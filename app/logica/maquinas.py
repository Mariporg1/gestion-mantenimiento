"""Reglas de negocio de las máquinas."""

from app.datos.averias import contar_pendientes_de_maquina
from app.datos.conexion import actualizar, buscar, buscar_uno, insertar
from app.errores import Conflicto, NoEncontrado

TABLA = "maquinas"


def listar_maquinas(conexion, estado=None, tipo=None, ubicacion=None):
    filtros = {"estado": estado, "tipo": tipo, "ubicacion": ubicacion}
    return buscar(conexion, TABLA, filtros, orden="codigo")


def obtener_maquina(conexion, id_maquina):
    maquina = buscar_uno(conexion, TABLA, {"id": id_maquina})
    if maquina is None:
        raise NoEncontrado("La máquina no existe")
    return maquina


def comprobar_codigo_libre(conexion, codigo, id_propio=None):
    """El código es único. Al editar, la propia máquina no cuenta como repetida."""
    existente = buscar_uno(conexion, TABLA, {"codigo": codigo})
    if existente and existente["id"] != id_propio:
        raise Conflicto(f"Ya existe una máquina con el código {codigo}")


def crear_maquina(conexion, datos):
    comprobar_codigo_libre(conexion, datos["codigo"])
    datos = {**datos, "estado": datos["estado"] or "Operativa"}
    # "with conexion" guarda los cambios al salir o los deshace si hay un error.
    with conexion:
        id_maquina = insertar(conexion, TABLA, datos)
    return obtener_maquina(conexion, id_maquina)


def editar_maquina(conexion, id_maquina, datos):
    maquina = obtener_maquina(conexion, id_maquina)
    comprobar_codigo_libre(conexion, datos["codigo"], id_propio=id_maquina)
    if datos["estado"] and maquina["estado"] == "En avería":
        raise Conflicto("La máquina está en avería: su estado cambiará al resolverla")
    datos = {**datos, "estado": datos["estado"] or maquina["estado"]}
    with conexion:
        actualizar(conexion, TABLA, id_maquina, datos)
    return obtener_maquina(conexion, id_maquina)


def dar_de_baja_maquina(conexion, id_maquina):
    """Marca la máquina como baja. No se borra para conservar su historial de averías."""
    maquina = obtener_maquina(conexion, id_maquina)
    if maquina["estado"] == "De baja":
        raise Conflicto("La máquina ya está de baja")
    if contar_pendientes_de_maquina(conexion, id_maquina) > 0:
        raise Conflicto("La máquina tiene averías sin resolver")
    with conexion:
        actualizar(conexion, TABLA, id_maquina, {"estado": "De baja"})
    return obtener_maquina(conexion, id_maquina)


def reactivar_maquina(conexion, id_maquina):
    """Deshace una baja: la máquina vuelve a estar operativa y admite averías."""
    maquina = obtener_maquina(conexion, id_maquina)
    if maquina["estado"] != "De baja":
        raise Conflicto("La máquina no está de baja")
    with conexion:
        actualizar(conexion, TABLA, id_maquina, {"estado": "Operativa"})
    return obtener_maquina(conexion, id_maquina)
