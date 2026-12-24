"""Diálogo para buscar un ticker y agregarlo a la lista."""

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout

from dca.configuracion import Instrumento
from dca.datos.catalogo import AltaInstrumento
from dca.datos.yahoo import BuscadorYahoo
from dca.presentacion.tareas import TareaEnSegundoPlano


class DialogoBuscador(QDialog):
    """Al aceptar, `instrumento` contiene el ticker ya descargado y revisado."""

    AYUDA = (
        "Con «.MX» usas el precio en pesos de la bolsa mexicana, por ejemplo KO.MX. "
        "Sin «.MX» se toma el precio de Estados Unidos convertido a pesos, que suele tener más historia."
    )

    def __init__(self, buscador: BuscadorYahoo, alta: AltaInstrumento, ventana=None):
        super().__init__(ventana)
        self.buscador = buscador
        self.alta = alta
        self.instrumento: Instrumento | None = None
        self.tarea: TareaEnSegundoPlano | None = None
        self.texto = QLineEdit(placeholderText="Empresa o ticker: Coca-Cola, WALMEX.MX…")
        self.boton_buscar = QPushButton("Buscar")
        self.resultados = QListWidget()
        self.estado = QLabel(self.AYUDA, wordWrap=True, objectName="suave")
        self.boton_agregar = QPushButton("Agregar", objectName="principal", enabled=False)
        self._acomodar()
        self._conectar()

    def buscar(self) -> None:
        texto = self.texto.text().strip()
        if texto:
            self._iniciar("Buscando…", self._mostrar_resultados, self.buscador.buscar, texto)

    def agregar(self) -> None:
        elegido = self.resultados.currentItem()
        if elegido:
            simbolo = elegido.data(Qt.ItemDataRole.UserRole)
            self._iniciar(f"Descargando {simbolo}…", self._aceptar_instrumento, self.alta.crear, simbolo)

    def reject(self) -> None:
        """Espera a que termine la descarga en curso antes de cerrar."""
        if self.tarea is None or not self.tarea.isRunning():
            super().reject()

    def _iniciar(self, mensaje: str, al_terminar, funcion, argumento: str) -> None:
        self.estado.setText(mensaje)
        self._habilitar(False)
        self.tarea = TareaEnSegundoPlano(funcion, argumento)
        self.tarea.termino.connect(al_terminar)
        self.tarea.fallo.connect(self._mostrar_error)
        self.tarea.start()

    def _mostrar_resultados(self, encontrados: pd.DataFrame) -> None:
        self.resultados.clear()
        escrito = self.texto.text().strip().upper()
        for fila in encontrados.itertuples():
            self._agregar_opcion(fila.simbolo, f"{fila.nombre}\n{fila.simbolo} · {fila.mercado}")
        # Yahoo no siempre sugiere el ticker mexicano; se permite usar el texto escrito.
        if " " not in escrito and escrito not in set(encontrados["simbolo"]):
            self._agregar_opcion(escrito, f"Usar «{escrito}» como ticker")
        self.resultados.setCurrentRow(0)
        self._habilitar(True)
        self.estado.setText(self.AYUDA)

    def _agregar_opcion(self, simbolo: str, texto: str) -> None:
        opcion = QListWidgetItem(texto)
        opcion.setData(Qt.ItemDataRole.UserRole, simbolo)
        self.resultados.addItem(opcion)

    def _aceptar_instrumento(self, instrumento: Instrumento) -> None:
        self.instrumento = instrumento
        self.tarea.wait()
        self.accept()

    def _mostrar_error(self, error: str) -> None:
        self._habilitar(True)
        self.estado.setText(f"No se pudo: {error}")

    def _habilitar(self, activo: bool) -> None:
        self.boton_buscar.setEnabled(activo)
        self.boton_agregar.setEnabled(activo and self.resultados.count() > 0)

    def _acomodar(self) -> None:
        self.setWindowTitle("Agregar ticker")
        self.resize(480, 460)
        fila = QHBoxLayout()
        fila.addWidget(self.texto, stretch=1)
        fila.addWidget(self.boton_buscar)
        columna = QVBoxLayout(self)
        columna.setContentsMargins(20, 20, 20, 20)
        columna.setSpacing(12)
        columna.addLayout(fila)
        columna.addWidget(self.resultados, stretch=1)
        columna.addWidget(self.estado)
        columna.addWidget(self.boton_agregar)

    def _conectar(self) -> None:
        # Enter busca; sin esto, Qt activaría el primer botón del diálogo.
        self.boton_buscar.setAutoDefault(False)
        self.boton_agregar.setAutoDefault(False)
        self.texto.returnPressed.connect(self.buscar)
        self.boton_buscar.clicked.connect(self.buscar)
        self.boton_agregar.clicked.connect(self.agregar)
        self.resultados.itemDoubleClicked.connect(self.agregar)
