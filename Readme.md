# PERÚ THERMO-DT · Atlas térmico del Perú

Explora la **temperatura del aire a 2 metros** sobre el relieve 3D del Perú. Puedes pasar del mapa nacional a una localidad, comparar su historia térmica con la de su región y ver cómo un Transformer estima la temperatura de la próxima hora o del próximo mes.

**25 regiones** · **293 localidades** · **395 puntos de consulta horaria** · **551 meses de historia**

![Atlas del Perú con temperaturas por ciudad, serie nacional de las últimas 24 horas y pronóstico del Transformer](docs/imagenes/peru.jpg)

*Vista nacional en modo sin conexión. El panel izquierdo resume las últimas 24 horas y el derecho muestra las 12 horas que usa el modelo para pronosticar la siguiente.*

[Inicio rápido](#inicio-rápido) · [Recorrido visual](#recorrido-visual) · [Modelo y datos](#modelo-y-datos) · [Pruebas](#pruebas)

## Inicio rápido

Necesitas **Python 3.10 o superior**, NumPy y un navegador con **WebGL 2**. El modelo se entrena en CPU.

En Windows, haz doble clic en [run.bat](run.bat) o ejecuta este comando en PowerShell desde la carpeta del proyecto.

```powershell
.\run.bat
```

El lanzador instala NumPy si falta, prepara el relieve y abre el atlas en el navegador. La primera instalación de NumPy requiere internet. Si la pestaña no se abre, copia la dirección `http://127.0.0.1:…` que aparece en la consola. Mantén la consola abierta durante la sesión y pulsa **Ctrl+C** para cerrar el servidor.

| Para… | Ejecuta en PowerShell |
|---|---|
| Usar la última descarga o la muestra incluida sin consultar Open-Meteo | `.\run.bat --offline` |
| Elegir el navegador y abrir el enlace manualmente | `.\run.bat --no-browser` |
| Comprobar las mallas, series y predicciones sin abrir el navegador | `.\run.bat --test` |

<details>
<summary>Ejecutar directamente con Python sin el lanzador de Windows</summary>

Desde la raíz del proyecto, con el entorno de Python que prefieras, ejecuta lo siguiente. Usa `python3` si así se llama el intérprete en tu sistema.

```bash
python -m pip install "numpy>=1.26,<3"
python -m visor.browser --offline
```

Quita `--offline` para permitir la actualización de las series horarias.

</details>

## Recorrido visual

Las capturas muestran una sesión con datos guardados. Al actualizar las series horarias pueden cambiar los valores y las fechas.

### 1. Compara la región de Puno con Juliaca

Abre **Historia**, selecciona **Región → Puno** y elige **Año natural**. Pulsa el botón de flechas opuestas junto al nombre de la región y busca **Juliaca**. Las dos curvas del panel izquierdo permiten comparar el mismo periodo en ambas escalas.

![Historia de Puno con la serie de Juliaca superpuesta y el año 2025 seleccionado](docs/imagenes/comparar.jpg)

En 2025, el atlas estima **9,6 °C** de media para la región y **9,9 °C** para Juliaca. La media regional pondera la superficie de las celdas. La cifra de la ciudad corresponde a su punto de consulta.

### 2. Averigua si un mes fue más cálido de lo habitual

Con Puno seleccionado, abre **Mes a mes**, activa **Anomalía** y mueve la línea de tiempo hasta octubre de 2026. Cada zona se compara con su propia media para los octubres de 1991 a 2020.

![Mapa de anomalías de Puno en octubre de 2026 con una desviación regional de más 0,69 grados](docs/imagenes/anomalia.jpg)

La región estuvo **0,69 °C por encima** de su referencia. El mapa permite distinguir dónde fue mayor la diferencia, incluso entre localidades con temperaturas habituales muy distintas.

### 3. Inspecciona el pronóstico de Juliaca

Vuelve a **Tiempo actual**, busca **Juliaca** y pulsa **Ampliar** en el panel Transformer. Mueve el puntero sobre las filas **A** y **B** para consultar el peso que cada cabeza de atención asigna a una hora. Pulsa **Ver en mapa** para alternar entre la estimación y los datos de origen.

![Transformer en Juliaca con la entrada de mediodía resaltada, dos filas de atención y pronóstico de 16,9 grados para las 18 horas](docs/imagenes/pesos.jpg)

En esta captura, el modelo parte de **19,0 °C a las 17:00** y estima una caída de **2,06 °C**. El resultado se muestra redondeado a **16,9 °C para las 18:00**. El error medio del panel inferior corresponde a predicciones anteriores. Aún falta el dato de las 18:00 para evaluar esta.

### Controles del mapa

| Acción | Control |
|---|---|
| Desplazar, girar y acercar | Arrastre izquierdo, arrastre derecho o Mayús + arrastre, y rueda |
| Restablecer la cámara o ampliar el mapa | **R** o **F**, respectivamente |
| Consultar un valor | Pasa el puntero sobre el terreno |
| Buscar una localidad de Puno | Filtra por provincia o escribe el nombre o UBIGEO |
| Guardar una imagen o descargar los datos | Cámara para PNG y botón de descarga para CSV |

## Modelo y datos

El atlas entrena dos [Transformers temporales en NumPy](visor/temporal.py). Cada uno recibe 12 valores por punto y aprende una corrección sobre una referencia sencilla. Las dos cabezas de atención pueden asignar pesos distintos a cada instante.

| Modelo | Fuente | Entrada | Referencia que corrige | Predicción |
|---|---|---|---|---|
| Horario | Open-Meteo | 12 horas | Última temperatura disponible | Hora siguiente |
| Mensual | NASA POWER · MERRA-2 | 12 meses | Mismo mes del año anterior | Mes siguiente |

El archivo mensual abarca **enero de 1981 a noviembre de 2026**. En **Historia**, aunque el gráfico muestre una media anual, el modelo toma los 12 meses hasta el cierre del periodo y pronostica el mes siguiente.

**Cómo leer la validación.** El error absoluto medio (MAE) indica en cuántos grados difieren, en promedio, las últimas 12 predicciones de un paso y los valores del proveedor. Compáralo con el MAE de la referencia, identificado como **Base**. Una ventana de 12 casos describe ese periodo y por sí sola no demuestra precisión frente a estaciones independientes.

**Cómo leer el mapa.** Los 395 puntos horarios incluyen 293 localidades y 102 puntos complementarios. El atlas interpola la temperatura y la ajusta por altitud. El detalle del relieve no equivale a precisión meteorológica por calle. En la vista urbana se aplica un único valor al área edificada. La capa **Nubes** ilustra la temperatura y su movimiento es decorativo.

Consulta las [fuentes, licencias y métodos de interpolación](docs/data_sources.md) para conocer la resolución de los datos y cómo regenerarlos.

## Código y versiones

| Componente | Dónde empezar |
|---|---|
| Atlas WebGL | [Servidor local](visor/browser.py), [interfaz y mapa 3D](visor/web/) |
| Predicción | [Entrenamiento, inferencia y validación](visor/temporal.py) |
| Preparación de datos | [Localidades y mallas](scripts/build_places.py), [archivo climático](scripts/build_climate.py) |
| Visor de escritorio anterior | [Lanzador OpenGL](escritorio.bat) y [guía de uso](docs/antecedentes.md) |
| Prototipo de simulación de temperatura superficial | [Modelo físico](src/physics/), [API](backend/), [frontend](frontend/) y [propuesta académica](docs/antecedentes.md#propuesta-académica-y-prototipo-web-original) |

El prototipo de simulación trabaja con datos sintéticos de superficie y se ejecuta por separado. El atlas WebGL utiliza series de temperatura del aire.

## Pruebas

Desde la raíz del proyecto, con NumPy instalado, ejecuta las comprobaciones del atlas y las pruebas de ambos visores.

```bash
python -m visor.browser --test
python -m unittest discover -s tests -p "test_visor*.py"
```

Para comprobar también el giro y el zoom de la cámara, usa Node.js 24.

```bash
node --test tests/camera.mjs
```

## Autoría y licencia

**[@FrannnSua21](https://github.com/FrannnSua21)** · Proyecto final de Redes Neuronales<br>
Ingeniería de Sistemas · Universidad Nacional del Altiplano

Proyecto académico de uso experimental. La licencia del código está pendiente de definición. Los datos conservan las condiciones de sus respectivos proveedores.
