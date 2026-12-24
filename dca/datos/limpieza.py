"""Deja los precios como se vieron en pantalla cada día."""

import pandas as pd

from dca.splits import factor_de_splits_posteriores


class LimpiadorMercado:
    """Reglas de limpieza. Cada método recibe una tabla y devuelve otra, sin modificar la original."""

    RAZON_MAXIMA_EN_DOLARES = 3.0

    def quitar_dias_sin_precio(self, tabla: pd.DataFrame) -> pd.DataFrame:
        """Elimina días sin cierre. Si solo falta la apertura, usa el cierre."""
        limpia = tabla[tabla["cierre"] > 0].copy()
        limpia["apertura"] = limpia["apertura"].where(limpia["apertura"] > 0, limpia["cierre"])
        limpia[["dividendo", "split"]] = limpia[["dividendo", "split"]].fillna(0.0)
        return limpia[~limpia.index.duplicated(keep="last")].sort_index()

    def deshacer_ajuste_por_split(
        self, tabla: pd.DataFrame, columnas: list[str], escisiones: tuple[str, ...] = ()
    ) -> pd.DataFrame:
        """Multiplica `columnas` por los splits que vinieron después de cada fecha.

        Yahoo divide los precios anteriores a un split para que la gráfica no salte.
        Ese precio nunca existió, y con títulos enteros cambia cuántos se pueden comprar.
        Las fechas en `escisiones` no se toman en cuenta.
        """
        splits = tabla["split"].where(~tabla.index.isin(pd.DatetimeIndex(escisiones)), 0.0)
        factor = factor_de_splits_posteriores(splits)
        original = tabla.copy()
        original[columnas] = original[columnas].mul(factor, axis=0)
        return original

    def convertir_precios_en_dolares(
        self, tabla: pd.DataFrame, origen: pd.DataFrame, fix: pd.Series
    ) -> pd.DataFrame:
        """Pasa a pesos las cotizaciones «.MX» que en realidad vienen en dólares.

        Hasta 2017 Yahoo mezcla ambas monedas en VOO.MX. Se reconocen porque valen casi
        lo mismo que en Nueva York, cuando en pesos valdrían al menos diez veces más.
        """
        convertida = tabla.copy()
        cambio = fix.reindex(tabla.index, method="ffill")
        for columna in ("apertura", "cierre"):
            referencia = origen[columna].reindex(tabla.index, method="ffill")
            esta_en_dolares = tabla[columna] / referencia < self.RAZON_MAXIMA_EN_DOLARES
            convertida[columna] = tabla[columna].where(~esta_en_dolares, tabla[columna] * cambio)
        return convertida

    def convertir_dividendos_a_pesos(
        self, dividendos_usd: pd.Series, fix: pd.Series, dias_habiles: pd.DatetimeIndex
    ) -> pd.Series:
        """Convierte dividendos en dólares con el FIX vigente y los pone en días hábiles de México.

        Si la fecha ex-dividendo fue feriado en México, pasa al siguiente día hábil.
        """
        pagos = dividendos_usd[dividendos_usd > 0].rename("usd").rename_axis("fecha").reset_index()
        pagos = pagos[pagos["fecha"].between(dias_habiles[0], dias_habiles[-1])]
        cambio = fix.rename("fix").rename_axis("fecha").reset_index()
        habiles = pd.DataFrame({"habil": dias_habiles})
        con_cambio = pd.merge_asof(pagos, cambio, on="fecha", direction="backward")
        con_dia = pd.merge_asof(
            con_cambio, habiles, left_on="fecha", right_on="habil", direction="forward"
        )
        pesos = (con_dia["usd"] * con_dia["fix"]).groupby(con_dia["habil"]).sum()
        return pesos.reindex(dias_habiles, fill_value=0.0)
