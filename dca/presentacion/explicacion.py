"""Explica los conceptos con los números que el usuario tiene en pantalla."""

import pandas as pd

from dca.presentacion.formato import Formato


class Explicacion:
    """Cada método redacta un concepto. Recibe resultados ya calculados por el motor."""

    COSTO_PROMEDIO = (
        "La línea ocre es lo que cuesta un título cada día. La azul es lo que has pagado en "
        "promedio por los que ya tienes. Cuando el precio está arriba de tu costo, tus títulos "
        "valen más de lo que pagaste; cuando está abajo, valen menos. No incluye dividendos."
    )

    def redactar(self, resumen: pd.DataFrame, precio: dict, costo_promedio: float) -> str:
        """Devuelve HTML con todos los conceptos."""
        dca, unica = resumen.loc["DCA"], resumen.loc["Inversión única"]
        partes = [
            self._estrategias(dca),
            self._costo_promedio(precio, costo_promedio),
            self._rendimiento(dca),
            self._tir(dca, unica),
            self._peor_momento(dca),
            self._pesos_de_hoy(),
            self._titulos_enteros(),
            self._anio_por_anio(),
            self._ventanas(),
        ]
        return "".join(f"<h3>{titulo}</h3><p>{texto}</p>" for titulo, texto in partes)

    def _estrategias(self, dca: pd.Series) -> tuple[str, str]:
        return (
            "Las tres estrategias",
            "<b>DCA</b>: compras poco a poco, en cada fecha programada. "
            "<b>Inversión única</b>: pones el mismo total el primer día. "
            "<b>Efectivo</b>: juntas el dinero y nunca compras.",
        )

    def _costo_promedio(self, precio: dict, costo: float) -> tuple[str, str]:
        comparacion = "arriba" if precio["final"] >= costo else "abajo"
        return (
            "Costo promedio",
            f"Es todo lo que gastaste dividido entre los títulos que compraste. Aquí pagaste en "
            f"promedio {Formato.precio(costo)} por título y al final cada uno vale "
            f"{Formato.precio(precio['final'])}: el precio quedó {comparacion} de tu costo.",
        )

    def _rendimiento(self, dca: pd.Series) -> tuple[str, str]:
        return (
            "Rendimiento",
            f"Es la ganancia dividida entre lo aportado: {Formato.pesos(dca['ganancia'])} ÷ "
            f"{Formato.pesos(dca['aportado'])} = {Formato.porcentaje(dca['rendimiento'])}. "
            "No dice cuánto tiempo tomó ganarlo.",
        )

    def _tir(self, dca: pd.Series, unica: pd.Series) -> tuple[str, str]:
        return (
            "Tasa anual (TIR)",
            "Es la tasa fija que tendría que pagarte un banco para que, depositando lo mismo en "
            f"las mismas fechas, acabaras con el mismo dinero. Con DCA fue "
            f"{Formato.porcentaje(dca['tir_anual'])} al año y con inversión única "
            f"{Formato.porcentaje(unica['tir_anual'])}. Sirve para comparar estrategias en las que "
            "el dinero no estuvo invertido el mismo tiempo.",
        )

    def _peor_momento(self, dca: pd.Series) -> tuple[str, str]:
        return (
            "Peor momento",
            f"Es la mayor pérdida que habrías visto en pantalla: {Formato.porcentaje(dca['peor_momento'])} "
            "de lo que llevabas aportado ese día. Ayuda a imaginar si habrías aguantado sin vender.",
        )

    def _pesos_de_hoy(self) -> tuple[str, str]:
        return (
            "Ajuste por inflación",
            "Con 100 pesos se compraban más cosas hace diez años que ahora. El botón convierte cada "
            "monto a lo que equivale hoy, según el INPC. Por eso, con el ajuste, el efectivo pierde, y la "
            "inversión única aparece con más dinero aportado: lo puso todo al principio, cuando cada peso valía más.",
        )

    def _titulos_enteros(self) -> tuple[str, str]:
        return (
            "Títulos enteros",
            "No se compran pedazos de un título. Si un título cuesta 2,800 pesos y tienes 2,400, el "
            "dinero espera en efectivo hasta que alcance. Mientras espera, la línea se ve plana.",
        )

    def _anio_por_anio(self) -> tuple[str, str]:
        return (
            "Año por año",
            "Es lo que habrías ganado comprando el primer día hábil de enero y esperando al último de "
            "diciembre, con los dividendos reinvertidos. Los años no se suman: si ganas 50% y luego "
            "pierdes 50%, 100 pesos pasan a 150 y terminan en 75.",
        )

    def _ventanas(self) -> tuple[str, str]:
        return (
            "Ventanas móviles",
            "Es repetir el mismo experimento cambiando solo la fecha de inicio. Con ventanas de cinco "
            "años, la primera va de enero de 2007 a diciembre de 2011; la siguiente, de febrero de 2007 "
            "a enero de 2012. Así ves si un resultado se repite o si dependía de empezar en buena fecha.",
        )
