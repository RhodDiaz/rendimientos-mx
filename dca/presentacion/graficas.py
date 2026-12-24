"""Construye las gráficas de Plotly a partir de un resultado del motor."""

import pandas as pd
import plotly.graph_objects as go

from dca.configuracion import PALETA
from dca.motor.experimento import Resultado
from dca.motor.precios import CostoPromedio
from dca.presentacion.formato import Formato


class FabricaGraficas:
    """Cada estrategia conserva siempre su color y su tipo de línea.

    El rojo y el verde de la paleta se confunden con ciertos daltonismos. Por eso el
    efectivo va punteado y cada línea lleva su nombre al final.
    """

    ESTILOS = {
        "DCA": {"color": PALETA.azul, "dash": "solid"},
        "Inversión única": {"color": PALETA.rojo, "dash": "solid"},
        "Efectivo": {"color": PALETA.verde, "dash": "dot"},
        "Lo que has puesto": {"color": PALETA.ocre, "dash": "longdashdot"},
    }
    SEPARACION_ETIQUETAS = 0.09
    ANIOS_CON_LETRA_NORMAL = 20
    FUENTE = "-apple-system, system-ui, Segoe UI, Roboto, sans-serif"

    def valor_del_portafolio(self, resultado: Resultado, en_pesos_de_hoy: bool) -> go.Figure:
        columna = "valor_real" if en_pesos_de_hoy else "valor"
        series = {nombre: historia[columna] for nombre, historia in resultado.historias.items()}
        if en_pesos_de_hoy:
            # En nominal coincide con la línea de efectivo, así que solo aporta aquí.
            series["Lo que has puesto"] = resultado.historias["DCA"]["aporte_real"].cumsum()
        figura = go.Figure()
        for nombre, serie in series.items():
            figura.add_trace(self._linea(nombre, serie, self.ESTILOS[nombre]))
        self._agregar_precio_al_cursor(figura, resultado, series["DCA"])
        self._etiquetar_finales(figura, series)
        unidad = "Pesos de hoy" if en_pesos_de_hoy else "Pesos"
        self._marcar_periodo(figura, resultado.mercado.index)
        return self._dar_formato(figura, unidad)

    def precio_y_costo(self, resultado: Resultado) -> go.Figure:
        tabla = CostoPromedio().calcular(resultado.mercado, resultado.historias["DCA"])
        series = {"Precio": tabla["precio"], "Costo promedio del DCA": tabla["costo_promedio"]}
        figura = go.Figure()
        figura.add_trace(self._linea("Precio", tabla["precio"], {"color": PALETA.ocre, "dash": "solid"}))
        figura.add_trace(
            self._linea("Costo promedio del DCA", tabla["costo_promedio"], self.ESTILOS["DCA"])
        )
        self._etiquetar_finales(figura, series)
        self._marcar_periodo(figura, resultado.mercado.index)
        return self._dar_formato(figura, "Pesos por título")

    def rendimiento_por_ventana(self, ventanas: pd.DataFrame, en_pesos_de_hoy: bool) -> go.Figure:
        """Un punto por ventana, colocado en la fecha en que empieza."""
        sufijo = "_real" if en_pesos_de_hoy else ""
        inicios = pd.DatetimeIndex(ventanas["inicio"])
        series = {
            "DCA": pd.Series(ventanas["dca" + sufijo].to_list(), index=inicios),
            "Inversión única": pd.Series(ventanas["unica" + sufijo].to_list(), index=inicios),
        }
        figura = go.Figure()
        for nombre, serie in series.items():
            linea = self._linea(nombre, serie, self.ESTILOS[nombre])
            linea.hovertemplate = "%{y:.1%}"
            figura.add_trace(linea)
        self._agregar_fin_al_cursor(figura, ventanas, series["DCA"])
        self._sombrear_perdidas(figura, ventanas, inicios)
        self._etiquetar_finales(figura, series)
        self._dar_formato(figura, "Rendimiento" + (" sobre la inflación" if en_pesos_de_hoy else ""))
        figura.update_yaxes(tickprefix="", tickformat=".0%", rangemode="normal", zeroline=True,
                            zerolinecolor=PALETA.texto_suave, zerolinewidth=1)
        figura.update_xaxes(title={"text": "Fecha en que empieza la ventana", "font": {"size": 12}},
                            hoverformat="Empieza el %d/%m/%Y")
        figura.update_layout(showlegend=False)
        return figura

    def rendimiento_por_anio(self, anios: pd.DataFrame, en_pesos_de_hoy: bool) -> go.Figure:
        """Una barra por año. Las rayadas son años incompletos."""
        valores = anios["rendimiento_real" if en_pesos_de_hoy else "rendimiento"]
        incompleto = ~(anios["desde_enero"] & anios["terminado"])
        periodos = [
            f"{Formato.fecha(inicio)} a {Formato.fecha(fin)}"
            for inicio, fin in zip(anios["inicio"], anios["fin"])
        ]
        letra = 10 if len(anios) > self.ANIOS_CON_LETRA_NORMAL else 12
        figura = go.Figure(go.Bar(
            x=anios["anio"].astype(str), y=valores, customdata=periodos,
            marker={
                "color": [PALETA.verde if valor >= 0 else PALETA.rojo for valor in valores],
                "pattern": {"shape": ["/" if parcial else "" for parcial in incompleto]},
            },
            text=[f"{valor:.0%}".replace("-", "−") for valor in valores],
            textposition="outside", textangle=0, cliponaxis=False,
            constraintext="none", textfont={"size": letra},
            hovertemplate="%{y:.1%}<br>%{customdata}<extra></extra>",
        ))
        self._dar_formato(figura, "Rendimiento" + (" sobre la inflación" if en_pesos_de_hoy else ""))
        figura.update_yaxes(tickprefix="", tickformat=".0%", zeroline=True,
                            zerolinecolor=PALETA.texto_suave, zerolinewidth=1)
        figura.update_xaxes(type="category", tickangle=0, tickfont={"size": letra})
        figura.update_layout(hovermode="closest", bargap=0.3, margin={"l": 70, "r": 10})
        return figura

    def _agregar_fin_al_cursor(
        self, figura: go.Figure, ventanas: pd.DataFrame, soporte: pd.Series
    ) -> None:
        figura.add_trace(go.Scatter(
            x=soporte.index, y=soporte, customdata=[Formato.fecha(fin) for fin in ventanas["fin"]],
            name="Termina el", mode="lines", line={"width": 0, "color": PALETA.ocre},
            showlegend=False, hovertemplate="%{customdata}",
        ))

    def _sombrear_perdidas(
        self, figura: go.Figure, ventanas: pd.DataFrame, inicios: pd.DatetimeIndex
    ) -> None:
        """Junta en una sola franja las ventanas perdidas consecutivas."""
        perdida = ventanas["perdida"].reset_index(drop=True)
        tramo = (perdida != perdida.shift()).cumsum()
        for _, filas in perdida[perdida].groupby(tramo[perdida]):
            figura.add_vrect(
                x0=inicios[filas.index[0]], x1=inicios[filas.index[-1]] + pd.DateOffset(months=1),
                fillcolor=PALETA.rejilla, opacity=0.7, line_width=0, layer="below",
            )

    def _linea(self, nombre: str, serie: pd.Series, estilo: dict) -> go.Scatter:
        return go.Scatter(
            x=serie.index, y=serie, name=nombre, mode="lines", line={"width": 2, **estilo},
            hovertemplate="$%{y:,.0f}",
        )

    def _agregar_precio_al_cursor(
        self, figura: go.Figure, resultado: Resultado, soporte: pd.Series
    ) -> None:
        """Agrega el precio del título al cuadro del cursor, sin dibujar otra línea.

        El precio y el portafolio tienen escalas muy distintas; en el mismo eje el
        precio se vería como una línea pegada al cero.
        """
        precio = CostoPromedio().calcular(resultado.mercado, resultado.historias["DCA"])["precio"]
        figura.add_trace(go.Scatter(
            x=soporte.index, y=soporte, customdata=precio, name="Precio del título", mode="lines",
            line={"width": 0, "color": PALETA.ocre}, showlegend=False,
            hovertemplate="$%{customdata:,.2f}",
        ))

    def _marcar_periodo(self, figura: go.Figure, dias: pd.DatetimeIndex) -> None:
        """Señala con una línea y su fecha dónde empieza y dónde termina el periodo."""
        for texto, dia, lado in (("Inicio", dias[0], "left"), ("Fin", dias[-1], "right")):
            figura.add_vline(x=dia, line={"width": 1, "color": PALETA.texto_suave, "dash": "dot"})
            figura.add_annotation(
                x=dia, y=1.0, yref="paper", yanchor="bottom", xanchor=lado, showarrow=False,
                text=f"{texto}: {Formato.fecha(dia)}", font={"color": PALETA.texto_suave, "size": 12},
            )

    def _etiquetar_finales(self, figura: go.Figure, series: dict[str, pd.Series]) -> None:
        """Escribe el nombre junto al final de cada línea y separa los que chocan."""
        finales = pd.Series({nombre: serie.iloc[-1] for nombre, serie in series.items()}).sort_values()
        maximo = max(serie.max() for serie in series.values())
        anterior = float("-inf")
        for nombre, final in finales.items():
            altura = max(final, anterior + maximo * self.SEPARACION_ETIQUETAS)
            anterior = altura
            figura.add_annotation(
                x=1.01, xref="paper", y=altura, text=nombre, showarrow=False,
                xanchor="left", font={"color": PALETA.texto, "size": 12},
            )

    def _dar_formato(self, figura: go.Figure, eje: str) -> go.Figure:
        figura.update_layout(
            hovermode="x unified", separators=".,",
            paper_bgcolor=PALETA.fondo, plot_bgcolor=PALETA.fondo, font={"color": PALETA.texto, "family": self.FUENTE},
            legend={"orientation": "h", "y": -0.1},
            margin={"l": 90, "r": 170, "t": 34, "b": 30},
        )
        figura.update_xaxes(showgrid=False, ticks="outside", ticklen=8, tickcolor=PALETA.fondo, hoverformat="%d/%m/%Y")
        figura.update_yaxes(gridcolor=PALETA.rejilla, tickprefix="$", tickformat=",.0f", rangemode="tozero", title={"text": eje, "font": {"color": PALETA.texto_suave, "size": 12}})
        return figura
