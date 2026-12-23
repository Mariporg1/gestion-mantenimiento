"""Reglas de negocio de los archivos adjuntos a una avería."""

from app.datos.adjuntos import listar_de_averia
from app.datos.conexion import borrar, buscar_uno, insertar
from app.errores import Conflicto, ErrorNegocio, NoEncontrado
from app.logica.averias import ahora, obtener_averia

TABLA = "adjuntos"
MEGAS_MAXIMOS = 10
BYTES_MAXIMOS = MEGAS_MAXIMOS * 1024 * 1024

# Los primeros bytes de un archivo dicen de qué tipo es de verdad, se llame como se llame.
FIRMAS = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"%PDF-": "application/pdf",
}


def detectar_tipo(contenido):
    for firma, tipo in FIRMAS.items():
        if contenido.startswith(firma):
            return tipo
    raise ErrorNegocio("Solo se pueden adjuntar fotos JPG o PNG y documentos PDF")


def comprobar_no_cerrada(averia):
    if averia["estado"] == "Cerrada":
        raise Conflicto("Una avería cerrada no cambia: no se pueden añadir ni borrar adjuntos")


def listar_adjuntos(conexion, id_averia):
    obtener_averia(conexion, id_averia)
    return listar_de_averia(conexion, id_averia)


def obtener_adjunto(conexion, id_averia, id_adjunto):
    adjunto = buscar_uno(conexion, TABLA, {"id": id_adjunto, "averia_id": id_averia})
    if adjunto is None:
        raise NoEncontrado("El adjunto no existe en esta avería")
    return adjunto


def adjuntar(conexion, id_averia, nombre, contenido):
    comprobar_no_cerrada(obtener_averia(conexion, id_averia))
    if len(contenido) > BYTES_MAXIMOS:
        raise ErrorNegocio(f"El archivo ocupa más de {MEGAS_MAXIMOS} MB")
    adjunto = {
        "averia_id": id_averia,
        "nombre": nombre,
        "tipo": detectar_tipo(contenido),
        "contenido": contenido,
        "fecha": ahora(),
    }
    with conexion:
        insertar(conexion, TABLA, adjunto)
    return listar_de_averia(conexion, id_averia)


def borrar_adjunto(conexion, id_averia, id_adjunto):
    comprobar_no_cerrada(obtener_averia(conexion, id_averia))
    obtener_adjunto(conexion, id_averia, id_adjunto)
    with conexion:
        borrar(conexion, TABLA, "id", id_adjunto)
