import xml.etree.ElementTree as ET

gold_sql = """
-- =========================================
-- LIMPIAR TODAS LAS TABLAS PREVIAS
-- =========================================
DROP TABLE IF EXISTS fact_estadisticas_laborales CASCADE;
DROP TABLE IF EXISTS fact_condiciones_vivienda CASCADE;
DROP TABLE IF EXISTS dim_laboral CASCADE;
DROP TABLE IF EXISTS dim_infraestructura CASCADE;
DROP TABLE IF EXISTS dim_demografia_trabajador CASCADE;
DROP TABLE IF EXISTS dim_demografia_jefe CASCADE;
DROP TABLE IF EXISTS dim_tiempo CASCADE;
DROP TABLE IF EXISTS dim_geografia CASCADE;

-- =========================================
-- CREAR DIMENSIONES COMPARTIDAS
-- =========================================
CREATE TABLE dim_geografia (
    id_geografia SERIAL PRIMARY KEY,
    area VARCHAR(50),
    ciudad VARCHAR(255),
    estrato VARCHAR(50),
    provincia VARCHAR(255)
);

CREATE TABLE dim_tiempo (
    id_tiempo SERIAL PRIMARY KEY,
    periodo VARCHAR(10),
    anio INT,
    semestre VARCHAR(20),
    trimestre VARCHAR(20),
    mes VARCHAR(20)
);

-- =========================================
-- DIMENSIONES ESPECIFICAS LABORALES
-- =========================================
CREATE TABLE dim_demografia_trabajador (
    id_demografia_trabajador SERIAL PRIMARY KEY,
    sexo VARCHAR(20),
    edad INT,
    rango_edad VARCHAR(30),
    nivel_instruccion VARCHAR(60),
    estado_civil VARCHAR(30),
    autoidentificacion_etnica VARCHAR(50)
);

CREATE TABLE dim_laboral (
    id_laboral SERIAL PRIMARY KEY,
    condicion_actividad VARCHAR(60),
    situacion_empleo VARCHAR(50),
    situacion_desempleo VARCHAR(50),
    rama_actividad VARCHAR(255),
    grupo_ocupacional VARCHAR(255),
    sector_empleo VARCHAR(20),
    categoria_ocupacional VARCHAR(60)
);

-- =========================================
-- DIMENSIONES ESPECIFICAS VIVIENDA
-- =========================================
CREATE TABLE dim_demografia_jefe (
    id_demografia_jefe SERIAL PRIMARY KEY,
    sexo_jefe VARCHAR(20),
    edad_jefe INT,
    rango_edad_jefe VARCHAR(30),
    nivel_instruccion_jefe VARCHAR(60),
    estado_civil_jefe VARCHAR(30),
    autoidentificacion_etnica_jefe VARCHAR(50)
);

CREATE TABLE dim_infraestructura (
    id_infraestructura SERIAL PRIMARY KEY,
    tipo_vivienda VARCHAR(50),
    via_acceso VARCHAR(60),
    material_techo VARCHAR(60),
    material_piso VARCHAR(60),
    num_cuartos INT,
    num_dormitorios INT,
    espacio_cocina VARCHAR(60),
    material_cocinar VARCHAR(60),
    servicio_higienico VARCHAR(60),
    fuente_agua VARCHAR(60),
    medidor_agua VARCHAR(5),
    servicio_ducha VARCHAR(60),
    sistema_basura VARCHAR(60),
    tenencia_vivienda VARCHAR(60),
    tipo_alumbrado VARCHAR(60)
);

-- =========================================
-- TABLAS DE HECHOS
-- =========================================
CREATE TABLE fact_estadisticas_laborales (
    id_fact SERIAL PRIMARY KEY,
    id_geografia INT REFERENCES dim_geografia(id_geografia),
    id_tiempo INT REFERENCES dim_tiempo(id_tiempo),
    id_demografia_trabajador INT REFERENCES dim_demografia_trabajador(id_demografia_trabajador),
    id_laboral INT REFERENCES dim_laboral(id_laboral),
    cantidad_poblacion NUMERIC,
    ingreso_total_expandido NUMERIC,
    horas_totales_expandidas NUMERIC,
    tiempo_busqueda_total_expandido NUMERIC
);

CREATE TABLE fact_condiciones_vivienda (
    id_fact SERIAL PRIMARY KEY,
    id_geografia INT REFERENCES dim_geografia(id_geografia),
    id_tiempo INT REFERENCES dim_tiempo(id_tiempo),
    id_demografia_jefe INT REFERENCES dim_demografia_jefe(id_demografia_jefe),
    id_infraestructura INT REFERENCES dim_infraestructura(id_infraestructura),
    cantidad_hogares NUMERIC,
    habitantes_totales_expandidos NUMERIC,
    cuartos_totales_expandidos NUMERIC,
    dormitorios_totales_expandidos NUMERIC
);

-- =========================================
-- INSERTAR DIMENSION TIEMPO
-- (usa ambas tablas silver para cubrir todos los periodos)
-- =========================================
INSERT INTO dim_tiempo (periodo, anio, semestre, trimestre, mes)
SELECT DISTINCT periodo, anio,
    CASE WHEN CAST(RIGHT(periodo, 2) AS INT) <= 6 THEN 'Semestre 1' ELSE 'Semestre 2' END,
    CASE WHEN CAST(RIGHT(periodo, 2) AS INT) <= 3 THEN 'Trimestre 1'
         WHEN CAST(RIGHT(periodo, 2) AS INT) <= 6 THEN 'Trimestre 2'
         WHEN CAST(RIGHT(periodo, 2) AS INT) <= 9 THEN 'Trimestre 3'
         ELSE 'Trimestre 4' END,
    CASE RIGHT(periodo, 2)
        WHEN '01' THEN 'Enero' WHEN '02' THEN 'Febrero' WHEN '03' THEN 'Marzo'
        WHEN '04' THEN 'Abril' WHEN '05' THEN 'Mayo' WHEN '06' THEN 'Junio'
        WHEN '07' THEN 'Julio' WHEN '08' THEN 'Agosto' WHEN '09' THEN 'Septiembre'
        WHEN '10' THEN 'Octubre' WHEN '11' THEN 'Noviembre' WHEN '12' THEN 'Diciembre'
        ELSE 'Desconocido' END
FROM (
    SELECT periodo, anio FROM enemdu_silver_personas WHERE periodo IS NOT NULL
    UNION
    SELECT periodo, anio FROM enemdu_silver_consolidado WHERE periodo IS NOT NULL
) t;

-- =========================================
-- INSERTAR DIMENSION GEOGRAFIA
-- (usa todas las personas para mayor cobertura geografica)
-- =========================================
INSERT INTO dim_geografia (area, ciudad, estrato, provincia)
SELECT DISTINCT geo_area, ciudad, estrato, provincia
FROM enemdu_silver_personas
WHERE ciudad IS NOT NULL AND ciudad != '';

-- =========================================
-- INSERTAR DIMENSION DEMOGRAFIA TRABAJADOR
-- (TODAS las personas, no solo jefes)
-- =========================================
INSERT INTO dim_demografia_trabajador (sexo, edad, rango_edad, nivel_instruccion, estado_civil, autoidentificacion_etnica)
SELECT DISTINCT dem_sexo, edad, rango_edad, dem_nivel_instruccion, dem_estado_civil, dem_etnia
FROM enemdu_silver_personas
WHERE dem_sexo NOT IN ('Desconocido', '') AND edad > 0;

-- =========================================
-- INSERTAR DIMENSION LABORAL
-- =========================================
INSERT INTO dim_laboral (condicion_actividad, situacion_empleo, situacion_desempleo, rama_actividad, grupo_ocupacional, sector_empleo, categoria_ocupacional)
SELECT DISTINCT condact_label, sit_empleo, sit_desempleo,
    COALESCE(NULLIF(rama1,''), 'No aplica'),
    COALESCE(NULLIF(grupo1,''), 'No aplica'),
    sector_empleo, cat_ocupacional
FROM enemdu_silver_personas;

-- =========================================
-- INSERTAR DIMENSION DEMOGRAFIA JEFE
-- (solo jefes, desde enemdu_silver_consolidado)
-- =========================================
INSERT INTO dim_demografia_jefe (sexo_jefe, edad_jefe, rango_edad_jefe, nivel_instruccion_jefe, estado_civil_jefe, autoidentificacion_etnica_jefe)
SELECT DISTINCT dem_sexo, edad, rango_edad, dem_nivel_instruccion, dem_estado_civil, dem_etnia
FROM enemdu_silver_consolidado
WHERE dem_sexo NOT IN ('Desconocido', '') AND edad > 0;

-- =========================================
-- INSERTAR DIMENSION INFRAESTRUCTURA
-- =========================================
INSERT INTO dim_infraestructura (tipo_vivienda, via_acceso, material_techo, material_piso, num_cuartos, num_dormitorios, espacio_cocina, material_cocinar, servicio_higienico, fuente_agua, medidor_agua, servicio_ducha, sistema_basura, tenencia_vivienda, tipo_alumbrado)
SELECT DISTINCT tipo_vivienda, via_acceso, mat_techo, mat_piso, vi06, vi07, esp_cocina, mat_cocinar, srv_higienico, fuente_agua, medidor_agua, srv_ducha, sistema_basura, tenencia_vivienda, tipo_alumbrado
FROM enemdu_silver_consolidado
WHERE tipo_vivienda IS NOT NULL;

-- =========================================
-- OPTIMIZACIÓN DE RENDIMIENTO: ÍNDICES Y ESTADÍSTICAS
-- =========================================
CREATE INDEX IF NOT EXISTS idx_dim_geo ON dim_geografia (area, ciudad, estrato, provincia);
CREATE INDEX IF NOT EXISTS idx_dim_tiempo ON dim_tiempo (periodo);
CREATE INDEX IF NOT EXISTS idx_dim_demo_trab ON dim_demografia_trabajador (sexo, edad, estado_civil, autoidentificacion_etnica);
CREATE INDEX IF NOT EXISTS idx_dim_laboral ON dim_laboral (condicion_actividad, situacion_empleo, situacion_desempleo, sector_empleo, categoria_ocupacional);
CREATE INDEX IF NOT EXISTS idx_dim_demo_jefe ON dim_demografia_jefe (sexo_jefe, edad_jefe, estado_civil_jefe, autoidentificacion_etnica_jefe);
CREATE INDEX IF NOT EXISTS idx_silver_personas_hogar ON enemdu_silver_personas (id_hogar, periodo);
CREATE INDEX IF NOT EXISTS idx_silver_consolidado_hogar ON enemdu_silver_consolidado (id_hogar, periodo);

ANALYZE enemdu_silver_personas;
ANALYZE enemdu_silver_consolidado;
ANALYZE dim_geografia;
ANALYZE dim_tiempo;
ANALYZE dim_demografia_trabajador;
ANALYZE dim_laboral;
ANALYZE dim_demografia_jefe;
ANALYZE dim_infraestructura;

-- =========================================
-- FACT ESTADISTICAS LABORALES
-- Lee de enemdu_silver_personas (TODAS las personas)
-- =========================================
INSERT INTO fact_estadisticas_laborales (id_geografia, id_tiempo, id_demografia_trabajador, id_laboral, cantidad_poblacion, ingreso_total_expandido, horas_totales_expandidas, tiempo_busqueda_total_expandido)
SELECT
    g.id_geografia,
    t.id_tiempo,
    d.id_demografia_trabajador,
    l.id_laboral,
    SUM(s.fexp),
    SUM(s.ingrl * s.fexp),
    SUM(s.p24 * s.fexp),
    SUM(s.p33 * s.fexp)
FROM enemdu_silver_personas s
JOIN dim_geografia g ON s.geo_area = g.area AND s.ciudad = g.ciudad AND s.estrato = g.estrato AND s.provincia = g.provincia
JOIN dim_tiempo t ON s.periodo = t.periodo
JOIN dim_demografia_trabajador d ON s.dem_sexo = d.sexo AND s.edad = d.edad AND s.dem_nivel_instruccion = d.nivel_instruccion AND s.dem_estado_civil = d.estado_civil AND s.dem_etnia = d.autoidentificacion_etnica
JOIN dim_laboral l ON s.condact_label = l.condicion_actividad AND s.sit_empleo = l.situacion_empleo AND s.sit_desempleo = l.situacion_desempleo AND COALESCE(NULLIF(s.rama1, ''), 'No aplica') = l.rama_actividad AND COALESCE(NULLIF(s.grupo1, ''), 'No aplica') = l.grupo_ocupacional AND s.sector_empleo = l.sector_empleo AND s.cat_ocupacional = l.categoria_ocupacional
WHERE s.periodo IS NOT NULL AND s.ciudad IS NOT NULL AND s.dem_sexo NOT IN ('Desconocido','')
GROUP BY g.id_geografia, t.id_tiempo, d.id_demografia_trabajador, l.id_laboral;

-- =========================================
-- FACT CONDICIONES VIVIENDA
-- Lee de enemdu_silver_consolidado (jefes + viviendas)
-- =========================================
INSERT INTO fact_condiciones_vivienda (id_geografia, id_tiempo, id_demografia_jefe, id_infraestructura, cantidad_hogares, habitantes_totales_expandidos, cuartos_totales_expandidos, dormitorios_totales_expandidos)
WITH hh_sizes AS (
    SELECT id_hogar, periodo, COUNT(*) as cant_miembros
    FROM enemdu_silver_personas
    GROUP BY id_hogar, periodo
)
SELECT
    g.id_geografia,
    t.id_tiempo,
    dj.id_demografia_jefe,
    i.id_infraestructura,
    SUM(s.fexp),
    SUM(COALESCE(h.cant_miembros, 1) * s.fexp),
    SUM(s.vi06 * s.fexp),
    SUM(s.vi07 * s.fexp)
FROM enemdu_silver_consolidado s
LEFT JOIN hh_sizes h ON s.id_hogar = h.id_hogar AND s.periodo = h.periodo
JOIN dim_geografia g ON s.geo_area = g.area AND s.ciudad = g.ciudad AND s.estrato = g.estrato AND s.provincia = g.provincia
JOIN dim_tiempo t ON s.periodo = t.periodo
JOIN dim_demografia_jefe dj ON s.dem_sexo = dj.sexo_jefe AND s.edad = dj.edad_jefe AND s.dem_nivel_instruccion = dj.nivel_instruccion_jefe AND s.dem_estado_civil = dj.estado_civil_jefe AND s.dem_etnia = dj.autoidentificacion_etnica_jefe
JOIN dim_infraestructura i ON s.tipo_vivienda = i.tipo_vivienda AND s.via_acceso = i.via_acceso AND s.mat_techo = i.material_techo AND s.mat_piso = i.material_piso AND s.vi06 = i.num_cuartos AND s.vi07 = i.num_dormitorios AND s.esp_cocina = i.espacio_cocina AND s.mat_cocinar = i.material_cocinar AND s.srv_higienico = i.servicio_higienico AND s.fuente_agua = i.fuente_agua AND s.medidor_agua = i.medidor_agua AND s.srv_ducha = i.servicio_ducha AND s.sistema_basura = i.sistema_basura AND s.tenencia_vivienda = i.tenencia_vivienda AND s.tipo_alumbrado = i.tipo_alumbrado
WHERE s.periodo IS NOT NULL AND s.ciudad IS NOT NULL AND s.tipo_vivienda IS NOT NULL AND s.dem_sexo NOT IN ('Desconocido','')
GROUP BY g.id_geografia, t.id_tiempo, dj.id_demografia_jefe, i.id_infraestructura;
"""

tree_gold = ET.parse('ETL_Gold_Maestro.ktr')
root_gold = tree_gold.getroot()
for step in root_gold.findall('step'):
    if step.find('name').text == 'Generar DW (Constelacion)':
        step.find('sql').text = gold_sql
        break

tree_gold.write('ETL_Gold_Maestro.ktr', encoding='utf-8', xml_declaration=True)
print("Gold KTR actualizado!")
print("\nARQUITECTURA FINAL:")
print("  Silver Flujo 1: enemdu_silver_consolidado (jefes + viviendas)")
print("  Silver Flujo 2: enemdu_silver_personas (TODAS las personas)")
print("")
print("  fact_estadisticas_laborales <- enemdu_silver_personas")
print("  fact_condiciones_vivienda   <- enemdu_silver_consolidado")
print("")
print("  Las 12 preguntas del informe quedan 100% cubiertas!")
