def test_la_raiz_sirve_la_aplicacion(cliente):
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert "text/html" in respuesta.headers["content-type"]
    assert cliente.get("/web/app.js").status_code == 200


def test_errores_de_validacion_en_espanol(cliente):
    respuesta = cliente.post("/api/personas", json={"nombre": " ", "rol": "Jefe", "email": "ana"})
    assert respuesta.status_code == 422
    campos = respuesta.json()["campos"]
    assert campos["nombre"] == "no puede estar vacío"
    assert campos["apellidos"] == "es obligatorio"
    assert campos["rol"] == "no es un valor permitido"
    assert "email" in campos
    vacios = cliente.post("/api/averias", json={"maquina_id": None, "tipo_fallo": None}).json()["campos"]
    assert vacios["maquina_id"] == vacios["tipo_fallo"] == "es obligatorio"
    assert "nombre: no puede estar vacío" in respuesta.json()["detail"]


def test_mensaje_de_nuestros_validadores(cliente):
    datos = {"tecnico_id": 1, "fecha": "2026-01-10", "horas": 1.1, "descripcion": "x"}
    respuesta = cliente.post("/api/averias/1/imputaciones", json=datos)
    assert respuesta.json()["campos"]["horas"] == "Las horas van en tramos de 0,25 h"


def test_la_web_no_se_queda_en_cache(cliente):
    assert cliente.get("/web/app.js").headers["cache-control"] == "no-cache"
    assert "cache-control" not in cliente.get("/api/maquinas").headers
