"""Trabajo de red fuera del hilo principal, para no congelar la ventana."""

from PySide6.QtCore import QThread, Signal


class TareaEnSegundoPlano(QThread):
    """Ejecuta una función. Avisa con `termino` (el resultado) o con `fallo` (el error)."""

    termino = Signal(object)
    fallo = Signal(str)

    def __init__(self, funcion, *argumentos):
        super().__init__()
        self.funcion = funcion
        self.argumentos = argumentos

    def run(self) -> None:
        try:
            resultado = self.funcion(*self.argumentos)
        except Exception as error:  # Cualquier falla de red se le muestra al usuario.
            self.fallo.emit(str(error))
            return
        self.termino.emit(resultado)
