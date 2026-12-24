"""Vuelve a descargar los datos: python descargar_datos.py"""

import os

from dca.configuracion import CARPETA_DATOS
from dca.datos.catalogo import CatalogoInstrumentos
from dca.datos.repositorio import RepositorioMercado

if __name__ == "__main__":
    instrumentos = list(CatalogoInstrumentos(CARPETA_DATOS).todos().values())
    RepositorioMercado(CARPETA_DATOS).actualizar(instrumentos, os.environ.get("BANXICO_TOKEN", ""))
    print(f"Datos guardados en {CARPETA_DATOS}")
