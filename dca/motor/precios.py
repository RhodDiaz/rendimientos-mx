"""Precio de mercado y costo promedio en la misma escala, aunque haya splits."""

import pandas as pd

from dca.splits import factor_de_splits_posteriores


class CostoPromedio:
    """Compara lo que cuesta un título con lo que ha costado en promedio al DCA.

    Mientras el precio esté arriba del costo promedio, los títulos valen más de lo que
    se pagó por ellos. Todo se expresa en títulos del final del periodo; si no, un split
    10×1 se vería como una caída de 90%.
    """

    def calcular(self, mercado: pd.DataFrame, historia: pd.DataFrame) -> pd.DataFrame:
        factor = factor_de_splits_posteriores(mercado["split"])
        gastado = (historia["titulos_comprados"] * mercado["apertura"]).cumsum()
        titulos = (historia["titulos_comprados"] * factor).cumsum()
        return pd.DataFrame(
            {"precio": mercado["cierre"] / factor, "costo_promedio": gastado / titulos.where(titulos > 0)}
        )


class ResumenPrecio:
    """Precio al empezar y al terminar, en títulos del final del periodo."""

    def calcular(self, mercado: pd.DataFrame) -> dict:
        factor = factor_de_splits_posteriores(mercado["split"])
        inicial = float(mercado["apertura"].iloc[0] / factor.iloc[0])
        final = float(mercado["cierre"].iloc[-1])
        return {
            "inicial": inicial,
            "final": final,
            "cambio": final / inicial - 1,
            "hubo_split": bool(factor.iloc[0] != 1),
            "fecha_inicial": mercado.index[0],
            "fecha_final": mercado.index[-1],
        }
