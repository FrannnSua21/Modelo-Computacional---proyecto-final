from __future__ import annotations

import argparse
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
    args = parser.parse_args()

    grid = PeruGrid()
    fields = generate_synthetic_fields(grid, args.steps)
    solver = ThermalSolver((grid.height, grid.width))
    temperature = fields["temperature"][0]
    for step in range(args.steps):
        if step % 6 == 0:
            print(
                f"step={step:02d} "
                f"mean_c={float(np.mean(temperature - 273.15)):.2f}"
            )
        temperature = solver.step(
            temperature,
            q_net=45.0,
            land_mask=fields["land_mask"],
        )


if __name__ == "__main__":
    main()
