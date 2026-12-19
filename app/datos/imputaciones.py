"""Consultas de horas imputadas: listado con nombres y totales agrupados."""


def listar_de_averia(conexion, id_averia):
    consulta = """
        SELECT imputaciones.*, personas.nombre || ' ' || personas.apellidos AS tecnico
        FROM imputaciones
        JOIN personas ON personas.id = imputaciones.tecnico_id
        WHERE averia_id = ?
        ORDER BY fecha, imputaciones.id
    """
    return [dict(fila) for fila in conexion.execute(consulta, [id_averia])]


def horas_por_maquina(conexion):
    consulta = """
        SELECT maquinas.id, maquinas.codigo, maquinas.nombre,
               COUNT(DISTINCT averias.id) AS averias,
               COALESCE(SUM(imputaciones.horas), 0) AS horas
        FROM maquinas
        LEFT JOIN averias ON averias.maquina_id = maquinas.id
        LEFT JOIN imputaciones ON imputaciones.averia_id = averias.id
        GROUP BY maquinas.id
        ORDER BY horas DESC, maquinas.codigo
    """
    return [dict(fila) for fila in conexion.execute(consulta)]


def horas_por_tecnico(conexion):
    consulta = """
        SELECT personas.id, personas.nombre || ' ' || personas.apellidos AS tecnico,
               COUNT(DISTINCT imputaciones.averia_id) AS averias,
               COALESCE(SUM(imputaciones.horas), 0) AS horas
        FROM personas
        LEFT JOIN imputaciones ON imputaciones.tecnico_id = personas.id
        WHERE personas.rol = 'Técnico'
        GROUP BY personas.id
        ORDER BY horas DESC, tecnico
    """
    return [dict(fila) for fila in conexion.execute(consulta)]
