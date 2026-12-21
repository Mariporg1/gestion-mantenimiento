from datetime import datetime, timedelta

import pytest

SOLUCION = {"causa_raiz": "Retén gastado por falta de engrase", "solucion": "Cambiar el retén"}


@pytest.fixture
def en_curso(abrir, accion, tecnico):
    """Avería con la máquina parada en la que ya se está trabajando."""
    id_averia = abrir().json()["id"]
    accion(id_averia, "asignar", tecnico_id=tecnico)
    accion(id_averia, "iniciar")
    return id_averia


def estado_maquina(cliente, maquina):
    return cliente.get(f"/api/maquinas/{maquina}").json()["estado"]


def test_abrir_averia_numera_y_para_la_maquina(cliente, abrir, maquina):
    anio = datetime.now().year
    primera, segunda = abrir(), abrir()
    assert primera.status_code == 201
    assert primera.json()["estado"] == "Abierta"
    assert primera.json()["numero"] == f"AV-{anio}-0001"
    assert segunda.json()["numero"] == f"AV-{anio}-0002"
    assert estado_maquina(cliente, maquina) == "En avería"


def test_averia_sin_parada_no_cambia_la_maquina(cliente, abrir, maquina):
    abrir(maquina_parada=False)
    assert estado_maquina(cliente, maquina) == "Operativa"


@pytest.mark.parametrize(
    "cambios, codigo",
    [
        ({"sintoma": " "}, 422),
        ({"prioridad": "Máxima"}, 422),
        ({"fecha_deteccion": str(datetime.now() + timedelta(days=1))}, 422),
        # Anterior a la puesta en marcha de la máquina.
        ({"fecha_deteccion": "2019-12-31T10:00:00"}, 409),
        ({"maquina_id": 99}, 404),
        ({"reportada_por_id": 99}, 404),
    ],
)
def test_apertura_no_valida(abrir, cambios, codigo):
    assert abrir(**cambios).status_code == codigo


def test_no_se_abre_en_maquina_ni_con_persona_de_baja(cliente, abrir, maquina, operario, tecnico):
    cliente.post(f"/api/personas/{operario}/baja")
    assert abrir().status_code == 409
    cliente.post(f"/api/maquinas/{maquina}/baja")
    assert abrir(reportada_por_id=tecnico).status_code == 409


def test_ciclo_completo(cliente, accion, en_curso, maquina, responsable):
    repuestos = [{"referencia": "RET-40", "cantidad": 2}]
    resuelta = accion(en_curso, "resolver", **SOLUCION, repuestos=repuestos).json()
    assert resuelta["estado"] == "Resuelta"
    assert resuelta["tiempo_parada_horas"] > 0
    assert resuelta["repuestos"][0]["referencia"] == "RET-40"
    assert estado_maquina(cliente, maquina) == "Operativa"

    cerrada = accion(en_curso, "cerrar", responsable_id=responsable).json()
    assert cerrada["estado"] == "Cerrada"
    assert cerrada["validada_por"] == "Rosa Pérez"
    assert cerrada["fecha_cierre"] is not None


def test_no_se_resuelve_sin_causa_y_solucion(accion, en_curso):
    assert accion(en_curso, "resolver", causa_raiz="Retén gastado").status_code == 422
    assert accion(en_curso, "resolver", causa_raiz=" ", solucion="Cambiarlo").status_code == 422


def test_no_se_pueden_saltar_estados(abrir, accion, tecnico, responsable):
    id_averia = abrir().json()["id"]
    assert accion(id_averia, "iniciar").status_code == 409
    assert accion(id_averia, "resolver", **SOLUCION).status_code == 409
    accion(id_averia, "asignar", tecnico_id=tecnico)
    assert accion(id_averia, "resolver", **SOLUCION).status_code == 409
    assert accion(id_averia, "devolver", responsable_id=responsable).status_code == 409
    assert accion(id_averia, "cerrar", responsable_id=responsable).status_code == 409


def test_una_averia_cerrada_no_cambia(accion, en_curso, tecnico, responsable):
    accion(en_curso, "resolver", **SOLUCION)
    accion(en_curso, "cerrar", responsable_id=responsable)
    assert accion(en_curso, "asignar", tecnico_id=tecnico).status_code == 409
    assert accion(en_curso, "iniciar").status_code == 409
    assert accion(en_curso, "devolver", responsable_id=responsable).status_code == 409


def test_solo_se_asigna_a_tecnicos_activos(cliente, abrir, accion, operario, tecnico):
    id_averia = abrir().json()["id"]
    assert accion(id_averia, "asignar", tecnico_id=operario).status_code == 409
    cliente.post(f"/api/personas/{tecnico}/baja")
    assert accion(id_averia, "asignar", tecnico_id=tecnico).status_code == 409


def test_solo_cierra_un_responsable(accion, en_curso, tecnico):
    accion(en_curso, "resolver", **SOLUCION)
    assert accion(en_curso, "cerrar", responsable_id=tecnico).status_code == 409


def test_devolver_y_resolver_de_nuevo(cliente, accion, en_curso, maquina, responsable):
    accion(en_curso, "resolver", **SOLUCION, repuestos=[{"referencia": "A", "cantidad": 1}])
    devuelta = accion(en_curso, "devolver", responsable_id=responsable).json()
    assert devuelta["estado"] == "En curso"
    assert devuelta["fecha_resolucion"] is None
    assert devuelta["causa_raiz"] == SOLUCION["causa_raiz"]
    assert estado_maquina(cliente, maquina) == "En avería"

    resuelta = accion(en_curso, "resolver", **SOLUCION, repuestos=[{"referencia": "B", "cantidad": 1}])
    assert [repuesto["referencia"] for repuesto in resuelta.json()["repuestos"]] == ["B"]


def test_maquina_con_dos_paradas_sigue_en_averia_hasta_la_ultima(
    cliente, abrir, accion, en_curso, maquina, tecnico
):
    otra = abrir().json()["id"]
    accion(en_curso, "resolver", **SOLUCION)
    assert estado_maquina(cliente, maquina) == "En avería"
    accion(otra, "asignar", tecnico_id=tecnico)
    accion(otra, "iniciar")
    accion(otra, "resolver", **SOLUCION)
    assert estado_maquina(cliente, maquina) == "Operativa"


def test_no_hay_bajas_con_averias_pendientes(cliente, en_curso, maquina, tecnico):
    assert cliente.post(f"/api/maquinas/{maquina}/baja").status_code == 409
    assert cliente.post(f"/api/personas/{tecnico}/baja").status_code == 409
    cambio_rol = {"nombre": "Teo", "apellidos": "Pérez", "rol": "Operario"}
    assert cliente.put(f"/api/personas/{tecnico}", json=cambio_rol).status_code == 409


def test_devolver_no_reactiva_una_maquina_de_baja(cliente, accion, en_curso, maquina, responsable):
    accion(en_curso, "resolver", **SOLUCION)
    cliente.post(f"/api/maquinas/{maquina}/baja")
    accion(en_curso, "devolver", responsable_id=responsable)
    assert estado_maquina(cliente, maquina) == "De baja"


def test_filtros_del_listado(cliente, abrir, en_curso, maquina):
    abrir(prioridad="Urgente")
    assert len(cliente.get("/api/averias", params={"maquina_id": maquina}).json()) == 2
    urgentes = cliente.get("/api/averias", params={"prioridad": "Urgente"}).json()
    assert [averia["estado"] for averia in urgentes] == ["Abierta"]
    assert cliente.get("/api/averias", params={"estado": "Cerrada"}).json() == []


CORRECCION = {
    "titulo": "Fuga en el cilindro",
    "sintoma": "Pierde aceite por la junta",
    "tipo_fallo": "Hidráulico",
    "prioridad": "Urgente",
    "maquina_parada": False,
}


def test_corregir_datos_de_la_deteccion(cliente, abrir, maquina):
    id_averia = abrir().json()["id"]
    corregida = cliente.put(f"/api/averias/{id_averia}", json=CORRECCION).json()
    assert corregida["titulo"] == "Fuga en el cilindro"
    assert corregida["prioridad"] == "Urgente"
    # Al quitar "máquina parada", la máquina deja de estar en avería.
    assert estado_maquina(cliente, maquina) == "Operativa"


def test_corregir_valida_los_datos(cliente, abrir):
    id_averia = abrir().json()["id"]
    assert cliente.put(f"/api/averias/{id_averia}", json={**CORRECCION, "titulo": " "}).status_code == 422
    assert cliente.put("/api/averias/99", json=CORRECCION).status_code == 404


def test_una_averia_cerrada_no_se_corrige(cliente, accion, en_curso, responsable):
    accion(en_curso, "resolver", **SOLUCION)
    accion(en_curso, "cerrar", responsable_id=responsable)
    assert cliente.put(f"/api/averias/{en_curso}", json=CORRECCION).status_code == 409


def test_deshacer_cada_paso(cliente, accion, en_curso, maquina, responsable):
    accion(en_curso, "resolver", **SOLUCION)
    assert estado_maquina(cliente, maquina) == "Operativa"

    en_curso_otra_vez = accion(en_curso, "deshacer").json()
    assert en_curso_otra_vez["estado"] == "En curso"
    assert en_curso_otra_vez["fecha_resolucion"] is None
    assert en_curso_otra_vez["causa_raiz"] == SOLUCION["causa_raiz"]
    assert estado_maquina(cliente, maquina) == "En avería"

    assert accion(en_curso, "deshacer").json()["estado"] == "Asignada"
    abierta = accion(en_curso, "deshacer").json()
    assert abierta["estado"] == "Abierta"
    assert abierta["tecnico_id"] is None
    assert accion(en_curso, "deshacer").status_code == 409


def test_no_se_quita_el_tecnico_si_hay_horas(cliente, abrir, accion, tecnico):
    id_averia = abrir().json()["id"]
    accion(id_averia, "asignar", tecnico_id=tecnico)
    horas = {"tecnico_id": tecnico, "fecha": "2026-01-10", "horas": 1, "descripcion": "Revisar"}
    cliente.post(f"/api/averias/{id_averia}/imputaciones", json=horas)
    assert accion(id_averia, "deshacer").status_code == 409


def test_una_averia_cerrada_no_se_deshace(accion, en_curso, responsable):
    accion(en_curso, "resolver", **SOLUCION)
    accion(en_curso, "cerrar", responsable_id=responsable)
    assert accion(en_curso, "deshacer").status_code == 409


def test_enlazar_con_una_averia_anterior(cliente, abrir):
    previa = abrir().json()
    nueva = abrir(averia_relacionada_id=previa["id"]).json()
    assert nueva["averia_relacionada_id"] == previa["id"]
    assert nueva["averia_relacionada_numero"] == previa["numero"]
    posteriores = cliente.get(f"/api/averias/{previa['id']}").json()["posteriores"]
    assert [averia["numero"] for averia in posteriores] == [nueva["numero"]]


def test_la_relacionada_es_de_la_misma_maquina(cliente, abrir):
    otra_maquina = cliente.post("/api/maquinas", json={"codigo": "CNC-1", "nombre": "Torno", "tipo": "CNC"}).json()
    de_otra = abrir(maquina_id=otra_maquina["id"]).json()
    assert abrir(averia_relacionada_id=de_otra["id"]).status_code == 409
    assert abrir(averia_relacionada_id=99).status_code == 404


def test_corregir_el_enlace(cliente, abrir):
    previa = abrir().json()
    nueva = abrir().json()
    ruta = f"/api/averias/{nueva['id']}"
    assert cliente.put(ruta, json={**CORRECCION, "averia_relacionada_id": previa["id"]}).status_code == 200
    # No se puede enlazar consigo misma ni con una posterior.
    assert cliente.put(ruta, json={**CORRECCION, "averia_relacionada_id": nueva["id"]}).status_code == 409
    posterior = f"/api/averias/{previa['id']}"
    assert cliente.put(posterior, json={**CORRECCION, "averia_relacionada_id": nueva["id"]}).status_code == 409
    # Quitar el enlace.
    assert cliente.put(ruta, json=CORRECCION).json()["averia_relacionada_id"] is None
