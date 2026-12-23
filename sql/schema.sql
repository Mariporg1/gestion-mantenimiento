-- Esquema de la base de datos (SQLite).
-- Las fechas se guardan como texto ISO: 2026-12-17 o 2026-12-17T09:30:00.

CREATE TABLE IF NOT EXISTS maquinas (
    id                      INTEGER PRIMARY KEY,
    codigo                  TEXT NOT NULL UNIQUE,
    nombre                  TEXT NOT NULL,
    tipo                    TEXT NOT NULL,
    fabricante              TEXT,
    modelo                  TEXT,
    numero_serie            TEXT,
    ubicacion               TEXT,
    fecha_puesta_en_marcha  TEXT,
    criticidad              TEXT NOT NULL DEFAULT 'Media'
        CHECK (criticidad IN ('Alta', 'Media', 'Baja')),
    estado                  TEXT NOT NULL DEFAULT 'Operativa'
        CHECK (estado IN ('Operativa', 'En avería', 'Fuera de servicio', 'De baja'))
);

CREATE TABLE IF NOT EXISTS personas (
    id            INTEGER PRIMARY KEY,
    nombre        TEXT NOT NULL,
    apellidos     TEXT NOT NULL,
    rol           TEXT NOT NULL
        CHECK (rol IN ('Técnico', 'Operario', 'Responsable')),
    especialidad  TEXT
        CHECK (especialidad IN ('Mecánica', 'Eléctrica', 'Electrónica', 'Hidráulica', 'Neumática')),
    email         TEXT,
    telefono      TEXT,
    coste_hora    REAL CHECK (coste_hora >= 0),
    activo        INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);

CREATE TABLE IF NOT EXISTS averias (
    id                        INTEGER PRIMARY KEY,
    numero                    TEXT NOT NULL UNIQUE,
    maquina_id                INTEGER NOT NULL REFERENCES maquinas (id),
    reportada_por_id          INTEGER NOT NULL REFERENCES personas (id),
    fecha_deteccion           TEXT NOT NULL,
    titulo                    TEXT NOT NULL,
    sintoma                   TEXT NOT NULL,
    tipo_fallo                TEXT NOT NULL
        CHECK (tipo_fallo IN ('Mecánico', 'Eléctrico', 'Electrónico', 'Hidráulico',
                              'Neumático', 'Software', 'Otro')),
    prioridad                 TEXT NOT NULL
        CHECK (prioridad IN ('Urgente', 'Alta', 'Media', 'Baja')),
    maquina_parada            INTEGER NOT NULL DEFAULT 0 CHECK (maquina_parada IN (0, 1)),
    tecnico_id                INTEGER REFERENCES personas (id),
    estado                    TEXT NOT NULL DEFAULT 'Abierta'
        CHECK (estado IN ('Abierta', 'Asignada', 'En curso', 'Resuelta', 'Cerrada')),
    causa_raiz                TEXT,
    solucion                  TEXT,
    tipo_solucion             TEXT
        CHECK (tipo_solucion IN ('Reparación definitiva', 'Provisional', 'Sustitución', 'Ajuste')),
    recomendacion_preventiva  TEXT,
    fecha_resolucion          TEXT,
    validada_por_id           INTEGER REFERENCES personas (id),
    fecha_cierre              TEXT,
    -- Avería anterior de la misma máquina con la que está relacionada (opcional).
    averia_relacionada_id     INTEGER REFERENCES averias (id),
    -- Solo una avería abierta puede estar sin técnico.
    CHECK (estado = 'Abierta' OR tecnico_id IS NOT NULL),
    -- Sin causa y solución no hay avería resuelta, aunque falle la validación de la API.
    CHECK (estado NOT IN ('Resuelta', 'Cerrada')
           OR (causa_raiz IS NOT NULL AND solucion IS NOT NULL AND fecha_resolucion IS NOT NULL)),
    CHECK (estado <> 'Cerrada'
           OR (validada_por_id IS NOT NULL AND fecha_cierre IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS repuestos (
    id          INTEGER PRIMARY KEY,
    averia_id   INTEGER NOT NULL REFERENCES averias (id),
    referencia  TEXT NOT NULL,
    cantidad    INTEGER NOT NULL CHECK (cantidad > 0),
    -- Opcional: sin precio, el repuesto no suma al coste y la ficha lo avisa.
    precio_unitario  REAL CHECK (precio_unitario IS NULL OR precio_unitario >= 0)
);

CREATE TABLE IF NOT EXISTS imputaciones (
    id           INTEGER PRIMARY KEY,
    averia_id    INTEGER NOT NULL REFERENCES averias (id),
    tecnico_id   INTEGER NOT NULL REFERENCES personas (id),
    fecha        TEXT NOT NULL,
    -- Tramos de 0,25 h: al multiplicar por 4 tiene que salir un número entero.
    horas        REAL NOT NULL CHECK (horas > 0 AND horas * 4 = CAST(horas * 4 AS INTEGER)),
    descripcion  TEXT NOT NULL,
    -- Coste por hora del técnico el día que imputó. Si luego cambia su tarifa, el coste de las
    -- averías ya hechas no se altera.
    coste_hora   REAL CHECK (coste_hora IS NULL OR coste_hora >= 0)
);

-- Fotos y documentos. El archivo se guarda dentro de la base de datos (BLOB).
CREATE TABLE IF NOT EXISTS adjuntos (
    id         INTEGER PRIMARY KEY,
    averia_id  INTEGER NOT NULL REFERENCES averias (id),
    nombre     TEXT NOT NULL,
    tipo       TEXT NOT NULL CHECK (tipo IN ('image/jpeg', 'image/png', 'application/pdf')),
    contenido  BLOB NOT NULL,
    fecha      TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_averias_maquina ON averias (maquina_id);
CREATE INDEX IF NOT EXISTS idx_averias_relacionada ON averias (averia_relacionada_id);
CREATE INDEX IF NOT EXISTS idx_imputaciones_averia ON imputaciones (averia_id);
CREATE INDEX IF NOT EXISTS idx_imputaciones_tecnico ON imputaciones (tecnico_id);

-- Averías con los nombres de su máquina y sus personas, y con sus horas, tiempo de parada y coste calculados.
-- Se vuelve a crear en cada arranque para que siempre esté actualizada.
DROP VIEW IF EXISTS vista_averias;
CREATE VIEW vista_averias AS
SELECT
    averias.*,
    maquinas.codigo AS maquina_codigo,
    maquinas.nombre AS maquina_nombre,
    maquinas.tipo   AS maquina_tipo,
    reporta.nombre || ' ' || reporta.apellidos AS reportada_por,
    tecnico.nombre || ' ' || tecnico.apellidos AS tecnico,
    valida.nombre  || ' ' || valida.apellidos  AS validada_por,
    previa.numero AS averia_relacionada_numero,
    CASE
        WHEN averias.maquina_parada = 1 AND averias.fecha_resolucion IS NOT NULL
        THEN ROUND((julianday(averias.fecha_resolucion) - julianday(averias.fecha_deteccion)) * 24, 2)
    END AS tiempo_parada_horas,
    COALESCE(mano_obra.horas, 0) AS horas_totales,
    -- Coste = horas por coste/hora de cada técnico, más cantidad por precio de cada repuesto.
    ROUND(COALESCE(mano_obra.coste, 0), 2) AS coste_mano_obra,
    ROUND(COALESCE(piezas.coste, 0), 2) AS coste_repuestos,
    ROUND(COALESCE(mano_obra.coste, 0) + COALESCE(piezas.coste, 0), 2) AS coste_total,
    -- Lo que no se ha podido valorar, para avisar de que el coste está incompleto.
    COALESCE(mano_obra.horas_sin_coste, 0) AS horas_sin_coste,
    COALESCE(piezas.sin_precio, 0) AS repuestos_sin_precio
FROM averias
JOIN maquinas ON maquinas.id = averias.maquina_id
JOIN personas AS reporta ON reporta.id = averias.reportada_por_id
LEFT JOIN personas AS tecnico ON tecnico.id = averias.tecnico_id
LEFT JOIN personas AS valida ON valida.id = averias.validada_por_id
LEFT JOIN averias AS previa ON previa.id = averias.averia_relacionada_id
LEFT JOIN (
    -- Las imputaciones antiguas, de antes de guardar el coste/hora, usan el actual del técnico.
    SELECT imputaciones.averia_id,
           SUM(imputaciones.horas) AS horas,
           SUM(imputaciones.horas * COALESCE(imputaciones.coste_hora, personas.coste_hora)) AS coste,
           SUM(CASE WHEN COALESCE(imputaciones.coste_hora, personas.coste_hora) IS NULL
                    THEN imputaciones.horas ELSE 0 END) AS horas_sin_coste
    FROM imputaciones
    JOIN personas ON personas.id = imputaciones.tecnico_id
    GROUP BY imputaciones.averia_id
) AS mano_obra ON mano_obra.averia_id = averias.id
LEFT JOIN (
    SELECT averia_id,
           SUM(cantidad * precio_unitario) AS coste,
           SUM(precio_unitario IS NULL) AS sin_precio
    FROM repuestos
    GROUP BY averia_id
) AS piezas ON piezas.averia_id = averias.id;
