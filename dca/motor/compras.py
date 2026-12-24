"""Detecta cuándo el dinero no alcanza para comprar títulos enteros."""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class PrimeraCompra:
    """Cuándo se quiso comprar y cuándo alcanzó. `lograda` es None si nunca alcanzó."""

    esperada: pd.Timestamp
    lograda: pd.Timestamp | None

    @property
    def se_retraso(self) -> bool:
        return self.lograda is None or self.lograda > self.esperada


class DetectorPrimeraCompra:
    def detectar(self, historia: pd.DataFrame, frecuencia: str) -> PrimeraCompra:
        depositos = historia.index[historia["aporte"] > 0]
        compras = historia.index[historia["titulos_comprados"] > 0]
        # En bimestral el primer mes solo se ahorra. La inversión única tiene un solo depósito.
        espera_un_mes = frecuencia == "bimestral" and len(depositos) > 1
        esperada = depositos[1] if espera_un_mes else depositos[0]
        return PrimeraCompra(esperada, compras[0] if len(compras) else None)
