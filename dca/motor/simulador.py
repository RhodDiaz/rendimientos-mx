"""Recorre los días hábiles uno por uno y mueve la cartera."""

import pandas as pd

from dca.motor.cartera import Cartera


class Simulador:
    """Aplica un plan de dinero a los precios de un instrumento.

    Se usa un ciclo por día, y no operaciones vectorizadas, porque el efectivo de hoy
    depende de la compra de ayer y así cada regla se lee en orden. Diez años son unas
    2,500 vueltas, que tardan centésimas de segundo.

    `mercado` necesita las columnas apertura, cierre, dividendo y split, con precios
    tal como se vieron ese día.
    """

    def __init__(self, mercado: pd.DataFrame):
        self.mercado = mercado

    def ejecutar(self, plan: pd.DataFrame) -> pd.DataFrame:
        cartera = Cartera()
        filas = []
        for dia in self.mercado.join(plan).itertuples():
            filas.append(self._simular_dia(cartera, dia))
        return pd.DataFrame(filas).set_index("fecha")

    def _simular_dia(self, cartera: Cartera, dia) -> dict:
        """Orden del día: split, derecho a dividendo, depósito, compra, cobro y valuación."""
        if dia.split > 0:
            cartera.aplicar_split(dia.split, dia.apertura)
        # Los títulos que se tenían al cierre de ayer; lo comprado hoy no da derecho.
        titulos_con_derecho = cartera.titulos
        cartera.depositar(dia.aporte)
        comprados = cartera.comprar(dia.apertura) if dia.compra else 0
        cobrado = cartera.cobrar_dividendo(titulos_con_derecho, dia.dividendo)
        return {
            "fecha": dia.Index,
            "aporte": dia.aporte,
            "titulos_comprados": comprados,
            "precio_compra": dia.apertura if comprados else float("nan"),
            "dividendo_cobrado": cobrado,
            "titulos": cartera.titulos,
            "efectivo": cartera.efectivo,
            "valor": cartera.valor(dia.cierre),
        }
