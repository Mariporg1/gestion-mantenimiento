"""Reglas de negocio de la imputación de horas."""

from app.datos.conexion import borrar, buscar_uno, insertar
from app.datos.imputaciones import listar_de_averia
from app.errores import Conflicto, NoEncontrado
from app.logica.averias import obtener_averia, obtener_persona_activa

TABLA = "imputaciones"

# Solo se trabaja, y se imputan horas, en una avería asignada o en curso.
ESTADOS_CON_HORAS = ("Asignada", "En curso")


def listar_imputaciones(conexion, id_averia):
    obtener_averia(conexion, id_averia)
    return listar_de_averia(conexion, id_averia)


def comprobar_admite_horas(averia):
    if averia["estado"] not in ESTADOS_CON_HORAS:
        raise Conflicto(f"No se pueden cambiar las horas de una avería {averia['estado']}")


def imputar_horas(conexion, id_averia, datos):
    averia = obtener_averia(conexion, id_averia)
    comprobar_admite_horas(averia)
    obtener_persona_activa(conexion, datos["tecnico_id"], rol="Técnico")
    # Cada avería es una tarea del técnico asignado: solo él imputa horas en ella.
    if datos["tecnico_id"] != averia["tecnico_id"]:
        raise Conflicto(f"Solo {averia['tecnico']}, el técnico asignado, puede imputar horas en esta avería")
    # [:10] se queda con el día de la detección: ese mismo día ya se puede trabajar.
    if datos["fecha"] < averia["fecha_deteccion"][:10]:
        raise Conflicto("La fecha no puede ser anterior a la detección de la avería")
    with conexion:
        id_imputacion = insertar(conexion, TABLA, {**datos, "averia_id": id_averia})
    return buscar_uno(conexion, TABLA, {"id": id_imputacion})


def borrar_imputacion(conexion, id_averia, id_imputacion):
    """Permite corregir un error mientras la avería sigue abierta a trabajo."""
    imputacion = buscar_uno(conexion, TABLA, {"id": id_imputacion, "averia_id": id_averia})
    if imputacion is None:
        raise NoEncontrado("La imputación no existe en esta avería")
    comprobar_admite_horas(obtener_averia(conexion, id_averia))
    with conexion:
        borrar(conexion, TABLA, "id", id_imputacion)
