# PERÚ THERMO-DT

## Gemelo digital térmico tridimensional del Perú mediante simulación computacional y Transformers espaciotemporales

**Proyecto final — Redes Neuronales**

Universidad Nacional del Altiplano — Ingeniería de Sistemas

Estado: propuesta de desarrollo.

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

Backend, una vez implementado:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Frontend, una vez inicializado:

```powershell
cd frontend
npm install
npm run dev
```

Los comandos son objetivos de configuración; los módulos y archivos todavía deben implementarse. Se recomienda Node.js LTS y una GPU compatible con PyTorch para entrenamiento, aunque el prototipo reducido podrá ejecutarse en CPU.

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