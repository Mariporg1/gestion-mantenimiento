"""Rutas de la API para las máquinas. Solo reciben la petición y llaman a la lógica."""

from fastapi import APIRouter, Depends

from app.datos.conexion import obtener_conexion
from app.esquemas import EstadoMaquina, MaquinaEntrada, TipoMaquina
from app.logica import averias, exportacion, maquinas
from app.rutas.descargas import responder_archivo

TIPO_EXCEL = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

router = APIRouter(prefix="/api/maquinas", tags=["Máquinas"])


@router.get("")
def listar(
    estado: EstadoMaquina | None = None,
    tipo: TipoMaquina | None = None,
    ubicacion: str | None = None,
    conexion=Depends(obtener_conexion),
):
    return maquinas.listar_maquinas(conexion, estado, tipo, ubicacion)


@router.get("/{id_maquina}")
def ver(id_maquina: int, conexion=Depends(obtener_conexion)):
    return maquinas.obtener_maquina(conexion, id_maquina)


@router.get("/{id_maquina}/historial")
def historial(id_maquina: int, conexion=Depends(obtener_conexion)):
    return averias.historial_de_maquina(conexion, id_maquina)


@router.get("/{id_maquina}/excel")
def exportar(id_maquina: int, conexion=Depends(obtener_conexion)):
    datos = averias.historial_de_maquina(conexion, id_maquina)
    archivo = exportacion.historial_en_excel(datos)
    return responder_archivo(archivo, TIPO_EXCEL, f"historial_{datos['codigo']}.xlsx")


@router.post("", status_code=201)
def crear(datos: MaquinaEntrada, conexion=Depends(obtener_conexion)):
    return maquinas.crear_maquina(conexion, datos.model_dump(mode="json"))


@router.put("/{id_maquina}")
def editar(id_maquina: int, datos: MaquinaEntrada, conexion=Depends(obtener_conexion)):
    return maquinas.editar_maquina(conexion, id_maquina, datos.model_dump(mode="json"))


@router.post("/{id_maquina}/baja")
def dar_de_baja(id_maquina: int, conexion=Depends(obtener_conexion)):
    return maquinas.dar_de_baja_maquina(conexion, id_maquina)


@router.post("/{id_maquina}/reactivar")
def reactivar(id_maquina: int, conexion=Depends(obtener_conexion)):
    return maquinas.reactivar_maquina(conexion, id_maquina)
