"""Rutas de la API para las averías. Cada cambio de estado tiene su propia ruta."""

from fastapi import APIRouter, Depends

from app.datos.conexion import obtener_conexion
from app.esquemas import (
    AsignacionEntrada,
    AveriaEntrada,
    EstadoAveria,
    Prioridad,
    ResolucionEntrada,
    ValidacionEntrada,
)
from app.logica import averias

router = APIRouter(prefix="/api/averias", tags=["Averías"])


@router.get("")
def listar(
    maquina_id: int | None = None,
    tecnico_id: int | None = None,
    estado: EstadoAveria | None = None,
    prioridad: Prioridad | None = None,
    conexion=Depends(obtener_conexion),
):
    return averias.listar_averias(
        conexion, maquina_id=maquina_id, tecnico_id=tecnico_id, estado=estado, prioridad=prioridad
    )


@router.get("/{id_averia}")
def ver(id_averia: int, conexion=Depends(obtener_conexion)):
    return averias.obtener_averia(conexion, id_averia)


@router.post("", status_code=201)
def abrir(datos: AveriaEntrada, conexion=Depends(obtener_conexion)):
    return averias.abrir_averia(conexion, datos.model_dump(mode="json"))


@router.post("/{id_averia}/asignar")
def asignar(id_averia: int, datos: AsignacionEntrada, conexion=Depends(obtener_conexion)):
    return averias.asignar_averia(conexion, id_averia, datos.tecnico_id)


@router.post("/{id_averia}/iniciar")
def iniciar(id_averia: int, conexion=Depends(obtener_conexion)):
    return averias.iniciar_averia(conexion, id_averia)


@router.post("/{id_averia}/resolver")
def resolver(id_averia: int, datos: ResolucionEntrada, conexion=Depends(obtener_conexion)):
    return averias.resolver_averia(conexion, id_averia, datos.model_dump(mode="json"))


@router.post("/{id_averia}/cerrar")
def cerrar(id_averia: int, datos: ValidacionEntrada, conexion=Depends(obtener_conexion)):
    return averias.cerrar_averia(conexion, id_averia, datos.responsable_id)


@router.post("/{id_averia}/devolver")
def devolver(id_averia: int, datos: ValidacionEntrada, conexion=Depends(obtener_conexion)):
    return averias.devolver_averia(conexion, id_averia, datos.responsable_id)
