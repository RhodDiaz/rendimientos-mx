"""Une calendario, planes, simulador, inflación y métricas. Es la entrada al motor."""

from dataclasses import dataclass

import pandas as pd

from dca.motor.calendario import CalendarioAportaciones
from dca.motor.inflacion import Deflactor
from dca.motor.metricas import ResumenInversion
from dca.motor.planes import PlanDCA, PlanEfectivo, PlanInversionUnica
from dca.motor.simulador import Simulador


@dataclass(frozen=True)
class Resultado:
    """Mercado del periodo y la historia diaria de cada estrategia."""

    mercado: pd.DataFrame
    historias: dict[str, pd.DataFrame]

    def resumen(self, en_pesos_de_hoy: bool = False) -> pd.DataFrame:
        """Una fila por estrategia y una columna por métrica."""
        filas = {
            nombre: ResumenInversion(historia).calcular(en_pesos_de_hoy)
            for nombre, historia in self.historias.items()
        }
        return pd.DataFrame.from_dict(filas, orient="index")


class Experimento:
    """Compara las tres estrategias con los mismos precios, fechas y pesos."""

    PLANES = (PlanDCA(), PlanInversionUnica(), PlanEfectivo())

    def __init__(self, mercado: pd.DataFrame, deflactor: Deflactor):
        self.mercado = mercado
        self.deflactor = deflactor

    def ejecutar(
        self, inicio, fin, presupuesto_mensual: float, frecuencia: str
    ) -> Resultado:
        periodo = self.mercado.loc[pd.Timestamp(inicio) : pd.Timestamp(fin)]
        if periodo.empty:
            raise ValueError("No hay precios en el periodo elegido")
        calendario = CalendarioAportaciones(presupuesto_mensual, frecuencia).generar(periodo.index)
        simulador = Simulador(periodo)
        historias = {}
        for plan in self.PLANES:
            historia = simulador.ejecutar(plan.construir(calendario))
            historias[plan.nombre] = self.deflactor.expresar_en_pesos_de_hoy(historia)
        return Resultado(periodo, historias)
