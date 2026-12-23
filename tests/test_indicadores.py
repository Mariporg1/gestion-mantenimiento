from datetime import datetime, timedelta

import pytest

SOLUCION = {"causa_raiz": "Retén gastado", "solucion": "Cambiar el retén"}


def hace(horas):
    return (datetime.now() - timedelta(hours=horas)).isoformat(timespec="seconds")


def ver(cliente):
    return cliente.get("/api/indicadores").json()


@pytest.fixture
def resolver(accion, tecnico):
    """Función que lleva una avería abierta hasta Resuelta. La resolución es siempre ahora."""

    def ejecutar(id_averia):
        accion(id_averia, "asignar", tecnico_id=tecnico)
        accion(id_averia, "iniciar")
        assert accion(id_averia, "resolver", **SOLUCION).status_code == 200

    return ejecutar


def test_sin_averias_no_hay_medias(cliente, maquina):
    datos = ver(cliente)
    assert datos["mttr_horas"] is None
    assert datos["mtbf_dias"] is None
    assert datos["por_maquina"][0]["mttr_horas"] is None


def test_mttr_es_la_media_de_las_resueltas(cliente, abrir, resolver):
    resolver(abrir(fecha_deteccion=hace(10)).json()["id"])
    resolver(abrir(fecha_deteccion=hace(20)).json()["id"])
    # Una avería sin resolver no cuenta.
    abrir(fecha_deteccion=hace(500))
    assert ver(cliente)["mttr_horas"] == pytest.approx(15, abs=0.05)


def test_una_averia_devuelta_deja_de_contar_en_el_mttr(cliente, abrir, accion, resolver, responsable):
    id_averia = abrir(fecha_deteccion=hace(10)).json()["id"]
    resolver(id_averia)
    accion(id_averia, "devolver", responsable_id=responsable)
    assert ver(cliente)["mttr_horas"] is None


def test_mtbf_es_la_media_de_dias_entre_averias(cliente, abrir):
    abrir(fecha_deteccion="2026-01-01T08:00:00")
    assert ver(cliente)["mtbf_dias"] is None
    abrir(fecha_deteccion="2026-01-05T08:00:00")
    abrir(fecha_deteccion="2026-01-11T08:00:00")
    # Entre las tres hay 4 y 6 días: 5 de media.
    assert ver(cliente)["mtbf_dias"] == 5


def test_mtbf_no_mezcla_maquinas(cliente, abrir):
    otra = cliente.post("/api/maquinas", json={"codigo": "CNC-1", "nombre": "Torno", "tipo": "CNC"}).json()["id"]
    abrir(fecha_deteccion="2026-01-01T08:00:00")
    abrir(fecha_deteccion="2026-01-11T08:00:00")
    # Es el primer fallo del torno: no tiene un intervalo con el que calcular.
    abrir(fecha_deteccion="2026-01-12T08:00:00", maquina_id=otra)
    datos = ver(cliente)
    assert datos["mtbf_dias"] == 10
    assert {fila["codigo"]: fila["mtbf_dias"] for fila in datos["por_maquina"]} == {"PRE-001": 10, "CNC-1": None}


def test_pendientes_por_prioridad(cliente, abrir, resolver):
    abrir(prioridad="Urgente")
    abrir(prioridad="Baja")
    abrir(prioridad="Baja")
    resolver(abrir(prioridad="Alta").json()["id"])
    assert ver(cliente)["pendientes_por_prioridad"] == {"Urgente": 1, "Alta": 0, "Media": 0, "Baja": 2}
