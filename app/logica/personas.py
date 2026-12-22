"""Reglas de negocio de las personas."""

from app.datos.averias import contar_pendientes_de_tecnico
from app.datos.conexion import actualizar, buscar, buscar_uno, insertar
from app.errores import Conflicto, NoEncontrado

TABLA = "personas"


def listar_personas(conexion, rol=None, activo=None):
    return buscar(conexion, TABLA, {"rol": rol, "activo": activo}, orden="apellidos, nombre")


def obtener_persona(conexion, id_persona):
    persona = buscar_uno(conexion, TABLA, {"id": id_persona})
    if persona is None:
        raise NoEncontrado("La persona no existe")
    return persona


def crear_persona(conexion, datos):
    with conexion:
        id_persona = insertar(conexion, TABLA, datos)
    return obtener_persona(conexion, id_persona)


def comprobar_sin_averias_pendientes(conexion, id_persona):
    if contar_pendientes_de_tecnico(conexion, id_persona) > 0:
        raise Conflicto("La persona tiene averías asignadas sin resolver")


def editar_persona(conexion, id_persona, datos):
    obtener_persona(conexion, id_persona)
    # Si deja de ser técnico, sus averías se quedarían sin nadie que pueda resolverlas.
    if datos["rol"] != "Técnico":
        comprobar_sin_averias_pendientes(conexion, id_persona)
    with conexion:
        actualizar(conexion, TABLA, id_persona, datos)
    return obtener_persona(conexion, id_persona)


def dar_de_baja_persona(conexion, id_persona):
    """Marca la persona como inactiva. No se borra para conservar sus averías y horas."""
    persona = obtener_persona(conexion, id_persona)
    if not persona["activo"]:
        raise Conflicto("La persona ya está de baja")
    comprobar_sin_averias_pendientes(conexion, id_persona)
    with conexion:
        actualizar(conexion, TABLA, id_persona, {"activo": 0})
    return obtener_persona(conexion, id_persona)


def reactivar_persona(conexion, id_persona):
    """Deshace una baja: la persona vuelve a estar disponible para trabajar."""
    persona = obtener_persona(conexion, id_persona)
    if persona["activo"]:
        raise Conflicto("La persona ya está activa")
    with conexion:
        actualizar(conexion, TABLA, id_persona, {"activo": 1})
    return obtener_persona(conexion, id_persona)
