"""Convierte pesos de una fecha a pesos de hoy."""

import pandas as pd


class Deflactor:
    """Usa el INPC mensual. «Hoy» es el último mes publicado.

    Pesos de hoy = pesos de entonces × (INPC de hoy / INPC de entonces).
    """

    def __init__(self, inpc: pd.Series):
        self.inpc = inpc.dropna().sort_index()
        self.mes_base = self.inpc.index[-1]

    def factores(self, fechas: pd.DatetimeIndex) -> pd.Series:
        """Un factor por fecha. Si el mes aún no se publica, se usa el último conocido."""
        meses = fechas.to_period("M")
        if meses[0] < self.inpc.index[0]:
            raise ValueError("No hay INPC para el inicio del periodo")
        calendario = pd.period_range(self.inpc.index[0], max(meses[-1], self.mes_base), freq="M")
        mensual = self.inpc.reindex(calendario).ffill()
        factor_mensual = self.inpc.iloc[-1] / mensual
        return pd.Series(factor_mensual.reindex(meses).to_list(), index=fechas, name="factor")

    def expresar_en_pesos_de_hoy(self, historia: pd.DataFrame) -> pd.DataFrame:
        """Agrega a una simulación las columnas `aporte_real` y `valor_real`."""
        factor = self.factores(historia.index)
        return historia.assign(
            aporte_real=historia["aporte"] * factor,
            valor_real=historia["valor"] * factor,
        )
