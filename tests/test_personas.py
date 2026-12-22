import pytest

TECNICA = {
    "nombre": "Ana",
    "apellidos": "Ruiz Gil",
    "rol": "Técnico",
    "especialidad": "Eléctrica",
    "email": "ana@empresa.com",
    "coste_hora": 25,
}


def crear(cliente, **cambios):
    return cliente.post("/api/personas", json={**TECNICA, **cambios})


def test_crear_persona(cliente):
    respuesta = crear(cliente)
    assert respuesta.status_code == 201
    assert respuesta.json()["activo"] == 1


@pytest.mark.parametrize(
    "cambios",
    [{"nombre": "  "}, {"rol": "Jefe"}, {"email": "ana"}, {"coste_hora": -1}],
)
def test_datos_no_validos(cliente, cambios):
    assert crear(cliente, **cambios).status_code == 422


def test_editar_persona(cliente):
    id_persona = crear(cliente).json()["id"]
    editada = cliente.put(f"/api/personas/{id_persona}", json={**TECNICA, "telefono": "600123123"})
    assert editada.json()["telefono"] == "600123123"


def test_baja_conserva_la_persona(cliente):
    id_persona = crear(cliente).json()["id"]
    assert cliente.post(f"/api/personas/{id_persona}/baja").json()["activo"] == 0
    assert cliente.get(f"/api/personas/{id_persona}").status_code == 200
    assert cliente.post(f"/api/personas/{id_persona}/baja").status_code == 409


def test_reactivar_a_una_persona_de_baja(cliente, abrir, accion):
    id_persona = crear(cliente).json()["id"]
    assert cliente.post(f"/api/personas/{id_persona}/reactivar").status_code == 409
    cliente.post(f"/api/personas/{id_persona}/baja")
    id_averia = abrir().json()["id"]
    assert accion(id_averia, "asignar", tecnico_id=id_persona).status_code == 409
    assert cliente.post(f"/api/personas/{id_persona}/reactivar").json()["activo"] == 1
    assert accion(id_averia, "asignar", tecnico_id=id_persona).status_code == 200


def test_filtros_del_listado(cliente):
    id_persona = crear(cliente).json()["id"]
    crear(cliente, nombre="Luis", rol="Operario", especialidad=None)
    cliente.post(f"/api/personas/{id_persona}/baja")
    activas = cliente.get("/api/personas", params={"activo": True}).json()
    tecnicas = cliente.get("/api/personas", params={"rol": "Técnico"}).json()
    assert [persona["nombre"] for persona in activas] == ["Luis"]
    assert [persona["nombre"] for persona in tecnicas] == ["Ana"]


def test_persona_inexistente(cliente):
    assert cliente.get("/api/personas/99").status_code == 404
    assert cliente.put("/api/personas/99", json=TECNICA).status_code == 404
