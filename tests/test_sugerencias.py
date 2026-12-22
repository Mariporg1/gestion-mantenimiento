import pytest


@pytest.fixture
def historial(cliente, abrir, accion, tecnico, maquina):
    """Averías resueltas en esta prensa, en otra prensa y en un torno, y una sin resolver."""

    def resolver(causa, solucion, **apertura):
        id_averia = abrir(**apertura).json()["id"]
        accion(id_averia, "asignar", tecnico_id=tecnico)
        accion(id_averia, "iniciar")
        accion(id_averia, "resolver", causa_raiz=causa, solucion=solucion)
        return id_averia

    otra_prensa = cliente.post("/api/maquinas", json={"codigo": "PRE-2", "nombre": "Prensa 2", "tipo": "Prensa"})
    torno = cliente.post("/api/maquinas", json={"codigo": "CNC-1", "nombre": "Torno", "tipo": "CNC"})
    return {
        "reten": resolver("Retén gastado", "Cambiar el retén del cilindro"),
        "fusible": resolver("Fusible fundido", "Cambiar el fusible F2", tipo_fallo="Eléctrico"),
        "otra_prensa": resolver("Válvula atascada", "Limpiar la válvula", maquina_id=otra_prensa.json()["id"]),
        "torno": resolver("Retén del husillo gastado", "Cambiar el retén", maquina_id=torno.json()["id"]),
        "sin_resolver": abrir(titulo="Pierde aceite por el retén").json()["id"],
    }


def sugerir(cliente, maquina, **parametros):
    respuesta = cliente.get("/api/averias/sugerencias", params={"maquina_id": maquina, **parametros})
    assert respuesta.status_code == 200
    return [averia["id"] for averia in respuesta.json()]


def test_solo_averias_resueltas_de_la_maquina_o_su_tipo(cliente, historial, maquina):
    ids = sugerir(cliente, maquina)
    assert set(ids) == {historial["reten"], historial["fusible"], historial["otra_prensa"]}


def test_primero_las_de_la_misma_maquina(cliente, historial, maquina):
    assert sugerir(cliente, maquina)[-1] == historial["otra_prensa"]


def test_lo_escrito_ordena_por_parecido(cliente, historial, maquina):
    assert sugerir(cliente, maquina, texto="El cilindro pierde aceite, ¿será el RETEN?")[0] == historial["reten"]
    assert sugerir(cliente, maquina, texto="salta el fusible")[0] == historial["fusible"]


def test_indica_por_que_se_parece(cliente, historial, maquina):
    primera = cliente.get(
        "/api/averias/sugerencias", params={"maquina_id": maquina, "texto": "retén del cilindro"}
    ).json()[0]
    assert primera["misma_maquina"] is True
    assert primera["palabras_en_comun"] == ["cilindro", "reten"]
    assert primera["solucion"] == "Cambiar el retén del cilindro"


def test_el_tipo_de_fallo_desempata(cliente, historial, maquina):
    assert sugerir(cliente, maquina, tipo_fallo="Eléctrico")[0] == historial["fusible"]


def test_maquina_inexistente(cliente):
    assert cliente.get("/api/averias/sugerencias", params={"maquina_id": 99}).status_code == 404
