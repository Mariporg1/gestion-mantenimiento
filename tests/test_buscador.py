import pytest


@pytest.fixture
def historico(cliente, abrir, accion, tecnico):
    """Dos averías resueltas y una todavía abierta."""

    def resolver(causa, solucion, **apertura):
        id_averia = abrir(**apertura).json()["id"]
        accion(id_averia, "asignar", tecnico_id=tecnico)
        accion(id_averia, "iniciar")
        accion(id_averia, "resolver", causa_raiz=causa, solucion=solucion)
        return id_averia

    resolver("Retén hidráulico gastado", "Cambiar el retén del cilindro")
    resolver("Fusible fundido", "Sustituir el fusible F2", tipo_fallo="Eléctrico", maquina_parada=False)
    abrir(titulo="Retén que gotea")


def numeros(respuesta):
    return [averia["numero"][-4:] for averia in respuesta.json()]


def buscar(cliente, **parametros):
    return cliente.get("/api/averias/buscar", params=parametros)


def test_busca_sin_mayusculas_ni_tildes(cliente, historico):
    assert numeros(buscar(cliente, texto="HIDRAULICO")) == ["0001"]
    assert numeros(buscar(cliente, texto="fusible")) == ["0002"]


def test_todas_las_palabras_en_cualquier_campo(cliente, historico):
    assert numeros(buscar(cliente, texto="cilindro retén")) == ["0001"]
    assert numeros(buscar(cliente, texto="retén fusible")) == []


def test_por_defecto_solo_averias_resueltas(cliente, historico):
    assert numeros(buscar(cliente, texto="retén")) == ["0001"]
    assert numeros(buscar(cliente, texto="retén", solo_resueltas=False)) == ["0003", "0001"]


def test_filtros(cliente, historico, maquina):
    assert numeros(buscar(cliente, tipo_fallo="Eléctrico")) == ["0002"]
    assert len(buscar(cliente, maquina_id=maquina, tipo_maquina="Prensa").json()) == 2
    assert buscar(cliente, tipo_maquina="CNC").json() == []


def test_los_comodines_se_buscan_tal_cual(cliente, historico):
    assert buscar(cliente, texto="%").json() == []
    assert buscar(cliente, texto="_").json() == []


def test_historial_de_la_maquina(cliente, historico, maquina):
    ficha = cliente.get(f"/api/maquinas/{maquina}/historial").json()
    assert ficha["codigo"] == "PRE-001"
    assert len(ficha["averias"]) == 3
    assert ficha["horas_totales"] == 0
    assert ficha["tiempo_parada_total"] > 0
    assert cliente.get("/api/maquinas/99/historial").status_code == 404
