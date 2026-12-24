"""Contrasta cada cotización mexicana con su acción de origen."""

import pandas as pd


class AuditorCotizaciones:
    """Un título del SIC debería valer lo mismo que en su bolsa de origen, en pesos.

    La diferencia entre ambos revela cotizaciones viejas o erróneas. `origen` es el
    cierre en dólares y `fix` el tipo de cambio.
    """

    DESVIACION_ANOMALA = 0.20
    DESVIACION_TOLERADA = 0.10
    PERCENTIL = 0.95

    def __init__(self, origen: pd.Series, fix: pd.Series):
        self.origen = origen
        self.fix = fix

    def desviacion(self, tabla: pd.DataFrame) -> pd.Series:
        """Distancia relativa entre el cierre mexicano y el de origen convertido."""
        esperado = self.origen.reindex(tabla.index, method="ffill") * self.fix.reindex(
            tabla.index, method="ffill"
        )
        return (tabla["cierre"] / esperado - 1).abs()

    def inicio_confiable(self, tabla: pd.DataFrame) -> pd.Timestamp:
        """Primer año desde el cual ningún año posterior falla la prueba.

        Un año falla si más del 5% de sus días se desvía más de 10%.
        """
        desviacion = self.desviacion(tabla)
        por_anio = desviacion.groupby(desviacion.index.year).quantile(self.PERCENTIL)
        fallidos = por_anio[por_anio > self.DESVIACION_TOLERADA]
        if fallidos.empty:
            return tabla.index[0]
        return pd.Timestamp(year=int(fallidos.index[-1]) + 1, month=1, day=1)

    def quitar_anomalias(self, tabla: pd.DataFrame) -> pd.DataFrame:
        """Descarta días sueltos que se alejan más de 20% de su origen."""
        return tabla[self.desviacion(tabla) <= self.DESVIACION_ANOMALA]
