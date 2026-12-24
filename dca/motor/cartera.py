"""Estado de una inversión: cuántos títulos hay y cuánto efectivo espera."""


class Cartera:
    """Títulos y efectivo. Cada método es un movimiento que ocurriría en la vida real."""

    def __init__(self):
        self.titulos = 0
        self.efectivo = 0.0

    def depositar(self, monto: float) -> None:
        self.efectivo += monto

    def comprar(self, precio: float) -> int:
        """Compra todos los títulos enteros que alcance el efectivo."""
        # El redondeo evita que 299.99999999 impida comprar 3 títulos de 100.
        cantidad = int(round(self.efectivo / precio, 9))
        self.titulos += cantidad
        self.efectivo = max(self.efectivo - cantidad * precio, 0.0)
        return cantidad

    def cobrar_dividendo(self, titulos_con_derecho: float, dividendo: float) -> float:
        monto = titulos_con_derecho * dividendo
        self.efectivo += monto
        return monto

    def aplicar_split(self, proporcion: float, precio: float) -> None:
        """Multiplica los títulos. Si queda una fracción, se paga en efectivo."""
        titulos_exactos = round(self.titulos * proporcion, 9)
        self.titulos = int(titulos_exactos)
        self.efectivo += (titulos_exactos - self.titulos) * precio

    def valor(self, precio: float) -> float:
        return self.titulos * precio + self.efectivo
