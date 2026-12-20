from __future__ import annotations

import numpy as np


class ThermalSolver:
    """Explicit finite-difference solver for the surface heat equation."""

    def __init__(
        self,
        shape: tuple[int, int],
        dx_m: float = 10_000,
        dy_m: float = 10_000,
        dt_s: float = 3_600,
        capacity: float = 1_200_000,
        conductivity: float = 0.8,
    ) -> None:
        self.shape = shape
        self.dx_m = dx_m
        self.dy_m = dy_m
        self.dt_s = dt_s
        self.capacity = capacity
        self.alpha = conductivity / capacity
        self._verify_stability()

    def _verify_stability(self) -> None:
        denominator = 2 * self.alpha * self.dt_s * (
            1 / self.dx_m**2 + 1 / self.dy_m**2
        )
        if denominator >= 1:
            raise ValueError(
                "Finite-difference scheme is unstable: use a smaller dt_s "
                "or a larger spatial spacing."
            )

    def step(
        self,
        temperature: np.ndarray,
        q_net: np.ndarray | float,
        land_mask: np.ndarray | None = None,
    ) -> np.ndarray:
        temperature = np.asarray(temperature, dtype=np.float64)
        if temperature.shape != self.shape:
            raise ValueError(f"Expected shape {self.shape}, got {temperature.shape}")

        laplacian = (
            (np.roll(temperature, 1, axis=0) - 2 * temperature + np.roll(temperature, -1, axis=0))
            / self.dy_m**2
            + (np.roll(temperature, 1, axis=1) - 2 * temperature + np.roll(temperature, -1, axis=1))
            / self.dx_m**2
        )
        if np.isscalar(q_net):
            source = np.full(self.shape, float(q_net), dtype=np.float64)
        else:
            source = np.asarray(q_net, dtype=np.float64)
            if source.shape != self.shape:
                raise ValueError(f"Expected source shape {self.shape}, got {source.shape}")

        next_temperature = (
            temperature
            + self.alpha * self.dt_s * laplacian
            + self.dt_s * source / self.capacity
        )

        if land_mask is not None:
            mask = np.asarray(land_mask, dtype=bool)
            next_temperature = np.where(mask, next_temperature, temperature)
        return next_temperature

