# Gestión de mantenimiento

Aplicación web de mantenimiento correctivo: registra máquinas y personas, sigue cada avería desde
que se abre hasta que se cierra y guarda la causa y la solución para poder consultarlas después.

> En desarrollo. Funciona la API de máquinas y personas. Faltan averías, horas, buscador e interfaz web.

## Arranque en local

Hace falta Python 3.11 o superior. En Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --reload
```

En Linux o macOS se usa `python3` y `.venv/bin/python`.

La documentación de la API, desde la que se puede probar, está en http://localhost:8000/docs.

Tests: `.venv\Scripts\python -m pytest`

## Estructura

| Carpeta | Contenido |
|---|---|
| `app/rutas` | Reciben la petición HTTP y llaman a la lógica |
| `app/logica` | Reglas de negocio |
| `app/datos` | Conexión y consultas a la base de datos |
| `app/esquemas.py` | Validación de los datos de entrada |
| `sql/schema.sql` | Tablas de la base de datos |
| `tests` | Tests automatizados |

## Stack

- **FastAPI:** valida los datos de entrada y genera la documentación de la API.
- **SQLite:** es relacional y no necesita instalar un servidor.
- **SQL directo, sin ORM:** el proyecto es pequeño y así hay una capa menos. Las operaciones comunes
  están en `app/datos/conexion.py` para no repetirlas.

## Decisiones y supuestos

- **Fabricante y modelo** son dos campos, para poder filtrar por cada uno.
- **Las máquinas y las personas no se borran**, se marcan de baja para conservar su historial.
- **«En avería» no se puede poner ni quitar a mano**, dependerá de las averías de la máquina.
- **La fecha de puesta en marcha** no puede ser futura.
- **Los repuestos** tienen su propia tabla, porque una avería puede usar varios.
- **Los totales de horas y el tiempo de parada** no se guardan, se calcularán a partir de los datos.

## Uso de IA

Este proyecto se hace con ayuda de Claude. Hasta ahora, Claude ha escrito la estructura, el esquema
de la base de datos, las API de máquinas y personas y sus tests, según un plan acordado conmigo.
Yo reviso, integro y pruebo cada parte.
