"""Repite el experimento empezando cada mes, para no depender de una fecha con suerte."""

from collections.abc import Iterator

import pandas as pd

from dca.motor.experimento import Experimento
from dca.motor.metricas import ResumenInversion
from dca.motor.precios import ResumenPrecio


class EstudioVentanas:
    """Ejecuta el experimento en todas las ventanas de cierta duración.

    Una ventana es «perdida» si la inversión única termina con menos poder de compra
    del que se puso el primer día, aun contando los dividendos.
    """

    def __init__(self, experimento: Experimento, presupuesto_mensual: float, frecuencia: str):
        self.experimento = experimento
        self.presupuesto_mensual = presupuesto_mensual
        self.frecuencia = frecuencia

    def ejecutar(self, anios: int) -> pd.DataFrame:
        """Una fila por ventana. Si la historia no alcanza, la tabla queda vacía."""
        return pd.DataFrame(self.recorrer(anios))

    def inicios(self, anios: int) -> pd.DatetimeIndex:
        """El primer día de cada mes desde el que caben `anios` completos."""
        dias = self.experimento.mercado.index
        ultimo_inicio = dias[-1] + pd.Timedelta(days=1) - pd.DateOffset(years=anios)
        return pd.date_range(dias[0].replace(day=1), ultimo_inicio, freq="MS")

    def recorrer(self, anios: int) -> Iterator[dict]:
        """Entrega las ventanas una por una, para poder mostrar el avance o detenerse."""
        for inicio in self.inicios(anios):
            yield self._ventana(inicio, anios)

    def _ventana(self, inicio: pd.Timestamp, anios: int) -> dict:
        fin = inicio + pd.DateOffset(years=anios) - pd.Timedelta(days=1)
        resultado = self.experimento.ejecutar(
            inicio, fin, self.presupuesto_mensual, self.frecuencia
        )
        dca = ResumenInversion(resultado.historias["DCA"])
        unica = ResumenInversion(resultado.historias["Inversión única"])
        efectivo = ResumenInversion(resultado.historias["Efectivo"])
        unica_real = unica.rendimiento(en_pesos_de_hoy=True)
        return {
            "inicio": inicio.date(),
            "fin": fin.date(),
            "cambio_precio": ResumenPrecio().calcular(resultado.mercado)["cambio"],
            "dca": dca.rendimiento(),
            "unica": unica.rendimiento(),
            "dca_real": dca.rendimiento(en_pesos_de_hoy=True),
            "unica_real": unica_real,
            "efectivo_real": efectivo.rendimiento(en_pesos_de_hoy=True),
            "perdida": unica_real < 0,
            "dca_sin_compras": bool(resultado.historias["DCA"]["titulos_comprados"].sum() == 0),
        }


class ResumenVentanas:
    """Cuenta en cuántas ventanas ocurrió cada cosa."""

    EVENTOS = ("dca_supera_unica", "dca_gana_pesos", "dca_gana_a_inflacion", "unica_gana_a_inflacion")

    def marcar(self, ventanas: pd.DataFrame) -> pd.DataFrame:
        """Agrega una columna de verdadero o falso por evento."""
        return ventanas.assign(
            dca_supera_unica=ventanas["dca"] > ventanas["unica"],
            dca_gana_pesos=ventanas["dca"] > 0,
            dca_gana_a_inflacion=ventanas["dca_real"] > 0,
            unica_gana_a_inflacion=ventanas["unica_real"] > 0,
        )

    def contar(self, ventanas: pd.DataFrame) -> dict[str, int]:
        """Cuántas ventanas hay, cuántas son perdidas y cuántas cumplen cada evento."""
        marcadas = self.marcar(ventanas)
        conteo = {evento: int(marcadas[evento].sum()) for evento in self.EVENTOS}
        return {"total": len(marcadas), "perdidas": int(marcadas["perdida"].sum()), **conteo}
