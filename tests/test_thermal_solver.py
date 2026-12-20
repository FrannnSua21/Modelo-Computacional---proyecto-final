import numpy as np

from src.physics.thermal_solver import ThermalSolver


def test_step_preserves_shape_and_honors_land_mask() -> None:
    solver = ThermalSolver((8, 8))
    temperature = np.full((8, 8), 291.0)
    mask = np.zeros((8, 8), dtype=bool)
    mask[2:6, 2:6] = True

    next_temperature = solver.step(temperature, q_net=60.0, land_mask=mask)

    assert next_temperature.shape == temperature.shape
    assert np.array_equal(next_temperature[~mask], temperature[~mask])
    assert np.any(next_temperature[mask] != temperature[mask])


def test_stability_rejects_unstable_configuration() -> None:
    try:
        ThermalSolver((8, 8), dx_m=1.0, dy_m=1.0, dt_s=10_000_000)
    except ValueError:
        return
    raise AssertionError("Expected unstable solver configuration to raise ValueError")

