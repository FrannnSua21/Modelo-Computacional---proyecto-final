from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np

from src.datasets.synthetic import generate_synthetic_fields
from src.geospatial.grid import PeruGrid
from src.physics.thermal_solver import ThermalSolver


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=24)
    parser.add_argument("--output", default="data/simulations")
    args = parser.parse_args()

    grid = PeruGrid()
    fields = generate_synthetic_fields(grid, args.steps)
    solver = ThermalSolver(grid.grid_shape if hasattr(grid, "grid_shape") else (grid.height, grid.width))
    temperature = fields["temperature"][0]
    numerical = np.empty((args.steps, grid.height, grid.width), dtype=np.float32)

    for step in range(args.steps):
        numerical[step] = temperature
        temperature = solver.step(temperature, q_net=45.0, land_mask=fields["land_mask"])

    transform = (fields["temperature"] - 273.15).astype(np.float32)
    numerical_c = (numerical - 273.15).astype(np.float32)
    residual = numerical_c + np.random.default_rng(42).normal(0, 0.35, numerical_c.shape)

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        output / "demo_fields.npz",
        observed=transform,
        numerical=numerical_c,
        hybrid=residual,
        elevation=fields["elevation"],
        longitude=fields["longitude"],
        latitude=fields["latitude"],
    )

    with (output / "metadata.json").open("w", encoding="utf-8") as handle:
        json.dump(
            {
                "grid": {"width": grid.width, "height": grid.height},
                "steps": args.steps,
                "bounds": {
                    "west": grid.west,
                    "east": grid.east,
                    "south": grid.south,
                    "north": grid.north,
                },
            },
            handle,
            indent=2,
        )
    print(f"Generated {args.steps} fields in {output}")


if __name__ == "__main__":
    main()
