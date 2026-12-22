import pytest

SOLUCION = {"causa_raiz": "Retén gastado", "solucion": "Cambiar el retén"}
ANA = {"nombre": "Ana", "apellidos": "Ruiz", "rol": "Técnico", "coste_hora": 30}


@pytest.fixture
def ana(cliente):
    return cliente.post("/api/personas", json=ANA).json()["id"]


@pytest.fixture
def en_curso(abrir, accion, ana):
    id_averia = abrir().json()["id"]
    accion(id_averia, "asignar", tecnico_id=ana)
    accion(id_averia, "iniciar")
    return id_averia


def imputar(cliente, id_averia, tecnico, horas):
    datos = {"tecnico_id": tecnico, "fecha": "2026-01-10", "horas": horas, "descripcion": "Trabajo"}
    return cliente.post(f"/api/averias/{id_averia}/imputaciones", json=datos)


def ver(cliente, id_averia):
    return cliente.get(f"/api/averias/{id_averia}").json()


def test_coste_de_mano_de_obra_y_repuestos(cliente, accion, en_curso, ana):
    imputar(cliente, en_curso, ana, 2.5)
    repuestos = [
        {"referencia": "RET-40", "cantidad": 2, "precio_unitario": 12.5},
        {"referencia": "ACE-46", "cantidad": 10, "precio_unitario": 4.2},
    ]
    accion(en_curso, "resolver", **SOLUCION, repuestos=repuestos)
    averia = ver(cliente, en_curso)
    # 2,5 h a 30 €/h, más 2 retenes a 12,50 € y 10 litros a 4,20 €.
    assert averia["coste_mano_obra"] == 75
    assert averia["coste_repuestos"] == 67
    assert averia["coste_total"] == 142
    assert averia["horas_sin_coste"] == 0 and averia["repuestos_sin_precio"] == 0


def test_un_cambio_de_tarifa_no_cambia_lo_ya_imputado(cliente, en_curso, ana):
    imputar(cliente, en_curso, ana, 1)
    cliente.put(f"/api/personas/{ana}", json={**ANA, "coste_hora": 40})
    imputar(cliente, en_curso, ana, 1)
    # La primera hora a 30 € y la segunda a 40 €.
    assert ver(cliente, en_curso)["coste_mano_obra"] == 70
    lineas = cliente.get(f"/api/averias/{en_curso}/imputaciones").json()
    assert [linea["coste"] for linea in lineas] == [30, 40]


def test_avisa_de_lo_que_no_se_puede_valorar(cliente, abrir, accion, tecnico):
    # El técnico de las fixtures no tiene coste por hora.
    id_averia = abrir().json()["id"]
    accion(id_averia, "asignar", tecnico_id=tecnico)
    accion(id_averia, "iniciar")
    imputar(cliente, id_averia, tecnico, 1.5)
    accion(id_averia, "resolver", **SOLUCION, repuestos=[{"referencia": "X", "cantidad": 1}])
    averia = ver(cliente, id_averia)
    assert averia["coste_total"] == 0
    assert averia["horas_sin_coste"] == 1.5
    assert averia["repuestos_sin_precio"] == 1


def test_el_precio_no_puede_ser_negativo(accion, en_curso):
    repuestos = [{"referencia": "X", "cantidad": 1, "precio_unitario": -1}]
    assert accion(en_curso, "resolver", **SOLUCION, repuestos=repuestos).status_code == 422


def test_costes_por_maquina_y_por_tecnico(cliente, accion, en_curso, ana, maquina):
    imputar(cliente, en_curso, ana, 2)
    accion(en_curso, "resolver", **SOLUCION, repuestos=[{"referencia": "R", "cantidad": 1, "precio_unitario": 15}])
    assert cliente.get(f"/api/maquinas/{maquina}/historial").json()["coste_total"] == 75
    por_maquina = cliente.get("/api/horas/por-maquina").json()
    assert (por_maquina[0]["horas"], por_maquina[0]["coste"]) == (2, 75)
    por_tecnico = {fila["tecnico"]: fila["coste"] for fila in cliente.get("/api/horas/por-tecnico").json()}
    assert por_tecnico["Ana Ruiz"] == 60
