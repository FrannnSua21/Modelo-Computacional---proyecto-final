import numpy as np

from fastapi.testclient import TestClient

from backend import main as api


def test_health_endpoint(tmp_path, monkeypatch) -> None:
    dummy = tmp_path / "demo_fields.npz"
    np.savez(dummy, observed=np.zeros((1, 2, 2)))
    monkeypatch.setattr(api, "DATA_PATH", dummy)

    response = TestClient(api.app).get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_root_explains_where_to_open_the_viewer() -> None:
    response = TestClient(api.app).get("/")

    assert response.status_code == 200
    assert "localhost:5173" in response.text
