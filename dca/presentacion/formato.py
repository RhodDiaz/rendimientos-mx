"""Convierte números y resultados en texto."""

import pandas as pd

from dca.motor.compras import PrimeraCompra


class Formato:
    @staticmethod
    def pesos(monto: float) -> str:
        signo = "−" if round(monto) < 0 else ""
        return f"{signo}${abs(monto):,.0f}"

    @staticmethod
    def precio(monto: float) -> str:
        """Los precios llevan centavos; en acciones baratas importan."""
        return "—" if pd.isna(monto) else f"${monto:,.2f}"

    @staticmethod
    def porcentaje(proporcion: float) -> str:
        if pd.isna(proporcion):
            return "—"
        signo = "−" if round(proporcion, 3) < 0 else ""
        return f"{signo}{abs(proporcion) * 100:,.1f}%"

    MESES = (
        "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
        "septiembre", "octubre", "noviembre", "diciembre",
    )

    @classmethod
    def mes(cls, periodo: pd.Period) -> str:
        return f"{cls.MESES[periodo.month - 1]} de {periodo.year}"

    @staticmethod
    def fecha(dia: pd.Timestamp) -> str:
        return f"{dia:%d/%m/%Y}"


class Conclusion:
    """Redacta en una frase quién ganó y si el DCA produjo ganancia."""

    def redactar(self, resumen: pd.DataFrame, en_pesos_de_hoy: bool) -> str:
        dca = resumen.loc["DCA"]
        unica = resumen.loc["Inversión única"]
        unidad = "pesos de hoy" if en_pesos_de_hoy else "pesos"
        verbo = "ganó" if dca["ganancia"] >= 0 else "perdió"
        ganador = "el DCA" if dca["valor_final"] > unica["valor_final"] else "la inversión única"
        return (
            f"Con DCA pusiste {Formato.pesos(dca['aportado'])} y tu dinero {verbo} "
            f"{Formato.pesos(abs(dca['ganancia']))} en {unidad}. "
            f"Al final, {ganador} tuvo más dinero."
        )


class NotaDeUnidades:
    """Explica en qué pesos está la gráfica, con la primera aportación del usuario."""

    def redactar(self, dca: pd.DataFrame, mes_base: pd.Period, en_pesos_de_hoy: bool) -> str:
        if not en_pesos_de_hoy:
            return "Montos en los pesos de cada fecha, sin descontar la inflación."
        primera = dca[dca["aporte"] > 0].iloc[0]
        return (
            f"Montos en pesos de {Formato.mes(mes_base)}. Los {Formato.pesos(primera['aporte'])} que "
            f"pusiste el {Formato.fecha(primera.name)} compraban lo que hoy cuesta "
            f"{Formato.pesos(primera['aporte_real'])}. «Lo que has puesto» suma así tus aportaciones de DCA."
        )


class AvisoDeCompras:
    """Avisa cuando el presupuesto no alcanza para un título entero."""

    def redactar(self, dca: PrimeraCompra, unica: PrimeraCompra, monto: float) -> str:
        partes = [self._dca(dca, monto), self._unica(unica)]
        return " ".join(parte for parte in partes if parte)

    def _dca(self, compra: PrimeraCompra, monto: float) -> str:
        if not compra.se_retraso:
            return ""
        if compra.lograda is None:
            return (
                f"Con {Formato.pesos(monto)} al mes el DCA no compró ningún título: solo se compran "
                "enteros y nunca juntó lo que cuesta uno. Por eso su línea es igual a la de efectivo."
            )
        return f"El DCA ahorró hasta el {Formato.fecha(compra.lograda)}, cuando juntó para su primer título."

    def _unica(self, compra: PrimeraCompra) -> str:
        if not compra.se_retraso:
            return ""
        if compra.lograda is None:
            return "A la inversión única tampoco le alcanzó."
        return (
            f"A la inversión única no le alcanzó para un título hasta el {Formato.fecha(compra.lograda)}; "
            "antes era puro efectivo y su línea se ve plana."
        )
