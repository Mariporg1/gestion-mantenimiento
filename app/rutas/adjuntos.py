"""Rutas de la API para las fotos y documentos de una avería."""

from fastapi import APIRouter, Depends, UploadFile

from app.datos.conexion import obtener_conexion
from app.logica import adjuntos
from app.rutas.descargas import responder_archivo

router = APIRouter(prefix="/api/averias/{id_averia}/adjuntos", tags=["Adjuntos"])


@router.get("")
def listar(id_averia: int, conexion=Depends(obtener_conexion)):
    return adjuntos.listar_adjuntos(conexion, id_averia)


@router.post("", status_code=201)
def subir(id_averia: int, archivo: UploadFile, conexion=Depends(obtener_conexion)):
    # Lee solo un byte más del máximo: basta para saber que se pasa, sin cargar un archivo enorme.
    contenido = archivo.file.read(adjuntos.BYTES_MAXIMOS + 1)
    return adjuntos.adjuntar(conexion, id_averia, archivo.filename, contenido)


@router.get("/{id_adjunto}")
def ver(id_averia: int, id_adjunto: int, conexion=Depends(obtener_conexion)):
    adjunto = adjuntos.obtener_adjunto(conexion, id_averia, id_adjunto)
    return responder_archivo(adjunto["contenido"], adjunto["tipo"], adjunto["nombre"], "inline")


@router.delete("/{id_adjunto}", status_code=204)
def borrar(id_averia: int, id_adjunto: int, conexion=Depends(obtener_conexion)):
    adjuntos.borrar_adjunto(conexion, id_averia, id_adjunto)
