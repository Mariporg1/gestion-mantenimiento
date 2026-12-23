"""Consultas de los indicadores: tiempos de cada máquina y averías pendientes por prioridad."""

from app.datos.averias import PENDIENTE


def tiempos_por_maquina(conexion):
    """Horas que se tardó en reparar y días entre la primera avería y la última."""
    # julianday convierte una fecha en días. Las averías sin resolver no tienen fecha de
    # resolución, así que no cuentan como resueltas ni suman horas.
    consulta = """
        SELECT maquinas.id, maquinas.codigo, maquinas.nombre,
               COUNT(averias.id) AS averias,
               COUNT(averias.fecha_resolucion) AS resueltas,
               COALESCE(SUM(julianday(averias.fecha_resolucion)
                            - julianday(averias.fecha_deteccion)) * 24, 0) AS horas_reparando,
               COALESCE(julianday(MAX(averias.fecha_deteccion))
                        - julianday(MIN(averias.fecha_deteccion)), 0) AS dias_entre_averias
        FROM maquinas
        LEFT JOIN averias ON averias.maquina_id = maquinas.id
        GROUP BY maquinas.id
        ORDER BY averias DESC, maquinas.codigo
    """
    return [dict(fila) for fila in conexion.execute(consulta)]


def pendientes_por_prioridad(conexion):
    """Devuelve, por ejemplo, {"Urgente": 1, "Media": 2}: solo las prioridades que tienen alguna."""
    consulta = f"SELECT prioridad, COUNT(*) FROM averias WHERE {PENDIENTE} GROUP BY prioridad"
    return dict(tuple(fila) for fila in conexion.execute(consulta))
