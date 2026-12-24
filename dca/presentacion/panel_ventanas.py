"""Pestaña para probar ventanas móviles con el instrumento elegido."""

import pandas as pd
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget

from dca.motor.ventanas import EstudioVentanas, ResumenVentanas
from dca.presentacion.componentes import TablaPeriodos, Tarjeta, VisorGrafica
from dca.presentacion.formato import Formato
from dca.presentacion.graficas import FabricaGraficas


class TareaVentanas(QThread):
    """Calcula las ventanas sin congelar la aplicación y se puede cancelar."""

    avance = Signal(int, int)
    termino = Signal(object)
    fallo = Signal(str)

    def __init__(self, estudio: EstudioVentanas, anios: int):
        super().__init__()
        self.estudio = estudio
        self.anios = anios

    def run(self) -> None:
        total = len(self.estudio.inicios(self.anios))
        filas = []
        try:
            for fila in self.estudio.recorrer(self.anios):
                if self.isInterruptionRequested():
                    return
                filas.append(fila)
                self.avance.emit(len(filas), total)
        except ValueError as error:
            self.fallo.emit(str(error))
            return
        self.termino.emit(pd.DataFrame(filas))


class TablaVentanas(TablaPeriodos):
    """Una fila por ventana. Doble clic la abre en la aplicación."""

    def __init__(self):
        super().__init__(("Inicio", "Fin", "DCA", "Inversión única", "Terminó con más"))

    def mostrar(self, ventanas: pd.DataFrame, sufijo: str) -> None:
        self.llenar(ventanas, [self._textos(v, sufijo) for v in ventanas.to_dict("records")])

    def _textos(self, ventana: dict, sufijo: str) -> tuple[str, ...]:
        # Con el mismo dinero nominal, gana quien rindió más en pesos de cada fecha.
        ganador = "DCA" if ventana["dca"] > ventana["unica"] else "Inversión única"
        return (
            Formato.fecha(ventana["inicio"]), Formato.fecha(ventana["fin"]),
            Formato.porcentaje(ventana["dca" + sufijo]),
            Formato.porcentaje(ventana["unica" + sufijo]), ganador,
        )


class PanelVentanas(QWidget):
    """Muestra el conteo, la gráfica y la lista de ventanas."""

    EXPLICACION = (
        "Una ventana es un periodo de duración fija que se va recorriendo mes a mes: la primera "
        "empieza en enero, la segunda en febrero, y así. Repetir el experimento en todas muestra "
        "si un resultado fue la regla o suerte de la fecha. Es «perdida» cuando la inversión única "
        "terminó comprando menos cosas que el dinero que pusiste (franjas grises)."
    )
    TITULOS = {
        "dca_supera_unica": "DCA terminó con más que la inversión única",
        "dca_gana_pesos": "DCA terminó con más dinero del que pusiste",
        "dca_gana_a_inflacion": "DCA le ganó a la inflación",
        "unica_gana_a_inflacion": "Inversión única le ganó a la inflación",
    }
    cambio_duracion = Signal()

    def __init__(self):
        super().__init__()
        self.ventanas = pd.DataFrame()
        self.en_pesos_de_hoy = False
        self.anios = QSpinBox(minimum=1, maximum=20, value=5, suffix=" años")
        self.anios.setKeyboardTracking(False)
        self.solo_perdidas = QPushButton("Ver solo las perdidas", checkable=True)
        self.estado = QLabel(objectName="suave")
        self.perdidas = Tarjeta("Ventanas perdidas")
        self.eventos = {evento: Tarjeta(titulo) for evento, titulo in self.TITULOS.items()}
        for tarjeta in (self.perdidas, *self.eventos.values()):
            tarjeta.permitir_dos_renglones()
        self.visor = VisorGrafica()
        self.tabla = TablaVentanas()
        self._acomodar()
        self.anios.valueChanged.connect(self._avisar_duracion)
        self.solo_perdidas.toggled.connect(self._mostrar_elegidas)

    def mostrar_avance(self, hechas: int, total: int) -> None:
        self.estado.setText(f"Calculando {hechas} de {total}…")

    def mostrar(self, ventanas: pd.DataFrame, en_pesos_de_hoy: bool) -> None:
        self.ventanas = ventanas
        self.en_pesos_de_hoy = en_pesos_de_hoy
        if ventanas.empty:
            self.mostrar_mensaje("La historia de este instrumento no alcanza para esa duración.")
            return
        conteo = ResumenVentanas().contar(ventanas)
        self.perdidas.mostrar(
            f"{conteo['perdidas']} de {conteo['total']}", "ventanas probadas"
        )
        self.visor.mostrar(FabricaGraficas().rendimiento_por_ventana(ventanas, en_pesos_de_hoy))
        self._mostrar_elegidas()
        sin_compras = int(ventanas["dca_sin_compras"].sum())
        aviso = (
            f"En {sin_compras} ventanas el DCA no compró nada: no juntó lo que cuesta un título."
            if sin_compras else "Doble clic en una ventana de la lista para abrirla."
        )
        self.estado.setText(aviso)

    def mostrar_mensaje(self, mensaje: str) -> None:
        """Vacía la pestaña y explica por qué."""
        self.ventanas = pd.DataFrame()
        self.estado.setText(mensaje)
        self.tabla.setRowCount(0)
        self.visor.vaciar()
        for tarjeta in (self.perdidas, *self.eventos.values()):
            tarjeta.mostrar("—", "")

    def _texto_de_evento(self, veces: int, total: int) -> tuple[str, str]:
        if total == 0:
            return "—", "no hubo ventanas perdidas"
        tipo = "perdidas" if self.solo_perdidas.isChecked() else "ventanas"
        return Formato.porcentaje(veces / total), f"{veces} de {total} {tipo}"

    def _mostrar_elegidas(self, *_) -> None:
        """Las tarjetas y la lista cuentan las mismas ventanas: todas o solo las perdidas."""
        if self.ventanas.empty:
            return
        elegidas = self.ventanas
        if self.solo_perdidas.isChecked():
            elegidas = elegidas[elegidas["perdida"]]
        conteo = ResumenVentanas().contar(elegidas)
        for evento, tarjeta in self.eventos.items():
            tarjeta.mostrar(*self._texto_de_evento(conteo[evento], conteo["total"]))
        self.tabla.mostrar(elegidas, "_real" if self.en_pesos_de_hoy else "")

    def _avisar_duracion(self, *_) -> None:
        self.anios.setSuffix(" año" if self.anios.value() == 1 else " años")
        self.cambio_duracion.emit()

    def _acomodar(self) -> None:
        opciones = QHBoxLayout()
        opciones.setSpacing(10)
        opciones.addWidget(QLabel("Duración de cada ventana"))
        opciones.addWidget(self.anios)
        opciones.addWidget(self.solo_perdidas)
        opciones.addWidget(self.estado, stretch=1)
        tarjetas = QHBoxLayout()
        tarjetas.setSpacing(12)
        for tarjeta in (self.perdidas, *self.eventos.values()):
            tarjetas.addWidget(tarjeta)
        columna = QVBoxLayout(self)
        columna.setContentsMargins(0, 8, 0, 0)
        columna.setSpacing(10)
        columna.addWidget(QLabel(self.EXPLICACION, wordWrap=True, objectName="suave"))
        columna.addLayout(opciones)
        columna.addLayout(tarjetas)
        columna.addWidget(self.visor, stretch=3)
        columna.addWidget(self.tabla, stretch=2)
