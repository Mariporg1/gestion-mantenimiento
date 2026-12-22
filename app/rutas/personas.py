"""Rutas de la API para las personas. Solo reciben la petición y llaman a la lógica."""

from fastapi import APIRouter, Depends

from app.datos.conexion import obtener_conexion
from app.esquemas import PersonaEntrada, RolPersona
from app.logica import personas

router = APIRouter(prefix="/api/personas", tags=["Personas"])


@router.get("")
def listar(
    rol: RolPersona | None = None,
    activo: bool | None = None,
    conexion=Depends(obtener_conexion),
):
    return personas.listar_personas(conexion, rol, activo)


@router.get("/{id_persona}")
def ver(id_persona: int, conexion=Depends(obtener_conexion)):
    return personas.obtener_persona(conexion, id_persona)


@router.post("", status_code=201)
def crear(datos: PersonaEntrada, conexion=Depends(obtener_conexion)):
    return personas.crear_persona(conexion, datos.model_dump(mode="json"))


@router.put("/{id_persona}")
def editar(id_persona: int, datos: PersonaEntrada, conexion=Depends(obtener_conexion)):
    return personas.editar_persona(conexion, id_persona, datos.model_dump(mode="json"))


@router.post("/{id_persona}/baja")
def dar_de_baja(id_persona: int, conexion=Depends(obtener_conexion)):
    return personas.dar_de_baja_persona(conexion, id_persona)


@router.post("/{id_persona}/reactivar")
def reactivar(id_persona: int, conexion=Depends(obtener_conexion)):
    return personas.reactivar_persona(conexion, id_persona)
