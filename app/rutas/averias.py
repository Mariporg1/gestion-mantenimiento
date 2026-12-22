"""Rutas de la API para las averías. Cada cambio de estado tiene su propia ruta."""

from fastapi import APIRouter, Depends

from app.datos.conexion import obtener_conexion
from app.esquemas import (
    AsignacionEntrada,
    AveriaEntrada,
    CorreccionAveria,
    EstadoAveria,
    Prioridad,
    ResolucionEntrada,
    TipoFallo,
    TipoMaquina,
    ValidacionEntrada,
)
from app.logica import averias, sugerencias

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


# Va antes de "/{id_averia}": si no, FastAPI intentaría leer "buscar" como un número.
@router.get("/buscar")
def buscar(
    texto: str = "",
    maquina_id: int | None = None,
    tipo_maquina: TipoMaquina | None = None,
    tipo_fallo: TipoFallo | None = None,
    solo_resueltas: bool = True,
    conexion=Depends(obtener_conexion),
):
    filtros = {"maquina_id": maquina_id, "maquina_tipo": tipo_maquina, "tipo_fallo": tipo_fallo}
    return averias.buscar_en_historico(conexion, texto, filtros, solo_resueltas)


# También va antes de "/{id_averia}".
@router.get("/sugerencias")
def sugerir(
    maquina_id: int,
    texto: str = "",
    tipo_fallo: TipoFallo | None = None,
    conexion=Depends(obtener_conexion),
):
    """Averías pasadas parecidas, con su solución, para quien está abriendo una avería nueva."""
    return sugerencias.sugerir_soluciones(conexion, maquina_id, texto, tipo_fallo)


@router.get("/{id_averia}")
def ver(id_averia: int, conexion=Depends(obtener_conexion)):
    return averias.obtener_averia(conexion, id_averia)


@router.post("", status_code=201)
def abrir(datos: AveriaEntrada, conexion=Depends(obtener_conexion)):
    return averias.abrir_averia(conexion, datos.model_dump(mode="json"))


@router.put("/{id_averia}")
def corregir(id_averia: int, datos: CorreccionAveria, conexion=Depends(obtener_conexion)):
    return averias.corregir_averia(conexion, id_averia, datos.model_dump(mode="json"))


@router.post("/{id_averia}/asignar")
def asignar(id_averia: int, datos: AsignacionEntrada, conexion=Depends(obtener_conexion)):
    return averias.asignar_averia(conexion, id_averia, datos.tecnico_id)


@router.post("/{id_averia}/iniciar")
def iniciar(id_averia: int, conexion=Depends(obtener_conexion)):
    return averias.iniciar_averia(conexion, id_averia)


@router.post("/{id_averia}/resolver")
def resolver(id_averia: int, datos: ResolucionEntrada, conexion=Depends(obtener_conexion)):
    return averias.resolver_averia(conexion, id_averia, datos.model_dump(mode="json"))


@router.post("/{id_averia}/deshacer")
def deshacer(id_averia: int, conexion=Depends(obtener_conexion)):
    return averias.deshacer_paso(conexion, id_averia)


@router.post("/{id_averia}/cerrar")
def cerrar(id_averia: int, datos: ValidacionEntrada, conexion=Depends(obtener_conexion)):
    return averias.cerrar_averia(conexion, id_averia, datos.responsable_id)


@router.post("/{id_averia}/devolver")
def devolver(id_averia: int, datos: ValidacionEntrada, conexion=Depends(obtener_conexion)):
    return averias.devolver_averia(conexion, id_averia, datos.responsable_id)
