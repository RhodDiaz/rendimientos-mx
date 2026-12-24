"""Pruebas de la limpieza, también calculadas a mano."""

import pandas as pd
import pytest

from dca.datos.auditoria import AuditorCotizaciones
from dca.datos.banxico import ClienteBanxico
from dca.datos.catalogo import AltaInstrumento
from dca.datos.limpieza import LimpiadorMercado
from dca.datos.repositorio import RepositorioMercado
from dca.datos.yahoo import FichaTicker


def test_deshacer_split():
    # Split 4×1 el día 2 y 10×1 el día 3. El día 1 se vio 40 veces más alto que en Yahoo.
    fechas = pd.date_range("2024-01-01", periods=3)
    tabla = pd.DataFrame(
        {"apertura": [1.0, 1.0, 1.0], "cierre": [1.0, 1.0, 1.0],
         "dividendo": [0.0, 0.1, 0.1], "split": [0.0, 4.0, 10.0]}, index=fechas)
    original = LimpiadorMercado().deshacer_ajuste_por_split(
        tabla, ["apertura", "cierre", "dividendo"]
    )
    assert original["cierre"].to_list() == [40.0, 10.0, 1.0]
    assert original["dividendo"].to_list() == pytest.approx([0.0, 1.0, 0.1])


def test_dividendo_en_dolares_pasa_a_pesos_y_a_dia_habil():
    # El 2 fue feriado en México: 0.5 USD × 20 (último FIX conocido) = 10 pesos el día 3.
    dividendos = pd.Series([0.5], index=pd.DatetimeIndex(["2024-01-02"]))
    fix = pd.Series([20.0, 21.0], index=pd.DatetimeIndex(["2024-01-01", "2024-01-03"]))
    dias = pd.DatetimeIndex(["2024-01-01", "2024-01-03"])
    pesos = LimpiadorMercado().convertir_dividendos_a_pesos(dividendos, fix, dias)
    assert pesos.to_list() == [0.0, 10.0]


def test_dia_sin_apertura_usa_el_cierre():
    tabla = pd.DataFrame(
        {"apertura": [0.0, 5.0], "cierre": [4.0, None], "dividendo": [0.0, 0.0], "split": [0.0, 0.0]},
        index=pd.date_range("2024-01-01", periods=2))
    limpia = LimpiadorMercado().quitar_dias_sin_precio(tabla)
    assert limpia["apertura"].to_list() == [4.0]


def test_respuesta_de_banxico():
    contenido = {"bmx": {"series": [{"datos": [
        {"fecha": "01/02/2024", "dato": "1,136.5"}, {"fecha": "02/02/2024", "dato": "N/E"}]}]}}
    serie = ClienteBanxico.interpretar(contenido)
    assert serie.to_dict() == {pd.Timestamp("2024-02-01"): 1136.5}


def test_la_escision_ajusta_precios_pero_no_dividendos():
    # Antes de una escisión de 1.25, un precio de 20 se vio como 25; el dividendo no cambia.
    fechas = pd.date_range("2024-01-01", periods=2)
    tabla = pd.DataFrame(
        {"cierre": [20.0, 20.0], "dividendo": [0.5, 0.0], "split": [0.0, 1.25]}, index=fechas)
    limpiador = LimpiadorMercado()
    precios = limpiador.deshacer_ajuste_por_split(tabla, ["cierre"])
    dividendos = limpiador.deshacer_ajuste_por_split(tabla, ["dividendo"], ("2024-01-02",))
    assert precios["cierre"].to_list() == [25.0, 20.0]
    assert dividendos["dividendo"].to_list() == [0.5, 0.0]


def test_precio_en_dolares_pasa_a_pesos():
    # 100 USD × 20 = 2,000 pesos. El segundo día ya venía en pesos y no se toca.
    fechas = pd.date_range("2024-01-01", periods=2)
    mexico = pd.DataFrame({"apertura": [100.0, 2020.0], "cierre": [100.0, 2040.0]}, index=fechas)
    origen = pd.DataFrame({"apertura": [100.0, 101.0], "cierre": [100.0, 102.0]}, index=fechas)
    fix = pd.Series([20.0, 20.0], index=fechas)
    pesos = LimpiadorMercado().convertir_precios_en_dolares(mexico, origen, fix)
    assert pesos["cierre"].to_list() == [2000.0, 2040.0]


def test_auditor_descarta_anomalias_y_encuentra_el_inicio():
    # 2020 cotiza 50% arriba de su origen todo el año; en 2021 solo falla un día.
    fechas = pd.bdate_range("2020-01-01", "2021-12-31")
    origen = pd.Series(10.0, index=fechas)
    fix = pd.Series(20.0, index=fechas)
    cierre = pd.Series(200.0, index=fechas)
    cierre[fechas.year == 2020] = 300.0
    cierre.iloc[-1] = 300.0
    auditor = AuditorCotizaciones(origen, fix)
    tabla = pd.DataFrame({"cierre": cierre})
    assert auditor.inicio_confiable(tabla) == pd.Timestamp("2021-01-01")
    assert auditor.quitar_anomalias(tabla["2021":]).index[-1] == fechas[-2]


class DescargadorFalso:
    """Responde sin internet. Todo título vale 10 dólares o 200 pesos, según el caso."""

    FICHAS = {"X": (10.0, "USD"), "X.MX": (200.0, "MXN"), "Y": (55.0, "USD"), "Y.MX": (200.0, "MXN"),
              "Z.TO": (10.0, "CAD")}

    def consultar(self, ticker):
        if ticker not in self.FICHAS:
            raise ValueError("no existe")
        precio, moneda = self.FICHAS[ticker]
        dias = pd.bdate_range("2023-01-02", "2024-12-31", name="fecha")
        historia = pd.DataFrame(
            {"apertura": precio, "cierre": precio, "dividendo": 0.0, "split": 0.0}, index=dias)
        return FichaTicker(historia, f"Empresa {ticker}", moneda)


@pytest.fixture
def alta(tmp_path):
    repositorio = RepositorioMercado(tmp_path)
    fix = pd.DataFrame({"valor": 20.0}, index=pd.bdate_range("2022-12-30", "2024-12-31"))
    repositorio.guardar(fix, "FIX")
    return AltaInstrumento(repositorio, DescargadorFalso())


def test_alta_en_dolares_se_convierte_a_pesos(alta):
    # 10 USD × 20 = 200 pesos.
    instrumento = alta.crear("x")
    assert (instrumento.ticker_mx, instrumento.ticker_origen) == (None, "X")
    assert alta.repositorio.leer_mercado(instrumento)["cierre"].iloc[-1] == 200.0


def test_alta_mexicana_reconoce_su_origen_solo_si_coincide(alta):
    # X.MX vale 200 = 10 × 20, coincide. Y vale 55 × 20 = 1,100: es otra empresa.
    assert alta.crear("X.MX").ticker_origen == "X"
    assert alta.crear("Y.MX").ticker_origen is None


@pytest.mark.parametrize("texto", ["Z.TO", "NADA", "../secreto"])
def test_alta_rechaza_lo_que_no_puede_expresar_en_pesos(alta, texto):
    with pytest.raises(ValueError):
        alta.crear(texto)
