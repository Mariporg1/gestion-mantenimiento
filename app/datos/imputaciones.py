"""Consultas de horas imputadas: listado con nombres y totales agrupados."""


def listar_de_averia(conexion, id_averia):
    consulta = """
        SELECT imputaciones.*, personas.nombre || ' ' || personas.apellidos AS tecnico,
               ROUND(imputaciones.horas * COALESCE(imputaciones.coste_hora, personas.coste_hora), 2) AS coste
        FROM imputaciones
        JOIN personas ON personas.id = imputaciones.tecnico_id
        WHERE averia_id = ?
        ORDER BY fecha, imputaciones.id
    """
    return [dict(fila) for fila in conexion.execute(consulta, [id_averia])]


def horas_por_maquina(conexion):
    # vista_averias ya trae las horas y el coste de cada avería: aquí solo se suman por máquina.
    consulta = """
        SELECT maquinas.id, maquinas.codigo, maquinas.nombre,
               COUNT(vista_averias.id) AS averias,
               COALESCE(SUM(vista_averias.horas_totales), 0) AS horas,
               ROUND(COALESCE(SUM(vista_averias.coste_total), 0), 2) AS coste
        FROM maquinas
        LEFT JOIN vista_averias ON vista_averias.maquina_id = maquinas.id
        GROUP BY maquinas.id
        ORDER BY horas DESC, maquinas.codigo
    """
    return [dict(fila) for fila in conexion.execute(consulta)]


def horas_por_tecnico(conexion):
    consulta = """
        SELECT personas.id, personas.nombre || ' ' || personas.apellidos AS tecnico,
               COUNT(DISTINCT imputaciones.averia_id) AS averias,
               COALESCE(SUM(imputaciones.horas), 0) AS horas,
               ROUND(COALESCE(SUM(imputaciones.horas
                     * COALESCE(imputaciones.coste_hora, personas.coste_hora)), 0), 2) AS coste
        FROM personas
        LEFT JOIN imputaciones ON imputaciones.tecnico_id = personas.id
        WHERE personas.rol = 'Técnico'
        GROUP BY personas.id
        ORDER BY horas DESC, tecnico
    """
    return [dict(fila) for fila in conexion.execute(consulta)]
