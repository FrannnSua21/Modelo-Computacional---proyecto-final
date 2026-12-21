# Fuentes y licencias

Las fuentes siguientes pertenecen a la propuesta de simulación de superficie. Las fuentes utilizadas por el atlas de aire a 2 m se detallan por separado más abajo.

- MODIS Terra/Aqua: temperatura superficial terrestre.
- ERA5-Land: variables meteorológicas y temperatura modelada.
- SRTM: elevación.
- ESA WorldCover: cobertura terrestre.
- SENAMHI: observaciones disponibles.
- INEI: límites administrativos.

La temperatura de superficie satelital no debe tratarse como temperatura del aire.

## Datos del visor OpenGL

- [Open-Meteo](https://open-meteo.com/) proporciona las series horarias de temperatura del aire a 2 m. Se consultan las coordenadas de 25 capitales y una cuadrícula de 0,8° dentro del territorio, excluyendo puntos próximos a las capitales. Cada actualización hace cinco solicitudes por lotes. Se lee el servicio público sin clave. Consúltanse sus [condiciones de uso](https://open-meteo.com/en/terms) para otros usos y límites. El archivo visor/sample.json se regenera con python visor/weather.py.
- Los [límites departamentales simplificados](https://github.com/juaneladio/peru-geojson) proceden de peru_departamental_simple.geojson. El visor rasteriza 24 departamentos y Callao con 45 nodos por grado. El contorno simplificado puede omitir islas pequeñas y detalles costeros.
- [Terrain Tiles en AWS](https://registry.opendata.aws/terrain-tiles/) aporta la elevación en formato Terrarium a zoom 6. Para reconstruir visor/peru.npz con NumPy y Pillow, guarda el GeoJSON en results/peru.json y las teselas de https://s3.amazonaws.com/elevation-tiles-prod/terrarium/6/{x}/{y}.png en results/{x}-{y}.png para x de 17 a 19 e y de 32 a 35. Ejecuta python scripts/build_terrain.py desde la raíz.
- La estimación usa seis vecinos, ponderación inversa al cuadrado de la distancia y un gradiente fijo supuesto de 6,5 °C/km. Puede fallar en valles, inversiones térmicas, cumbres o cerca del litoral. El sombreado y la exageración vertical aproximada de 18 veces ayudan a ver el relieve. La escala de color satura en 0 y 36 °C. La lectura numérica conserva los extremos.

### Contexto geográfico y capas

El archivo visor/context.npz guarda una textura de elevación y sombreado calculada a partir de Terrain Tiles. Para regenerarla, ejecuta python scripts/build_context.py desde la raíz con Pillow y NumPy. Se usan las teselas Terrarium de nivel 6, columnas 15 a 21 y filas 30 a 36. Se reutilizan los archivos disponibles en results. El fondo representa la topografía vecina y el fondo marino, sin asignarles temperaturas. La cuadrícula está separada cada 2 grados. Las curvas opcionales marcan intervalos de 1.000 metros.

La capa de cambio muestra la temperatura de la hora elegida menos la de la hora inmediatamente anterior. En +1 h compara la predicción con la última temperatura disponible. La escala de colores se satura en ±6 °C de cambio. La altitud del marcador de consulta procede de Open-Meteo y puede diferir de la malla del terreno. La media regional se pondera por el coseno de la latitud para aproximar el área de cada celda. La distancia de comparación se calcula sobre una esfera de 6.371 km de radio y se expresa en kilómetros.

### Clima histórico

El archivo visor/climate.npz contiene 551 meses de la variable T2M de [NASA POWER, API regional mensual](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/). Se descargaron cuatro recortes de la fuente MERRA-2, con 936 nodos en 39 latitudes y 24 longitudes, de enero de 1981 a noviembre de 2026. Son medias de temperatura del aire a 2 metros en °C. La separación original es 0,5° de latitud por 0,625° de longitud. El recorte incluye países vecinos y océano para interpolar cerca de los bordes.

- El procesamiento verifica la fuente, las unidades y la continuidad de la serie. Elimina los meses finales sin cobertura completa. Ignora la clave mensual 13 del proveedor y calcula las medias anuales ponderando por la duración de cada mes, incluido el 29 de febrero.
- Cada vértice o punto de ciudad se estima por interpolación bilineal de los cuatro nodos próximos con corrección fija de altura de 6,5 °C/km. Se usan las elevaciones de POWER para los nodos, el relieve de AWS para la malla y las elevaciones de Open-Meteo para las capitales. Puede haber sesgos importantes en áreas de montaña, a orillas de lagos y en la costa.
- Las medias regional y nacional usan todos los nodos terrestres del contorno simplificado, ponderados por superficie aproximada. La anomalía resta la media del mismo periodo entre 1991 y 2020. Para ventanas de doce meses se usa el año final. La tendencia ajusta una recta sobre la serie completa de la selección temporal, sin inferir causalidad.
- El paquete histórico es una instantánea. Para ampliar la serie se ejecuta python scripts/build_climate.py desde la raíz con NumPy e internet y se reinicia el visor. Las solicitudes se almacenan en results por mes de descarga. Una actualización horaria de Open-Meteo no altera la serie climática.

Se agradecen los datos del proyecto POWER de NASA Langley Research Center y el reanálisis MERRA-2 de NASA Global Modeling and Assimilation Office.

### Ciudades y representación del calor

La vista urbana utiliza [ESA WorldCover 2021 v200, Zanaga et al. (2022)](https://doi.org/10.5281/zenodo.7254221), [distribuido bajo CC BY 4.0](https://esa-worldcover.org/en/data-access). © ESA WorldCover project 2021, datos producidos con observaciones de Copernicus Sentinel. El proyecto recorta, remuestrea y recolorea la clasificación. La clase 50 identifica la zona edificada y la 80 identifica el agua permanente. La vista es un recorte cuadrado alrededor de la coordenada de consulta, sin pretensión de reproducir límites legales de la ciudad. El área de Puno tiene 14 km de lado. Las demás ventanas varían de 9 a 38 km.

El relieve urbano procede de Terrain Tiles a nivel 11. Para regenerar visor/cities.npz se ejecuta python scripts/build_cities.py con NumPy, Rasterio y Pillow. Los recortes se guardan en resultados intermedios de 336 × 336 muestras. El sombreado y el relieve son ilustrativos. No hay información sobre alturas individuales de los edificios. El efecto OpenGL se ancla en nodos del terreno o en píxeles edificados del recorte urbano. El efecto está desactivado en altitud y en las capas de diferencias.

### Demostración

El módulo opcional python -m scripts.record_atlas captura directamente el framebuffer de OpenGL y genera results/atlas.mp4 con imageio-ffmpeg. Para esta herramienta de desarrollo se necesita imageio-ffmpeg además de las bibliotecas del visor. El arranque normal no requiere FFmpeg.

## Ampliación del atlas WebGL

La versión web usa el [catálogo de capitales legales por UBIGEO de 2025](https://github.com/MichaelSuarez0/ubigeos_peru/blob/main/databases/municipalidades_centros_poblados_2025.csv). Conserva los centros originales de las 25 capitales regionales. Incorpora las demás capitales provinciales y las distritales de Puno. Los 293 puntos urbanos junto con 102 puntos complementarios separados de las localidades por más de 0,32 grados dan 395 consultas horarias a Open-Meteo. El archivo visor/web_sample.json se distribuye por separado. El archivo visor/web_latest.json es la caché. El módulo de escritorio conserva el conjunto anterior.

Para regenerar el material WebGL se ejecuta python -m scripts.build_places --terrain --sample desde la raíz con internet, NumPy, Pillow y Rasterio. Las 268 mallas adicionales de visor/localities.npz usan Terrain Tiles y ESA WorldCover 2021 bajo las condiciones descritas arriba. Cada recorte adicional tiene 192 muestras por lado y abarca 5, 9 o 15 km. El vapor térmico ilustra temperatura y no mide viento ni nubes atmosféricas.

Los modelos horarios y mensuales de visor/temporal.py se entrenan por separado en CPU. La evaluación local y la global usan los doce últimos objetivos de un paso. El entrenamiento horario reserva 24 objetivos y el mensual termina en diciembre de 2000. Los pesos de atención se agregan con las mismas ponderaciones espaciales que las temperaturas. Las predicciones no sustituyen el archivo mensual.
