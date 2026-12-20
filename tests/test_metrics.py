import numpy as np

from src.evaluation.metrics import temperature_metrics


def test_metrics_are_reported_in_celsius_units() -> None:
    target = np.zeros((4, 4))
    prediction = np.ones((4, 4))

    result = temperature_metrics(prediction, target)

    assert result["mae_c"] == 1.0
    assert result["rmse_c"] == 1.0
    assert result["bias_c"] == 1.0

