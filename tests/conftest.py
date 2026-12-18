import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    """Cliente de la API con una base de datos vacía para cada test."""
    monkeypatch.setenv("RUTA_BD", str(tmp_path / "pruebas.db"))
    with TestClient(app) as cliente_pruebas:
        yield cliente_pruebas


@pytest.fixture
def maquina(cliente):
    datos = {
        "codigo": "PRE-001",
        "nombre": "Prensa",
        "tipo": "Prensa",
        "fecha_puesta_en_marcha": "2020-01-01",
    }
    return cliente.post("/api/maquinas", json=datos).json()["id"]


def crear_persona(cliente, nombre, rol):
    datos = {"nombre": nombre, "apellidos": "Pérez", "rol": rol}
    return cliente.post("/api/personas", json=datos).json()["id"]


@pytest.fixture
def operario(cliente):
    return crear_persona(cliente, "Olga", "Operario")


@pytest.fixture
def tecnico(cliente):
    return crear_persona(cliente, "Teo", "Técnico")


@pytest.fixture
def responsable(cliente):
    return crear_persona(cliente, "Rosa", "Responsable")


@pytest.fixture
def abrir(cliente, maquina, operario):
    """Función que abre una avería; se le pasan solo los datos que cambian."""

    def abrir_averia(**cambios):
        datos = {
            "maquina_id": maquina,
            "reportada_por_id": operario,
            "fecha_deteccion": "2026-01-10T08:00:00",
            "titulo": "No sube",
            "sintoma": "El cilindro no sube y hace ruido",
            "tipo_fallo": "Hidráulico",
            "prioridad": "Alta",
            "maquina_parada": True,
        }
        return cliente.post("/api/averias", json={**datos, **cambios})

    return abrir_averia


@pytest.fixture
def accion(cliente):
    """Función que ejecuta una acción del ciclo de vida: accion(1, "asignar", tecnico_id=2)."""

    def ejecutar(id_averia, nombre, **datos):
        return cliente.post(f"/api/averias/{id_averia}/{nombre}", json=datos)

    return ejecutar
