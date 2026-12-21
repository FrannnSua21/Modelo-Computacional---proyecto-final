# PERÚ THERMO-DT

## Gemelo digital térmico tridimensional del Perú mediante simulación computacional y Transformers espaciotemporales

**Proyecto final — Redes Neuronales**

Universidad Nacional del Altiplano — Ingeniería de Sistemas

[Informe en PDF](Informe/REDES%20NEURONALES%20Modelo%20Computacional/main.pdf) · [Fuentes LaTeX y capturas](Informe/Atlas-Termico-LaTeX.zip)

## Inicio rápido · Atlas WebGL

Abre **run.bat** en Windows. El lanzador usa Python 3.10 o posterior con NumPy, prepara los datos, entrena el Transformer en CPU y abre una pestaña en tu navegador predeterminado. Requiere WebGL 2. No hay que ejecutar FastAPI, Vite ni npm. La primera instalación de NumPy requiere internet si falta el paquete.

El proceso de run.bat escucha únicamente en 127.0.0.1 y Windows asigna un puerto libre en cada arranque. Mantén esa consola abierta mientras uses la pestaña. Si el navegador no se abre automáticamente, usa el enlace que aparece en la consola. Cierra el proceso con Ctrl+C al terminar.

- **run.bat --offline** usa la última descarga o la muestra incluida. No consulta Open-Meteo.
- **run.bat --test** prepara las tres mallas y comprueba la disponibilidad de las series sin abrir ventanas.
- **run.bat --no-browser** muestra el enlace sin abrirlo.
- **escritorio.bat** conserva el visor anterior de escritorio. El prototipo de frontend y backend también se conserva por separado.

### Leer y explorar

1. Arrastra con el botón izquierdo para desplazar y con el derecho o Mayús para girar e inclinar. También puedes elegir la herramienta de giro. La rueda acerca al puntero. Con dos dedos puedes hacer zoom y desplazar. La brújula orienta al norte. R restablece la cámara y F amplía el mapa.
2. Haz clic en una etiqueta como Puno para ver la ciudad o en el terreno para aislar una región. Pulsa el nombre sobre el gráfico para buscar una capital. Los botones Perú, Región y Ciudad conservan el periodo seleccionado. El icono de flechas opuestas compara la serie seleccionada con otra capital.
3. Activa Nubes para ver el vapor térmico. En Ajustes se controlan la animación y su densidad. Los colores fríos y cálidos corresponden a la escala numérica. La capa de temperatura muestra isotermas a intervalos de 5 °C. Los ajustes permiten ocultar líneas, límites y nombres, mostrar los 395 puntos o bajar el relieve a cero. El sombreado es topográfico. El puntero muestra el valor numérico.
4. Mes a mes recorre los 551 meses con velocidad ajustable. Reproduce las últimas 24 horas o los años de Historia. En Historia se pueden elegir ventanas de 12 meses, años naturales o un mes concreto en cada año. La anomalía usa 1991–2020 como referencia. Los archivos incluidos cubren enero de 1981 a noviembre de 2026. Las ventanas de 12 meses terminan en noviembre de cada año y la primera completa termina en 1982.
5. El Transformer muestra las doce entradas, los pesos de dos cabezas, la predicción y su validación. El control Ampliar centra el análisis. Ver en mapa proyecta el siguiente paso. En Historia la red mensual utiliza el cierre del periodo, incluso si el gráfico presenta medias anuales. Los primeros once meses no tienen suficiente contexto.
6. El icono de cámara guarda un PNG. El botón de descarga junto al nombre exporta un CSV con los 395 puntos de la hora seleccionada o con el historial del país, las regiones y las 293 localidades.

El valor de la ciudad corresponde al punto de consulta. Se representa sobre el área edificada de ESA WorldCover 2021, sin inferir diferencias entre calles. La media nacional y las regionales se ponderan por superficie. La red trabaja por punto. Los resultados y la atención de las regiones se agregan con los pesos de la interpolación espacial. El MAE global compara las últimas 12 predicciones de un paso con Open-Meteo o con NASA POWER según el modo. Consulta las [fuentes y límites](docs/data_sources.md).

La conexión horaria se actualiza automáticamente. El archivo climático mensual se distribuye con el proyecto. Para probar la cámara se puede ejecutar **node --test tests/camera.mjs** con Node 24. El visor no necesita Node.

En Puno, Región muestra 110 capitales distritales de 13 provincias. Filtra por provincia o busca el UBIGEO. El visor usa la última descarga válida o visor/web_sample.json. Para comprobar el código ejecuta python -m unittest discover -s tests -p "test_visor*.py".

## Visor OpenGL de escritorio anterior

Haz doble clic en **escritorio.bat** o ejecuta `.\escritorio.bat` desde PowerShell. Requiere Windows, Python 3.10+ con pip en el PATH y un controlador OpenGL 3.3. Se probó con Python 3.15. El lanzador instala NumPy y pyglet en results/gl si faltan. La primera instalación necesita internet. No hace falta iniciar FastAPI, Vite, Node ni PyTorch para este visor.

- `.\escritorio.bat --offline` abre la última descarga válida o la muestra incluida del 20/12/2026 a las 16 h de Perú.
- `.\escritorio.bat --test` verifica el render, la selección de un punto y la predicción sin consultar el servicio. Guarda capturas de las tres secciones, los efectos y las escalas geográficas en results.
- `python -m unittest discover -s tests -p test_visor.py` prueba la cobertura, los datos, el pronóstico y los gradientes con NumPy instalado.

### Explorar el mapa

El visor abre maximizado con Puno seleccionado. **F11** alterna la pantalla completa y **Tab** oculta el panel. El botón **?** abre la guía. No hace falta iniciar ningún servidor local.

1. En **Tiempo actual**, haz clic en la etiqueta **Puno** para abrir el entorno urbano. En **Región** se recorta el departamento, con su propia serie y su media por superficie. Pulsa **Perú** o Retroceso para volver al mapa nacional. Desde el mapa nacional, un clic en el terreno abre directamente el departamento correspondiente.
2. En **Historia** pulsa el botón de reproducción o arrastra por los años. El panel muestra la serie de la escala elegida. En Perú se muestra la media nacional. Elige una capital desde **Capitales** o cambia entre ciudad y región sin perder el periodo.
3. Usa las flechas de **Periodo de comparación** para alternar entre ventanas de doce meses, el mismo mes de todos los años y años naturales completos. La línea horizontal del gráfico es la referencia 1991–2020. **Anomalía** muestra cuánto se apartó cada lugar de su propia referencia. La tendencia es un ajuste lineal descriptivo en °C por década.
4. En **Transformer**, el mapa muestra el pronóstico para la hora siguiente. El panel compara los pronósticos de un paso con Open-Meteo para la capital elegida y muestra los pesos de atención calculados por la red. **Ver método** explica los datos, el entrenamiento y la validación.

| Acción | Control |
| --- | --- |
| Rotar e inclinar, desplazar, acercar | Botón izquierdo, botón derecho, rueda |
| Temperatura, cambio horario o anomalía, altitud | Botones del mapa o 1, 2 y 3 |
| Llamas, humo y sin efecto | Botón del efecto o V. La altura, velocidad y opacidad dependen de la temperatura |
| Restaurar la cámara | R o clic en la brújula |
| Puntos de consulta, etiquetas y curvas de nivel | P, L y C |
| Consultar la malla | Pasa el cursor sobre el mapa nacional o regional |
| Comparar lugares | En el mapa nacional selecciona un punto, pulsa B y elige el segundo. La referencia se dibuja en azul |
| Clasificar capitales | Abre Capitales y elige Más calor o Más frío |
| Reproducir, pausar y cambiar de periodo | Espacio, flechas o arrastra por la barra inferior o el gráfico |
| Actualizar los datos horarios | A o Actualizar |
| Guardar captura o exportar a CSV | S y E guardan en results. En Historia se exportan todos los periodos de la selección temporal, el país, 25 regiones y 25 capitales |

Las llamas y el humo representan calor de forma simbólica. No indican incendios, calidad del aire ni dirección del viento. Los edificios y el agua de la vista urbana proceden de una clasificación de suelo de 2021 y permanecen fijos durante la reproducción. El valor térmico corresponde al punto de la capital y se aplica a toda la zona edificada. No hay mediciones por calle.

El historial incorporado cubre enero de 1981 a noviembre de 2026. El último intervalo anual de la vista predeterminada comprende diciembre de 2025 a noviembre de 2026. **Año natural** termina en 2025. La serie horaria y el archivo mensual se mantienen separados. El programa consulta Open-Meteo al arrancar si falta la hora actual y al cambiar la hora. Con --offline o si falla la red, comprueba la fecha de la copia local. Las instrucciones para actualizar el archivo mensual están en [fuentes y límites](docs/data_sources.md).

### Interpretación

El visor estima **temperatura del aire a 2 m**. Consulta modelos meteorológicos de Open-Meteo en 181 ubicaciones. Los puntos no son estaciones físicas. El color representa una interpolación ajustada por altitud sobre relieve real. El espaciado del relieve no indica precisión meteorológica. Véanse [fuentes y límites](docs/data_sources.md).

El Transformer temporal ligero de visor/transformer.py se entrena en CPU al cargar la serie. Usa 12 horas de contexto, hora cíclica, posición, elevación y cambios térmicos. Optimiza la atención de una cabeza y una capa densa residual mediante Adam para estimar el cambio a una hora. Excluye los valores futuros del proveedor. Reserva los últimos 12 objetivos horarios para comparar el error absoluto medio (MAE) en los 181 puntos contra la persistencia, que repite el último valor disponible. Esta evaluación de un paso usa la historia conocida hasta cada hora. No demuestra precisión frente a estaciones independientes.

## Propuesta académica y prototipo web original

Se conserva el prototipo web con datos sintéticos y su flujo de simulación de temperatura superficial. Las secciones siguientes describen ese proyecto original y sus objetivos.



## 1. Descripción

PERÚ THERMO-DT es un proyecto de simulación y predicción térmica del territorio peruano. Integra un modelo físico-matemático de transferencia de calor, un modelo neuronal Transformer y una representación geográfica tridimensional interactiva del país.

El sistema permitirá visualizar la evolución de la temperatura a escala nacional y por departamento, analizar diferencias entre costa, sierra y selva, y comparar las predicciones del modelo numérico tradicional con las del modelo mejorado mediante inteligencia artificial.

El alcance inicial será la temperatura superficial terrestre, no la temperatura del aire ni una simulación atmosférica completa. El prototipo será un gemelo digital basado en datos y simulación, con sincronización periódica de observaciones como objetivo de integración.

## 2. Planteamiento del problema

La diversidad geográfica del Perú genera patrones térmicos complejos debido a la altitud, radiación solar, cobertura terrestre, humedad y condiciones meteorológicas. Los métodos numéricos requieren recursos computacionales que aumentan con la resolución espacial y temporal.

Se propone investigar si un Transformer espaciotemporal puede aproximar o corregir las soluciones de un modelo numérico de transferencia térmica, reduciendo el costo de inferencia y manteniendo un error aceptable.

## 3. Objetivos

### Objetivo general

Desarrollar un gemelo digital térmico 3D del Perú mediante un modelo computacional de transferencia de calor mejorado con Transformers espaciotemporales.

### Objetivos específicos

- Construir un modelo numérico de evolución térmica superficial.
- Integrar datos geográficos, satelitales y meteorológicos.
- Generar un dataset de simulaciones térmicas y observaciones históricas.
- Entrenar un Transformer para predecir y corregir campos de temperatura.
- Comparar precisión, estabilidad y rendimiento computacional.
- Implementar un visor 3D nacional con selección de departamentos.
- Visualizar mapas térmicos históricos, simulados y pronosticados.

## 4. Cobertura territorial

El sistema abarcará los 24 departamentos y la Provincia Constitucional del Callao:

Amazonas, Áncash, Apurímac, Arequipa, Ayacucho, Cajamarca, Callao, Cusco, Huancavelica, Huánuco, Ica, Junín, La Libertad, Lambayeque, Lima, Loreto, Madre de Dios, Moquegua, Pasco, Piura, Puno, San Martín, Tacna, Tumbes y Ucayali.

La visualización permitirá seleccionar cada territorio, consultar estadísticas y comparar resultados. El modelo nacional utilizará una malla continua: los límites administrativos serán filtros de análisis, no fronteras físicas aislantes.

## 5. Modelo físico-matemático

Se utilizará una ecuación de difusión térmica superficial con fuentes y pérdidas de energía:

```math
C_s \frac{\partial T}{\partial t} = \nabla \cdot (K_s \nabla T) + Q_{net}
```

Donde:

- T: temperatura superficial (K).
- C_s: capacidad térmica efectiva por unidad de superficie (J/m²/K).
- K_s: conductancia térmica superficial efectiva (W/K).
- Q_net: flujo energético neto (W/m²), que representa radiación, intercambio con la atmósfera y otros procesos parametrizados.
- t: tiempo.

El modelo será una aproximación física efectiva, no una descripción completa del clima peruano. La elevación, cobertura terrestre y variables meteorológicas podrán condicionar sus parámetros y fuentes.

### 5.1. Modelo computacional tradicional

Se implementará el método de diferencias finitas sobre una malla geográfica proyectada en unidades métricas. Para una malla uniforme y coeficientes constantes, la actualización explícita simplificada será:

```math
T_{i,j}^{n+1}=T_{i,j}^{n}+\alpha\Delta t\left(\frac{T_{i+1,j}^{n}-2T_{i,j}^{n}+T_{i-1,j}^{n}}{\Delta x^2}+\frac{T_{i,j+1}^{n}-2T_{i,j}^{n}+T_{i,j-1}^{n}}{\Delta y^2}\right)+\frac{\Delta t}{C_s}Q_{i,j}^{n}
```

Con α = K_s/C_s. Se verificará la condición de estabilidad del esquema explícito y se implementarán condiciones iniciales y de frontera coherentes. Para coeficientes variables se discretizarán los flujos de forma conservativa.

La simulación inicial será 2D sobre la superficie terrestre, representada sobre relieve 3D. Una extensión volumétrica del subsuelo será opcional y no se confundirá con la visualización tridimensional.

## 6. Modelo computacional mejorado con Transformer

Se propone un Transformer espaciotemporal con atención por ventanas espaciales y atención temporal, para evitar el costo de atención global sobre todo el territorio.

### Entradas

- Secuencia histórica de temperaturas superficiales.
- Predicción del modelo numérico.
- Elevación y cobertura terrestre.
- Radiación solar, humedad, viento y temperatura del aire como variables auxiliares.
- Máscaras de datos faltantes y codificación espacial y temporal.

### Arquitectura

```mermaid
flowchart TD
    A[Datos históricos y geográficos] --> B[Modelo numérico]
    A --> C[Codificación por parches]
    B --> C
    C --> D[Transformer espacial]
    D --> E[Transformer temporal]
    E --> F[Decodificador térmico]
    F --> G[Corrección neuronal]
    B --> H[Predicción híbrida]
    G --> H
    H --> I[Gemelo digital 3D]
```

La estrategia principal será el aprendizaje residual:

```math
\widehat{T}_{hibrido}=T_{numerico}+f_{\theta}(X,T_{numerico})
```

También se evaluará un Transformer sustituto que prediga directamente el campo futuro, para determinar si puede acelerar la simulación. La corrección residual por sí sola no garantiza una reducción del tiempo total.

La función de pérdida combinará error de predicción y, opcionalmente, una penalización de inconsistencia física. Sus pesos se ajustarán mediante validación.

## 7. Fuentes de datos propuestas

| Fuente | Datos | Portal |
|---|---|---|
| MODIS Terra/Aqua | Temperatura superficial terrestre | https://earthdata.nasa.gov/ |
| ERA5-Land | Variables meteorológicas y temperatura de superficie modelada | https://cds.climate.copernicus.eu/ |
| SRTM | Modelo digital de elevación | https://earthexplorer.usgs.gov/ |
| ESA WorldCover | Cobertura terrestre | https://esa-worldcover.org/ |
| SENAMHI | Observaciones meteorológicas disponibles | https://www.senamhi.gob.pe/ |
| INEI | Límites administrativos | https://www.inei.gob.pe/ |

Se verificará disponibilidad, licencia, resolución y cobertura antes de descargar los datos. Las observaciones de temperatura del aire no se tratarán como equivalentes directos a la temperatura superficial satelital.

### Preprocesamiento

- Reproyección y alineación espacial.
- Conversión de unidades y sincronización temporal.
- Aplicación de máscaras de calidad, nubes y datos faltantes.
- Generación de parches espaciales y ventanas temporales.
- Normalización calculada únicamente con el conjunto de entrenamiento.
- División cronológica en entrenamiento, validación y prueba, con evaluación adicional por territorios no vistos.

## 8. Gemelo digital 3D

El visor representará el relieve del Perú mediante un modelo digital de elevación y capas térmicas georreferenciadas.

Funcionalidades previstas:

- Navegación 3D: rotación, zoom y desplazamiento.
- Selección de departamentos mediante mapa o menú.
- Escala térmica en grados Celsius.
- Línea temporal y reproducción de la evolución térmica.
- Comparación entre observaciones, simulación numérica y predicción Transformer.
- Mapas de error y estadísticas regionales.
- Visualización de altitud y cobertura terrestre.
- Escenarios hipotéticos de variación de condiciones térmicas.
- Actualización periódica de datos cuando las fuentes lo permitan.

Los pronósticos serán experimentales y no sustituirán los avisos oficiales meteorológicos.

## 9. Stack tecnológico

| Componente | Tecnología |
|---|---|
| Lenguaje | Python 3.12 |
| Computación numérica | NumPy, SciPy |
| Redes neuronales | PyTorch |
| Procesamiento geoespacial | Rasterio, GeoPandas, PyProj |
| Datos multidimensionales | Xarray, NetCDF, Zarr |
| Backend | FastAPI, Uvicorn |
| Frontend | React, TypeScript, Vite |
| Visualización geográfica 3D | CesiumJS |
| Gráficos | Plotly |
| Control de versiones | Git y GitHub |

CesiumJS se propone por su soporte geoespacial y visualización de terreno a escala nacional. El terreno podrá generarse a partir de datos de elevación propios o de un proveedor autorizado.

## 10. Estructura del repositorio

```text
peru-thermo-dt/
├── README.md
├── requirements.txt
├── configs/
├── data/
│   ├── raw/
│   ├── processed/
│   ├── simulations/
│   └── boundaries/
├── src/
│   ├── physics/
│   ├── geospatial/
│   ├── datasets/
│   ├── models/
│   ├── training/
│   └── evaluation/
├── scripts/
├── backend/
├── frontend/
├── checkpoints/
├── results/
├── tests/
└── docs/
```

## 11. Instalación prevista

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

El script inicia el backend y Vite en ventanas separadas. El visor se abre en
`http://127.0.0.1:5173`; `http://127.0.0.1:8000` es la API y su documentación está en
`http://127.0.0.1:8000/docs`.

### Inicio manual

Si prefieres iniciar cada servicio por separado, abre dos terminales desde la raíz.
No ejecutes estos comandos uno tras otro en la misma terminal: Uvicorn queda activo
hasta que lo detengas con `Ctrl+C`.

Terminal 1 — backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Terminal 2 — frontend:

```powershell
Set-Location frontend
npm install
npm run dev
```

Abre la URL que muestre Vite (normalmente `http://127.0.0.1:5173`). Se recomienda
Node.js LTS y una GPU compatible con PyTorch para entrenamiento, aunque el prototipo
reducido podrá ejecutarse en CPU.

## 12. Evaluación experimental

Se compararán cuatro referencias: persistencia de la última observación, modelo numérico, modelo híbrido y Transformer sustituto.

| Métrica | Propósito |
|---|---|
| MAE | Error absoluto medio de temperatura |
| RMSE | Penalización de errores grandes |
| Sesgo medio | Sobreestimación o subestimación |
| Residuo físico | Consistencia con el modelo matemático |
| Tiempo de inferencia | Rendimiento computacional |
| Speedup | Tiempo numérico / tiempo del modelo evaluado |
| Memoria | Costo de ejecución |

Las pruebas utilizarán los mismos horizontes, mallas y condiciones de entrada. Se informarán resultados nacionales y por departamento, incluyendo cobertura de observaciones válidas. Se distinguirá la fidelidad al simulador de la precisión frente a observaciones reales. No se asumirán mejoras antes de realizar los experimentos.

## 13. Plan de desarrollo

- [ ] Obtener límites administrativos y modelo digital de elevación.
- [ ] Implementar y verificar el solucionador numérico con casos sintéticos.
- [ ] Construir una malla nacional inicial de aproximadamente 10 km.
- [ ] Integrar observaciones históricas y variables meteorológicas.
- [ ] Generar el dataset y entrenar el Transformer.
- [ ] Evaluar horizontes iniciales de 24 horas y ampliar según resultados.
- [ ] Implementar API y visor geográfico 3D.
- [ ] Incorporar filtros y estadísticas para todos los departamentos.
- [ ] Realizar comparación experimental y documentar resultados.
- [ ] Explorar mayor resolución regional y sincronización periódica.

## 14. Aporte científico esperado

Determinar si un Transformer espaciotemporal mejora la capacidad predictiva o el rendimiento computacional de un modelo físico de evolución térmica superficial aplicado al Perú, integrando sus resultados en un gemelo digital geográfico tridimensional.

La contribución será evaluada experimentalmente; el proyecto no presupone que la red neuronal supere al modelo tradicional.

## 15. Limitaciones y alcance

- La difusión térmica simplificada no reproduce todos los procesos atmosféricos, oceánicos o del suelo.
- La resolución inicial de 10 km es provisional y depende de los datos y recursos disponibles.
- La representación 3D del relieve no implica una simulación térmica volumétrica 3D.
- El prototipo evolucionará de simulador geográfico a gemelo digital sincronizado conforme se integren observaciones periódicas.
- El sistema tendrá finalidad académica y experimental.

## 16. Autoría y licencia

Proyecto académico del curso de Redes Neuronales — Ingeniería de Sistemas, Universidad Nacional del Altiplano.

Licencia del código: pendiente de definir. Los datasets conservarán las condiciones de uso de sus respectivos proveedores.
