# Gestión de mantenimiento

Aplicación web de mantenimiento correctivo para una planta industrial. Registra máquinas y personas,
sigue cada avería desde que se detecta hasta que un responsable la cierra, cuenta las horas de
reparación y guarda la causa y la solución de cada fallo para poder consultarlas la próxima vez.

**Demostración en línea:** https://gestion-mantenimiento-ri8w.onrender.com (con datos de ejemplo; si lleva un
rato sin visitas, tarda cerca de un minuto en abrirse).

## Arranque rápido con Docker

Hace falta Docker Desktop (o Docker con Compose).

```bash
docker compose up --build
```

La aplicación se abre en http://localhost:8000. La primera vez arranca con los **datos de ejemplo**
ya cargados. La base de datos se guarda en un volumen, así que se conserva al parar el contenedor.
Para empezar de cero: `docker compose down -v`.

## Arranque sin Docker

Hace falta Python 3.11 o superior. En Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m app.datos_ejemplo
.venv\Scripts\python -m uvicorn app.main:app --reload
```

En Linux o macOS se usa `python3` y `.venv/bin/python`.

- **La aplicación** está en http://localhost:8000.
- **La documentación de la API**, desde la que también se puede probar, está en http://localhost:8000/docs.
- **Los tests:** `.venv\Scripts\python -m pytest`

### Despliegue en internet

El repositorio incluye `render.yaml`, que despliega la aplicación en el plan gratuito de
[Render](https://render.com) con el mismo `Dockerfile` que en local: **New → Blueprint** y elegir este
repositorio.

- **Es una demostración.** El plan gratuito borra los datos cada vez que el servicio se reinicia o se duerme
  (a los 15 minutos sin visitas), y al despertar vuelve a cargar los de ejemplo. Despertar tarda cerca de un
  minuto.
- **No conviene meter datos reales:** no hay inicio de sesión, así que cualquiera con la dirección puede
  cambiarlos. Para usarla de verdad harían falta el inicio de sesión y un disco permanente.

### Datos de ejemplo

`python -m app.datos_ejemplo` carga 6 máquinas, 8 personas (técnicos de cada especialidad, operarios,
una responsable y un técnico de baja) y 12 averías repartidas por los cinco estados, con horas
imputadas, repuestos y soluciones que se pueden encontrar en el histórico (prueba a buscar «retén» o
«aceite»).

- Solo carga si la base de datos está vacía. Con `--reiniciar` la borra y la vuelve a crear.
- Pasa por la misma lógica que la API, así que los datos cumplen las mismas reglas.
- Las fechas se calculan hacia atrás desde el día en que se ejecuta, para que nunca queden en el futuro.

## Stack y por qué

| Pieza | Por qué |
|---|---|
| **Python con FastAPI** | Valida los datos de entrada con Pydantic, devuelve los errores con su código HTTP y genera sola la documentación de la API en `/docs`. |
| **SQLite** | Es una base de datos relacional de verdad (claves foráneas, `CHECK`, vistas) que no necesita instalar ni mantener un servidor. Para el volumen de una planta es suficiente. |
| **SQL directo, sin ORM** | El modelo es pequeño y así hay una capa menos que entender. Las operaciones comunes están en `app/datos/conexion.py` para no repetirlas, y los valores viajan siempre como parámetros (`?`), nunca pegados al SQL. |
| **HTML, CSS y JavaScript sin frameworks** | No hay nada que compilar ni instalar, y la interfaz solo llama a la API. |
| **openpyxl** | Crea los archivos de Excel sin tener Excel instalado. |
| **pytest** | Tests de la lógica de negocio a través de la API, cada uno con una base de datos vacía. |
| **Docker Compose** | Arranque con un solo comando, igual en cualquier equipo. |

## Estructura

| Carpeta o archivo | Contenido |
|---|---|
| `app/rutas` | Reciben la petición HTTP y llaman a la lógica. No toman decisiones. |
| `app/logica` | Reglas de negocio: transiciones, quién puede hacer qué, estado de las máquinas. |
| `app/datos` | Conexión y consultas a la base de datos. Es la única capa que escribe SQL. |
| `app/esquemas.py` | Validación de los datos de entrada (obligatorios, listas cerradas, fechas). |
| `app/errores.py` | Errores de negocio: `NoEncontrado` (404) y `Conflicto` (409). |
| `app/web` | Interfaz web, servida por FastAPI en `/`. |
| `app/datos_ejemplo.py` | Script de datos de ejemplo. |
| `render.yaml` | Despliegue gratuito en Render. |
| `sql/schema.sql` | Tablas, restricciones y la vista `vista_averias`. Se aplica al arrancar. |
| `tests` | Tests automatizados. |

Una petición recorre siempre el mismo camino: **ruta → esquema → lógica → datos**. Por eso la web se
podría cambiar por una aplicación móvil sin tocar las reglas.

## Modelo de datos

```mermaid
erDiagram
    MAQUINAS ||--o{ AVERIAS : "tiene"
    PERSONAS ||--o{ AVERIAS : "reporta"
    PERSONAS |o--o{ AVERIAS : "repara (técnico)"
    PERSONAS |o--o{ AVERIAS : "valida (responsable)"
    AVERIAS ||--o{ REPUESTOS : "usa"
    AVERIAS ||--o{ IMPUTACIONES : "acumula"
    AVERIAS ||--o{ ADJUNTOS : "documenta"
    PERSONAS ||--o{ IMPUTACIONES : "imputa"
    AVERIAS |o--o{ AVERIAS : "se repite en"

    MAQUINAS {
        int id PK
        text codigo UK
        text nombre
        text tipo
        text fabricante
        text modelo
        text numero_serie
        text ubicacion
        date fecha_puesta_en_marcha
        text criticidad
        text estado
    }
    PERSONAS {
        int id PK
        text nombre
        text apellidos
        text rol
        text especialidad
        text email
        text telefono
        real coste_hora
        bool activo
    }
    AVERIAS {
        int id PK
        text numero UK
        int maquina_id FK
        int reportada_por_id FK
        int tecnico_id FK
        int validada_por_id FK
        int averia_relacionada_id FK
        datetime fecha_deteccion
        text titulo
        text sintoma
        text tipo_fallo
        text prioridad
        bool maquina_parada
        text estado
        text causa_raiz
        text solucion
        text tipo_solucion
        text recomendacion_preventiva
        datetime fecha_resolucion
        datetime fecha_cierre
    }
    REPUESTOS {
        int id PK
        int averia_id FK
        text referencia
        int cantidad
        real precio_unitario
    }
    IMPUTACIONES {
        int id PK
        int averia_id FK
        int tecnico_id FK
        date fecha
        real horas
        text descripcion
        real coste_hora
    }
    ADJUNTOS {
        int id PK
        int averia_id FK
        text nombre
        text tipo
        blob contenido
        datetime fecha
    }
```

- **Una avería apunta tres veces a `personas`**: quién la detectó, el técnico y el responsable que la
  validó. Que el técnico sea de verdad un técnico activo lo comprueba la lógica, no la clave foránea.
- **Una avería puede apuntar a una avería anterior** de la misma máquina (`averia_relacionada_id`), para
  enlazar los fallos que se repiten.
- **`imputaciones` es la relación muchos a muchos entre técnicos y averías**, con datos propios
  (fecha, horas y descripción). Un técnico puede tener horas en una avería que antes era suya aunque
  ahora esté asignada a otro.
- **La base de datos también protege las reglas** con `CHECK`: una avería no puede estar resuelta sin
  causa y solución, ni cerrada sin responsable, y las horas van en tramos de 0,25.
- **No se guardan datos calculados.** El tiempo de parada, las horas totales y el coste los calcula la
  vista `vista_averias`, así nunca se desincronizan. La excepción es el coste por hora de cada
  imputación, que se copia a propósito (ver «Coste de la avería»).
- **Las bases de datos creadas con una versión anterior se ponen al día solas** al arrancar:
  `anadir_columnas_nuevas`, en `app/datos/conexion.py`, añade las columnas que falten.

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

Todas las transiciones están en `TRANSICIONES`, en `app/logica/averias.py`, y solo `cambiar_estado`
modifica el estado. El servidor las comprueba siempre, aunque la web ya oculte los botones que no
tocan: la API se puede llamar sin pasar por la web.

## Decisiones de diseño y supuestos

El enunciado deja algunos puntos abiertos. Pregunté a la empresa los más importantes, y las respuestas
están marcadas como **(confirmado)**. El resto son decisiones mías.

**Máquinas y personas**
- **No se borran: se dan de baja**, para que su historial de averías y horas no se quede huérfano.
  Una baja se puede deshacer con «Reactivar».
- **No se puede dar de baja** una máquina con averías sin resolver, ni un técnico que las tenga asignadas.
  Tampoco se le puede cambiar el rol a un técnico con averías pendientes.
- **El código de máquina es único** y se guarda en mayúsculas, así que `pre-004` y `PRE-004` son la misma.
- **Fabricante y modelo** son dos campos, para poder filtrar por cada uno.

**Estado de las máquinas**
- **«En avería» no se pone ni se quita a mano:** depende de sus averías. Una máquina sigue «En avería»
  hasta que se resuelve la última avería que la para; después vuelve a «Operativa», también si antes
  estaba «Fuera de servicio».
- **Una avería resuelta ya libera la máquina,** aunque falte que el responsable la valide: la máquina
  vuelve a producir en cuanto se repara.

**Averías**
- **El número se genera solo** (`AV-2026-0001`) y se reinicia cada año. Se reserva con un bloqueo de
  escritura para que dos averías abiertas a la vez no reciban el mismo número.
- **La fecha de detección no puede ser futura ni anterior a la puesta en marcha de la máquina.** Las
  fechas se guardan en hora local de la planta (por eso el contenedor usa la zona de Madrid).
- **Las averías no se borran.** Lo que se apuntó mal se corrige: el título, el síntoma, el tipo de fallo,
  la prioridad y si la máquina está parada se pueden cambiar hasta que la avería se cierra. La máquina,
  quién la detectó y cuándo no cambian: si se eligió mal la máquina, es otra avería.
- **Un paso marcado por error se puede deshacer** al estado anterior. No se puede volver a «Abierta» si
  ya hay horas imputadas, porque esas horas se quedarían sin técnico.
- **El responsable puede devolver una avería resuelta** si no valida la solución. La causa y la solución
  se conservan para corregirlas.
- **Una avería cerrada no cambia nunca:** ya la ha validado un responsable.
- **El tiempo de parada se cuenta en horas de reloj (confirmado),** desde la detección hasta la resolución,
  y solo en las averías que paran la máquina.
- **Si una máquina vuelve a fallar, se abre siempre una avería nueva (confirmado),** y al abrirla se puede
  indicar, de forma opcional, la avería anterior con la que está relacionada. Tiene que ser de la misma
  máquina y anterior a la nueva. La ficha muestra el enlace en los dos sentidos, y el enlace se puede
  corregir mientras la avería no esté cerrada.

**Horas**
- **Cada avería asignada es una tarea de su técnico, y solo él imputa horas en ella (confirmado).**
  Un técnico puede tener varias averías asignadas. Si la avería pasa a otro técnico, las horas ya
  imputadas se conservan y desde ese momento imputa el nuevo.
- **Solo se imputan horas en averías asignadas o en curso.**
- **En tramos de 0,25 h, como máximo 24 h por imputación,** y con una fecha entre la detección y hoy.
- **Una imputación se puede borrar** para corregir un error mientras la avería siga abierta a trabajo.

**Histórico**
- **El buscador** encuentra las averías que contienen todas las palabras escritas, en cualquier campo de
  texto y sin distinguir mayúsculas ni tildes. Por defecto solo muestra las averías resueltas o
  cerradas, que son las que tienen causa y solución.

**Sugerencia de soluciones** (extra)
- **Al abrir una avería** aparecen, al lado del formulario, hasta cinco averías ya resueltas de la misma
  máquina o de otras del mismo tipo, con su causa y su solución.
- **Se ordenan por parecido** mientras se escribe: cuentan las palabras que comparten con el título y el
  síntoma (sin tildes, ni mayúsculas, ni palabras de menos de 4 letras), ser de la misma máquina y tener
  el mismo tipo de fallo. A igualdad, va antes la más reciente. Está en `app/logica/sugerencias.py`.
- **Desde una sugerencia de la misma máquina** se puede enlazar la avería nueva con un clic.

**Coste de la avería** (extra)
- **Coste = horas × coste por hora de cada técnico + cantidad × precio de cada repuesto.** Se ve en la
  ficha de la avería con su desglose, en la ficha de la máquina y en la pantalla de indicadores.
- **Cada imputación guarda el coste por hora del técnico ese día.** Si después cambia su tarifa, el coste
  de las averías ya trabajadas no se altera. Las imputaciones anteriores a este cambio usan la tarifa
  actual del técnico.
- **El precio de los repuestos es opcional.** Si falta un precio o un técnico no tiene coste por hora, esa
  parte no suma y la ficha avisa de que el coste está incompleto, en lugar de dar una cifra falsa.
- **En la pantalla de indicadores,** el coste de cada máquina incluye mano de obra y repuestos; el de cada
  técnico, solo sus horas.

**Indicadores** (extra)
- **MTTR (tiempo medio de reparación):** media de horas de reloj desde que se detecta una avería hasta que se
  resuelve. Cuentan todas las averías resueltas o cerradas, paren o no la máquina.
- **MTBF (tiempo medio entre fallos):** media de días entre una avería y la siguiente de la misma máquina.
  Con una sola avería no se puede calcular. Son días de calendario, porque la aplicación no conoce las horas
  que trabaja cada máquina.
- **La media general** se calcula con todas las averías juntas, no con la media de las medias, para que una
  máquina con una sola avería no pese igual que otra con diez.
- **Sin datos se muestra un guion, no un 0:** un MTTR de 0 parecería un resultado perfecto.
- **«Averías abiertas por prioridad»** cuenta las que están sin resolver: abiertas, asignadas y en curso.
- Los calcula `app/logica/indicadores.py` cada vez que se consultan; no se guarda ninguno.

**Exportación a Excel** (extra)
- **Desde la ficha de una máquina** se descarga su historial en un `.xlsx` con dos hojas: el resumen de la
  máquina y una fila por avería, con su causa, su solución, sus horas y su coste.
- **Las fechas y los números van como tales,** no como texto, para poder ordenar, filtrar y sumar en Excel.
- **Lo que escribe un usuario nunca se ejecuta como fórmula,** aunque empiece por `=`.
- Reutiliza la misma función que la ficha (`historial_de_maquina`), así que los totales siempre coinciden.

**Fotos y documentos** (extra)
- **Cada avería admite fotos (JPG o PNG) y documentos PDF de hasta 10 MB.** Se añaden y se borran desde su
  ficha hasta que se cierra; después solo se consultan.
- **El tipo se comprueba en los primeros bytes del archivo,** no en su nombre, para que nadie suba otra cosa
  con el nombre cambiado.
- **Los archivos se guardan dentro de la base de datos.** Así una copia de seguridad es un solo archivo y no
  puede quedar una foto sin su avería. Con miles de fotos convendría pasarlos a una carpeta o a un
  almacenamiento de archivos, y guardar aquí solo la ruta.

**Personas y permisos**
- **No hay inicio de sesión (confirmado: no hace falta para la prueba).** Quién hace cada acción se indica
  en el formulario, y la lógica comprueba su rol: solo un técnico activo puede ser asignado, solo el
  técnico asignado imputa horas, y solo un responsable activo puede cerrar o devolver una avería.

## Interfaz web

Una sola página con una pantalla por sección: inicio con el estado de la planta, averías, ficha de
avería, máquinas, personas, histórico e indicadores.

- **La ficha de la avería ofrece solo las acciones que permite su estado,** con el recorrido de los cinco
  estados siempre a la vista.
- **Los errores salen junto a cada campo y en español.** `app/main.py` traduce los mensajes de Pydantic.
- **Los filtros viven en la dirección** (`#/averias?estado=Abierta`), así una búsqueda se puede guardar.
- **Cada pantalla tiene estado de carga, vacío y error,** y se puede usar con teclado.
- **Los textos de la base de datos se escapan al pintarlos,** para que nadie pueda inyectar HTML.

## Rutas principales de la API

| Ruta | Para qué sirve |
|---|---|
| `/api/maquinas`, `/api/personas` | Alta, edición, baja, reactivación y listado con filtros |
| `/api/maquinas/{id}/historial` | Ficha de la máquina con todas sus averías y sus totales |
| `/api/maquinas/{id}/excel` | Historial de la máquina en Excel |
| `/api/averias` | Abrir y listar averías; `PUT /api/averias/{id}` corrige los datos de detección |
| `/api/averias/{id}/asignar`, `iniciar`, `resolver`, `cerrar`, `devolver`, `deshacer` | Cambios de estado |
| `/api/averias/{id}/imputaciones` | Imputar, listar y borrar horas |
| `/api/averias/{id}/adjuntos` | Subir, ver y borrar fotos y documentos |
| `/api/averias/buscar` | Buscador del histórico |
| `/api/averias/sugerencias` | Averías resueltas parecidas, para quien abre una avería nueva |
| `/api/horas/por-maquina`, `/api/horas/por-tecnico` | Totales de horas |
| `/api/indicadores` | MTTR, MTBF y averías pendientes por prioridad |

La documentación completa, con todos los campos, está en `/docs`.

## Qué mejoraría con más tiempo

- **Inicio de sesión con roles,** para que cada persona solo vea y haga lo que le toca y quede registrado
  quién hizo cada cambio, en lugar de indicarlo en el formulario.
- **Avisar de las averías crónicas:** con los enlaces entre averías, señalar las máquinas cuyos fallos se
  repiten.
- **Un catálogo de repuestos** con su precio, para no escribirlo a mano en cada avería.
- **Sugerencias con búsqueda de texto completo** (FTS5 de SQLite) si el histórico crece mucho.
- **Tiempo de parada por turnos,** contando solo las horas en que la máquina debería producir, como
  comentó la empresa que sería lo ideal más adelante.
- **Un registro de cambios** de cada avería (quién cambió qué y cuándo).
- **PostgreSQL y migraciones** si la aplicación la usaran varias plantas a la vez.
- **Tests de la interfaz** que recorran las pantallas en un navegador, y paginación en los listados.

## Uso de IA

He hecho este proyecto con ayuda de Claude, como permite el enunciado. Claude ha escrito la mayor
parte del código, siguiendo un plan y un reparto de tareas que acordamos al principio. Mi trabajo ha
sido decidir qué se construía, revisar y probar cada parte en mi equipo antes de subirla, y pedir
cambios cuando algo no encajaba: por ejemplo, poder corregir los datos de una avería y deshacer un
paso marcado por error surgieron al probar la aplicación a mano. La dirección visual de la interfaz
parte de una referencia que elegí yo.
