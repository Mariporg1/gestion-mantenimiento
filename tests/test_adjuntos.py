import pytest

from app.logica import adjuntos

FOTO = b"\x89PNG\r\n\x1a\n" + b"contenido de la foto"


@pytest.fixture
def averia(abrir):
    return abrir().json()["id"]


def subir(cliente, id_averia, contenido=FOTO, nombre="fuga.png"):
    return cliente.post(f"/api/averias/{id_averia}/adjuntos", files={"archivo": (nombre, contenido)})


def test_subir_ver_y_borrar_una_foto(cliente, averia):
    respuesta = subir(cliente, averia, nombre="fuga de aceite, máquina 1.png")
    assert respuesta.status_code == 201
    adjunto = respuesta.json()[0]
    assert (adjunto["nombre"], adjunto["tipo"]) == ("fuga de aceite, máquina 1.png", "image/png")
    assert adjunto["bytes"] == len(FOTO)
    ruta = f"/api/averias/{averia}/adjuntos/{adjunto['id']}"
    descarga = cliente.get(ruta)
    assert descarga.content == FOTO
    assert descarga.headers["content-type"] == "image/png"
    assert cliente.delete(ruta).status_code == 204
    assert cliente.get(ruta).status_code == 404
    assert cliente.get(f"/api/averias/{averia}/adjuntos").json() == []


def test_el_tipo_se_mira_en_el_contenido_y_no_en_el_nombre(cliente, averia):
    respuesta = subir(cliente, averia, contenido=b"<script>alert(1)</script>", nombre="foto.png")
    assert respuesta.status_code == 400
    assert "JPG o PNG" in respuesta.json()["detail"]
    assert subir(cliente, averia, contenido=b"").status_code == 400


def test_no_se_admiten_archivos_demasiado_grandes(cliente, averia, monkeypatch):
    monkeypatch.setattr(adjuntos, "BYTES_MAXIMOS", len(FOTO))
    assert subir(cliente, averia).status_code == 201
    assert subir(cliente, averia, contenido=FOTO + b"x").status_code == 400


def test_una_averia_cerrada_conserva_sus_adjuntos(cliente, averia, accion, tecnico, responsable):
    id_adjunto = subir(cliente, averia).json()[0]["id"]
    accion(averia, "asignar", tecnico_id=tecnico)
    accion(averia, "iniciar")
    accion(averia, "resolver", causa_raiz="Retén gastado", solucion="Cambiar el retén")
    accion(averia, "cerrar", responsable_id=responsable)
    assert subir(cliente, averia).status_code == 409
    assert cliente.delete(f"/api/averias/{averia}/adjuntos/{id_adjunto}").status_code == 409
    assert cliente.get(f"/api/averias/{averia}/adjuntos/{id_adjunto}").status_code == 200


def test_un_adjunto_solo_se_ve_desde_su_averia(cliente, averia, abrir):
    id_adjunto = subir(cliente, averia).json()[0]["id"]
    otra = abrir().json()["id"]
    assert cliente.get(f"/api/averias/{otra}/adjuntos/{id_adjunto}").status_code == 404
    assert subir(cliente, 999).status_code == 404
