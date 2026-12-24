"""Instrumentos disponibles: los del experimento más los que agrega el usuario."""

import json
import re
from dataclasses import asdict, replace
from pathlib import Path

from dca.configuracion import CATALOGO, Instrumento
from dca.datos.auditoria import AuditorCotizaciones
from dca.datos.limpieza import LimpiadorMercado
from dca.datos.repositorio import RepositorioMercado
from dca.datos.yahoo import DescargadorYahoo, FichaTicker


class CatalogoInstrumentos:
    """Guarda en JSON los instrumentos agregados y los apodos, para que sigan ahí al reabrir."""

    ARCHIVO = "mis_instrumentos.json"
    ARCHIVO_APODOS = "mis_apodos.json"

    def __init__(self, carpeta: Path):
        self.ruta = Path(carpeta) / self.ARCHIVO
        self.ruta_apodos = Path(carpeta) / self.ARCHIVO_APODOS
        self.agregados = self._leer()
        self.apodos = self._leer_apodos()

    def todos(self) -> dict[str, Instrumento]:
        """Todos los instrumentos, ya con los apodos que puso el usuario."""
        instrumentos = {**CATALOGO, **self.agregados}
        for clave, apodo in self.apodos.items():
            if clave in instrumentos:
                instrumentos[clave] = replace(instrumentos[clave], apodo=apodo)
        return instrumentos

    def poner_apodo(self, clave: str, apodo: str) -> None:
        """Un apodo vacío regresa al que traía de origen."""
        self.apodos.pop(clave, None)
        if apodo.strip():
            self.apodos[clave] = apodo.strip()
        self._escribir_apodos()

    def agregar(self, instrumento: Instrumento) -> None:
        self.agregados[instrumento.clave] = instrumento
        self._escribir()

    def quitar(self, clave: str) -> None:
        """Solo quita los agregados; los del experimento permanecen."""
        if self.agregados.pop(clave, None):
            self._escribir()
            self.poner_apodo(clave, "")

    def _leer_apodos(self) -> dict[str, str]:
        if not self.ruta_apodos.exists():
            return {}
        return json.loads(self.ruta_apodos.read_text(encoding="utf-8"))

    def _escribir_apodos(self) -> None:
        texto = json.dumps(self.apodos, ensure_ascii=False, indent=2)
        self.ruta_apodos.write_text(texto, encoding="utf-8")

    def _leer(self) -> dict[str, Instrumento]:
        if not self.ruta.exists():
            return {}
        filas = json.loads(self.ruta.read_text(encoding="utf-8"))
        return {fila["clave"]: Instrumento(**fila) for fila in filas}

    def _escribir(self) -> None:
        filas = [asdict(instrumento) for instrumento in self.agregados.values()]
        self.ruta.write_text(json.dumps(filas, ensure_ascii=False, indent=2), encoding="utf-8")


class AltaInstrumento:
    """Descarga un ticker nuevo y decide cómo expresarlo en pesos.

    - Si cotiza en dólares, se convierte con el FIX.
    - Si termina en «.MX», se busca su acción de origen quitando esa terminación. Se
      acepta como origen solo si ambos precios coinciden; si no, se toma como mexicana.
    """

    SIMBOLO_VALIDO = re.compile(r"[A-Z0-9.^=&-]{1,20}")
    DESVIACION_MAXIMA = 0.03
    DIAS_COMPARADOS = 250

    def __init__(self, repositorio: RepositorioMercado, descargador: DescargadorYahoo):
        self.repositorio = repositorio
        self.descargador = descargador

    def crear(self, texto: str) -> Instrumento:
        simbolo = texto.strip().upper()
        if not self.SIMBOLO_VALIDO.fullmatch(simbolo):
            raise ValueError(f"«{texto}» no parece un ticker")
        ficha = self.descargador.consultar(simbolo)
        if ficha.moneda == "USD":
            instrumento = Instrumento(simbolo, ficha.nombre, None, simbolo)
        elif ficha.moneda == "MXN":
            origen = self._guardar_origen(simbolo, ficha)
            instrumento = Instrumento(simbolo, ficha.nombre, simbolo, origen)
        else:
            raise ValueError(f"{simbolo} cotiza en {ficha.moneda}; solo se admiten pesos y dólares")
        self.repositorio.guardar(ficha.historia, simbolo)
        # Leerlo aquí avisa de inmediato si no hay cotizaciones confiables.
        self.repositorio.leer_mercado(instrumento)
        return instrumento

    def _guardar_origen(self, simbolo: str, ficha: FichaTicker) -> str | None:
        """Devuelve el ticker de origen y guarda su historia, o None si es mexicana."""
        candidato = simbolo.removesuffix(".MX")
        if candidato == simbolo:
            return None
        try:
            origen = self.descargador.consultar(candidato)
        except ValueError:
            return None
        if origen.moneda != "USD" or not self._coinciden(ficha, origen):
            return None
        self.repositorio.guardar(origen.historia, candidato)
        return candidato

    def _coinciden(self, mexicana: FichaTicker, origen: FichaTicker) -> bool:
        limpiador = LimpiadorMercado()
        reciente = limpiador.quitar_dias_sin_precio(mexicana.historia).tail(self.DIAS_COMPARADOS)
        cierre = limpiador.quitar_dias_sin_precio(origen.historia)["cierre"]
        desviacion = AuditorCotizaciones(cierre, self.repositorio.leer_fix()).desviacion(reciente)
        return bool(desviacion.median() <= self.DESVIACION_MAXIMA)
