# Rendimientos MX

Aplicación de escritorio para ver cuánto ha rendido una inversión **en pesos mexicanos**. Es una versión local y sencilla de lo que ofrecen las plataformas de trading: sin cuenta, sin órdenes de compra y con los datos guardados en tu computadora.

Nació como un experimento para responder una pregunta: en una década perdida, ¿conviene más aportar poco a poco (DCA), invertir todo el primer día o guardar el efectivo?

## Pensado para México

- Trabaja con lo que se puede comprar desde México: acciones y ETF del Sistema Internacional de Cotizaciones (SIC), acciones mexicanas y fondos de inversión locales.
- Todo se muestra en pesos. Si hace falta convertir dólares, usa el tipo de cambio FIX de Banxico.
- La inflación se descuenta con el INPC.
- Los instrumentos que no están en el SIC quedan fuera del propósito del proyecto. El buscador no revisa si un ticker está listado ahí, así que eso te toca comprobarlo.

## Qué puedes ver

- Cuánto valdría tu dinero con DCA, inversión única o efectivo.
- El precio del título comparado con tu costo promedio.
- El rendimiento de cada año, incluido el año en curso.
- Ventanas móviles: el mismo experimento empezando en cada mes de la historia.

No incluye comisiones ni impuestos. Es un proyecto para aprender, no una recomendación de inversión.

## Cómo abrirlo

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Requiere Python 3.10 o posterior. El repositorio no trae datos: la primera vez se descargan de Yahoo Finanzas y Banxico, y se guardan en `datos_locales/`. Después abre sin internet.

## Probar ventanas móviles

En la pestaña **Ventanas móviles**, elige cuántos años dura cada ventana. La aplicación repite el experimento empezando cada mes, con el instrumento, el monto y la frecuencia que tengas elegidos. Doble clic en una ventana la abre en la gráfica principal. Puede tardar unos 20 segundos con historias largas.

## Ver el rendimiento año por año

La pestaña **Año por año** mide cada año por separado, del primer día hábil al último, con dividendos. El año en curso llega hasta el último dato; pulsa **Actualizar datos** para traer el más reciente. Doble clic en un año lo abre en la gráfica principal.

## Poner apodos

Doble clic en un instrumento de la lista, o el botón **Cambiar apodo**. El nombre real se queda debajo. Los apodos se guardan en `datos_locales/mis_apodos.json`.

## Agregar otros tickers

Pulsa **Agregar ticker**, busca por nombre o símbolo y elige. La historia se descarga una vez y el ticker queda en la lista para siempre (`datos_locales/mis_instrumentos.json`).

- Con `.MX` (por ejemplo `KO.MX`) se usa el precio en pesos de la bolsa mexicana.
- Sin `.MX` (por ejemplo `KO`) se usa el precio de Estados Unidos convertido a pesos con el FIX. Suele tener más historia.
- Solo se aceptan tickers que cotizan en pesos o en dólares.
- Los tickers agregados no pasan por la revisión manual que tuvieron los del experimento. Si ves un salto raro, compáralo con otra fuente.

## Otros comandos

| Comando | Qué hace |
|---|---|
| `python -m pytest` | Necesita los datos descargados. Comprueba el motor con casos hechos a mano, y que la interfaz coincida con él |
| `python correr_experimento.py` | Rehace las tablas de `resultados/` (tarda cerca de un minuto) |
| `python descargar_datos.py` | Baja otra vez los datos de Yahoo Finanzas y Banxico |

Si defines la variable `BANXICO_TOKEN`, la descarga usa la API SIE oficial. Si no, toma las mismas series de la gráfica pública del SIE. El token es gratuito: https://www.banxico.org.mx/SieAPIRest/service/v1/token

## Por dónde empezar a leer

1. `dca/motor/simulador.py`: lo que ocurre cada día. Es el corazón del experimento.
2. `dca/motor/planes.py`: en qué se distinguen las tres estrategias.
3. `pruebas/test_motor.py`: ejemplos con números que puedes seguir a mano.
4. `dca/datos/repositorio.py`: qué se corrige de los datos crudos.

## Capas

| Carpeta | Responsabilidad | Depende de |
|---|---|---|
| `dca/datos` | Descargar, guardar, limpiar y recordar tus tickers | pandas, Yahoo, Banxico |
| `dca/motor` | Simular y medir | solo pandas |
| `dca/presentacion` | Mostrar | el motor, PySide6 y Plotly |

El motor no importa nada de las otras dos capas, así que puedes cambiar la interfaz sin tocar los cálculos.
