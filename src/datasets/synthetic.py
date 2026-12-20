from __future__ import annotations

import numpy as np

from src.geospatial.grid import PeruGrid


def generate_synthetic_fields(
    grid: PeruGrid,
    steps: int = 24,
    seed: int = 42,
) -> dict[str, np.ndarray]:
    """Generate reproducible demo fields without requiring external downloads."""
    rng = np.random.default_rng(seed)
    lon, lat = grid.coordinates()
    elevation = (
        700 * np.cos((lon + 75) * np.pi / 10)
        + 2400 * np.exp(-((lon + 77.5) ** 2 + (lat + 11) ** 2) / 35)
        + 500 * rng.random(grid.height * grid.width).reshape(grid.height, grid.width)
    )
    elevation = np.clip(elevation, 0, 5000)
    land_mask = (
        ((lat > -18.5) & (lat < -0.05))
        & (lon > -81.4)
        & (lon < -68.5)
    )
    base = 298 - 0.0048 * elevation - 0.35 * lat
    fields = np.empty((steps, grid.height, grid.width), dtype=np.float32)
    for i in range(steps):
        diurnal = 4.5 * np.sin(2 * np.pi * i / 24 - np.pi / 2)
        trend = 0.015 * i
        noise = rng.normal(0, 0.12, base.shape)
        fields[i] = base + diurnal + trend + noise
    return {
        "temperature": fields.astype(np.float32),
        "elevation": elevation.astype(np.float32),
        "land_mask": land_mask,
        "longitude": lon,
        "latitude": lat,
    }

