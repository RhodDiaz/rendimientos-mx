"""Decide en qué días entra dinero y en qué días se compra."""

import pandas as pd

FRECUENCIAS = ("semanal", "quincenal", "mensual", "bimestral")


class CalendarioAportaciones:
    """Traduce «10,000 pesos al mes, cada quincena» a fechas hábiles concretas.

    Semanal son cuatro compras por mes (días 1, 8, 15 y 22), porque el requisito
    divide el presupuesto mensual en cuatro. Bimestral guarda el dinero del primer
    mes y compra en el segundo.
    """

    DIAS_POR_FRECUENCIA = {
        "semanal": (1, 8, 15, 22),
        "quincenal": (1, 16),
        "mensual": (1,),
        "bimestral": (1,),
    }

    def __init__(self, presupuesto_mensual: float, frecuencia: str):
        if frecuencia not in FRECUENCIAS:
            raise ValueError(f"Frecuencia desconocida: {frecuencia}")
        if presupuesto_mensual <= 0:
            raise ValueError("El presupuesto mensual debe ser mayor que cero")
        self.presupuesto_mensual = presupuesto_mensual
        self.frecuencia = frecuencia

    def generar(self, dias_habiles: pd.DatetimeIndex) -> pd.DataFrame:
        """Devuelve una fila por día hábil con las columnas `aporte` y `compra`."""
        programadas = self._fechas_programadas(dias_habiles)
        programadas["fecha"] = self._siguiente_dia_habil(programadas["fecha"], dias_habiles)
        por_dia = programadas.dropna(subset=["fecha"]).groupby("fecha")
        plan = pd.DataFrame(
            {"aporte": por_dia["aporte"].sum(), "compra": por_dia["compra"].any()}
        ).reindex(dias_habiles)
        plan["aporte"] = plan["aporte"].fillna(0.0)
        plan["compra"] = plan["compra"].eq(True)
        return plan

    def _fechas_programadas(self, dias_habiles: pd.DatetimeIndex) -> pd.DataFrame:
        """Fechas de calendario, todavía sin considerar fines de semana ni feriados."""
        meses = pd.period_range(dias_habiles[0], dias_habiles[-1], freq="M")
        dias = self.DIAS_POR_FRECUENCIA[self.frecuencia]
        aporte = self.presupuesto_mensual / len(dias)
        filas = []
        for numero_mes, mes in enumerate(meses):
            toca_comprar = self.frecuencia != "bimestral" or numero_mes % 2 == 1
            for dia in dias:
                fecha = mes.to_timestamp() + pd.Timedelta(days=dia - 1)
                filas.append({"fecha": fecha, "aporte": aporte, "compra": toca_comprar})
        return pd.DataFrame(filas)

    def _siguiente_dia_habil(
        self, fechas: pd.Series, dias_habiles: pd.DatetimeIndex
    ) -> pd.Series:
        """Mueve cada fecha al primer día hábil igual o posterior; si no hay, queda vacía."""
        habiles = pd.DataFrame({"habil": dias_habiles})
        pedidas = pd.DataFrame({"fecha": fechas.astype(habiles["habil"].dtype)})
        cruce = pd.merge_asof(
            pedidas, habiles, left_on="fecha", right_on="habil", direction="forward"
        )
        return cruce["habil"]
