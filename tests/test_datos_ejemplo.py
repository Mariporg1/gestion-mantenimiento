from app.datos.conexion import abrir_conexion
from app.datos_ejemplo import cargar_si_esta_vacia


def test_carga_lo_que_pide_el_enunciado(cliente):
    cargados = cargar_si_esta_vacia()
    assert cargados["maquinas"] >= 5 and cargados["personas"] >= 5 and cargados["averias"] >= 10

    averias = cliente.get("/api/averias").json()
    estados = {averia["estado"] for averia in averias}
    assert estados == {"Abierta", "Asignada", "En curso", "Resuelta", "Cerrada"}
    assert sum(averia["horas_totales"] for averia in averias) > 0
    numeros = sorted(averia["numero"] for averia in averias)
    assert len(set(numeros)) == len(numeros)


def test_los_datos_cumplen_las_reglas(cliente):
    cargar_si_esta_vacia()
    for averia in cliente.get("/api/averias").json():
        if averia["estado"] in ("Resuelta", "Cerrada"):
            assert averia["causa_raiz"] and averia["solucion"]
            assert averia["fecha_resolucion"] > averia["fecha_deteccion"]
            assert averia["tiempo_parada_horas"] is None or averia["tiempo_parada_horas"] < 100
    maquinas = {maquina["codigo"]: maquina["estado"] for maquina in cliente.get("/api/maquinas").json()}
    assert maquinas["PRE-004"] == "En avería"
    assert maquinas["PRE-007"] == "Operativa"


def test_incluyen_una_averia_repetida_enlazada(cliente):
    cargar_si_esta_vacia()
    enlazadas = [averia for averia in cliente.get("/api/averias").json() if averia["averia_relacionada_id"]]
    assert [(averia["maquina_codigo"], averia["averia_relacionada_numero"][-4:]) for averia in enlazadas] == [
        ("PRE-004", "0001")
    ]


def test_sirven_para_el_buscador(cliente):
    cargar_si_esta_vacia()
    encontradas = cliente.get("/api/averias/buscar", params={"texto": "RETEN"}).json()
    assert [averia["maquina_codigo"] for averia in encontradas] == ["PRE-004"]


def test_no_duplica_si_ya_hay_datos(cliente):
    assert cargar_si_esta_vacia() is not None
    assert cargar_si_esta_vacia() is None
    conexion = abrir_conexion()
    assert conexion.execute("SELECT COUNT(*) FROM maquinas").fetchone()[0] == 6
    conexion.close()


def test_docker_carga_el_ejemplo_al_arrancar(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    monkeypatch.setenv("RUTA_BD", str(tmp_path / "docker.db"))
    monkeypatch.setenv("DATOS_EJEMPLO", "1")
    with TestClient(app) as cliente:
        assert len(cliente.get("/api/averias").json()) >= 10


def test_incluyen_costes(cliente):
    cargar_si_esta_vacia()
    averias = cliente.get("/api/averias").json()
    assert all(averia["horas_sin_coste"] == 0 and averia["repuestos_sin_precio"] == 0 for averia in averias)
    assert sum(averia["coste_total"] for averia in averias) > 0
