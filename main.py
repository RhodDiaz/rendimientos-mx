"""Abre la aplicación: python main.py"""

import os
import sys

from PySide6.QtWidgets import QApplication

from dca.configuracion import CARPETA_DATOS
from dca.datos.catalogo import CatalogoInstrumentos
from dca.datos.repositorio import RepositorioMercado
from dca.presentacion.ventana import VentanaPrincipal

if __name__ == "__main__":
    repositorio, catalogo = RepositorioMercado(CARPETA_DATOS), CatalogoInstrumentos(CARPETA_DATOS)
    instrumentos = list(catalogo.todos().values())
    if repositorio.falta_descargar(instrumentos):
        print("Descargando precios e inflación por primera vez. Tarda cerca de un minuto…")
        repositorio.actualizar(instrumentos, os.environ.get("BANXICO_TOKEN", ""))
    aplicacion = QApplication(sys.argv)
    # Fusion respeta la hoja de estilo completa; el estilo nativo de macOS la mezcla
    # con sus propios controles y se ven anticuados.
    aplicacion.setStyle("Fusion")
    ventana = VentanaPrincipal(repositorio, catalogo)
    ventana.show()
    sys.exit(aplicacion.exec())
