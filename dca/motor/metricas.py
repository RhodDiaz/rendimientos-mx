"""Resume una simulación en unos cuantos números."""

import pandas as pd


class TasaInternaRetorno:
    """Tasa anual que iguala las aportaciones, cada una con su antigüedad, al valor final.

    Se resuelve por bisección: probar una tasa a la mitad del intervalo y quedarse con
    la mitad que contiene la respuesta. Es válida porque todos los depósitos son
    positivos y su valor futuro siempre crece con la tasa, así que la solución es única.
    """

    TASA_MINIMA = -0.9999
    TASA_MAXIMA = 100.0
    ITERACIONES = 80

    def calcular(self, aportes: pd.Series, valor_final: float) -> float:
        flujos = aportes[aportes > 0]
        anios = pd.Series((aportes.index[-1] - flujos.index).days / 365, index=flujos.index)
        if valor_final <= 0 or anios.max() == 0:
            return float("nan")
        baja, alta = self.TASA_MINIMA, self.TASA_MAXIMA
        for _ in range(self.ITERACIONES):
            media = (baja + alta) / 2
            if self._valor_futuro(flujos, anios, media) < valor_final:
                baja = media
            else:
                alta = media
        return round((baja + alta) / 2, 12) + 0.0

    def _valor_futuro(self, flujos: pd.Series, anios: pd.Series, tasa: float) -> float:
        return float((flujos * (1 + tasa) ** anios).sum())


class ResumenInversion:
    """Calcula las métricas de una historia, en pesos nominales o en pesos de hoy."""

    def __init__(self, historia: pd.DataFrame):
        self.historia = historia

    def calcular(self, en_pesos_de_hoy: bool = False) -> dict:
        sufijo = "_real" if en_pesos_de_hoy else ""
        aportes = self.historia["aporte" + sufijo]
        valor = self.historia["valor" + sufijo]
        aportado = float(aportes.sum())
        final = float(valor.iloc[-1])
        return {
            "aportado": aportado,
            "valor_final": final,
            "ganancia": final - aportado,
            "rendimiento": final / aportado - 1,
            "tir_anual": TasaInternaRetorno().calcular(aportes, final),
            "peor_momento": self._peor_momento(aportes, valor),
        }

    def rendimiento(self, en_pesos_de_hoy: bool = False) -> float:
        """Solo ganancia entre aportado. Evita calcular la TIR cuando no hace falta."""
        sufijo = "_real" if en_pesos_de_hoy else ""
        aportado = self.historia["aporte" + sufijo].sum()
        return float(self.historia["valor" + sufijo].iloc[-1] / aportado - 1)

    def _peor_momento(self, aportes: pd.Series, valor: pd.Series) -> float:
        """La mayor pérdida, en proporción a lo aportado hasta ese día."""
        return min(float((valor / aportes.cumsum() - 1).min()), 0.0)
