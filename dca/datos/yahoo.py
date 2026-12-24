"""Busca tickers y descarga precios, dividendos y splits de Yahoo Finanzas."""

from dataclasses import dataclass

import pandas as pd
import yfinance


@dataclass(frozen=True)
class FichaTicker:
    """Lo que Yahoo sabe de un ticker: su historia, su nombre y su moneda."""

    historia: pd.DataFrame
    nombre: str
    moneda: str


class DescargadorYahoo:
    """Trae toda la historia diaria de un ticker, sin ajuste por dividendos."""

    COLUMNAS = {
        "Open": "apertura",
        "Close": "cierre",
        "Dividends": "dividendo",
        "Stock Splits": "split",
    }

    def consultar(self, ticker: str) -> FichaTicker:
        fuente = yfinance.Ticker(ticker)
        # auto_adjust=False evita que el dividendo quede contado dentro del precio.
        historia = fuente.history(period="max", auto_adjust=False, actions=True)
        if historia.empty:
            raise ValueError(f"Yahoo Finanzas no tiene datos de {ticker}")
        datos = fuente.history_metadata
        nombre = datos.get("longName") or datos.get("shortName") or ticker
        return FichaTicker(self._limpiar_columnas(historia), nombre, datos.get("currency", ""))

    def _limpiar_columnas(self, historia: pd.DataFrame) -> pd.DataFrame:
        tabla = historia[list(self.COLUMNAS)].rename(columns=self.COLUMNAS)
        tabla.index = tabla.index.tz_localize(None).normalize().rename("fecha")
        # La fila de hoy puede traer un precio a media sesión.
        return tabla[tabla.index < pd.Timestamp.today().normalize()]


class BuscadorYahoo:
    """Encuentra tickers por nombre de empresa o por símbolo."""

    MAXIMO = 10

    def buscar(self, texto: str) -> pd.DataFrame:
        """Una fila por resultado, con las columnas simbolo, nombre y mercado."""
        encontrados = yfinance.Search(texto, max_results=self.MAXIMO, news_count=0).quotes
        filas = [
            {
                "simbolo": opcion["symbol"],
                "nombre": opcion.get("longname") or opcion.get("shortname") or opcion["symbol"],
                "mercado": opcion.get("exchDisp", ""),
            }
            for opcion in encontrados
        ]
        return pd.DataFrame(filas, columns=["simbolo", "nombre", "mercado"])
