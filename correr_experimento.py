"""Genera las tablas del documento en resultados/: python correr_experimento.py"""

from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from dca.configuracion import CARPETA_DATOS, CARPETA_PROYECTO, CATALOGO
from dca.datos.repositorio import RepositorioMercado
from dca.motor.calendario import FRECUENCIAS
from dca.motor.experimento import Experimento
from dca.motor.inflacion import Deflactor
from dca.motor.ventanas import EstudioVentanas, ResumenVentanas

PRESUPUESTO_MENSUAL = 10_000
DURACIONES = (5, 10)


class CorridaCompleta:
    """Corre los instrumentos del experimento, cada uno en su propio proceso."""

    def __init__(self, repositorio: RepositorioMercado):
        self.repositorio = repositorio

    def ejecutar(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Devuelve la tabla de historia completa y la de ventanas."""
        with ProcessPoolExecutor() as procesos:
            tablas = list(procesos.map(self.estudiar, CATALOGO))
        historias, ventanas = zip(*tablas)
        return pd.concat(historias, ignore_index=True), pd.concat(ventanas, ignore_index=True)

    def estudiar(self, clave: str) -> tuple[pd.DataFrame, pd.DataFrame]:
        mercado = self.repositorio.leer_mercado(CATALOGO[clave])
        experimento = Experimento(mercado, Deflactor(self.repositorio.leer_inpc()))
        return self._historia_completa(clave, experimento), self._ventanas(clave, experimento)

    def _historia_completa(self, clave: str, experimento: Experimento) -> pd.DataFrame:
        """Cada frecuencia, en toda la historia confiable del instrumento."""
        dias = experimento.mercado.index
        tablas = []
        for frecuencia in FRECUENCIAS:
            resultado = experimento.ejecutar(dias[0], dias[-1], PRESUPUESTO_MENSUAL, frecuencia)
            real = resultado.resumen(en_pesos_de_hoy=True).add_suffix("_real")
            tabla = resultado.resumen().join(real).rename_axis("estrategia").reset_index()
            tablas.append(tabla.assign(
                instrumento=clave, frecuencia=frecuencia,
                inicio=dias[0].date(), fin=dias[-1].date()))
        return pd.concat(tablas, ignore_index=True)

    def _ventanas(self, clave: str, experimento: Experimento) -> pd.DataFrame:
        estudio = EstudioVentanas(experimento, PRESUPUESTO_MENSUAL, "mensual")
        tablas = [estudio.ejecutar(anios).assign(instrumento=clave, anios=anios) for anios in DURACIONES]
        return pd.concat(tablas, ignore_index=True)

    def resumir_ventanas(self, ventanas: pd.DataFrame) -> pd.DataFrame:
        """Proporción de ventanas en que ocurre cada cosa, por duración y tipo."""
        eventos = ResumenVentanas().marcar(ventanas).assign(numero=1)
        por_grupo = eventos.groupby(["instrumento", "anios", "perdida"])
        columnas = list(ResumenVentanas.EVENTOS)
        return por_grupo[columnas].mean().join(por_grupo["numero"].sum()).reset_index()


if __name__ == "__main__":
    carpeta = CARPETA_PROYECTO / "resultados"
    carpeta.mkdir(exist_ok=True)
    corrida = CorridaCompleta(RepositorioMercado(CARPETA_DATOS))
    tabla_historia, tabla_ventanas = corrida.ejecutar()
    tabla_historia.to_csv(carpeta / "historia_completa.csv", index=False)
    tabla_ventanas.to_csv(carpeta / "ventanas.csv", index=False)
    corrida.resumir_ventanas(tabla_ventanas).to_csv(carpeta / "resumen_ventanas.csv", index=False)
    print(f"Tablas guardadas en {carpeta}")
