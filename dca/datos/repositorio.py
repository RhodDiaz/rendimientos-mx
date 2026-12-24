"""Punto único de acceso a los datos. Descarga a CSV y entrega tablas limpias."""

from pathlib import Path

import pandas as pd

from dca.configuracion import Instrumento
from dca.datos.auditoria import AuditorCotizaciones
from dca.datos.banxico import SERIE_FIX, SERIE_INPC, ClienteBanxico, PaginaPublicaBanxico
from dca.datos.limpieza import LimpiadorMercado
from dca.datos.yahoo import DescargadorYahoo


class RepositorioMercado:
    """Guarda lo descargado sin modificar y aplica la limpieza al leer.

    Así siempre se puede comparar el dato crudo con el dato usado.
    """

    COLUMNAS_EN_PESOS = ["apertura", "cierre", "dividendo"]

    def __init__(self, carpeta: Path):
        self.carpeta = Path(carpeta)
        self.limpiador = LimpiadorMercado()

    # --- Descarga -----------------------------------------------------------------

    def actualizar(self, instrumentos: list[Instrumento], token_banxico: str = "") -> None:
        """Descarga todo y reemplaza los CSV."""
        self.carpeta.mkdir(parents=True, exist_ok=True)
        banxico = ClienteBanxico(token_banxico) if token_banxico else PaginaPublicaBanxico()
        self.guardar(banxico.descargar(SERIE_INPC).to_frame("valor"), "INPC")
        self.guardar(banxico.descargar(SERIE_FIX).to_frame("valor"), "FIX")
        for instrumento in instrumentos:
            self.descargar_instrumento(instrumento)

    def falta_descargar(self, instrumentos: list[Instrumento]) -> bool:
        """Verdadero la primera vez que se abre la aplicación en una computadora."""
        nombres = ["INPC", "FIX"]
        for instrumento in instrumentos:
            nombres += [t for t in (instrumento.ticker_mx, instrumento.ticker_origen) if t]
        return any(not (self.carpeta / f"{nombre}.csv").exists() for nombre in nombres)

    def descargar_instrumento(self, instrumento: Instrumento) -> None:
        yahoo = DescargadorYahoo()
        for ticker in (instrumento.ticker_mx, instrumento.ticker_origen):
            if ticker:
                self.guardar(yahoo.consultar(ticker).historia, ticker)

    def guardar(self, tabla: pd.DataFrame, nombre: str) -> None:
        tabla.to_csv(self.carpeta / f"{nombre}.csv", index_label="fecha")

    # --- Lectura ------------------------------------------------------------------

    def leer_crudo(self, nombre: str) -> pd.DataFrame:
        return pd.read_csv(self.carpeta / f"{nombre}.csv", index_col="fecha", parse_dates=True)

    def leer_inpc(self) -> pd.Series:
        inpc = self.leer_crudo("INPC")["valor"]
        inpc.index = inpc.index.to_period("M")
        return inpc

    def leer_fix(self) -> pd.Series:
        return self.leer_crudo("FIX")["valor"]

    def leer_mercado(self, instrumento: Instrumento) -> pd.DataFrame:
        """Precios en pesos tal como se vieron, dividendos en pesos y splits."""
        if instrumento.ticker_mx is None:
            tabla = self._convertir_origen(instrumento)
        else:
            tabla = self.limpiador.quitar_dias_sin_precio(self.leer_crudo(instrumento.ticker_mx))
            if instrumento.ticker_origen:
                tabla = self._completar_con_origen(tabla, instrumento)
            else:
                tabla = self.limpiador.deshacer_ajuste_por_split(tabla, self.COLUMNAS_EN_PESOS)
        if instrumento.inicio_minimo:
            tabla = tabla.loc[instrumento.inicio_minimo :]
        if tabla.empty:
            raise ValueError(f"{instrumento.nombre} no tiene cotizaciones confiables")
        return self._desde_mes_completo(tabla)

    def _convertir_origen(self, instrumento: Instrumento) -> pd.DataFrame:
        """Precio de Estados Unidos, como se vio cada día, multiplicado por el FIX."""
        origen = self.limpiador.quitar_dias_sin_precio(self.leer_crudo(instrumento.ticker_origen))
        vistos = self.limpiador.deshacer_ajuste_por_split(origen, ["apertura", "cierre"])
        vistos["dividendo"] = self._dividendos_de_origen(origen, instrumento)
        fix = self.leer_fix()
        vistos = vistos.loc[fix.index[0] :]
        cambio = fix.reindex(vistos.index, method="ffill")
        vistos[self.COLUMNAS_EN_PESOS] = vistos[self.COLUMNAS_EN_PESOS].mul(cambio, axis=0)
        return vistos

    def _completar_con_origen(self, tabla: pd.DataFrame, instrumento: Instrumento) -> pd.DataFrame:
        origen = self.limpiador.quitar_dias_sin_precio(self.leer_crudo(instrumento.ticker_origen))
        fix = self.leer_fix()
        auditor = AuditorCotizaciones(origen["cierre"], fix)
        pesos = self.limpiador.convertir_precios_en_dolares(tabla, origen, fix)
        pesos = pesos.loc[auditor.inicio_confiable(pesos) :]
        pesos = auditor.quitar_anomalias(pesos).copy()
        if pesos.empty:
            raise ValueError(f"{instrumento.nombre} no tiene cotizaciones confiables")
        # Yahoo omite en «.MX» algunos eventos (la escisión de AT&T), así que manda el origen.
        pesos["split"] = self._mover_a_dias_habiles(origen["split"], pesos.index)
        vistos = self.limpiador.deshacer_ajuste_por_split(pesos, ["apertura", "cierre"])
        vistos["dividendo"] = self.limpiador.convertir_dividendos_a_pesos(
            self._dividendos_de_origen(origen, instrumento), fix, vistos.index
        )
        return vistos

    def _dividendos_de_origen(self, origen: pd.DataFrame, instrumento: Instrumento) -> pd.Series:
        """Dividendos en dólares, como se pagaron, más los que Yahoo omite."""
        completo = origen.copy()
        for fecha, monto in instrumento.dividendos_faltantes:
            completo.loc[pd.Timestamp(fecha), "dividendo"] = monto
        return self.limpiador.deshacer_ajuste_por_split(
            completo, ["dividendo"], instrumento.escisiones
        )["dividendo"]

    def _mover_a_dias_habiles(
        self, splits: pd.Series, dias_habiles: pd.DatetimeIndex
    ) -> pd.Series:
        """Un split en día feriado de México se aplica el siguiente día hábil."""
        eventos = splits[(splits > 0) & (splits.index > dias_habiles[0])]
        posiciones = dias_habiles.searchsorted(eventos.index)
        return pd.Series(eventos.to_list(), index=dias_habiles[posiciones], dtype=float).reindex(
            dias_habiles, fill_value=0.0
        )

    def _desde_mes_completo(self, tabla: pd.DataFrame) -> pd.DataFrame:
        """Empieza en el primer mes que se conoce desde sus primeros días."""
        primero = tabla.index[0]
        if primero.day <= 7:
            return tabla
        return tabla.loc[(primero + pd.offsets.MonthBegin(1)).normalize() :]
