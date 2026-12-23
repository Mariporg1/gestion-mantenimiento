"""Ruta de la API para el panel de indicadores."""

from fastapi import APIRouter, Depends

from app.datos.conexion import obtener_conexion
from app.logica import indicadores

router = APIRouter(prefix="/api/indicadores", tags=["Indicadores"])


@router.get("")
def ver(conexion=Depends(obtener_conexion)):
    return indicadores.calcular_indicadores(conexion)
