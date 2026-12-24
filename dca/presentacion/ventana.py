"""Ventana principal: recibe elecciones, llama al motor y muestra el resultado."""

import os

from PySide6.QtCore import QDate, QTimer
from PySide6.QtWidgets import (
    QHBoxLayout, QInputDialog, QLabel, QMainWindow, QMessageBox, QStackedWidget, QTabBar, QTextBrowser, QVBoxLayout, QWidget,
)

from dca.datos.catalogo import AltaInstrumento, CatalogoInstrumentos
from dca.datos.repositorio import RepositorioMercado
from dca.datos.yahoo import BuscadorYahoo, DescargadorYahoo
from dca.motor.anios import RendimientoPorAnio
from dca.motor.compras import DetectorPrimeraCompra
from dca.motor.experimento import Experimento
from dca.motor.inflacion import Deflactor
from dca.motor.precios import CostoPromedio, ResumenPrecio
from dca.motor.ventanas import EstudioVentanas
from dca.presentacion.buscador import DialogoBuscador
from dca.presentacion.componentes import FilaPrecios, PanelLateral, TablaResumen, VisorGrafica
from dca.presentacion.estilo import HOJA_DE_ESTILO
from dca.presentacion.explicacion import Explicacion
from dca.presentacion.formato import AvisoDeCompras, Conclusion, NotaDeUnidades
from dca.presentacion.graficas import FabricaGraficas
from dca.presentacion.panel_anios import PanelAnios
from dca.presentacion.panel_ventanas import PanelVentanas, TareaVentanas
from dca.presentacion.tareas import TareaEnSegundoPlano


class VentanaPrincipal(QMainWindow):
    INSTRUMENTO_INICIAL = "VOO"
    PAUSA_VENTANAS_MS = 400

    def __init__(self, repositorio: RepositorioMercado, catalogo: CatalogoInstrumentos):
        super().__init__()
        self.repositorio = repositorio
        self.catalogo = catalogo
        self.graficas = FabricaGraficas()
        self.descarga: TareaEnSegundoPlano | None = None
        self.tarea_ventanas: TareaVentanas | None = None
        self.ventanas_calculadas: tuple | None = None
        self.controles = PanelLateral()
        self.titulo = QLabel(objectName="titulo")
        self.nombre_real = QLabel(objectName="suave")
        self.aviso = QLabel(wordWrap=True, objectName="aviso")
        self.unidades = QLabel(wordWrap=True, objectName="suave")
        self.conclusion = QLabel(wordWrap=True, objectName="conclusion")
        self.precios = FilaPrecios()
        self.tabla = TablaResumen()
        self.visor_valor, self.visor_precio = VisorGrafica(), VisorGrafica()
        self.explicacion = QTextBrowser()
        self.panel_anios = PanelAnios()
        self.panel_ventanas = PanelVentanas()
        # Espera a que el usuario termine de cambiar opciones antes de recalcular.
        self.pausa_ventanas = QTimer(self, singleShot=True, interval=self.PAUSA_VENTANAS_MS)
        self._acomodar()
        self._conectar()
        self.controles.mostrar_instrumentos(catalogo.todos(), self.INSTRUMENTO_INICIAL)
        self.cargar_instrumento(self.INSTRUMENTO_INICIAL)

    def cargar_instrumento(self, clave: str) -> None:
        instrumento = self.catalogo.todos()[clave]
        mercado = self.repositorio.leer_mercado(instrumento)
        self.experimento = Experimento(mercado, Deflactor(self.repositorio.leer_inpc()))
        self.anios = RendimientoPorAnio(mercado, self.experimento.deflactor).calcular()
        self._escribir_titulo(instrumento)
        self.controles.fijar_rango(mercado.index[0], mercado.index[-1])
        self.recalcular()

    def recalcular(self) -> None:
        try:
            self.resultado = self.experimento.ejecutar(
                self.controles.inicio.date().toPython(), self.controles.fin.date().toPython(),
                self.controles.monto.value(), self.controles.frecuencia.currentText(),
            )
        except ValueError as error:
            self.conclusion.setText(str(error))
            return
        self._mostrar()

    def _mostrar(self) -> None:
        en_pesos_de_hoy = self.controles.inflacion.isChecked()
        resumen = self.resultado.resumen(en_pesos_de_hoy)
        precio = ResumenPrecio().calcular(self.resultado.mercado)
        costo = CostoPromedio().calcular(self.resultado.mercado, self.resultado.historias["DCA"])
        costo_final = float(costo["costo_promedio"].iloc[-1])
        self.conclusion.setText(Conclusion().redactar(resumen, en_pesos_de_hoy))
        self._mostrar_notas(en_pesos_de_hoy)
        self.precios.mostrar(precio, costo_final)
        self.tabla.mostrar(resumen)
        self.explicacion.setHtml(Explicacion().redactar(resumen, precio, costo_final))
        self.visor_valor.mostrar(self.graficas.valor_del_portafolio(self.resultado, en_pesos_de_hoy))
        self.visor_precio.mostrar(self.graficas.precio_y_costo(self.resultado))
        self.panel_anios.mostrar(self.anios, en_pesos_de_hoy)
        self._preparar_ventanas()

    def _mostrar_notas(self, en_pesos_de_hoy: bool) -> None:
        historias = self.resultado.historias
        self.unidades.setText(NotaDeUnidades().redactar(
            historias["DCA"], self.experimento.deflactor.mes_base, en_pesos_de_hoy))
        frecuencia = self.controles.frecuencia.currentText()
        detector = DetectorPrimeraCompra()
        self.aviso.setText(AvisoDeCompras().redactar(
            detector.detectar(historias["DCA"], frecuencia),
            detector.detectar(historias["Inversión única"], frecuencia),
            self.controles.monto.value(),
        ))
        self._acomodar_segun_pestana()

    # --- Ventanas móviles -----------------------------------------------------------

    def _en_ventanas(self) -> bool:
        return self.paginas.currentWidget() is self.panel_ventanas

    def _acomodar_segun_pestana(self, *_) -> None:
        """Los datos del periodo elegido solo se ven en las pestañas que hablan de él."""
        usa_periodo = self.paginas.currentWidget() not in (self.panel_anios, self.panel_ventanas)
        for pieza in (self.conclusion, self.precios, self.tabla):
            pieza.setVisible(usa_periodo)
        self.aviso.setVisible(bool(self.aviso.text()) and usa_periodo)

    def _cambiar_pestana(self, indice: int) -> None:
        self.paginas.setCurrentIndex(indice)
        self._acomodar_segun_pestana()
        self._preparar_ventanas()

    def _opciones_ventanas(self) -> tuple:
        return (
            self.experimento, self.controles.monto.value(),
            self.controles.frecuencia.currentText(), self.panel_ventanas.anios.value(),
        )

    def _preparar_ventanas(self) -> None:
        """Solo calcula si la pestaña está abierta y algo cambió desde la última vez."""
        if not self._en_ventanas():
            return
        if self.ventanas_calculadas == self._opciones_ventanas():
            self.panel_ventanas.mostrar(
                self.panel_ventanas.ventanas, self.controles.inflacion.isChecked())
            return
        self.pausa_ventanas.start()

    def calcular_ventanas(self) -> None:
        self._cancelar_ventanas()
        self.ventanas_calculadas = None
        self.opciones_en_curso = self._opciones_ventanas()
        experimento, monto, frecuencia, anios = self.opciones_en_curso
        self.panel_ventanas.mostrar_mensaje("Calculando…")
        self.tarea_ventanas = TareaVentanas(EstudioVentanas(experimento, monto, frecuencia), anios)
        self.tarea_ventanas.avance.connect(self.panel_ventanas.mostrar_avance)
        self.tarea_ventanas.termino.connect(self._terminaron_ventanas)
        self.tarea_ventanas.fallo.connect(self.panel_ventanas.mostrar_mensaje)
        self.tarea_ventanas.start()

    def _terminaron_ventanas(self, ventanas) -> None:
        self.ventanas_calculadas = self.opciones_en_curso
        self.panel_ventanas.mostrar(ventanas, self.controles.inflacion.isChecked())

    def _cancelar_ventanas(self) -> None:
        if self.tarea_ventanas is None:
            return
        self.tarea_ventanas.disconnect(self)
        self.tarea_ventanas.disconnect(self.panel_ventanas)
        self.tarea_ventanas.requestInterruption()
        self.tarea_ventanas.wait()
        self.tarea_ventanas = None

    def abrir_ventana(self, inicio, fin) -> None:
        """Lleva a las fechas de una ventana o de un año y muestra su gráfica."""
        self.barra.setCurrentIndex(self.paginas.indexOf(self.pestana_valor))
        self.controles.inicio.setDate(QDate(inicio.year, inicio.month, inicio.day))
        self.controles.fin.setDate(QDate(fin.year, fin.month, fin.day))

    # --- Tickers y descargas --------------------------------------------------------

    def _abrir_buscador(self) -> None:
        alta = AltaInstrumento(self.repositorio, DescargadorYahoo())
        dialogo = DialogoBuscador(BuscadorYahoo(), alta, self)
        if dialogo.exec():
            self.agregar_instrumento(dialogo.instrumento)

    def agregar_instrumento(self, instrumento) -> None:
        self.catalogo.agregar(instrumento)
        self.controles.mostrar_instrumentos(self.catalogo.todos(), instrumento.clave)
        self.cargar_instrumento(instrumento.clave)

    def quitar_instrumento(self, clave: str) -> None:
        self.catalogo.quitar(clave)
        self.controles.mostrar_instrumentos(self.catalogo.todos(), self.INSTRUMENTO_INICIAL)
        self.cargar_instrumento(self.INSTRUMENTO_INICIAL)

    def _pedir_apodo(self, clave: str) -> None:
        instrumento = self.catalogo.todos()[clave]
        apodo, aceptado = QInputDialog.getText(
            self, "Cambiar apodo", f"Apodo para {instrumento.nombre} ({instrumento.ticker}).\n"
            "Déjalo vacío para usar el original.", text=instrumento.como_mostrarlo)
        if aceptado:
            self.poner_apodo(clave, apodo)

    def poner_apodo(self, clave: str, apodo: str) -> None:
        self.catalogo.poner_apodo(clave, apodo)
        self.controles.mostrar_instrumentos(self.catalogo.todos(), clave)
        self._escribir_titulo(self.catalogo.todos()[clave])

    def _escribir_titulo(self, instrumento) -> None:
        self.titulo.setText(instrumento.como_mostrarlo)
        self.nombre_real.setText(f"{instrumento.ticker} · {instrumento.nombre}")

    def _actualizar_datos(self) -> None:
        self.controles.actualizar.setEnabled(False)
        self.controles.actualizar.setText("Descargando…")
        self.descarga = TareaEnSegundoPlano(
            self.repositorio.actualizar, list(self.catalogo.todos().values()),
            os.environ.get("BANXICO_TOKEN", ""),
        )
        self.descarga.termino.connect(self._termino_descarga)
        self.descarga.fallo.connect(self._fallo_descarga)
        self.descarga.start()

    def _termino_descarga(self, _) -> None:
        self._liberar_boton()
        self.cargar_instrumento(self.controles.clave())

    def _fallo_descarga(self, error: str) -> None:
        self._liberar_boton()
        QMessageBox.warning(self, "No se pudieron actualizar los datos", error)

    def _liberar_boton(self) -> None:
        self.controles.actualizar.setEnabled(True)
        self.controles.actualizar.setText("Actualizar datos")

    def closeEvent(self, evento) -> None:
        """Deja terminar la descarga en curso; cortarla dejaría archivos a medias."""
        self._cancelar_ventanas()
        if self.descarga is not None:
            self.descarga.wait()
        super().closeEvent(evento)

    # --- Construcción ---------------------------------------------------------------

    def _acomodar(self) -> None:
        self.setWindowTitle("Rendimientos MX")
        self.setStyleSheet(HOJA_DE_ESTILO)
        self.resize(1320, 880)
        contenido = QWidget(objectName="contenido")
        columna = QVBoxLayout(contenido)
        columna.setContentsMargins(24, 18, 24, 20)
        columna.setSpacing(12)
        encabezado = QVBoxLayout()
        encabezado.setSpacing(0)
        encabezado.addWidget(self.titulo)
        encabezado.addWidget(self.nombre_real)
        columna.addLayout(encabezado)
        self._crear_pestanas()
        columna.addWidget(self.barra)
        columna.addWidget(self.conclusion)
        columna.addWidget(self.aviso)
        columna.addWidget(self.precios)
        columna.addWidget(self.paginas, stretch=1)
        columna.addWidget(self.tabla)
        centro = QWidget()
        fila = QHBoxLayout(centro)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(0)
        fila.addWidget(self.controles)
        fila.addWidget(contenido, stretch=1)
        self.setCentralWidget(centro)

    def _crear_pestanas(self) -> None:
        """La barra va aparte de su contenido para que siempre quede bajo el título."""
        nota_costo = QLabel(Explicacion.COSTO_PROMEDIO, wordWrap=True, objectName="suave")
        self.pestana_valor = self._pestana_con_nota(self.unidades, self.visor_valor)
        pestana_precio = self._pestana_con_nota(nota_costo, self.visor_precio)
        self.barra = QTabBar(drawBase=False, expanding=False)
        self.paginas = QStackedWidget()
        for titulo, pagina in (
            ("Valor del portafolio", self.pestana_valor),
            ("Precio y costo promedio", pestana_precio),
            ("Año por año", self.panel_anios),
            ("Ventanas móviles", self.panel_ventanas),
            ("¿Qué significa todo esto?", self.explicacion),
        ):
            self.barra.addTab(titulo)
            self.paginas.addWidget(pagina)

    def _pestana_con_nota(self, nota: QLabel, visor: VisorGrafica) -> QWidget:
        pestana = QWidget()
        columna = QVBoxLayout(pestana)
        columna.setContentsMargins(0, 8, 0, 0)
        columna.addWidget(nota)
        columna.addWidget(visor, stretch=1)
        return pestana

    def _conectar(self) -> None:
        self.controles.cambio.connect(self.recalcular)
        self.controles.instrumento_elegido.connect(self.cargar_instrumento)
        self.controles.pidio_agregar.connect(self._abrir_buscador)
        self.controles.pidio_apodo.connect(self._pedir_apodo)
        self.barra.currentChanged.connect(self._cambiar_pestana)
        self.panel_ventanas.cambio_duracion.connect(self._preparar_ventanas)
        self.panel_anios.tabla.abrir.connect(self.abrir_ventana)
        self.panel_ventanas.tabla.abrir.connect(self.abrir_ventana)
        self.pausa_ventanas.timeout.connect(self.calcular_ventanas)
        self.controles.pidio_quitar.connect(self.quitar_instrumento)
        self.controles.pidio_actualizar.connect(self._actualizar_datos)
