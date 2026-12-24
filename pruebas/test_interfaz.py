"""La interfaz debe mostrar exactamente lo que calcula el motor."""

import pytest

pytest.importorskip("PySide6.QtWebEngineWidgets")

from PySide6.QtCore import QDate
from PySide6.QtWidgets import QApplication

from dca.configuracion import CARPETA_DATOS, CATALOGO, Instrumento
from dca.datos.catalogo import CatalogoInstrumentos
from dca.datos.repositorio import RepositorioMercado
from dca.motor.anios import RendimientoPorAnio
from dca.motor.experimento import Experimento
from dca.motor.inflacion import Deflactor
from dca.motor.ventanas import EstudioVentanas, ResumenVentanas
from dca.presentacion.componentes import TablaResumen
from dca.presentacion.formato import Formato
from dca.presentacion.graficas import FabricaGraficas
from dca.presentacion.ventana import VentanaPrincipal


@pytest.fixture(scope="module")
def ventana(tmp_path_factory):
    aplicacion = QApplication.instance() or QApplication([])
    # El catálogo va en una carpeta temporal para no tocar los tickers del usuario.
    catalogo = CatalogoInstrumentos(tmp_path_factory.mktemp("catalogo"))
    yield VentanaPrincipal(RepositorioMercado(CARPETA_DATOS), catalogo)
    aplicacion.processEvents()


@pytest.mark.parametrize("ajuste", [False, True])
@pytest.mark.parametrize("clave", list(CATALOGO))
def test_tabla_y_grafica_coinciden_con_el_motor(ventana, clave, ajuste):
    controles = ventana.controles
    controles.elegir(clave)
    controles.inicio.setDate(QDate(2023, 1, 1))
    controles.fin.setDate(QDate(2025, 12, 31))
    controles.monto.setValue(25_000)
    controles.frecuencia.setCurrentText("quincenal")
    controles.inflacion.setChecked(ajuste)

    repositorio = RepositorioMercado(CARPETA_DATOS)
    directo = Experimento(
        repositorio.leer_mercado(CATALOGO[clave]), Deflactor(repositorio.leer_inpc())
    ).ejecutar("2023-01-01", "2025-12-31", 25_000, "quincenal")
    resumen = directo.resumen(ajuste)
    for fila, estrategia in enumerate(resumen.index):
        for columna, (metrica, (_, formato)) in enumerate(TablaResumen.COLUMNAS.items(), start=1):
            assert ventana.tabla.item(fila, columna).text() == formato(resumen.loc[estrategia, metrica])

    figura = FabricaGraficas().valor_del_portafolio(ventana.resultado, ajuste)
    for linea in figura.data[:3]:
        assert linea.y[-1] == pytest.approx(resumen.loc[linea.name, "valor_final"])


def test_precios_a_la_vista(ventana):
    # Se pasa por otro instrumento para que Nike recupere su periodo completo.
    ventana.controles.elegir("VOO")
    ventana.controles.elegir("NKE")
    mercado = ventana.resultado.mercado
    assert ventana.precios.final.valor.text() == f"${mercado['cierre'].iloc[-1]:,.2f}"
    # El único split de Nike en el periodo fue 2×1, así que el precio inicial se divide entre 2.
    assert ventana.precios.inicial.valor.text() == f"${mercado['apertura'].iloc[0] / 2:,.2f}"


def test_el_cursor_muestra_el_precio(ventana):
    ventana.controles.elegir("VOO")
    figura = FabricaGraficas().valor_del_portafolio(ventana.resultado, False)
    linea = next(linea for linea in figura.data if linea.name == "Precio del título")
    assert linea.customdata[-1] == pytest.approx(ventana.resultado.mercado["cierre"].iloc[-1])


def test_agregar_y_quitar_un_ticker(ventana):
    ventana.agregar_instrumento(Instrumento("PRUEBA", "Prueba", None, "SPY"))
    assert ventana.controles.clave() == "PRUEBA"
    assert "PRUEBA" in CatalogoInstrumentos(ventana.catalogo.ruta.parent).todos()
    ventana.quitar_instrumento("PRUEBA")
    assert "PRUEBA" not in CatalogoInstrumentos(ventana.catalogo.ruta.parent).todos()


def test_apodo_se_guarda_y_conserva_el_nombre_real(ventana):
    ventana.controles.elegir("NKE")
    ventana.poner_apodo("NKE", "Tenis")
    assert ventana.titulo.text() == "Tenis"
    assert "NIKE, Inc." in ventana.nombre_real.text()
    assert CatalogoInstrumentos(ventana.catalogo.ruta.parent).todos()["NKE"].apodo == "Tenis"
    ventana.poner_apodo("NKE", "")
    assert ventana.titulo.text() == "Nike"


def test_atajos_de_fecha(ventana):
    ventana.controles.elegir("VOO")
    ventana.controles.elegir("NKE")
    controles = ventana.controles
    controles.inicio.setDate(QDate(2020, 1, 1))
    controles.fin.setDate(QDate(2021, 1, 1))
    controles.campo_inicio.atajo.click()
    controles.campo_fin.atajo.click()
    assert controles.inicio.date() == controles.inicio.minimumDate()
    assert controles.fin.date() == controles.fin.maximumDate()


def test_avisa_si_no_alcanza_para_un_titulo(ventana):
    # En 2025 y 2026 NVIDIA nunca costó menos de 100 pesos × los meses ahorrados.
    ventana.controles.elegir("NVDA")
    ventana.controles.inicio.setDate(QDate(2025, 1, 1))
    ventana.controles.frecuencia.setCurrentText("mensual")
    ventana.controles.monto.setValue(100)
    assert "no compró ningún título" in ventana.aviso.text()
    ventana.controles.monto.setValue(10_000)
    assert ventana.aviso.text() == ""


def test_panel_de_ventanas_coincide_con_el_motor(ventana):
    ventana.controles.elegir("NKE")
    ventana.controles.monto.setValue(10_000)
    ventana.controles.frecuencia.setCurrentText("mensual")
    ventana.controles.inflacion.setChecked(False)
    ventana.panel_ventanas.anios.setValue(10)
    ventana.calcular_ventanas()
    ventana.tarea_ventanas.wait()
    QApplication.processEvents()
    directas = EstudioVentanas(ventana.experimento, 10_000, "mensual").ejecutar(10)
    conteo = ResumenVentanas().contar(directas)
    panel = ventana.panel_ventanas
    assert panel.perdidas.valor.text() == f"{conteo['perdidas']} de {conteo['total']}"
    assert panel.tabla.rowCount() == len(directas)
    ganadas = int((directas["unica_real"] > 0).sum())
    tarjeta = panel.eventos["unica_gana_a_inflacion"]
    assert tarjeta.detalle.text() == f"{ganadas} de {len(directas)} ventanas"
    panel.solo_perdidas.setChecked(True)
    assert panel.tabla.rowCount() == conteo["perdidas"]
    # Por definición, en una ventana perdida la inversión única no le ganó a la inflación.
    assert tarjeta.detalle.text() == f"0 de {conteo['perdidas']} perdidas"
    ventana.abrir_ventana(directas["inicio"].iloc[0], directas["fin"].iloc[0])
    dca = ventana.resultado.resumen().loc["DCA", "rendimiento"]
    assert dca == pytest.approx(directas["dca"].iloc[0])


def test_las_pestanas_no_se_mueven(ventana):
    ventana.show()
    posiciones = set()
    for indice in range(ventana.barra.count()):
        ventana.barra.setCurrentIndex(indice)
        QApplication.processEvents()
        posiciones.add(ventana.barra.geometry().getRect())
    ventana.barra.setCurrentIndex(0)
    ventana.hide()
    assert len(posiciones) == 1


def test_anio_por_anio_coincide_con_el_motor(ventana):
    ventana.controles.elegir("VOO")
    ventana.controles.inflacion.setChecked(False)
    experimento = ventana.experimento
    ultimo = RendimientoPorAnio(experimento.mercado, experimento.deflactor).calcular().iloc[-1]
    panel = ventana.panel_anios
    assert panel.actual.valor.text() == Formato.porcentaje(ultimo["rendimiento"])
    assert panel.tabla.item(0, 0).text() == str(ultimo["anio"])
    assert panel.tabla.item(0, 2).text() == Formato.fecha(experimento.mercado.index[-1])
    ventana.controles.inflacion.setChecked(True)
    assert panel.actual.valor.text() == Formato.porcentaje(ultimo["rendimiento_real"])
    ventana.controles.inflacion.setChecked(False)
