"""Catálogo de instrumentos, rutas y colores. No contiene cálculos."""

from dataclasses import dataclass
from pathlib import Path

CARPETA_PROYECTO = Path(__file__).resolve().parent.parent
CARPETA_DATOS = CARPETA_PROYECTO / "datos_locales"


@dataclass(frozen=True)
class Instrumento:
    """Un instrumento y los tickers de Yahoo de donde salen sus datos.

    Hay tres casos:
    - `ticker_mx` y `ticker_origen`: cotiza en el SIC; el origen aporta dividendos y splits.
    - solo `ticker_mx`: acción o fondo mexicano.
    - solo `ticker_origen`: precio de Estados Unidos convertido a pesos con el FIX.

    `escisiones` son fechas que Yahoo registra como split pero fueron la separación de
    una filial: ajusta con ellas los precios, no los dividendos.
    `dividendos_faltantes` son pagos en dólares que Yahoo omite en el ticker de origen.
    `inicio_minimo` descarta historia que pertenece a otro producto.
    `apodo` es el nombre corto que se ve en la aplicación; `nombre` es el real.
    """

    clave: str
    nombre: str
    ticker_mx: str | None
    ticker_origen: str | None
    escisiones: tuple[str, ...] = ()
    dividendos_faltantes: tuple[tuple[str, float], ...] = ()
    inicio_minimo: str | None = None
    apodo: str = ""

    @property
    def como_mostrarlo(self) -> str:
        """El apodo si lo tiene; si no, su nombre real."""
        return self.apodo or self.nombre

    @property
    def ticker(self) -> str:
        return self.ticker_mx or self.ticker_origen


CATALOGO = {
    "INTC": Instrumento("INTC", "Intel Corporation", "INTC.MX", "INTC", apodo="Intel"),
    "AMD": Instrumento("AMD", "Advanced Micro Devices, Inc.", "AMD.MX", "AMD", apodo="AMD"),
    # El 11 de abril de 2022 AT&T separó WarnerMedia; Yahoo lo anota como split de 1.324.
    "T": Instrumento("T", "AT&T Inc.", "T.MX", "T", escisiones=("2022-04-11",), apodo="AT&T"),
    "NVDA": Instrumento("NVDA", "NVIDIA Corporation", "NVDA.MX", "NVDA", apodo="NVIDIA"),
    # Yahoo tiene el pago de diciembre de 2014 en VOO.MX pero no en VOO.
    "VOO": Instrumento(
        "VOO", "Vanguard S&P 500 ETF", "VOO.MX", "VOO",
        dividendos_faltantes=(("2014-12-18", 1.026),), apodo="S&P 500",
    ),
    # VOO nació en 2010. SPY sigue el mismo índice desde 1993 y cubre 2000-2009.
    "SPY": Instrumento("SPY", "SPDR S&P 500 ETF Trust", None, "SPY", apodo="S&P 500 desde 1993"),
    # Antes del 26 de septiembre de 2022 el fondo seguía otra estrategia (BBVARV2).
    "BBVADIG": Instrumento(
        "BBVADIG", "Fondo Acciones Economía Digital", "BBVADIGC.MX", None,
        inicio_minimo="2022-10-01", apodo="BBVA Digital",
    ),
    "NKE": Instrumento("NKE", "NIKE, Inc.", "NKE.MX", "NKE", apodo="Nike"),
}


@dataclass(frozen=True)
class Paleta:
    """Colores de una paleta de Adobe Color y grises neutros para el resto."""

    vino: str = "#660106"
    azul: str = "#010D66"
    verde: str = "#01661B"
    ocre: str = "#664F00"
    rojo: str = "#BA000A"
    texto: str = "#1D1D1F"
    texto_suave: str = "#6E6E73"
    rejilla: str = "#E5E5EA"
    fondo: str = "#FFFFFF"
    fondo_lateral: str = "#F5F5F7"


PALETA = Paleta()
