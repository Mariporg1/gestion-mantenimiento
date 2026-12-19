"""Punto de entrada de la aplicación."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.datos.conexion import crear_tablas
from app.errores import ErrorNegocio
from app.rutas import averias, imputaciones, maquinas, personas


@asynccontextmanager
async def al_arrancar(app):
    crear_tablas()
    yield


app = FastAPI(title="Gestión de mantenimiento", lifespan=al_arrancar)
app.include_router(maquinas.router)
app.include_router(personas.router)
app.include_router(averias.router)
app.include_router(imputaciones.router)


@app.exception_handler(ErrorNegocio)
def responder_error(peticion, error):
    return JSONResponse(status_code=error.codigo_http, content={"detail": str(error)})
