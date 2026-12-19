"""Rutas de la API para imputar horas y consultar los totales."""

from fastapi import APIRouter, Depends

from app.datos import imputaciones as consultas
from app.datos.conexion import obtener_conexion
from app.esquemas import ImputacionEntrada
from app.logica import imputaciones

router = APIRouter(prefix="/api", tags=["Horas"])


@router.get("/averias/{id_averia}/imputaciones")
def listar(id_averia: int, conexion=Depends(obtener_conexion)):
    return imputaciones.listar_imputaciones(conexion, id_averia)


@router.post("/averias/{id_averia}/imputaciones", status_code=201)
def imputar(id_averia: int, datos: ImputacionEntrada, conexion=Depends(obtener_conexion)):
    return imputaciones.imputar_horas(conexion, id_averia, datos.model_dump(mode="json"))


@router.delete("/averias/{id_averia}/imputaciones/{id_imputacion}", status_code=204)
def borrar(id_averia: int, id_imputacion: int, conexion=Depends(obtener_conexion)):
    imputaciones.borrar_imputacion(conexion, id_averia, id_imputacion)


@router.get("/horas/por-maquina")
def por_maquina(conexion=Depends(obtener_conexion)):
    return consultas.horas_por_maquina(conexion)


@router.get("/horas/por-tecnico")
def por_tecnico(conexion=Depends(obtener_conexion)):
    return consultas.horas_por_tecnico(conexion)
