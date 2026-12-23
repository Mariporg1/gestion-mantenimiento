"""Indicadores de mantenimiento: MTTR, MTBF y averías pendientes por prioridad."""

from app.datos import indicadores as consultas

PRIORIDADES = ["Urgente", "Alta", "Media", "Baja"]


def media(total, cantidad):
    """Sin datos no hay media: devuelve None en lugar de un 0, que parecería un dato bueno."""
    if cantidad == 0:
        return None
    return round(total / cantidad, 2)


def calcular_indicadores(conexion):
    maquinas = consultas.tiempos_por_maquina(conexion)
    for maquina in maquinas:
        # Entre 3 averías hay 2 intervalos. Con una sola avería no hay ninguno.
        maquina["intervalos"] = max(maquina["averias"] - 1, 0)
        maquina["mttr_horas"] = media(maquina["horas_reparando"], maquina["resueltas"])
        maquina["mtbf_dias"] = media(maquina["dias_entre_averias"], maquina["intervalos"])

    pendientes = consultas.pendientes_por_prioridad(conexion)
    return {
        "mttr_horas": media(sumar(maquinas, "horas_reparando"), sumar(maquinas, "resueltas")),
        "mtbf_dias": media(sumar(maquinas, "dias_entre_averias"), sumar(maquinas, "intervalos")),
        "pendientes_por_prioridad": {nombre: pendientes.get(nombre, 0) for nombre in PRIORIDADES},
        "por_maquina": maquinas,
    }


def sumar(filas, campo):
    return sum(fila[campo] for fila in filas)
