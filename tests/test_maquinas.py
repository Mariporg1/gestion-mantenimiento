from datetime import date, timedelta

import pytest

PRENSA = {"codigo": "PRE-004", "nombre": "Prensa hidráulica", "tipo": "Prensa", "ubicacion": "Nave 1"}


def crear(cliente, **cambios):
    return cliente.post("/api/maquinas", json={**PRENSA, **cambios})


def test_crear_maquina(cliente):
    respuesta = crear(cliente)
    assert respuesta.status_code == 201
    assert respuesta.json()["estado"] == "Operativa"
    assert respuesta.json()["criticidad"] == "Media"


def test_codigo_repetido_aunque_cambien_las_mayusculas(cliente):
    crear(cliente)
    assert crear(cliente, codigo="pre-004").status_code == 409


@pytest.mark.parametrize(
    "cambios",
    [
        {"nombre": "   "},
        {"codigo": ""},
        {"tipo": "Cafetera"},
        {"estado": "En avería"},
        {"fecha_puesta_en_marcha": str(date.today() + timedelta(days=1))},
    ],
)
def test_datos_no_validos(cliente, cambios):
    assert crear(cliente, **cambios).status_code == 422


def test_filtros_del_listado(cliente):
    crear(cliente)
    crear(cliente, codigo="CNC-001", tipo="CNC", ubicacion="Nave 2")
    assert len(cliente.get("/api/maquinas").json()) == 2
    filtradas = cliente.get("/api/maquinas", params={"tipo": "CNC", "ubicacion": "Nave 2"}).json()
    assert [maquina["codigo"] for maquina in filtradas] == ["CNC-001"]


def test_editar_sin_enviar_estado_lo_conserva(cliente):
    id_maquina = crear(cliente, estado="Fuera de servicio").json()["id"]
    editada = cliente.put(f"/api/maquinas/{id_maquina}", json={**PRENSA, "nombre": "Prensa nueva"})
    assert editada.json()["nombre"] == "Prensa nueva"
    assert editada.json()["estado"] == "Fuera de servicio"


def test_editar_con_el_codigo_de_otra_maquina(cliente):
    crear(cliente)
    id_otra = crear(cliente, codigo="PRE-005").json()["id"]
    assert cliente.put(f"/api/maquinas/{id_otra}", json=PRENSA).status_code == 409


def test_baja_conserva_la_maquina(cliente):
    id_maquina = crear(cliente).json()["id"]
    assert cliente.post(f"/api/maquinas/{id_maquina}/baja").json()["estado"] == "De baja"
    assert cliente.get(f"/api/maquinas/{id_maquina}").status_code == 200
    assert cliente.post(f"/api/maquinas/{id_maquina}/baja").status_code == 409


def test_reactivar_una_maquina_de_baja(cliente, abrir, maquina):
    assert cliente.post(f"/api/maquinas/{maquina}/reactivar").status_code == 409
    cliente.post(f"/api/maquinas/{maquina}/baja")
    assert abrir().status_code == 409
    assert cliente.post(f"/api/maquinas/{maquina}/reactivar").json()["estado"] == "Operativa"
    assert abrir().status_code == 201


def test_maquina_en_averia_no_cambia_de_estado_a_mano(cliente, abrir, maquina):
    abrir()
    ruta = f"/api/maquinas/{maquina}"
    assert cliente.put(ruta, json={**PRENSA, "estado": "Operativa"}).status_code == 409
    assert cliente.put(ruta, json=PRENSA).json()["estado"] == "En avería"


def test_maquina_inexistente(cliente):
    respuesta = cliente.get("/api/maquinas/99")
    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "La máquina no existe"}
