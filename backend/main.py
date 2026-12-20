from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Literal

import numpy
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.evaluation.metrics import temperature_metrics
from src.geospatial.grid import PERU_DEPARTMENTS


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "simulations" / "demo_fields.npz"

app = FastAPI(
    title="PERU THERMO-DT",
    version="0.1.0",
    description="Gemelo digital térmico experimental del Perú",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    frontend_url = escape("http://localhost:5173")
    return f"""
    <!doctype html>
    <html lang="es">
      <meta charset="utf-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>PERÚ THERMO-DT · API</title>
      <body style="font:16px Segoe UI, sans-serif;max-width:680px;margin:12vh auto;padding:24px;color:#e9eef5;background:#09111f">
        <h1>PERÚ THERMO-DT</h1>
        <p>La API está activa. Para abrir el visor, inicia el proyecto con
        <code>.\scripts\start.ps1</code> y visita
        <a style="color:#7db9ef" href="{frontend_url}">{frontend_url}</a>.</p>
        <p>Documentación de la API: <a style="color:#7db9ef" href="/docs">/docs</a></p>
      </body>
    </html>
    """


class HealthResponse(BaseModel):
    status: str
    service: str
    data_available: bool


class FieldResponse(BaseModel):
    step: int
    source: Literal["observed", "numerical", "hybrid"]
    bounds: dict[str, float]
    shape: list[int]
    temperatures: list[list[float]]
    elevation: list[list[float]]


class MetricsResponse(BaseModel):
    observed_vs_numerical: dict[str, float]
    observed_vs_hybrid: dict[str, float]


def load_fields() -> dict[str, numpy.ndarray]:
    if not DATA_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="No hay datos de demostración. Ejecuta scripts/generate_synthetic.py.",
        )
    with numpy.load(DATA_PATH) as archive:
        return {name: archive[name].copy() for name in archive.files}


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="peru-thermo-dt",
        data_available=DATA_PATH.exists(),
    )


@app.get("/api/departments")
def departments() -> list[str]:
    return PERU_DEPARTMENTS


@app.get("/api/field", response_model=FieldResponse)
def field(
    step: int = Query(default=0, ge=0),
    source: Literal["observed", "numerical", "hybrid"] = "hybrid",
) -> FieldResponse:
    fields = load_fields()
    if step >= fields[source].shape[0]:
        raise HTTPException(status_code=404, detail="Paso temporal fuera de rango")
    return FieldResponse(
        step=step,
        source=source,
        bounds={"west": -81.35, "east": -68.65, "south": -18.35, "north": -0.03},
        shape=list(fields[source][step].shape),
        temperatures=fields[source][step].astype(float).tolist(),
        elevation=fields["elevation"].astype(float).tolist(),
    )


@app.get("/api/metrics", response_model=MetricsResponse)
def metrics() -> MetricsResponse:
    fields = load_fields()
    observed = fields["observed"]
    numerical = fields["numerical"]
    hybrid = fields["hybrid"]
    return MetricsResponse(
        observed_vs_numerical=temperature_metrics(numerical, observed),
        observed_vs_hybrid=temperature_metrics(hybrid, observed),
    )
