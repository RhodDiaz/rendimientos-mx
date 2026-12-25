# Rendimientos MX

Aplicación de escritorio para ver cuánto ha rendido una inversión **en pesos mexicanos**. Es una versión local y sencilla de lo que ofrecen las plataformas de trading: sin cuenta, sin órdenes de compra y con los datos guardados en tu computadora.

Nació como un experimento para responder una pregunta: en una década perdida, ¿conviene más aportar poco a poco (DCA), invertir todo el primer día o guardar el efectivo?

![Comparación de DCA, inversión única y efectivo con el S&P 500 entre 2000 y 2009](capturas/valor.png)

*S&P 500 de 2000 a 2009, en pesos y con $10,000 al mes: el DCA terminó con un poco más que la inversión única.*

## Pensado para México

- Trabaja con lo que se puede comprar desde México: acciones y ETF del Sistema Internacional de Cotizaciones (SIC), acciones mexicanas y fondos de inversión locales.
- Todo se muestra en pesos. Si hace falta convertir dólares, usa el tipo de cambio FIX de Banxico.
- La inflación se descuenta con el INPC.
- Los instrumentos que no están en el SIC quedan fuera del propósito del proyecto. El buscador no revisa si un ticker está listado ahí, así que eso te toca comprobarlo.

## Qué puedes hacer

- **Comparar estrategias:** cuánto valdría tu dinero con DCA, inversión única o efectivo, con el monto, las fechas y la frecuencia que elijas.
- **Ver el rendimiento de cada año**, incluido el año en curso, con dividendos e inflación.
- **Comparar el precio del título con tu costo promedio.**
- **Probar ventanas móviles:** repetir el experimento empezando en cada mes de la historia, para saber si un resultado fue la regla o suerte de la fecha.
- **Descontar la inflación** con un botón.
- **Agregar tus tickers** y ponerles apodo.

## Capturas

**Año por año.** Cuánto rindió cada año, con dividendos. Las barras rayadas son años incompletos.

![Rendimiento anual del S&P 500 en pesos](capturas/anio_por_anio.png)

**Ventanas móviles.** El mismo experimento a 3 años, empezando en cada mes. Las franjas grises son periodos en que la inversión única no le ganó a la inflación.

![Ventanas móviles de 3 años con Nike](capturas/ventanas_moviles.png)

**Precio y costo promedio.** Cuando el precio está abajo de tu costo, tus títulos valen menos de lo que pagaste.

![Precio de Nike comparado con el costo promedio del DCA](capturas/precio_y_costo.png)

Las cifras son de diciembre de 2026 y sirven de ejemplo; cambian al actualizar los datos.

## Ventajas y limitaciones

| Ventajas | Limitaciones |
|---|---|
| Funciona en tu computadora, sin cuenta ni registro | No compra ni vende; no se conecta con ninguna casa de bolsa |
| Tus tickers y apodos no salen de tu equipo | Los precios son diarios, no en tiempo real, y se actualizan cuando tú lo pides |
| Todo en pesos, con dividendos e inflación de México | No descuenta comisiones ni impuestos, así que el rendimiento real sería menor |
| Después de la primera descarga abre sin internet | Depende de Yahoo Finanzas, que a veces tiene huecos o errores en tickers mexicanos |
| Compra solo títulos enteros, como lo harías en el SIC | Con montos chicos puede que no alcance para ningún título |
| El motor de cálculo está separado y probado con casos hechos a mano | Los tickers que agregues no pasan por la revisión manual que tuvieron los incluidos |

Es un proyecto para aprender, no una recomendación de inversión. Que algo haya rendido antes no asegura que lo vuelva a hacer.

## Instalación

Necesitas [Python](https://www.python.org/downloads/) 3.10 o posterior, [Git](https://git-scm.com/downloads) e internet para la primera vez. Se ha usado en macOS y Linux; en Windows no se ha probado.

**macOS y Linux**

```bash
git clone https://github.com/RhodDiaz/rendimientos-mx.git
cd rendimientos-mx
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/RhodDiaz/rendimientos-mx.git
cd rendimientos-mx
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

El repositorio no trae datos. La primera vez se descargan de Yahoo Finanzas y Banxico, tarda cerca de un minuto y quedan en `datos_locales/`. Para traer los más recientes, pulsa **Actualizar datos**.

Las siguientes veces solo hay que entrar a la carpeta, activar el entorno (`source .venv/bin/activate`) y ejecutar `python main.py`.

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

## Licencia

[MIT](LICENSE). Los datos pertenecen a sus fuentes y no forman parte del repositorio.
