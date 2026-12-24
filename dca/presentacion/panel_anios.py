"""Pestaña con el rendimiento de cada año calendario."""

import pandas as pd
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from dca.motor.anios import ResumenAnios
from dca.presentacion.componentes import TablaPeriodos, Tarjeta, VisorGrafica
from dca.presentacion.formato import Formato
from dca.presentacion.graficas import FabricaGraficas


class PanelAnios(QWidget):
    """Muestra el año en curso, el mejor y el peor, la gráfica y la lista."""

    EXPLICACION = (
        "Lo que rindió cada año si compraste el primer día hábil y esperaste al último, con "
        "dividendos. El año en curso llega hasta el último dato. Usa toda la historia del "
        "instrumento, sin importar las fechas ni el monto de la izquierda. Las barras rayadas son "
        "años incompletos. Doble clic en un año de la lista para abrirlo."
    )
    TITULOS = ("Año", "Desde", "Hasta", "Solo precio", "Con dividendos", "Inflación", "Sobre la inflación")

    def __init__(self):
        super().__init__()
        self.actual = Tarjeta("En lo que va del año")
        self.ganadores = Tarjeta("Años con ganancia")
        self.mejor = Tarjeta("Mejor año")
        self.peor = Tarjeta("Peor año")
        self.visor = VisorGrafica()
        self.tabla = TablaPeriodos(self.TITULOS)
        self._acomodar()

    def mostrar(self, anios: pd.DataFrame, en_pesos_de_hoy: bool) -> None:
        columna = "rendimiento_real" if en_pesos_de_hoy else "rendimiento"
        self._mostrar_tarjetas(anios, columna)
        self.visor.mostrar(FabricaGraficas().rendimiento_por_anio(anios, en_pesos_de_hoy))
        recientes = anios.iloc[::-1]
        self.tabla.llenar(recientes, [self._textos(anio) for anio in recientes.to_dict("records")])

    def _mostrar_tarjetas(self, anios: pd.DataFrame, columna: str) -> None:
        ultimo = anios.iloc[-1]
        self.actual.titulo.setText(
            f"Todo {ultimo['anio']}" if ultimo["terminado"] else f"En lo que va de {ultimo['anio']}")
        self.actual.mostrar(
            Formato.porcentaje(ultimo[columna]),
            f"del {Formato.fecha(ultimo['inicio'])} al {Formato.fecha(ultimo['fin'])}",
        )
        resumen = ResumenAnios().calcular(anios, columna)
        self.ganadores.titulo.setText(
            "Años que le ganaron a la inflación" if columna == "rendimiento_real" else "Años con ganancia")
        self.ganadores.mostrar(f"{resumen['con_ganancia']} de {resumen['completos']}", "años completos")
        for tarjeta, anio in ((self.mejor, resumen["mejor"]), (self.peor, resumen["peor"])):
            if anio is None:
                tarjeta.mostrar("—", "aún no hay años completos")
            else:
                tarjeta.mostrar(Formato.porcentaje(anio[columna]), f"en {anio['anio']}")

    def _textos(self, anio: dict) -> tuple[str, ...]:
        numeros = ("cambio_precio", "rendimiento", "inflacion", "rendimiento_real")
        return (
            str(anio["anio"]), Formato.fecha(anio["inicio"]), Formato.fecha(anio["fin"]),
            *(Formato.porcentaje(anio[numero]) for numero in numeros),
        )

    def _acomodar(self) -> None:
        tarjetas = QHBoxLayout()
        tarjetas.setSpacing(12)
        for tarjeta in (self.actual, self.ganadores, self.mejor, self.peor):
            tarjetas.addWidget(tarjeta, stretch=1)
        columna = QVBoxLayout(self)
        columna.setContentsMargins(0, 8, 0, 0)
        columna.setSpacing(10)
        columna.addWidget(QLabel(self.EXPLICACION, wordWrap=True, objectName="suave"))
        columna.addLayout(tarjetas)
        columna.addWidget(self.visor, stretch=3)
        columna.addWidget(self.tabla, stretch=2)
