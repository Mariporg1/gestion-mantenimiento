"""Punto de entrada de la aplicación."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.datos.conexion import crear_tablas
from app.datos_ejemplo import cargar_si_esta_vacia
from app.errores import ErrorNegocio
from app.rutas import adjuntos, averias, imputaciones, indicadores, maquinas, personas

CARPETA_WEB = Path(__file__).parent / "web"

# Traducción de los errores de validación de Pydantic más habituales.
MENSAJES = {
    "missing": "es obligatorio",
    "string_too_short": "no puede estar vacío",
    "string_type": "es obligatorio",
    "literal_error": "no es un valor permitido",
    "int_parsing": "debe ser un número entero",
    "int_type": "es obligatorio",
    "float_parsing": "debe ser un número",
    "greater_than": "debe ser mayor que {gt}",
    "less_than_equal": "debe ser como mucho {le}",
    "date_from_datetime_parsing": "no es una fecha válida",
    "date_parsing": "no es una fecha válida",
    "datetime_from_date_parsing": "no es una fecha y hora válidas",
    "datetime_parsing": "no es una fecha y hora válidas",
}


@asynccontextmanager
async def al_arrancar(app):
    crear_tablas()
    # Con DATOS_EJEMPLO=1 (lo pone docker-compose.yml) la primera vez arranca con datos de prueba.
    if os.getenv("DATOS_EJEMPLO") == "1":
        cargar_si_esta_vacia()
    yield


app = FastAPI(title="Gestión de mantenimiento", lifespan=al_arrancar)
app.include_router(maquinas.router)
app.include_router(personas.router)
app.include_router(averias.router)
app.include_router(imputaciones.router)
app.include_router(adjuntos.router)
app.include_router(indicadores.router)
app.mount("/web", StaticFiles(directory=CARPETA_WEB), name="web")


@app.middleware("http")
async def revalidar_web(peticion, siguiente):
    """Que el navegador pregunte siempre si la web ha cambiado, para no usar una versión vieja."""
    respuesta = await siguiente(peticion)
    if peticion.url.path == "/" or peticion.url.path.startswith("/web/"):
        respuesta.headers["Cache-Control"] = "no-cache"
    return respuesta


@app.get("/", include_in_schema=False)
def inicio():
    return FileResponse(CARPETA_WEB / "index.html")


@app.exception_handler(ErrorNegocio)
def responder_error(peticion, error):
    return JSONResponse(status_code=error.codigo_http, content={"detail": str(error)})


def traducir(error):
    """Convierte un error de Pydantic en un mensaje en español que se pueda leer."""
    # Un desplegable o una casilla obligatoria que se deja vacía llega como null.
    if error.get("input", "") is None:
        return "es obligatorio"
    plantilla = MENSAJES.get(error["type"])
    if plantilla:
        return plantilla.format(**error.get("ctx", {}))
    if "email" in error["msg"]:
        return "no es un correo válido"
    if error["type"] == "value_error":
        # Los errores de nuestros validadores llegan como "Value error, <mensaje>".
        return str(error["ctx"]["error"])
    return error["msg"]


@app.exception_handler(RequestValidationError)
def responder_validacion(peticion, error):
    """Responde 422 con un mensaje por campo, para mostrarlo junto a cada casilla del formulario."""
    campos = {}
    for detalle in error.errors():
        # La ubicación es, por ejemplo, ("body", "causa_raiz") o ("body", "repuestos", 0, "cantidad").
        nombre = ".".join(str(parte) for parte in detalle["loc"][1:]) or "datos"
        campos.setdefault(nombre, traducir(detalle))
    resumen = "; ".join(f"{nombre.replace('_', ' ')}: {mensaje}" for nombre, mensaje in campos.items())
    return JSONResponse(status_code=422, content={"detail": resumen, "campos": campos})
