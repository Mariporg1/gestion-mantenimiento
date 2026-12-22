"""Consultas propias de las averías, que no encajan en las funciones comunes."""

from app.datos.conexion import normalizar

# Una avería está pendiente hasta que se resuelve.
PENDIENTE = "estado IN ('Abierta', 'Asignada', 'En curso')"


def contar(conexion, condicion, valor):
    consulta = f"SELECT COUNT(*) FROM averias WHERE {PENDIENTE} AND {condicion}"
    return conexion.execute(consulta, [valor]).fetchone()[0]


def contar_pendientes_de_maquina(conexion, id_maquina):
    return contar(conexion, "maquina_id = ?", id_maquina)


def contar_paradas_de_maquina(conexion, id_maquina):
    return contar(conexion, "maquina_parada = 1 AND maquina_id = ?", id_maquina)


def contar_pendientes_de_tecnico(conexion, id_persona):
    return contar(conexion, "tecnico_id = ?", id_persona)


def siguiente_numero(conexion, anio):
    """Devuelve el número siguiente del año: AV-2026-0001, AV-2026-0002..."""
    prefijo = f"AV-{anio}-"
    ultimo = conexion.execute(
        "SELECT MAX(CAST(SUBSTR(numero, 9) AS INTEGER)) FROM averias WHERE numero LIKE ?",
        [prefijo + "%"],
    ).fetchone()[0]
    return f"{prefijo}{(ultimo or 0) + 1:04d}"


# Todo el texto en el que busca el buscador del histórico, unido en una sola cadena.
TEXTO_AVERIA = """normalizar(
    titulo || ' ' || sintoma || ' ' || COALESCE(causa_raiz, '') || ' ' || COALESCE(solucion, '')
    || ' ' || COALESCE(recomendacion_preventiva, '') || ' ' || maquina_codigo || ' ' || maquina_nombre
)"""


def escapar_comodines(palabra):
    """Que un % o un _ escrito por el usuario se busque tal cual y no como comodín de LIKE."""
    return palabra.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def buscar_historico(conexion, texto, filtros, solo_resueltas):
    """Averías que contienen todas las palabras del texto, en cualquier orden y campo."""
    condiciones = []
    valores = []
    for palabra in normalizar(texto).split():
        condiciones.append(f"{TEXTO_AVERIA} LIKE ? ESCAPE '\\'")
        valores.append(f"%{escapar_comodines(palabra)}%")
    for columna, valor in filtros.items():
        if valor is not None:
            condiciones.append(f"{columna} = ?")
            valores.append(valor)
    if solo_resueltas:
        condiciones.append("estado IN ('Resuelta', 'Cerrada')")
    consulta = "SELECT * FROM vista_averias"
    if condiciones:
        consulta += " WHERE " + " AND ".join(condiciones)
    consulta += " ORDER BY fecha_deteccion DESC, id DESC"
    return [dict(fila) for fila in conexion.execute(consulta, valores)]


def resueltas_de_maquina_o_tipo(conexion, id_maquina, tipo_maquina):
    """Averías resueltas o cerradas de esa máquina o de otras del mismo tipo, de la más reciente a la más antigua."""
    consulta = """
        SELECT * FROM vista_averias
        WHERE estado IN ('Resuelta', 'Cerrada') AND (maquina_id = ? OR maquina_tipo = ?)
        ORDER BY fecha_deteccion DESC, id DESC
    """
    return [dict(fila) for fila in conexion.execute(consulta, [id_maquina, tipo_maquina])]
