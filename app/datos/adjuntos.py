"""Consultas de los archivos adjuntos."""


def listar_de_averia(conexion, id_averia):
    # Sin la columna contenido: para pintar la lista no hace falta cargar los archivos enteros.
    consulta = """
        SELECT id, averia_id, nombre, tipo, LENGTH(contenido) AS bytes, fecha
        FROM adjuntos
        WHERE averia_id = ?
        ORDER BY id
    """
    return [dict(fila) for fila in conexion.execute(consulta, [id_averia])]
