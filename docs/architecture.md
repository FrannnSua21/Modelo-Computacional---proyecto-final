# Arquitectura técnica

## Flujo de datos

1. Los scripts generan o procesan campos geoespaciales.
2. El solucionador físico calcula la evolución térmica mediante diferencias finitas.
3. El Transformer residual corrige el campo numérico.
4. FastAPI expone campos, métricas y departamentos.
5. React y Cesium renderizan el relieve y las capas térmicas.

## Componentes principales

- `src/physics`: ecuación de calor y comprobación de estabilidad.
- `src/geospatial`: malla nacional y territorios.
- `src/datasets`: carga sintética y preparación futura de datos reales.
- `src/models`: arquitectura Transformer espaciotemporal residual.
- `src/training`: entrenamiento y guardado de checkpoints.
- `src/evaluation`: métricas comparables.
- `backend`: API HTTP.
- `frontend`: visor 3D interactivo.

## Procedimiento experimental

Usar una partición cronológica. Reportar MAE, RMSE y sesgo nacionales y por departamento.
Distinguir siempre entre fidelidad al simulador y precisión frente a observaciones reales.

