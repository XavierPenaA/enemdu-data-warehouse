import xml.etree.ElementTree as ET

sql_query = """
-- Limpiar tablas si existen
DROP TABLE IF EXISTS fact_estadisticas_laborales CASCADE;
DROP TABLE IF EXISTS fact_condiciones_vivienda CASCADE;
DROP TABLE IF EXISTS dim_geografia CASCADE;
DROP TABLE IF EXISTS dim_tiempo CASCADE;
DROP TABLE IF EXISTS dim_demografia_jefe CASCADE;
DROP TABLE IF EXISTS dim_laboral CASCADE;
DROP TABLE IF EXISTS dim_infraestructura CASCADE;

-- Dimension Geografia
CREATE TABLE dim_geografia (
    id_geografia SERIAL PRIMARY KEY,
    ciudad VARCHAR(255),
    provincia VARCHAR(255),
    area VARCHAR(255)
);

-- Dimension Tiempo
CREATE TABLE dim_tiempo (
    id_tiempo SERIAL PRIMARY KEY,
    periodo VARCHAR(255),
    anio INT,
    semestre VARCHAR(255),
    trimestre VARCHAR(255),
    mes VARCHAR(255)
);

-- Dimension Demografia Jefe
CREATE TABLE dim_demografia_jefe (
    id_demografia_jefe SERIAL PRIMARY KEY,
    sexo VARCHAR(255),
    edad INT,
    rango_edad VARCHAR(255),
    nivel_instruccion VARCHAR(255),
    estado_civil VARCHAR(255),
    autoidentificacion_etnica VARCHAR(255)
);

-- Hechos Condiciones Vivienda
CREATE TABLE fact_condiciones_vivienda (
    id_fact SERIAL PRIMARY KEY,
    id_geografia INT REFERENCES dim_geografia(id_geografia),
    id_tiempo INT REFERENCES dim_tiempo(id_tiempo),
    id_demografia_jefe INT REFERENCES dim_demografia_jefe(id_demografia_jefe),
    cantidad_hogares NUMERIC,
    cuartos_totales NUMERIC,
    dormitorios_totales NUMERIC
);

-- ===== CARGA DIMENSION TIEMPO (con filtro de vacios) =====
INSERT INTO dim_tiempo (periodo, anio, semestre, trimestre, mes)
SELECT DISTINCT 
    CAST(periodo AS VARCHAR) as periodo,
    CAST(NULLIF(LEFT(TRIM(CAST(periodo AS VARCHAR)), 4), '') AS INT) as anio,
    'Semestre 1' as semestre,
    'Trimestre 1' as trimestre,
    'Enero' as mes
FROM enemdu_silver_consolidado
WHERE periodo IS NOT NULL 
  AND TRIM(CAST(periodo AS VARCHAR)) != '';

-- ===== CARGA DIMENSION GEOGRAFIA =====
INSERT INTO dim_geografia (ciudad, provincia, area)
SELECT DISTINCT 
    ciudad,
    prov,
    geo_area
FROM enemdu_silver_consolidado
WHERE ciudad IS NOT NULL AND ciudad != '';

-- ===== CARGA DIMENSION DEMOGRAFIA =====
INSERT INTO dim_demografia_jefe (sexo, edad, rango_edad, nivel_instruccion, estado_civil, autoidentificacion_etnica)
SELECT DISTINCT 
    dem_sexo,
    CASE WHEN p03 IS NULL OR TRIM(CAST(p03 AS VARCHAR)) = '' THEN 0 ELSE CAST(p03 AS INT) END as edad,
    CASE 
        WHEN CAST(NULLIF(TRIM(CAST(p03 AS VARCHAR)),'') AS INT) < 15 THEN 'Menores de 15'
        WHEN CAST(NULLIF(TRIM(CAST(p03 AS VARCHAR)),'') AS INT) < 25 THEN '15-24 anos'
        WHEN CAST(NULLIF(TRIM(CAST(p03 AS VARCHAR)),'') AS INT) < 40 THEN '25-39 anos'
        WHEN CAST(NULLIF(TRIM(CAST(p03 AS VARCHAR)),'') AS INT) < 65 THEN '40-64 anos'
        ELSE '65 anos y mas'
    END as rango_edad,
    dem_nivel_instruccion,
    dem_estado_civil,
    dem_etnia
FROM enemdu_silver_consolidado
WHERE dem_sexo IS NOT NULL AND dem_sexo != 'Desconocido'
  AND p03 IS NOT NULL AND TRIM(CAST(p03 AS VARCHAR)) != '';

-- ===== CARGA TABLA DE HECHOS =====
INSERT INTO fact_condiciones_vivienda (id_geografia, id_tiempo, id_demografia_jefe, cantidad_hogares, cuartos_totales, dormitorios_totales)
SELECT 
    g.id_geografia,
    t.id_tiempo,
    d.id_demografia_jefe,
    SUM(CAST(NULLIF(TRIM(CAST(s.fexp AS VARCHAR)),'') AS NUMERIC)),
    SUM(CAST(NULLIF(TRIM(CAST(s.vi06 AS VARCHAR)),'') AS NUMERIC) * CAST(NULLIF(TRIM(CAST(s.fexp AS VARCHAR)),'') AS NUMERIC)),
    SUM(CAST(NULLIF(TRIM(CAST(s.vi07 AS VARCHAR)),'') AS NUMERIC) * CAST(NULLIF(TRIM(CAST(s.fexp AS VARCHAR)),'') AS NUMERIC))
FROM enemdu_silver_consolidado s
JOIN dim_geografia g ON s.ciudad = g.ciudad AND s.prov = g.provincia AND s.geo_area = g.area
JOIN dim_tiempo t ON TRIM(CAST(s.periodo AS VARCHAR)) = t.periodo
JOIN dim_demografia_jefe d ON 
    s.dem_sexo = d.sexo AND
    CAST(NULLIF(TRIM(CAST(s.p03 AS VARCHAR)),'') AS INT) = d.edad AND
    s.dem_estado_civil = d.estado_civil AND
    s.dem_etnia = d.autoidentificacion_etnica
WHERE s.ciudad IS NOT NULL AND s.ciudad != ''
  AND TRIM(CAST(s.periodo AS VARCHAR)) != ''
  AND s.dem_sexo NOT IN ('Desconocido', '')
GROUP BY g.id_geografia, t.id_tiempo, d.id_demografia_jefe;
"""

tree = ET.parse('ETL_Gold_Maestro.ktr')
root = tree.getroot()
for step in root.findall('step'):
    if step.find('name').text == 'Generar DW (Constelacion)':
        step.find('sql').text = sql_query
        break

tree.write('ETL_Gold_Maestro.ktr', encoding='utf-8', xml_declaration=True)
print("ETL_Gold_Maestro.ktr actualizado con manejo de valores vacios!")
