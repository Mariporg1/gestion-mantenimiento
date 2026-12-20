# Gestión de mantenimiento

Aplicación web de mantenimiento correctivo: registra máquinas y personas, sigue cada avería desde
que se abre hasta que se cierra y guarda la causa y la solución para poder consultarlas después.

> En desarrollo. Funcionan la API y la interfaz web. Faltan los datos de ejemplo y Docker.

## Arranque en local

Hace falta Python 3.11 o superior. En Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --reload
```

En Linux o macOS se usa `python3` y `.venv/bin/python`.

La aplicación se abre en http://localhost:8000. La documentación de la API, desde la que también se
puede probar, está en http://localhost:8000/docs.

Tests: `.venv\Scripts\python -m pytest`

## Estructura

| Carpeta | Contenido |
|---|---|
| `app/rutas` | Reciben la petición HTTP y llaman a la lógica |
| `app/logica` | Reglas de negocio |
| `app/datos` | Conexión y consultas a la base de datos |
| `app/esquemas.py` | Validación de los datos de entrada |
| `app/web` | Interfaz web: HTML, CSS y JavaScript sin dependencias, servidos por FastAPI |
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
- **Los datos de detección se pueden corregir** (título, síntoma, tipo de fallo, prioridad y si la máquina
  está parada) hasta que la avería se cierra. La máquina, quién la detectó y cuándo no cambian: si se
  eligió mal la máquina, es otra avería. Una avería cerrada ya está validada y no se modifica.
- **El responsable puede devolver una avería resuelta** si no valida la solución. La causa y la solución
  se conservan para corregirlas.
- **Un paso marcado por error se puede deshacer** (`POST /api/averias/{id}/deshacer`): de Asignada a
  Abierta (si nadie ha imputado horas todavía, porque se quita el técnico), de En curso a Asignada y de
  Resuelta a En curso. Una avería cerrada no se deshace: ya la ha validado un responsable.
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
    EnCurso --> Asignada: cambiar de técnico o deshacer
    EnCurso --> Resuelta: causa y solución
    Resuelta --> EnCurso: devolver o deshacer
    Asignada --> Abierta: deshacer
    Resuelta --> Cerrada: validar
    EnCurso: En curso
    Cerrada --> [*]
```

Estas transiciones están en `TRANSICIONES`, en `app/logica/averias.py`.

## Interfaz web

Una sola página (`app/web/index.html`) con una pantalla por sección: inicio con el estado de la planta,
averías, ficha de avería, máquinas, personas, histórico y horas. Está hecha con HTML, CSS y JavaScript
sin frameworks ni compilación, porque así no hay nada más que instalar y cualquiera puede leerla.

- **Solo llama a la API.** Todas las reglas están en el servidor; la web únicamente pinta lo que recibe.
  Se podría sustituir por una aplicación móvil sin tocar la lógica.
- **La ficha de la avería ofrece solo las acciones que permite su estado**, con el recorrido de los cinco
  estados siempre a la vista.
- **Los errores se muestran junto a cada campo y en español.** `app/main.py` traduce los mensajes de
  validación de Pydantic.
- **Los filtros viven en la dirección** (`#/averias?estado=Abierta`), así una búsqueda se puede guardar o compartir.
- **Cada pantalla tiene estado de carga, vacío y error**, y se puede usar con teclado.
- **Los textos de la base de datos se escapan al pintarlos**, para que nadie pueda inyectar HTML.

## Rutas principales de la API

| Ruta | Para qué sirve |
|---|---|
| `/api/maquinas`, `/api/personas` | Alta, edición, baja y listado con filtros |
| `/api/maquinas/{id}/historial` | Ficha de la máquina con todas sus averías y sus totales |
| `/api/averias` | Abrir y listar averías; `PUT /api/averias/{id}` corrige los datos de detección |
| `/api/averias/{id}/asignar`, `iniciar`, `resolver`, `cerrar`, `devolver`, `deshacer` | Cambios de estado |
| `/api/averias/{id}/imputaciones` | Imputar, listar y borrar horas |
| `/api/averias/buscar` | Buscador del histórico |
| `/api/horas/por-maquina`, `/api/horas/por-tecnico` | Totales de horas |

## Uso de IA

Este proyecto se hace con ayuda de Claude. Hasta ahora, Claude ha escrito la estructura, el esquema
de la base de datos, toda la API (máquinas, personas, averías, horas y buscador) y sus tests, según
un plan acordado conmigo, y la interfaz web a partir de una referencia visual que elegí yo. Yo reviso,
integro y pruebo cada parte.
