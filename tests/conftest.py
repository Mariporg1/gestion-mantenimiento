import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    """Cliente de la API con una base de datos vacía para cada test."""
    monkeypatch.setenv("RUTA_BD", str(tmp_path / "pruebas.db"))
    with TestClient(app) as cliente_pruebas:
        yield cliente_pruebas
