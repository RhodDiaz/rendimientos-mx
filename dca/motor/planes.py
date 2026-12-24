"""Las tres estrategias, expresadas como planes de dinero.

Las tres usan el mismo simulador. Solo cambia cuándo entra el dinero y si se compra,
de modo que cualquier diferencia en el resultado viene de la estrategia.
"""

import pandas as pd


class PlanDCA:
    """El dinero entra poco a poco y se invierte en cada fecha de compra."""

    nombre = "DCA"

    def construir(self, calendario: pd.DataFrame) -> pd.DataFrame:
        return calendario.copy()


class PlanInversionUnica:
    """Todo el dinero entra el primer día. Después solo se reinvierten dividendos y sobrantes."""

    nombre = "Inversión única"

    def construir(self, calendario: pd.DataFrame) -> pd.DataFrame:
        plan = calendario.copy()
        primer_dia = plan.index[0]
        total = plan["aporte"].sum()
        plan["aporte"] = 0.0
        plan.loc[primer_dia, "aporte"] = total
        plan.loc[primer_dia, "compra"] = True
        return plan


class PlanEfectivo:
    """El dinero entra igual que en el DCA, pero nunca se compra nada."""

    nombre = "Efectivo"

    def construir(self, calendario: pd.DataFrame) -> pd.DataFrame:
        plan = calendario.copy()
        plan["compra"] = False
        return plan
