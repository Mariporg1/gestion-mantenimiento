"""Consultas propias de las averías, que no encajan en las funciones comunes."""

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
