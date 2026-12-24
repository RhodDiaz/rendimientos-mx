"""Descarga series del Sistema de Información Económica (SIE) del Banco de México."""

import pandas as pd
import requests


SERIE_INPC = "SP1"
SERIE_FIX = "SF43718"


class ClienteBanxico:
    """API oficial. El token gratuito se pide en https://www.banxico.org.mx/SieAPIRest/service/v1/token"""

    DIRECCION = "https://www.banxico.org.mx/SieAPIRest/service/v1/series/{serie}/datos"

    def __init__(self, token: str):
        if not token:
            raise ValueError("Falta el token de Banxico (variable de entorno BANXICO_TOKEN)")
        self.token = token

    def descargar(self, serie: str) -> pd.Series:
        respuesta = requests.get(
            self.DIRECCION.format(serie=serie), headers={"Bmx-Token": self.token}, timeout=30
        )
        respuesta.raise_for_status()
        return self.interpretar(respuesta.json())

    @staticmethod
    def interpretar(contenido: dict) -> pd.Series:
        """Convierte la respuesta en una serie. «N/E» significa que no hay dato ese día."""
        tabla = pd.DataFrame(contenido["bmx"]["series"][0]["datos"])
        valores = pd.to_numeric(tabla["dato"].str.replace(",", ""), errors="coerce")
        valores.index = pd.DatetimeIndex(pd.to_datetime(tabla["fecha"], dayfirst=True), name="fecha")
        return valores.dropna().rename("valor").sort_index()


class PaginaPublicaBanxico:
    """Mismas series, tomadas de la gráfica pública del SIE. No necesita token.

    Es la alternativa cuando no hay token. No está documentada como API, así que
    Banxico podría cambiarla; por eso los datos descargados se guardan en CSV.
    """

    DIRECCION = "https://www.banxico.org.mx/SieInternet/consultaSerieGrafica.do"
    CUADROS = {SERIE_INPC: "CP154,1", SERIE_FIX: "CF102,3"}

    def descargar(self, serie: str) -> pd.Series:
        parametros = {
            "s": f"{serie},{self.CUADROS[serie]}",
            "versionSerie": "LA-MAS-RECIENTE",
            "l": "es",
        }
        respuesta = requests.get(self.DIRECCION, params=parametros, timeout=60)
        respuesta.raise_for_status()
        return self.interpretar(respuesta.json())

    @staticmethod
    def interpretar(contenido: dict) -> pd.Series:
        tabla = pd.DataFrame(contenido["valores"], columns=["fecha", "valor"])
        tabla["fecha"] = pd.to_datetime(tabla["fecha"])
        serie = tabla.set_index("fecha")["valor"].dropna()
        return serie[serie > 0].sort_index()
