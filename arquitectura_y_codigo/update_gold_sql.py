import xml.etree.ElementTree as ET
import os

sql_query = """
-- Limpiar tablas si existen
DROP TABLE IF EXISTS fact_estadisticas_laborales CASCADE;
DROP TABLE IF EXISTS fact_condiciones_vivienda CASCADE;
DROP TABLE IF EXISTS dim_geografia CASCADE;
DROP TABLE IF EXISTS dim_tiempo CASCADE;
DROP TABLE IF EXISTS dim_demografia_trabajador CASCADE;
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

-- Dimension Demografia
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

-- ========================================================
-- CARGA DE DIMENSIONES DESDE LA CAPA PLATA
-- ========================================================

-- Cargar Tiempo
INSERT INTO dim_tiempo (periodo, anio, semestre, trimestre, mes)
SELECT DISTINCT 
    CAST(periodo AS VARCHAR) as periodo,
    CAST(LEFT(CAST(periodo AS VARCHAR), 4) AS INT) as anio,
    'Semestre 1' as semestre,
    'Trimestre 1' as trimestre,
    'Enero' as mes
FROM enemdu_silver_consolidado
WHERE periodo IS NOT NULL;

-- Cargar Geografia
INSERT INTO dim_geografia (ciudad, provincia, area)
SELECT DISTINCT 
    ciudad,
    prov,
    CASE WHEN CAST(area AS INT) = 1 THEN 'Urbana' ELSE 'Rural' END
FROM enemdu_silver_consolidado
WHERE ciudad IS NOT NULL;

-- Cargar Demografia
INSERT INTO dim_demografia_jefe (sexo, edad, rango_edad, nivel_instruccion, estado_civil, autoidentificacion_etnica)
SELECT DISTINCT 
    CASE WHEN CAST(p02 AS INT) = 1 THEN 'Hombre' ELSE 'Mujer' END as sexo,
    CAST(p03 AS INT) as edad,
    CASE 
        WHEN CAST(p03 AS INT) < 15 THEN 'Menores de 15'
        WHEN CAST(p03 AS INT) < 25 THEN '15-24 años'
        WHEN CAST(p03 AS INT) < 40 THEN '25-39 años'
        WHEN CAST(p03 AS INT) < 65 THEN '40-64 años'
        ELSE '65 años y más'
    END as rango_edad,
    CASE CAST(p10a AS INT)
        WHEN 1 THEN 'Ninguno'
        WHEN 2 THEN 'Centro de alfabetización'
        WHEN 3 THEN 'Primaria'
        WHEN 4 THEN 'Secundaria'
        WHEN 5 THEN 'Educación básica'
        WHEN 6 THEN 'Bachillerato'
        WHEN 9 THEN 'Superior universitaria'
        ELSE 'Desconocido'
    END as nivel_instruccion,
    CASE CAST(p06 AS INT)
        WHEN 1 THEN 'Unido'
        WHEN 2 THEN 'Casado'
        WHEN 3 THEN 'Divorciado'
        WHEN 6 THEN 'Soltero'
        ELSE 'Desconocido'
    END as estado_civil,
    CASE CAST(p15 AS INT)
        WHEN 1 THEN 'Indígena'
        WHEN 2 THEN 'Afroecuatoriano'
        WHEN 6 THEN 'Mestizo'
        WHEN 7 THEN 'Blanco'
        ELSE 'Otro'
    END as autoidentificacion_etnica
FROM enemdu_silver_consolidado
WHERE p03 IS NOT NULL;

-- ========================================================
-- CARGA DE HECHOS DESDE LA CAPA PLATA CON CRUCES (JOIN)
-- ========================================================

INSERT INTO fact_condiciones_vivienda (id_geografia, id_tiempo, id_demografia_jefe, cantidad_hogares, cuartos_totales, dormitorios_totales)
SELECT 
    g.id_geografia,
    t.id_tiempo,
    d.id_demografia_jefe,
    SUM(CAST(s.fexp AS NUMERIC)),
    SUM(CAST(s.vi06 AS NUMERIC) * CAST(s.fexp AS NUMERIC)),
    SUM(CAST(s.vi07 AS NUMERIC) * CAST(s.fexp AS NUMERIC))
FROM enemdu_silver_consolidado s
JOIN dim_geografia g ON s.ciudad = g.ciudad AND s.prov = g.provincia AND (CASE WHEN CAST(s.area AS INT) = 1 THEN 'Urbana' ELSE 'Rural' END) = g.area
JOIN dim_tiempo t ON CAST(s.periodo AS VARCHAR) = t.periodo
JOIN dim_demografia_jefe d ON 
    (CASE WHEN CAST(s.p02 AS INT) = 1 THEN 'Hombre' ELSE 'Mujer' END) = d.sexo AND
    CAST(s.p03 AS INT) = d.edad AND
    (CASE CAST(s.p06 AS INT) WHEN 1 THEN 'Unido' WHEN 2 THEN 'Casado' WHEN 3 THEN 'Divorciado' WHEN 6 THEN 'Soltero' ELSE 'Desconocido' END) = d.estado_civil AND
    (CASE CAST(s.p15 AS INT) WHEN 1 THEN 'Indígena' WHEN 2 THEN 'Afroecuatoriano' WHEN 6 THEN 'Mestizo' WHEN 7 THEN 'Blanco' ELSE 'Otro' END) = d.autoidentificacion_etnica
GROUP BY g.id_geografia, t.id_tiempo, d.id_demografia_jefe;

"""

tree = ET.parse('ETL_Gold_Maestro.ktr')
root = tree.getroot()

for step in root.findall('step'):
    if step.find('name').text == 'Generar DW (Constelacion)':
        step.find('sql').text = sql_query

tree.write('ETL_Gold_Maestro.ktr', encoding='utf-8', xml_declaration=True)
print("ETL_Gold_Maestro.ktr actualizado con la logica real de extraccion desde Silver!")
