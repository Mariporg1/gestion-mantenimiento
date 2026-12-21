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
    cantidad    INTEGER NOT NULL CHECK (cantidad > 0)
);

CREATE TABLE IF NOT EXISTS imputaciones (
    id           INTEGER PRIMARY KEY,
    averia_id    INTEGER NOT NULL REFERENCES averias (id),
    tecnico_id   INTEGER NOT NULL REFERENCES personas (id),
    fecha        TEXT NOT NULL,
    -- Tramos de 0,25 h: al multiplicar por 4 tiene que salir un número entero.
    horas        REAL NOT NULL CHECK (horas > 0 AND horas * 4 = CAST(horas * 4 AS INTEGER)),
    descripcion  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_averias_maquina ON averias (maquina_id);
CREATE INDEX IF NOT EXISTS idx_averias_relacionada ON averias (averia_relacionada_id);
CREATE INDEX IF NOT EXISTS idx_imputaciones_averia ON imputaciones (averia_id);
CREATE INDEX IF NOT EXISTS idx_imputaciones_tecnico ON imputaciones (tecnico_id);

-- Averías con los nombres de su máquina y sus personas, sus horas y el tiempo de parada calculados.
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
    (SELECT COALESCE(SUM(horas), 0) FROM imputaciones
     WHERE imputaciones.averia_id = averias.id) AS horas_totales
FROM averias
JOIN maquinas ON maquinas.id = averias.maquina_id
JOIN personas AS reporta ON reporta.id = averias.reportada_por_id
LEFT JOIN personas AS tecnico ON tecnico.id = averias.tecnico_id
LEFT JOIN personas AS valida ON valida.id = averias.validada_por_id
LEFT JOIN averias AS previa ON previa.id = averias.averia_relacionada_id;
