"""Cálculo de splits que comparten la capa de datos y el motor."""

import pandas as pd


def factor_de_splits_posteriores(splits: pd.Series) -> pd.Series:
    """Producto de los splits estrictamente posteriores a cada día.

    Un título de ese día equivale a esta cantidad de títulos al final de la serie.
    """
    proporciones = splits.where(splits > 0, 1.0)
    incluye_hoy = proporciones[::-1].cumprod()[::-1]
    return incluye_hoy / proporciones
