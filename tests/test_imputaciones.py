from datetime import date, timedelta

import pytest

SOLUCION = {"causa_raiz": "Retén gastado", "solucion": "Cambiar el retén"}


@pytest.fixture
def asignada(abrir, accion, tecnico):
    id_averia = abrir().json()["id"]
    accion(id_averia, "asignar", tecnico_id=tecnico)
    return id_averia


@pytest.fixture
def imputar(cliente, tecnico):
    """Función que imputa horas; se le pasan solo los datos que cambian."""

    def imputar_horas(id_averia, **cambios):
        datos = {"tecnico_id": tecnico, "fecha": "2026-01-10", "horas": 1.5, "descripcion": "Desmontar"}
        return cliente.post(f"/api/averias/{id_averia}/imputaciones", json={**datos, **cambios})

    return imputar_horas


def test_imputar_y_sumar_horas(cliente, asignada, imputar):
    assert imputar(asignada).status_code == 201
    imputar(asignada, horas=2.25, fecha="2026-01-11")
    lineas = cliente.get(f"/api/averias/{asignada}/imputaciones").json()
    assert [linea["horas"] for linea in lineas] == [1.5, 2.25]
    assert lineas[0]["tecnico"] == "Teo Pérez"
    assert cliente.get(f"/api/averias/{asignada}").json()["horas_totales"] == 3.75


@pytest.mark.parametrize(
    "cambios",
    [
        {"horas": 0},
        {"horas": 1.1},
        {"horas": 25},
        {"descripcion": " "},
        {"fecha": str(date.today() + timedelta(days=1))},
    ],
)
def test_imputacion_no_valida(asignada, imputar, cambios):
    assert imputar(asignada, **cambios).status_code == 422


def test_fecha_anterior_a_la_deteccion(asignada, imputar):
    # La avería se detecta el 2026-01-10: ese día sí vale, el anterior no.
    assert imputar(asignada, fecha="2026-01-09").status_code == 409


def test_solo_imputan_tecnicos_activos(cliente, asignada, imputar, operario, tecnico):
    assert imputar(asignada, tecnico_id=operario).status_code == 409
    otro = cliente.post("/api/personas", json={"nombre": "Iker", "apellidos": "Sanz", "rol": "Técnico"})
    cliente.post(f"/api/personas/{otro.json()['id']}/baja")
    assert imputar(asignada, tecnico_id=otro.json()["id"]).status_code == 409


def test_solo_imputa_el_tecnico_asignado(cliente, asignada, imputar):
    otro = cliente.post("/api/personas", json={"nombre": "Iker", "apellidos": "Sanz", "rol": "Técnico"})
    respuesta = imputar(asignada, tecnico_id=otro.json()["id"])
    assert respuesta.status_code == 409
    assert "Teo Pérez" in respuesta.json()["detail"]


def test_al_reasignar_imputa_el_nuevo_tecnico(cliente, accion, asignada, imputar, tecnico):
    imputar(asignada)
    otro = cliente.post("/api/personas", json={"nombre": "Iker", "apellidos": "Sanz", "rol": "Técnico"}).json()["id"]
    accion(asignada, "asignar", tecnico_id=otro)
    # Las horas del primer técnico se conservan, pero ya no puede imputar más.
    assert imputar(asignada, tecnico_id=tecnico).status_code == 409
    assert imputar(asignada, tecnico_id=otro, horas=1).status_code == 201
    assert cliente.get(f"/api/averias/{asignada}").json()["horas_totales"] == 2.5


def test_sin_horas_en_averias_abiertas_ni_resueltas(abrir, accion, asignada, imputar):
    abierta = abrir().json()["id"]
    assert imputar(abierta).status_code == 409
    accion(asignada, "iniciar")
    accion(asignada, "resolver", **SOLUCION)
    assert imputar(asignada).status_code == 409


def test_borrar_imputacion(cliente, asignada, imputar):
    id_linea = imputar(asignada).json()["id"]
    ruta = f"/api/averias/{asignada}/imputaciones/{id_linea}"
    assert cliente.delete(ruta).status_code == 204
    assert cliente.delete(ruta).status_code == 404
    assert cliente.get(f"/api/averias/{asignada}").json()["horas_totales"] == 0


def test_totales_por_maquina_y_por_tecnico(cliente, asignada, imputar, tecnico):
    imputar(asignada, horas=2)
    imputar(asignada, horas=0.5)
    cliente.post("/api/maquinas", json={"codigo": "CNC-1", "nombre": "Torno", "tipo": "CNC"})
    por_maquina = cliente.get("/api/horas/por-maquina").json()
    assert [(fila["codigo"], fila["averias"], fila["horas"]) for fila in por_maquina] == [
        ("PRE-001", 1, 2.5),
        ("CNC-1", 0, 0),
    ]
    por_tecnico = cliente.get("/api/horas/por-tecnico").json()
    assert por_tecnico == [{"id": tecnico, "tecnico": "Teo Pérez", "averias": 1, "horas": 2.5, "coste": 0}]
