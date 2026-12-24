"""Rendimiento del instrumento en cada año calendario."""

import pandas as pd

from dca.motor.inflacion import Deflactor
from dca.motor.precios import ResumenPrecio


class RendimientoPorAnio:
    """Mide cada año por separado: comprar el primer día hábil y esperar al último.

    El año en curso llega hasta el último dato. No depende de tu presupuesto ni de
    comprar títulos enteros; solo del instrumento.
    """

    # Un año cuenta completo si su primer dato cae en la primera semana. A veces falta un día.
    ULTIMO_DIA_DE_ARRANQUE = 7

    def __init__(self, mercado: pd.DataFrame, deflactor: Deflactor):
        self.mercado = mercado
        self.deflactor = deflactor

    def calcular(self) -> pd.DataFrame:
        """Una fila por año, del más antiguo al más reciente."""
        return pd.DataFrame(
            [self._medir(anio, dias) for anio, dias in self.mercado.groupby(self.mercado.index.year)]
        )

    def _medir(self, anio: int, mercado: pd.DataFrame) -> dict:
        crecimiento = self._crecimiento_con_dividendos(mercado)
        inicio, fin = mercado.index[0], mercado.index[-1]
        precios_subieron = self._alza_de_precios(inicio, fin)
        return {
            "anio": anio,
            "inicio": inicio,
            "fin": fin,
            "cambio_precio": ResumenPrecio().calcular(mercado)["cambio"],
            "rendimiento": crecimiento - 1,
            "inflacion": precios_subieron - 1,
            "rendimiento_real": crecimiento / precios_subieron - 1,
            "desde_enero": inicio.month == 1 and inicio.day <= self.ULTIMO_DIA_DE_ARRANQUE,
            "terminado": self._ya_termino(fin),
        }

    def _crecimiento_con_dividendos(self, mercado: pd.DataFrame) -> float:
        """En cuánto se convierte un peso si cada dividendo se reinvierte ese mismo día.

        Quien compra el primer día no tiene derecho al dividendo de ese día.
        """
        split = mercado["split"].where(mercado["split"] > 0, 1.0)
        diario = split * (mercado["cierre"] + mercado["dividendo"]) / mercado["cierre"].shift()
        primer_dia = mercado["cierre"].iloc[0] / mercado["apertura"].iloc[0]
        return float(primer_dia * diario.iloc[1:].prod())

    def _alza_de_precios(self, inicio: pd.Timestamp, fin: pd.Timestamp) -> float:
        """Compara con el INPC del mes anterior, como la inflación anual oficial.

        El INPC de enero es el promedio de todo enero; el nivel de precios con que
        empieza el año es el de diciembre.
        """
        extremos = pd.DatetimeIndex([inicio - pd.DateOffset(months=1), fin])
        factores = self.deflactor.factores(extremos)
        return float(factores.iloc[0] / factores.iloc[-1])

    def _ya_termino(self, fin: pd.Timestamp) -> bool:
        if fin < self.mercado.index[-1]:
            return True
        # Es el último dato: el año terminó solo si ya no quedan días hábiles en él.
        return pd.bdate_range(fin + pd.Timedelta(days=1), pd.Timestamp(fin.year, 12, 31)).empty


class ResumenAnios:
    """Cuenta y compara solo años completos; uno a medias no es comparable."""

    def calcular(self, anios: pd.DataFrame, columna: str) -> dict:
        completos = anios[anios["desde_enero"] & anios["terminado"]]
        if completos.empty:
            return {"completos": 0, "con_ganancia": 0, "mejor": None, "peor": None}
        return {
            "completos": len(completos),
            "con_ganancia": int((completos[columna] > 0).sum()),
            "mejor": completos.loc[completos[columna].idxmax()],
            "peor": completos.loc[completos[columna].idxmin()],
        }
