# Gestión de mantenimiento

Aplicación web de mantenimiento correctivo: registra máquinas y personas, sigue cada avería desde
que se abre hasta que se cierra y guarda la causa y la solución para poder consultarlas después.

> En desarrollo. Funciona toda la API: máquinas, personas, averías, horas y buscador. Falta la interfaz web.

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

- **Una máquina sigue «En avería» hasta que se resuelve la última avería que la para.** Después vuelve
  a «Operativa», también si antes estaba «Fuera de servicio».
- **No se puede dar de baja** una máquina con averías sin resolver ni un técnico que las tenga asignadas.
- **Los datos de detección no se editan** una vez abierta la avería, para conservar lo que se observó.
- **El responsable puede devolver una avería resuelta** si no valida la solución. La causa y la solución
  se conservan para corregirlas.
- **Las horas solo se imputan en averías asignadas o en curso**, por cualquier técnico activo, no solo
  el asignado, porque en una avería pueden trabajar varios. Una imputación se puede borrar para
  corregir un error mientras la avería siga en esos estados.
- **Cada imputación tiene como máximo 24 h** y su fecha no puede ser futura.
- **El buscador del histórico** encuentra las averías que contienen todas las palabras escritas, en
  cualquier campo de texto y sin distinguir mayúsculas ni tildes. Por defecto solo muestra averías
  resueltas o cerradas, que son las que tienen causa y solución.

## Ciclo de vida de una avería

```mermaid
stateDiagram-v2
    [*] --> Abierta
    Abierta --> Asignada: asignar técnico
    Asignada --> Asignada: cambiar de técnico
    Asignada --> EnCurso: iniciar
    EnCurso --> Asignada: cambiar de técnico
    EnCurso --> Resuelta: causa y solución
    Resuelta --> EnCurso: devolver
    Resuelta --> Cerrada: validar
    EnCurso: En curso
    Cerrada --> [*]
```

Estas transiciones están en `TRANSICIONES`, en `app/logica/averias.py`.

## Rutas principales de la API

| Ruta | Para qué sirve |
|---|---|
| `/api/maquinas`, `/api/personas` | Alta, edición, baja y listado con filtros |
| `/api/maquinas/{id}/historial` | Ficha de la máquina con todas sus averías y sus totales |
| `/api/averias` | Abrir y listar averías |
| `/api/averias/{id}/asignar`, `iniciar`, `resolver`, `cerrar`, `devolver` | Cambios de estado |
| `/api/averias/{id}/imputaciones` | Imputar, listar y borrar horas |
| `/api/averias/buscar` | Buscador del histórico |
| `/api/horas/por-maquina`, `/api/horas/por-tecnico` | Totales de horas |

## Uso de IA

Este proyecto se hace con ayuda de Claude. Hasta ahora, Claude ha escrito la estructura, el esquema
de la base de datos, toda la API (máquinas, personas, averías, horas y buscador) y sus tests, según
un plan acordado conmigo. Yo reviso, integro y pruebo cada parte.
