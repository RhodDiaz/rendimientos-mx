"""Piezas de la ventana: controles, tarjetas, tabla y visor de gráficas."""

import tempfile
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs
from PySide6.QtCore import QDate, QSize, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from dca.configuracion import CATALOGO, PALETA, Instrumento
from dca.motor.calendario import FRECUENCIAS
from dca.presentacion.calendario import CampoFecha
from dca.presentacion.formato import Formato
from dca.presentacion.graficas import FabricaGraficas


class PanelLateral(QWidget):
    """Lista de instrumentos y opciones de inversión. Solo avisa; no calcula."""

    ALTO_OPCION = 48

    cambio = Signal()
    instrumento_elegido = Signal(str)
    pidio_agregar = Signal()
    pidio_quitar = Signal(str)
    pidio_apodo = Signal(str)
    pidio_actualizar = Signal()

    def __init__(self):
        super().__init__(objectName="lateral")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.lista = QListWidget()
        self.lista.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.lista.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.lista.setResizeMode(QListWidget.ResizeMode.Adjust)
        # Sin esto, un nombre largo ensancha los renglones en vez de cortarse con «…».
        self.lista.setSizeAdjustPolicy(QListWidget.SizeAdjustPolicy.AdjustIgnored)
        self.agregar = QPushButton("Agregar ticker")
        self.apodo = QPushButton("Cambiar apodo")
        self.quitar = QPushButton("Quitar")
        self.campo_inicio = CampoFecha("Desde", "Más antigua", va_al_inicio=True)
        self.campo_fin = CampoFecha("Hasta", "Más reciente", va_al_inicio=False)
        self.inicio, self.fin = self.campo_inicio.fecha, self.campo_fin.fecha
        self.monto = QSpinBox(minimum=100, maximum=10_000_000, singleStep=1000, value=10_000)
        self.monto.setPrefix("$")
        self.monto.setGroupSeparatorShown(True)
        self.monto.setKeyboardTracking(False)
        self.frecuencia = QComboBox()
        self.frecuencia.addItems(FRECUENCIAS)
        self.frecuencia.setCurrentText("mensual")
        self.inflacion = QPushButton("Ajuste por inflación", checkable=True)
        self.actualizar = QPushButton("Actualizar datos")
        self.rango = QLabel(wordWrap=True, objectName="suave")
        self._acomodar()
        self._conectar()

    def clave(self) -> str:
        return self.lista.currentItem().data(Qt.ItemDataRole.UserRole)

    def mostrar_instrumentos(self, instrumentos: dict[str, Instrumento], elegido: str) -> None:
        """Rellena la lista y deja seleccionado `elegido`, sin avisar del cambio."""
        self.lista.blockSignals(True)
        self.lista.clear()
        for clave, instrumento in instrumentos.items():
            detalle = f"{instrumento.ticker} · {instrumento.nombre}"
            opcion = QListWidgetItem(f"{instrumento.como_mostrarlo}\n{detalle}")
            opcion.setToolTip(detalle)
            opcion.setSizeHint(QSize(0, self.ALTO_OPCION))
            opcion.setData(Qt.ItemDataRole.UserRole, clave)
            self.lista.addItem(opcion)
            if clave == elegido:
                self.lista.setCurrentItem(opcion)
        self.lista.blockSignals(False)
        self._revisar_quitar()

    def elegir(self, clave: str) -> None:
        for fila in range(self.lista.count()):
            if self.lista.item(fila).data(Qt.ItemDataRole.UserRole) == clave:
                self.lista.setCurrentRow(fila)

    def fijar_rango(self, primero: pd.Timestamp, ultimo: pd.Timestamp) -> None:
        """Limita las fechas a la historia disponible y propone todo el periodo."""
        minimo, maximo = QDate(primero.year, primero.month, 1), QDate(ultimo.year, ultimo.month, ultimo.day)
        self.campo_inicio.fijar_rango(minimo, maximo)
        self.campo_fin.fijar_rango(minimo, maximo)
        self.rango.setText(f"Hay datos del {Formato.fecha(primero)} al {Formato.fecha(ultimo)}.")

    def _acomodar(self) -> None:
        self.setFixedWidth(272)
        columna = QVBoxLayout(self)
        columna.setContentsMargins(16, 16, 16, 16)
        columna.setSpacing(6)
        columna.addWidget(QLabel("INSTRUMENTOS", objectName="seccion"))
        columna.addWidget(self.lista, stretch=1)
        columna.addWidget(self.agregar)
        botones = QHBoxLayout()
        botones.addWidget(self.apodo, stretch=1)
        botones.addWidget(self.quitar)
        columna.addLayout(botones)
        columna.addWidget(QLabel("TU INVERSIÓN", objectName="seccion"))
        columna.addWidget(self.campo_inicio)
        columna.addWidget(self.campo_fin)
        for texto, control in (("Máximo por mes", self.monto), ("Frecuencia", self.frecuencia)):
            fila = QHBoxLayout()
            fila.addWidget(QLabel(texto))
            control.setFixedWidth(130)
            fila.addWidget(control)
            columna.addLayout(fila)
        columna.addWidget(self.rango)
        columna.addSpacing(4)
        columna.addWidget(self.inflacion)
        columna.addWidget(self.actualizar)

    def _conectar(self) -> None:
        self.lista.currentRowChanged.connect(self._avisar_instrumento)
        self.lista.itemDoubleClicked.connect(self._avisar_apodo)
        self.campo_inicio.cambio.connect(self._avisar_cambio)
        self.campo_fin.cambio.connect(self._avisar_cambio)
        self.monto.valueChanged.connect(self._avisar_cambio)
        self.frecuencia.currentIndexChanged.connect(self._avisar_cambio)
        self.inflacion.toggled.connect(self._avisar_cambio)
        self.agregar.clicked.connect(self._avisar_agregar)
        self.apodo.clicked.connect(self._avisar_apodo)
        self.quitar.clicked.connect(self._avisar_quitar)
        self.actualizar.clicked.connect(self._avisar_actualizar)

    def _revisar_quitar(self) -> None:
        """Los instrumentos del experimento no se quitan; los agregados sí."""
        self.quitar.setEnabled(self.clave() not in CATALOGO)

    def _avisar_cambio(self, *_) -> None:
        self.cambio.emit()

    def _avisar_instrumento(self, *_) -> None:
        self._revisar_quitar()
        self.instrumento_elegido.emit(self.clave())

    def _avisar_agregar(self, *_) -> None:
        self.pidio_agregar.emit()

    def _avisar_apodo(self, *_) -> None:
        self.pidio_apodo.emit(self.clave())

    def _avisar_quitar(self, *_) -> None:
        self.pidio_quitar.emit(self.clave())

    def _avisar_actualizar(self, *_) -> None:
        self.pidio_actualizar.emit()


class Tarjeta(QFrame):
    """Un dato importante, siempre a la vista."""

    def __init__(self, titulo: str):
        super().__init__(objectName="tarjeta")
        self.titulo = QLabel(titulo, objectName="suave")
        self.valor = QLabel(objectName="valor")
        self.detalle = QLabel(objectName="suave")
        columna = QVBoxLayout(self)
        columna.setContentsMargins(14, 10, 14, 10)
        columna.setSpacing(2)
        columna.addWidget(self.titulo)
        columna.addWidget(self.valor)
        columna.addWidget(self.detalle)

    def permitir_dos_renglones(self) -> None:
        """Para títulos largos. Se reserva el alto para que las tarjetas queden parejas."""
        self.titulo.setWordWrap(True)
        self.titulo.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.titulo.setFixedHeight(2 * self.titulo.fontMetrics().height() + 4)

    def mostrar(self, valor: str, detalle: str) -> None:
        self.valor.setText(valor)
        self.detalle.setText(detalle)


class FilaPrecios(QWidget):
    """Precio inicial, precio final, su cambio y el costo promedio del DCA."""

    def __init__(self):
        super().__init__()
        self.inicial = Tarjeta("Precio inicial")
        self.final = Tarjeta("Precio final")
        self.cambio = Tarjeta("Cambio del precio")
        self.costo = Tarjeta("Costo promedio del DCA")
        fila = QHBoxLayout(self)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(12)
        for tarjeta in (self.inicial, self.final, self.cambio, self.costo):
            fila.addWidget(tarjeta)

    def mostrar(self, precio: dict, costo_promedio: float) -> None:
        aviso = ", corregido por splits" if precio["hubo_split"] else ""
        self.inicial.mostrar(
            Formato.precio(precio["inicial"]), Formato.fecha(precio["fecha_inicial"]) + aviso
        )
        self.final.mostrar(Formato.precio(precio["final"]), Formato.fecha(precio["fecha_final"]))
        self.cambio.mostrar(Formato.porcentaje(precio["cambio"]), "sin dividendos ni inflación")
        self.costo.mostrar(Formato.precio(costo_promedio), "lo que pagaste por título")


class TablaPeriodos(QTableWidget):
    """Una fila por periodo. Doble clic avisa sus fechas para abrirlo en la gráfica."""

    abrir = Signal(object, object)

    def __init__(self, titulos: tuple[str, ...]):
        super().__init__(0, len(titulos))
        self.setHorizontalHeaderLabels(titulos)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.horizontalHeader().setHighlightSections(False)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(30)
        self.setShowGrid(False)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.cellDoubleClicked.connect(self._abrir_fila)
        self.periodos = pd.DataFrame()

    def llenar(self, periodos: pd.DataFrame, textos: list[tuple[str, ...]]) -> None:
        """`periodos` lleva las columnas inicio y fin; `textos`, lo que se lee en cada fila."""
        self.periodos = periodos
        self.setRowCount(len(textos))
        for fila, renglon in enumerate(textos):
            for columna, texto in enumerate(renglon):
                celda = QTableWidgetItem(texto)
                celda.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.setItem(fila, columna, celda)

    def _abrir_fila(self, fila: int, _columna: int) -> None:
        periodo = self.periodos.iloc[fila]
        self.abrir.emit(periodo["inicio"], periodo["fin"])


class TablaResumen(QTableWidget):
    """Una fila por estrategia, con las métricas del motor."""

    COLUMNAS = {
        "aportado": ("Aportado", Formato.pesos),
        "valor_final": ("Valor final", Formato.pesos),
        "ganancia": ("Ganancia", Formato.pesos),
        "rendimiento": ("Rendimiento", Formato.porcentaje),
        "tir_anual": ("Tasa anual (TIR)", Formato.porcentaje),
        "peor_momento": ("Peor momento", Formato.porcentaje),
    }
    AYUDAS = {
        "aportado": "Todo el dinero que se puso.",
        "valor_final": "Títulos al último precio de cierre, más el efectivo sin invertir.",
        "ganancia": "Valor final menos lo aportado.",
        "rendimiento": "Ganancia dividida entre lo aportado. No considera cuánto tiempo estuvo invertido.",
        "tir_anual": "Tasa anual que toma en cuenta la fecha de cada aportación.",
        "peor_momento": "La mayor pérdida que habrías visto, comparada con lo aportado hasta ese día.",
    }
    CON_SIGNO = ("ganancia", "rendimiento", "tir_anual")
    ALTO_FILA = 42

    def __init__(self):
        super().__init__(3, len(self.COLUMNAS) + 1)
        self.setHorizontalHeaderLabels(["Estrategia", *[titulo for titulo, _ in self.COLUMNAS.values()]])
        for columna, ayuda in enumerate(self.AYUDAS.values(), start=1):
            self.horizontalHeaderItem(columna).setToolTip(ayuda)
            self.horizontalHeaderItem(columna).setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
        self.horizontalHeaderItem(0).setTextAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.setColumnWidth(0, 190)
        self.horizontalHeader().setFixedHeight(36)
        self.horizontalHeader().setHighlightSections(False)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(self.ALTO_FILA)
        self.setShowGrid(False)
        self.setIconSize(QSize(22, 12))
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFixedHeight(36 + 3 * self.ALTO_FILA + 2)

    def mostrar(self, resumen: pd.DataFrame) -> None:
        for fila, estrategia in enumerate(resumen.index):
            self.setItem(fila, 0, QTableWidgetItem(self._muestra_de_linea(estrategia), estrategia))
            for columna, (metrica, (_, formato)) in enumerate(self.COLUMNAS.items(), start=1):
                valor = resumen.loc[estrategia, metrica]
                celda = QTableWidgetItem(formato(valor))
                celda.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if metrica in self.CON_SIGNO and round(valor, 3) != 0:
                    celda.setForeground(QColor(PALETA.verde if valor > 0 else PALETA.rojo))
                self.setItem(fila, columna, celda)

    def _muestra_de_linea(self, estrategia: str) -> QIcon:
        """El mismo trazo que en la gráfica, para reconocer cada estrategia."""
        estilo = FabricaGraficas.ESTILOS[estrategia]
        imagen = QPixmap(66, 36)
        imagen.setDevicePixelRatio(3)
        imagen.fill(Qt.GlobalColor.transparent)
        trazo = Qt.PenStyle.DotLine if estilo["dash"] == "dot" else Qt.PenStyle.SolidLine
        pintor = QPainter(imagen)
        pintor.setPen(QPen(QColor(estilo["color"]), 3, trazo))
        pintor.drawLine(1, 6, 21, 6)
        pintor.end()
        return QIcon(imagen)


class VisorGrafica(QWebEngineView):
    """Muestra una figura de Plotly. La biblioteca se guarda en disco para no usar internet."""

    PAGINA = """<!DOCTYPE html><html><head><meta charset="utf-8"><script src="plotly.min.js"></script>
<style>html, body {{ margin: 0; height: 100%; overflow: hidden; }}</style></head><body>{grafica}</body></html>"""

    def __init__(self):
        super().__init__()
        self.carpeta = tempfile.TemporaryDirectory()
        self._ruta("plotly.min.js").write_text(get_plotlyjs(), encoding="utf-8")

    def mostrar(self, figura: go.Figure) -> None:
        grafica = figura.to_html(
            full_html=False, include_plotlyjs=False, default_height="100vh",
            config={"displaylogo": False, "displayModeBar": False, "responsive": True},
        )
        archivo = self._ruta("grafica.html")
        archivo.write_text(self.PAGINA.format(grafica=grafica), encoding="utf-8")
        self.load(QUrl.fromLocalFile(str(archivo)))

    def vaciar(self) -> None:
        self.setHtml("")

    def _ruta(self, nombre: str) -> Path:
        return Path(self.carpeta.name) / nombre
