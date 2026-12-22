"""Reglas de negocio de las averías: apertura y ciclo de vida."""

from datetime import datetime

from app.datos.averias import buscar_historico, contar_paradas_de_maquina, siguiente_numero
from app.datos.conexion import actualizar, borrar, buscar, buscar_uno, insertar
from app.errores import Conflicto, NoEncontrado
from app.logica.maquinas import obtener_maquina
from app.logica.personas import obtener_persona

TABLA = "averias"
VISTA = "vista_averias"

# A qué estados se puede pasar desde cada uno.
# Al deshacer un paso, la avería vuelve a este estado. Una avería cerrada ya no se deshace.
ESTADO_ANTERIOR = {"Asignada": "Abierta", "En curso": "Asignada", "Resuelta": "En curso"}

TRANSICIONES = {
    "Abierta": ["Asignada"],
    # De Asignada a Asignada: cambiar de técnico. De Asignada a Abierta: deshacer la asignación.
    "Asignada": ["Abierta", "Asignada", "En curso"],
    # De En curso a Asignada: pasar el trabajo a otro técnico.
    "En curso": ["Asignada", "Resuelta"],
    # De Resuelta a En curso: el responsable no da por buena la solución, o se deshace la resolución.
    "Resuelta": ["En curso", "Cerrada"],
    "Cerrada": [],
}


def ahora():
    return datetime.now().isoformat(timespec="seconds")


def listar_averias(conexion, **filtros):
    return buscar(conexion, VISTA, filtros, orden="fecha_deteccion DESC, id DESC")


def obtener_averia(conexion, id_averia):
    averia = buscar_uno(conexion, VISTA, {"id": id_averia})
    if averia is None:
        raise NoEncontrado("La avería no existe")
    averia["repuestos"] = buscar(conexion, "repuestos", {"averia_id": id_averia})
    # Las averías que se abrieron más tarde enlazadas a esta.
    averia["posteriores"] = buscar(conexion, VISTA, {"averia_relacionada_id": id_averia}, orden="id")
    return averia


def buscar_en_historico(conexion, texto, filtros, solo_resueltas=True):
    return buscar_historico(conexion, texto, filtros, solo_resueltas)


def historial_de_maquina(conexion, id_maquina):
    """Ficha de la máquina con todas sus averías y sus totales."""
    maquina = obtener_maquina(conexion, id_maquina)
    averias = listar_averias(conexion, maquina_id=id_maquina)
    paradas = [averia["tiempo_parada_horas"] or 0 for averia in averias]
    return {
        **maquina,
        "averias": averias,
        "horas_totales": sum(averia["horas_totales"] for averia in averias),
        "tiempo_parada_total": round(sum(paradas), 2),
        "coste_total": round(sum(averia["coste_total"] for averia in averias), 2),
    }


def obtener_persona_activa(conexion, id_persona, rol=None):
    """Devuelve la persona si está activa y, cuando se indica, tiene ese rol."""
    persona = obtener_persona(conexion, id_persona)
    nombre = f"{persona['nombre']} {persona['apellidos']}"
    if not persona["activo"]:
        raise Conflicto(f"{nombre} está de baja")
    if rol and persona["rol"] != rol:
        raise Conflicto(f"{nombre} no tiene el rol {rol}")
    return persona


def actualizar_estado_maquina(conexion, id_maquina):
    """La máquina está en avería mientras le quede alguna avería pendiente que la pare."""
    maquina = obtener_maquina(conexion, id_maquina)
    if maquina["estado"] == "De baja":
        return
    if contar_paradas_de_maquina(conexion, id_maquina) > 0:
        estado = "En avería"
    elif maquina["estado"] == "En avería":
        estado = "Operativa"
    else:
        estado = maquina["estado"]
    actualizar(conexion, "maquinas", id_maquina, {"estado": estado})


def comprobar_relacionada(conexion, id_relacionada, id_maquina, id_propio=None):
    """La avería relacionada tiene que existir, ser de la misma máquina y ser anterior."""
    if id_relacionada is None:
        return
    previa = buscar_uno(conexion, TABLA, {"id": id_relacionada})
    if previa is None:
        raise NoEncontrado("La avería relacionada no existe")
    if previa["maquina_id"] != id_maquina:
        raise Conflicto(f"La avería {previa['numero']} es de otra máquina")
    # Los números de avería crecen con el tiempo: una avería anterior tiene un id menor.
    if id_propio is not None and previa["id"] >= id_propio:
        raise Conflicto("Solo se puede enlazar con una avería anterior")


def abrir_averia(conexion, datos):
    maquina = obtener_maquina(conexion, datos["maquina_id"])
    obtener_persona_activa(conexion, datos["reportada_por_id"])
    if maquina["estado"] == "De baja":
        raise Conflicto("No se puede abrir una avería en una máquina de baja")
    comprobar_relacionada(conexion, datos["averia_relacionada_id"], maquina["id"])
    puesta_en_marcha = maquina["fecha_puesta_en_marcha"]
    # Las fechas ISO se pueden comparar como texto. [:10] se queda solo con el día.
    if puesta_en_marcha and datos["fecha_deteccion"][:10] < puesta_en_marcha:
        raise Conflicto("La avería no puede ser anterior a la puesta en marcha de la máquina")
    with conexion:
        # Bloquea la escritura para que dos averías a la vez no reciban el mismo número.
        conexion.execute("BEGIN IMMEDIATE")
        numero = siguiente_numero(conexion, datetime.now().year)
        id_averia = insertar(conexion, TABLA, {**datos, "numero": numero})
        actualizar_estado_maquina(conexion, maquina["id"])
    return obtener_averia(conexion, id_averia)


def corregir_averia(conexion, id_averia, datos):
    """Corrige lo que se apuntó mal al abrirla. Una avería cerrada ya está validada y no cambia."""
    averia = obtener_averia(conexion, id_averia)
    if averia["estado"] == "Cerrada":
        raise Conflicto("Una avería cerrada no se puede corregir")
    comprobar_relacionada(conexion, datos["averia_relacionada_id"], averia["maquina_id"], id_propio=id_averia)
    with conexion:
        actualizar(conexion, TABLA, id_averia, datos)
        # Si cambia "¿máquina parada?", el estado de la máquina tiene que seguirlo.
        actualizar_estado_maquina(conexion, averia["maquina_id"])
    return obtener_averia(conexion, id_averia)


def comprobar_transicion(averia, estado_nuevo):
    if estado_nuevo not in TRANSICIONES[averia["estado"]]:
        raise Conflicto(f"Una avería {averia['estado']} no puede pasar a {estado_nuevo}")


def deshacer_paso(conexion, id_averia):
    """Devuelve la avería a su estado anterior cuando se pulsó un paso por error."""
    averia = obtener_averia(conexion, id_averia)
    anterior = ESTADO_ANTERIOR.get(averia["estado"])
    if anterior is None:
        raise Conflicto(f"Una avería {averia['estado']} no tiene un paso que deshacer")
    cambios = {}
    if anterior == "Abierta":
        # Si alguien ya ha imputado horas, la avería no puede quedarse sin técnico.
        if averia["horas_totales"] > 0:
            raise Conflicto("Ya tiene horas imputadas: bórralas antes de quitar el técnico")
        cambios["tecnico_id"] = None
    if anterior == "En curso":
        # La causa y la solución se conservan para corregirlas.
        cambios["fecha_resolucion"] = None
    return cambiar_estado(conexion, id_averia, anterior, cambios)


def comprobar_estado_actual(conexion, id_averia, estado):
    """A En curso se llega al iniciar y al devolver: cada acción exige su estado de partida."""
    averia = obtener_averia(conexion, id_averia)
    if averia["estado"] != estado:
        raise Conflicto(f"La avería está {averia['estado']} y debería estar {estado}")


def cambiar_estado(conexion, id_averia, estado_nuevo, datos=None, repuestos=None):
    """Único sitio donde cambia el estado de una avería. Guarda todo o no guarda nada."""
    averia = obtener_averia(conexion, id_averia)
    comprobar_transicion(averia, estado_nuevo)
    with conexion:
        actualizar(conexion, TABLA, id_averia, {**(datos or {}), "estado": estado_nuevo})
        if repuestos is not None:
            guardar_repuestos(conexion, id_averia, repuestos)
        actualizar_estado_maquina(conexion, averia["maquina_id"])
    return obtener_averia(conexion, id_averia)


def guardar_repuestos(conexion, id_averia, repuestos):
    """Sustituye la lista anterior, por si la avería se resuelve por segunda vez."""
    borrar(conexion, "repuestos", "averia_id", id_averia)
    for repuesto in repuestos:
        insertar(conexion, "repuestos", {**repuesto, "averia_id": id_averia})


def asignar_averia(conexion, id_averia, id_tecnico):
    obtener_persona_activa(conexion, id_tecnico, rol="Técnico")
    return cambiar_estado(conexion, id_averia, "Asignada", {"tecnico_id": id_tecnico})


def iniciar_averia(conexion, id_averia):
    comprobar_estado_actual(conexion, id_averia, "Asignada")
    return cambiar_estado(conexion, id_averia, "En curso")


def resolver_averia(conexion, id_averia, datos):
    repuestos = datos["repuestos"]
    resolucion = {campo: valor for campo, valor in datos.items() if campo != "repuestos"}
    resolucion["fecha_resolucion"] = ahora()
    return cambiar_estado(conexion, id_averia, "Resuelta", resolucion, repuestos)


def cerrar_averia(conexion, id_averia, id_responsable):
    obtener_persona_activa(conexion, id_responsable, rol="Responsable")
    cierre = {"validada_por_id": id_responsable, "fecha_cierre": ahora()}
    return cambiar_estado(conexion, id_averia, "Cerrada", cierre)


def devolver_averia(conexion, id_averia, id_responsable):
    """El responsable no valida la solución. La causa y la solución se conservan para corregirlas."""
    obtener_persona_activa(conexion, id_responsable, rol="Responsable")
    comprobar_estado_actual(conexion, id_averia, "Resuelta")
    return cambiar_estado(conexion, id_averia, "En curso", {"fecha_resolucion": None})
