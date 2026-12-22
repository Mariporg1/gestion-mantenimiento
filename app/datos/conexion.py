"""Conexión con SQLite y funciones comunes a todas las tablas."""

import os
import sqlite3
import unicodedata
from pathlib import Path

RUTA_ESQUEMA = Path(__file__).parents[2] / "sql" / "schema.sql"


def normalizar(texto):
    """Pasa a minúsculas y quita las tildes, para buscar "hidráulica" escribiendo "HIDRAULICA"."""
    separado = unicodedata.normalize("NFD", (texto or "").lower())
    return "".join(letra for letra in separado if not unicodedata.combining(letra))


def abrir_conexion():
    ruta = os.getenv("RUTA_BD", "mantenimiento.db")
    # FastAPI puede abrir y usar la conexión desde hilos distintos dentro de una petición.
    conexion = sqlite3.connect(ruta, check_same_thread=False)
    # Permite leer las columnas por su nombre: fila["codigo"].
    conexion.row_factory = sqlite3.Row
    # SQLite no comprueba las claves foráneas si no se activa en cada conexión.
    conexion.execute("PRAGMA foreign_keys = ON")
    # Permite usar normalizar() dentro de las consultas SQL.
    conexion.create_function("normalizar", 1, normalizar, deterministic=True)
    return conexion


def obtener_conexion():
    """Da una conexión a cada petición y la cierra al terminar."""
    conexion = abrir_conexion()
    try:
        yield conexion
    finally:
        conexion.close()


# Columnas añadidas al esquema después de la primera versión: (tabla, columna, definición).
COLUMNAS_NUEVAS = [
    ("averias", "averia_relacionada_id", "INTEGER REFERENCES averias (id)"),
    ("repuestos", "precio_unitario", "REAL"),
    ("imputaciones", "coste_hora", "REAL"),
]


def anadir_columnas_nuevas(conexion):
    """Pone al día una base de datos creada con una versión anterior del esquema.

    CREATE TABLE IF NOT EXISTS no toca una tabla que ya existe, así que las columnas añadidas
    después se crean aquí. En una base de datos nueva no hace nada.
    """
    for tabla, columna, definicion in COLUMNAS_NUEVAS:
        columnas = [fila["name"] for fila in conexion.execute(f"PRAGMA table_info({tabla})")]
        if columnas and columna not in columnas:
            conexion.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} {definicion}")


def crear_tablas():
    conexion = abrir_conexion()
    try:
        anadir_columnas_nuevas(conexion)
        conexion.executescript(RUTA_ESQUEMA.read_text(encoding="utf-8"))
    finally:
        conexion.close()


# En las funciones siguientes los valores viajan siempre como parámetros (?).
# Los nombres de tabla y columna los pone nuestro código, nunca el usuario.


def buscar(conexion, tabla, filtros, orden="id"):
    """Devuelve las filas que cumplen los filtros; ignora los que valen None."""
    usados = {columna: valor for columna, valor in filtros.items() if valor is not None}
    consulta = f"SELECT * FROM {tabla}"
    if usados:
        consulta += " WHERE " + " AND ".join(f"{columna} = ?" for columna in usados)
    filas = conexion.execute(f"{consulta} ORDER BY {orden}", list(usados.values()))
    return [dict(fila) for fila in filas]


def buscar_uno(conexion, tabla, filtros):
    filas = buscar(conexion, tabla, filtros)
    return filas[0] if filas else None


def insertar(conexion, tabla, datos):
    columnas = ", ".join(datos)
    huecos = ", ".join("?" for _ in datos)
    cursor = conexion.execute(
        f"INSERT INTO {tabla} ({columnas}) VALUES ({huecos})", list(datos.values())
    )
    return cursor.lastrowid


def actualizar(conexion, tabla, id_fila, datos):
    asignaciones = ", ".join(f"{columna} = ?" for columna in datos)
    conexion.execute(
        f"UPDATE {tabla} SET {asignaciones} WHERE id = ?", [*datos.values(), id_fila]
    )


def borrar(conexion, tabla, columna, valor):
    conexion.execute(f"DELETE FROM {tabla} WHERE {columna} = ?", [valor])
