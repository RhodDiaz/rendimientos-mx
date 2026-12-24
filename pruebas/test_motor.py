"""Casos calculados a mano. Cada número esperado está desarrollado en su comentario."""

import pandas as pd
import pytest

from dca.motor.anios import RendimientoPorAnio, ResumenAnios
from dca.motor.calendario import CalendarioAportaciones
from dca.motor.compras import DetectorPrimeraCompra
from dca.motor.experimento import Experimento
from dca.motor.inflacion import Deflactor
from dca.motor.metricas import ResumenInversion, TasaInternaRetorno
from dca.motor.planes import PlanDCA, PlanEfectivo, PlanInversionUnica
from dca.motor.precios import CostoPromedio
from dca.motor.simulador import Simulador
from dca.motor.ventanas import EstudioVentanas, ResumenVentanas


def crear_mercado(fechas, aperturas, cierres=None, dividendos=None, splits=None):
    ceros = [0.0] * len(fechas)
    return pd.DataFrame(
        {
            "apertura": aperturas,
            "cierre": cierres or aperturas,
            "dividendo": dividendos or ceros,
            "split": splits or ceros,
        },
        index=pd.DatetimeIndex(fechas),
    )


def crear_plan(fechas, aportes, compras):
    return pd.DataFrame({"aporte": aportes, "compra": compras}, index=pd.DatetimeIndex(fechas))


def inpc_constante():
    return pd.Series([100.0, 100.0], index=pd.PeriodIndex(["2020-01", "2030-12"], freq="M"))


def test_ejemplo_del_documento_una_accion_cada_vez():
    # 100+95+90+85+90+110 = 570 pesos y 6 títulos. A 100 pesos valen 600: se ganan 30.
    precios = [100.0, 95.0, 90.0, 85.0, 90.0, 110.0, 100.0]
    fechas = pd.date_range("2020-01-01", periods=7, freq="MS")
    plan = crear_plan(fechas, precios[:6] + [0.0], [True] * 6 + [False])
    historia = Simulador(crear_mercado(fechas, precios)).ejecutar(plan)
    resumen = ResumenInversion(
        Deflactor(inpc_constante()).expresar_en_pesos_de_hoy(historia)
    ).calcular()
    assert historia["titulos"].iloc[-1] == 6
    assert resumen["ganancia"] == pytest.approx(30.0)
    assert resumen["rendimiento"] == pytest.approx(30 / 570)


def test_el_remanente_se_guarda_y_se_usa_despues():
    # 100/40 = 2 títulos, sobran 20. Luego 20+100 = 120; 120/60 = 2 títulos, sobran 0.
    fechas = ["2020-01-01", "2020-02-03"]
    mercado = crear_mercado(fechas, [40.0, 60.0], [41.0, 65.0])
    historia = Simulador(mercado).ejecutar(crear_plan(fechas, [100.0, 100.0], [True, True]))
    assert historia["efectivo"].to_list() == [20.0, 0.0]
    assert historia["titulos"].to_list() == [2, 4]
    # Se compra a la apertura pero se valúa al cierre: 2*41+20 = 102 y 4*65 = 260.
    assert historia["valor"].to_list() == [102.0, 260.0]


def test_dividendo_usa_los_titulos_del_dia_anterior():
    # Día 1: 2 títulos de 50. Día 2 (ex-dividendo de 5): se compran 2 más que no dan derecho.
    # Se cobran 2*5 = 10, que no alcanzan para la compra del día 2 pero sí para la del día 3:
    # 10+90 = 100, o sea 2 títulos más.
    fechas = ["2020-01-01", "2020-01-02", "2020-01-03"]
    mercado = crear_mercado(fechas, [50.0] * 3, dividendos=[0.0, 5.0, 0.0])
    plan = crear_plan(fechas, [100.0, 100.0, 90.0], [True] * 3)
    historia = Simulador(mercado).ejecutar(plan)
    assert historia["dividendo_cobrado"].to_list() == [0.0, 10.0, 0.0]
    assert historia["titulos"].to_list() == [2, 4, 6]
    assert historia["efectivo"].to_list() == [0.0, 10.0, 0.0]


def test_split_conserva_el_valor():
    # 1 título de 400 se vuelve 4 de 100.
    fechas = ["2020-01-01", "2020-01-02"]
    mercado = crear_mercado(fechas, [400.0, 100.0], splits=[0.0, 4.0])
    historia = Simulador(mercado).ejecutar(crear_plan(fechas, [400.0, 0.0], [True, False]))
    assert historia["titulos"].to_list() == [1, 4]
    assert historia["valor"].to_list() == [400.0, 400.0]


def test_split_con_fraccion_la_paga_en_efectivo():
    # 3 títulos × 1.5 = 4.5: quedan 4 y se cobra medio título de 20 = 10.
    fechas = ["2020-01-01", "2020-01-02"]
    mercado = crear_mercado(fechas, [30.0, 20.0], splits=[0.0, 1.5])
    historia = Simulador(mercado).ejecutar(crear_plan(fechas, [90.0, 0.0], [True, False]))
    assert historia["titulos"].iloc[-1] == 4
    assert historia["efectivo"].iloc[-1] == pytest.approx(10.0)


def test_dividendo_el_dia_del_split_se_paga_sobre_los_titulos_nuevos():
    # 1 título se vuelve 2 y cada uno paga 3: se cobran 6.
    fechas = ["2020-01-01", "2020-01-02"]
    mercado = crear_mercado(fechas, [100.0, 50.0], dividendos=[0.0, 3.0], splits=[0.0, 2.0])
    historia = Simulador(mercado).ejecutar(crear_plan(fechas, [100.0, 0.0], [True, False]))
    assert historia["dividendo_cobrado"].iloc[-1] == pytest.approx(6.0)


@pytest.mark.parametrize(
    "frecuencia, aporte, numero_compras",
    [("semanal", 2500.0, 16), ("quincenal", 5000.0, 8), ("mensual", 10000.0, 4), ("bimestral", 10000.0, 2)],
)
def test_todas_las_frecuencias_aportan_lo_mismo(frecuencia, aporte, numero_compras):
    dias = pd.bdate_range("2021-01-01", "2021-04-30")
    plan = CalendarioAportaciones(10000, frecuencia).generar(dias)
    assert plan["aporte"].sum() == pytest.approx(40000)
    assert plan["aporte"].max() == pytest.approx(aporte)
    assert plan["compra"].sum() == numero_compras


def test_fecha_inhabil_pasa_al_siguiente_dia_habil():
    # El 1 de mayo de 2021 fue sábado: se compra el lunes 3.
    dias = pd.bdate_range("2021-05-01", "2021-05-31")
    plan = CalendarioAportaciones(100, "mensual").generar(dias)
    assert plan.index[plan["compra"]].to_list() == [pd.Timestamp("2021-05-03")]


def test_los_tres_planes_ponen_los_mismos_pesos():
    dias = pd.bdate_range("2021-01-01", "2021-12-31")
    calendario = CalendarioAportaciones(1000, "quincenal").generar(dias)
    totales = [p.construir(calendario)["aporte"].sum() for p in (PlanDCA(), PlanInversionUnica(), PlanEfectivo())]
    assert totales == pytest.approx([12000.0] * 3)


def test_deflactor():
    # Con INPC 50 → 100, cien pesos de enero equivalen a doscientos de febrero.
    # Marzo aún no se publica: se usa febrero.
    inpc = pd.Series([50.0, 100.0], index=pd.PeriodIndex(["2020-01", "2020-02"], freq="M"))
    fechas = pd.DatetimeIndex(["2020-01-15", "2020-02-15", "2020-03-15"])
    assert Deflactor(inpc).factores(fechas).to_list() == [2.0, 1.0, 1.0]


def test_tir_un_solo_deposito():
    # 100 pesos que en 365 días valen 110 rinden 10% anual.
    aportes = pd.Series([100.0, 0.0], index=pd.DatetimeIndex(["2021-01-01", "2022-01-01"]))
    assert TasaInternaRetorno().calcular(aportes, 110.0) == pytest.approx(0.10)


def test_tir_dos_depositos():
    # 100 dos años y 100 un año al 10%: 100*1.21 + 100*1.10 = 231.
    fechas = pd.DatetimeIndex(["2021-01-01", "2022-01-01", "2023-01-01"])
    aportes = pd.Series([100.0, 100.0, 0.0], index=fechas)
    assert TasaInternaRetorno().calcular(aportes, 231.0) == pytest.approx(0.10)


def test_peor_momento():
    # Se aportan 100 y el valor baja a 70 antes de recuperarse: −30%.
    fechas = pd.date_range("2021-01-01", periods=3)
    historia = pd.DataFrame({"aporte": [100.0, 0.0, 0.0], "valor": [100.0, 70.0, 120.0]}, index=fechas)
    assert ResumenInversion(historia).calcular()["peor_momento"] == pytest.approx(-0.30)


def test_experimento_completo_a_mano():
    # Presupuesto 1,000 al mes; aperturas 100, 50 y 100; el último cierre es 100.
    # DCA: 10 + 20 + 10 = 40 títulos → 4,000. Inversión única: 3,000/100 = 30 → 3,000.
    # Efectivo: 3,000. El precio acabó donde empezó y el DCA ganó 1,000.
    dias = pd.bdate_range("2021-01-01", "2021-03-31")
    precios = pd.Series(100.0, index=dias)
    precios[dias.month == 2] = 50.0
    mercado = crear_mercado(dias, precios.to_list())
    resultado = Experimento(mercado, Deflactor(inpc_constante())).ejecutar(
        "2021-01-01", "2021-03-31", 1000, "mensual"
    )
    finales = resultado.resumen()["valor_final"]
    assert finales.to_dict() == pytest.approx(
        {"DCA": 4000.0, "Inversión única": 3000.0, "Efectivo": 3000.0}
    )


def test_costo_promedio_con_split():
    # 1 título de 100 y, tras un split 2×1, 2 títulos de 40: 180 pesos entre 4 títulos = 45.
    fechas = ["2020-01-01", "2020-01-02"]
    mercado = crear_mercado(fechas, [100.0, 40.0], splits=[0.0, 2.0])
    historia = Simulador(mercado).ejecutar(crear_plan(fechas, [100.0, 80.0], [True, True]))
    tabla = CostoPromedio().calcular(mercado, historia)
    assert tabla["costo_promedio"].to_list() == [50.0, 45.0]
    assert tabla["precio"].to_list() == [50.0, 40.0]


def test_primera_compra_espera_a_juntar_un_titulo():
    # 100 pesos al mes y un título de 250: alcanza en el tercer mes (300 pesos).
    fechas = pd.date_range("2020-01-01", periods=4, freq="MS")
    mercado = crear_mercado(fechas, [250.0] * 4)
    historia = Simulador(mercado).ejecutar(crear_plan(fechas, [100.0] * 4, [True] * 4))
    compra = DetectorPrimeraCompra().detectar(historia, "mensual")
    assert compra.lograda == pd.Timestamp("2020-03-01")
    assert compra.se_retraso
    # Un título de 1,000 nunca alcanza con 400 pesos en total.
    caro = Simulador(crear_mercado(fechas, [1000.0] * 4))
    historia = caro.ejecutar(crear_plan(fechas, [100.0] * 4, [True] * 4))
    assert DetectorPrimeraCompra().detectar(historia, "mensual").lograda is None


def test_ventanas_moviles_a_mano():
    # De ene 2020 a ene 2022 caben 14 ventanas de un año: inician de ene 2020 a feb 2021.
    # El precio es 100 en 2020 y 50 desde ene 2021, sin inflación.
    fechas = pd.date_range("2020-01-01", "2022-01-31", freq="D")
    mercado = crear_mercado(fechas, [100.0 if dia.year == 2020 else 50.0 for dia in fechas])
    estudio = EstudioVentanas(Experimento(mercado, Deflactor(inpc_constante())), 100.0, "mensual")
    ventanas = estudio.ejecutar(1)
    assert len(ventanas) == 14
    # Primera (todo a 100): nadie gana ni pierde. No es perdida.
    assert ventanas.loc[0, ["dca", "unica", "perdida"]].to_list() == [0.0, 0.0, False]
    # Segunda, feb 2020 a ene 2021: la única compra 12 títulos a 100 que acaban en 50: −50%.
    # El DCA compra 11 a 100 y, con el último depósito, 2 a 50. Son 13 títulos,
    # que valen 650 de 1,200 aportados: −45.83%.
    assert ventanas.loc[1, "unica"] == pytest.approx(-0.5)
    assert ventanas.loc[1, "dca"] == pytest.approx(650 / 1200 - 1)
    conteo = ResumenVentanas().contar(ventanas)
    assert conteo["perdidas"] == 11
    assert conteo["dca_supera_unica"] == 11
    assert conteo["dca_gana_pesos"] == 0
    # Sin inflación y con precio plano o a la baja, la única nunca gana poder de compra.
    assert conteo["unica_gana_a_inflacion"] == 0


def test_rendimiento_por_anio_con_dividendo_split_y_anio_en_curso():
    # 2024: compra a 100 y cierra en 110. Paga 11 el 1-jul con cierre 110: 110/100 × 121/110 = 1.21.
    # Luego split 2×1 y cierre de 66: 2×66/110 = 1.2. Total 1.21 × 1.2 = 1.452 → 45.2%.
    # Solo precio: 100 de antes son 50 de después del split; 66/50 − 1 = 32%.
    # 2025: compra a 60 y va en 45 → −25%, sin terminar. El dividendo del primer día no cuenta.
    mercado = crear_mercado(
        ["2024-01-02", "2024-07-01", "2024-12-31", "2025-01-02", "2025-06-02"],
        [100.0, 110.0, 66.0, 60.0, 45.0], [110.0, 110.0, 66.0, 60.0, 45.0],
        dividendos=[0.0, 11.0, 0.0, 5.0, 0.0], splits=[0.0, 0.0, 2.0, 0.0, 0.0],
    )
    # El INPC pasa de 100 en diciembre de 2023 a 110 en diciembre de 2024: 1.452 / 1.1 = 1.32.
    # El 105 de enero no debe usarse como punto de partida.
    meses = pd.period_range("2023-12", "2025-06", freq="M")
    inpc = pd.Series([100.0] + [105.0] * 11 + [110.0] * 7, index=meses)
    anios = RendimientoPorAnio(mercado, Deflactor(inpc)).calcular()
    assert anios["rendimiento"].to_list() == pytest.approx([0.452, -0.25])
    assert anios["cambio_precio"].iloc[0] == pytest.approx(0.32)
    assert anios["rendimiento_real"].iloc[0] == pytest.approx(0.32)
    assert anios["terminado"].to_list() == [True, False]
    # Solo 2024 está completo, así que es el mejor y el peor.
    resumen = ResumenAnios().calcular(anios, "rendimiento")
    assert (resumen["completos"], resumen["con_ganancia"], resumen["peor"]["anio"]) == (1, 1, 2024)
