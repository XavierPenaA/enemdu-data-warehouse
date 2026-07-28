import requests
import json
import time

BASE = 'http://localhost:3000'
token = requests.post(f'{BASE}/api/session', json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}).json()['id']
h = {'X-Metabase-Session': token, 'Content-Type': 'application/json'}

# Fetch database ID
dbs = requests.get(f'{BASE}/api/database', headers=h).json()
db_id = None
for db in (dbs.get('data', dbs) if isinstance(dbs, dict) else dbs):
    if db.get('name') != 'Sample Database':
        db_id = db['id']
        break
print(f"Database ID: {db_id}")

# Archive all existing pivot, chart, and base SQL cards to start completely clean
all_cards = requests.get(f'{BASE}/api/card', headers=h).json()
for c in all_cards:
    name = c['name']
    if any(p in name for p in ['[Pivot] P', '[Base SQL] P', '[Gráfico] P', 'OLAP-', 'TEST-OLAP-', 'TEST-MBQL-']):
        if not c.get('archived'):
            print(f"Archiving old card: {name} (id={c['id']})")
            requests.put(f'{BASE}/api/card/{c["id"]}', headers=h, json={"archived": True})

# 13 Analytical Questions with SQL queries, MBQL config, Chart type and settings
# Note: Metabase renames columns during MBQL aggregation to 'sum', 'sum_2', 'avg', 'avg_2' in sequential order.
QUESTIONS_CONFIG = [
    {
        "id": 1,
        "name_base": "[Base SQL] P1: PEA y Desempleo",
        "name_pivot": "[Pivot] P1: PEA y Desempleo por Año/Provincia/Área",
        "name_chart": "[Gráfico] P1: Tendencia de PEA y Desempleo",
        "desc": "PEA y Desocupados por jerarquía geográfica y temporal (INEC ENEMDU)",
        "sql": """
SELECT 
    t.anio::text AS "Año",
    g.provincia AS "Provincia",
    g.area AS "Área",
    ROUND(SUM(CASE WHEN l.condicion_actividad ILIKE '%desemple%' THEN f.cantidad_poblacion ELSE 0 END)) AS "Desempleados",
    ROUND(SUM(CASE WHEN l.condicion_actividad NOT ILIKE '%inactiv%' AND l.condicion_actividad NOT ILIKE '%no aplica%' THEN f.cantidad_poblacion ELSE 0 END)) AS "PEA"
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
GROUP BY t.anio, g.provincia, g.area
ORDER BY t.anio, g.provincia, g.area
""",
        "mbql_agg": [
            ["sum", ["field", "PEA", {"base-type": "type/Number"}]],
            ["sum", ["field", "Desempleados", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Provincia", {"base-type": "type/Text"}],
            ["field", "Área", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Provincia"],
        "columns": ["Área"],
        "values": ["sum", "sum_2"], # 'sum' maps to sum of PEA, 'sum_2' to sum of Desempleados
        "chart_type": "line",
        "chart_settings": {
            "graph.x_axis_column_name": "Año",
            "graph.y_axis_column_names": ["sum", "sum_2"],
            "graph.dimensions": ["Año", "Provincia", "Área"],
            "graph.metrics": ["sum", "sum_2"]
        }
    },
    {
        "id": 2,
        "name_base": "[Base SQL] P2: Ingreso Promedio",
        "name_pivot": "[Pivot] P2: Ingreso Promedio por Instrucción/Sexo/Año",
        "name_chart": "[Gráfico] P2: Ingreso Promedio por Instrucción y Sexo",
        "desc": "Ingreso promedio mensual por nivel de instrucción y sexo",
        "sql": """
SELECT 
    t.anio::text AS "Año",
    d.nivel_instruccion AS "Nivel de Instrucción",
    d.sexo AS "Sexo",
    ROUND(SUM(f.ingreso_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 2) AS "Ingreso Promedio USD",
    ROUND(SUM(f.cantidad_poblacion)) AS "Personas Ocupadas"
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
WHERE f.ingreso_total_expandido > 0
GROUP BY t.anio, d.nivel_instruccion, d.sexo
ORDER BY t.anio, "Ingreso Promedio USD" DESC
""",
        "mbql_agg": [
            ["avg", ["field", "Ingreso Promedio USD", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Nivel de Instrucción", {"base-type": "type/Text"}],
            ["field", "Sexo", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Nivel de Instrucción"],
        "columns": ["Sexo"],
        "values": ["avg"], # 'avg' maps to avg of Ingreso Promedio USD
        "chart_type": "bar",
        "chart_settings": {
            "graph.x_axis_column_name": "Nivel de Instrucción",
            "graph.y_axis_column_names": ["avg"],
            "graph.dimensions": ["Nivel de Instrucción", "Sexo"],
            "graph.metrics": ["avg"]
        }
    },
    {
        "id": 3,
        "name_base": "[Base SQL] P3: Horas Semanales",
        "name_pivot": "[Pivot] P3: Horas Semanales por Categoría/Sexo/Año",
        "name_chart": "[Gráfico] P3: Promedio de Horas por Categoría y Sexo",
        "desc": "Promedio de horas trabajadas por semana por categoría ocupacional y sexo",
        "sql": """
SELECT 
    t.anio::text AS "Año",
    l.categoria_ocupacional AS "Categoría Ocupacional",
    d.sexo AS "Sexo",
    ROUND(SUM(f.horas_totales_expandidas) / NULLIF(SUM(f.cantidad_poblacion), 0), 1) AS "Promedio Horas Semanales"
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
WHERE f.horas_totales_expandidas > 0
GROUP BY t.anio, l.categoria_ocupacional, d.sexo
ORDER BY t.anio, "Promedio Horas Semanales" DESC
""",
        "mbql_agg": [
            ["avg", ["field", "Promedio Horas Semanales", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Categoría Ocupacional", {"base-type": "type/Text"}],
            ["field", "Sexo", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Categoría Ocupacional"],
        "columns": ["Sexo"],
        "values": ["avg"],
        "chart_type": "bar",
        "chart_settings": {
            "graph.x_axis_column_name": "Categoría Ocupacional",
            "graph.y_axis_column_names": ["avg"],
            "graph.dimensions": ["Categoría Ocupacional", "Sexo"],
            "graph.metrics": ["avg"]
        }
    },
    {
        "id": 4,
        "name_base": "[Base SQL] P4: Tipo de Empleo",
        "name_pivot": "[Pivot] P4: Empleo Adecuado vs Subempleo por Área/Estado Civil/Año",
        "name_chart": "[Gráfico] P4: Distribución de Población Ocupada por Condición",
        "desc": "Clasificación laboral detallada (Empleo Adecuado, Subempleo, etc.) por área y estado civil",
        "sql": """
SELECT 
    t.anio::text AS "Año",
    g.provincia AS "Provincia",
    g.area AS "Área",
    d.estado_civil AS "Estado Civil",
    l.condicion_actividad AS "Condición de Actividad",
    ROUND(SUM(f.cantidad_poblacion)) AS "Población"
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
WHERE l.condicion_actividad ILIKE '%empleo%' OR l.condicion_actividad ILIKE '%subempleo%'
GROUP BY t.anio, g.provincia, g.area, d.estado_civil, l.condicion_actividad
ORDER BY t.anio, g.provincia, g.area, "Población" DESC
""",
        "mbql_agg": [
            ["sum", ["field", "Población", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Provincia", {"base-type": "type/Text"}],
            ["field", "Área", {"base-type": "type/Text"}],
            ["field", "Condición de Actividad", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Provincia", "Área"],
        "columns": ["Condición de Actividad"],
        "values": ["sum"],
        "chart_type": "bar",
        "chart_settings": {
            "graph.x_axis_column_name": "Área",
            "graph.y_axis_column_names": ["sum"],
            "graph.dimensions": ["Área", "Condición de Actividad"],
            "graph.metrics": ["sum"]
        }
    },
    {
        "id": 5,
        "name_base": "[Base SQL] P5: Tiempo de Búsqueda",
        "name_pivot": "[Pivot] P5: Tiempo de Búsqueda por Nivel Instrucción/Sexo/Año",
        "name_chart": "[Gráfico] P5: Promedio Semanas de Búsqueda por Nivel y Sexo",
        "desc": "Semanas promedio de búsqueda de trabajo para la población desocupada",
        "sql": """
SELECT 
    t.anio::text AS "Año",
    d.nivel_instruccion AS "Nivel de Instrucción",
    d.sexo AS "Sexo",
    ROUND(SUM(f.tiempo_busqueda_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 1) AS "Promedio Semanas Búsqueda"
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
WHERE f.tiempo_busqueda_total_expandido > 0
GROUP BY t.anio, d.nivel_instruccion, d.sexo
ORDER BY t.anio, "Promedio Semanas Búsqueda" DESC
""",
        "mbql_agg": [
            ["avg", ["field", "Promedio Semanas Búsqueda", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Nivel de Instrucción", {"base-type": "type/Text"}],
            ["field", "Sexo", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Nivel de Instrucción"],
        "columns": ["Sexo"],
        "values": ["avg"],
        "chart_type": "bar",
        "chart_settings": {
            "graph.x_axis_column_name": "Nivel de Instrucción",
            "graph.y_axis_column_names": ["avg"],
            "graph.dimensions": ["Nivel de Instrucción", "Sexo"],
            "graph.metrics": ["avg"]
        }
    },
    {
        "id": 6,
        "name_base": "[Base SQL] P6: Informalidad",
        "name_pivot": "[Pivot] P6: Trabajadores Informales por Edad/Sector/Año",
        "name_chart": "[Gráfico] P6: Distribución de Informales por Rango de Edad",
        "desc": "Distribución e ingresos promedio de trabajadores informales",
        "sql": """
SELECT 
    t.anio::text AS "Año",
    l.categoria_ocupacional AS "Categoría Ocupacional",
    d.rango_edad AS "Rango de Edad",
    ROUND(SUM(f.cantidad_poblacion)) AS "Trabajadores"
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
WHERE l.sector_empleo = 'Informal'
GROUP BY t.anio, l.categoria_ocupacional, d.rango_edad
ORDER BY t.anio, "Trabajadores" DESC
""",
        "mbql_agg": [
            ["sum", ["field", "Trabajadores", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Categoría Ocupacional", {"base-type": "type/Text"}],
            ["field", "Rango de Edad", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Categoría Ocupacional"],
        "columns": ["Rango de Edad"],
        "values": ["sum"],
        "chart_type": "bar",
        "chart_settings": {
            "graph.x_axis_column_name": "Categoría Ocupacional",
            "graph.y_axis_column_names": ["sum"],
            "graph.dimensions": ["Categoría Ocupacional", "Rango de Edad"],
            "graph.metrics": ["sum"]
        }
    },
    {
        "id": 7,
        "name_base": "[Base SQL] P7: Cobertura Agua Luz",
        "name_pivot": "[Pivot] P7: Cobertura de Agua y Luz por Provincia/Área/Año",
        "name_chart": "[Gráfico] P7: Porcentaje de Cobertura por Servicios Básicos",
        "desc": "Porcentaje de cobertura de agua por red pública y energía eléctrica",
        "sql": """
SELECT 
    t.anio::text AS "Año",
    g.provincia AS "Provincia",
    g.area AS "Área",
    ROUND(100.0 * SUM(CASE WHEN i.fuente_agua = 'Red publica' THEN f.cantidad_hogares ELSE 0 END) / NULLIF(SUM(f.cantidad_hogares), 0), 1) AS "Pct Agua Pública",
    ROUND(100.0 * SUM(CASE WHEN i.tipo_alumbrado = 'Red empresa electrica' THEN f.cantidad_hogares ELSE 0 END) / NULLIF(SUM(f.cantidad_hogares), 0), 1) AS "Pct Luz Eléctrica"
FROM fact_condiciones_vivienda f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
GROUP BY t.anio, g.provincia, g.area
ORDER BY t.anio, g.provincia, g.area
""",
        "mbql_agg": [
            ["avg", ["field", "Pct Agua Pública", {"base-type": "type/Number"}]],
            ["avg", ["field", "Pct Luz Eléctrica", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Provincia", {"base-type": "type/Text"}],
            ["field", "Área", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Provincia", "Área"],
        "columns": [],
        "values": ["avg", "avg_2"], # 'avg' is Pct Agua, 'avg_2' is Pct Luz
        "chart_type": "bar",
        "chart_settings": {
            "graph.x_axis_column_name": "Provincia",
            "graph.y_axis_column_names": ["avg", "avg_2"],
            "graph.dimensions": ["Provincia"],
            "graph.metrics": ["avg", "avg_2"]
        }
    },
    {
        "id": 8,
        "name_base": "[Base SQL] P8: Piso de Tierra",
        "name_pivot": "[Pivot] P8: Piso de Tierra por Demografía del Jefe/Provincia/Año",
        "name_chart": "[Gráfico] P8: Hogares con Piso de Tierra por Sexo del Jefe",
        "desc": "Volumen de hogares con piso de tierra cruzados por edad y sexo del jefe de hogar",
        "sql": """
SELECT 
    t.anio::text AS "Año",
    g.provincia AS "Provincia",
    dj.sexo_jefe AS "Sexo Jefe",
    ROUND(SUM(f.cantidad_hogares)) AS "Hogares Piso Tierra"
FROM fact_condiciones_vivienda f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_demografia_jefe dj ON f.id_demografia_jefe = dj.id_demografia_jefe
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
WHERE i.material_piso = 'Tierra'
GROUP BY t.anio, g.provincia, dj.sexo_jefe
ORDER BY t.anio, g.provincia, "Hogares Piso Tierra" DESC
""",
        "mbql_agg": [
            ["sum", ["field", "Hogares Piso Tierra", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Provincia", {"base-type": "type/Text"}],
            ["field", "Sexo Jefe", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Provincia"],
        "columns": ["Sexo Jefe"],
        "values": ["sum"],
        "chart_type": "bar",
        "chart_settings": {
            "graph.x_axis_column_name": "Provincia",
            "graph.y_axis_column_names": ["sum"],
            "graph.dimensions": ["Provincia", "Sexo Jefe"],
            "graph.metrics": ["sum"]
        }
    },
    {
        "id": 9,
        "name_base": "[Base SQL] P9: Hacinamiento",
        "name_pivot": "[Pivot] P9: Cuartos y Dormitorios por Hogar por Área/Provincia/Año",
        "name_chart": "[Gráfico] P9: Promedio de Habitaciones por Año",
        "desc": "Promedio de cuartos y dormitorios por vivienda en zonas urbanas y rurales",
        "sql": """
SELECT 
    t.anio::text AS "Año",
    g.provincia AS "Provincia",
    g.area AS "Área",
    ROUND(SUM(f.cuartos_totales_expandidos) / NULLIF(SUM(f.cantidad_hogares), 0), 2) AS "Cuartos por Hogar",
    ROUND(SUM(f.dormitorios_totales_expandidos) / NULLIF(SUM(f.cantidad_hogares), 0), 2) AS "Dormitorios por Hogar"
FROM fact_condiciones_vivienda f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
GROUP BY t.anio, g.provincia, g.area
ORDER BY t.anio, g.provincia, g.area
""",
        "mbql_agg": [
            ["avg", ["field", "Cuartos por Hogar", {"base-type": "type/Number"}]],
            ["avg", ["field", "Dormitorios por Hogar", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Provincia", {"base-type": "type/Text"}],
            ["field", "Área", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Provincia", "Área"],
        "columns": [],
        "values": ["avg", "avg_2"], # 'avg' is Cuartos, 'avg_2' is Dormitorios
        "chart_type": "line",
        "chart_settings": {
            "graph.x_axis_column_name": "Año",
            "graph.y_axis_column_names": ["avg", "avg_2"],
            "graph.dimensions": ["Año"],
            "graph.metrics": ["avg", "avg_2"]
        }
    },
    {
        "id": 10,
        "name_base": "[Base SQL] P10: Tenencia de Vivienda",
        "name_pivot": "[Pivot] P10: Tenencia de Vivienda por Provincia/Área/Año",
        "name_chart": "[Gráfico] P10: Modalidades de Tenencia de la Vivienda",
        "desc": "Distribución de modalidades de tenencia (propia, rentada, prestada)",
        "sql": """
SELECT 
    t.anio::text AS "Año",
    g.provincia AS "Provincia",
    g.area AS "Área",
    i.tenencia_vivienda AS "Tenencia de Vivienda",
    ROUND(SUM(f.cantidad_hogares)) AS "Hogares"
FROM fact_condiciones_vivienda f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
GROUP BY t.anio, g.provincia, g.area, i.tenencia_vivienda
ORDER BY t.anio, g.provincia, "Hogares" DESC
""",
        "mbql_agg": [
            ["sum", ["field", "Hogares", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Provincia", {"base-type": "type/Text"}],
            ["field", "Área", {"base-type": "type/Text"}],
            ["field", "Tenencia de Vivienda", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Provincia", "Área"],
        "columns": ["Tenencia de Vivienda"],
        "values": ["sum"],
        "chart_type": "bar",
        "chart_settings": {
            "graph.x_axis_column_name": "Provincia",
            "graph.y_axis_column_names": ["sum"],
            "graph.dimensions": ["Provincia", "Tenencia de Vivienda"],
            "graph.metrics": ["sum"]
        }
    },
    {
        "id": 11,
        "name_base": "[Base SQL] P11: Tipo de Alumbrado",
        "name_pivot": "[Pivot] P11: Tipo de Alumbrado por Área/Provincia/Año",
        "name_chart": "[Gráfico] P11: Cobertura y Tipos de Energía para Alumbrado",
        "desc": "Distribución del tipo de energía para iluminación en el hogar",
        "sql": """
SELECT 
    t.anio::text AS "Año",
    g.provincia AS "Provincia",
    g.area AS "Área",
    i.tipo_alumbrado AS "Tipo de Alumbrado",
    ROUND(SUM(f.cantidad_hogares)) AS "Hogares"
FROM fact_condiciones_vivienda f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
GROUP BY t.anio, g.provincia, g.area, i.tipo_alumbrado
ORDER BY t.anio, "Hogares" DESC
""",
        "mbql_agg": [
            ["sum", ["field", "Hogares", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Provincia", {"base-type": "type/Text"}],
            ["field", "Área", {"base-type": "type/Text"}],
            ["field", "Tipo de Alumbrado", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Provincia", "Área"],
        "columns": ["Tipo de Alumbrado"],
        "values": ["sum"],
        "chart_type": "bar",
        "chart_settings": {
            "graph.x_axis_column_name": "Provincia",
            "graph.y_axis_column_names": ["sum"],
            "graph.dimensions": ["Provincia", "Tipo de Alumbrado"],
            "graph.metrics": ["sum"]
        }
    },
    {
        "id": 12,
        "name_base": "[Base SQL] P12: Hacinamiento Crítico Sin Agua",
        "name_pivot": "[Pivot] P12: Hacinamiento Crítico Sin Agua por Provincia/Área/Año",
        "name_chart": "[Gráfico] P12: Hogares en Situación de Vulnerabilidad Crítica",
        "desc": "Cantidad de hogares vulnerables en hacinamiento crítico y sin agua potable",
        "sql": """
SELECT 
    t.anio::text AS "Año",
    g.provincia AS "Provincia",
    g.area AS "Área",
    ROUND(SUM(f.cantidad_hogares)) AS "Hogares Críticos"
FROM fact_condiciones_vivienda f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
WHERE i.num_dormitorios <= 1
  AND i.fuente_agua != 'Red publica'
GROUP BY t.anio, g.provincia, g.area
ORDER BY t.anio, g.provincia, "Hogares Críticos" DESC
""",
        "mbql_agg": [
            ["sum", ["field", "Hogares Críticos", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Provincia", {"base-type": "type/Text"}],
            ["field", "Área", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Provincia", "Área"],
        "columns": [],
        "values": ["sum"],
        "chart_type": "bar",
        "chart_settings": {
            "graph.x_axis_column_name": "Provincia",
            "graph.y_axis_column_names": ["sum"],
            "graph.dimensions": ["Provincia"],
            "graph.metrics": ["sum"]
        }
    },
    {
        "id": 13,
        "name_base": "[Base SQL] P13: Cruce Drill-Across",
        "name_pivot": "[Pivot] P13: Ingresos, Desempleo y Hacinamiento Provincial (Drill-Across)",
        "name_chart": "[Gráfico] P13: Cruce Histórico de Ingresos y Desocupación",
        "desc": "Cruce analítico multidimensional de ambas tablas de hechos (Laboral y Vivienda)",
        "sql": """
WITH query_laboral AS (
    SELECT 
        g.provincia,
        t.anio::text AS "Año",
        ROUND(
            SUM(CASE WHEN f.ingreso_total_expandido > 0 AND f.ingreso_total_expandido < 999999 * f.cantidad_poblacion THEN f.ingreso_total_expandido ELSE 0 END) / 
            NULLIF(SUM(CASE WHEN f.ingreso_total_expandido > 0 AND f.ingreso_total_expandido < 999999 * f.cantidad_poblacion THEN f.cantidad_poblacion ELSE 0 END), 0), 
            2
        ) as "Ingreso Promedio",
        ROUND(
            100.0 * SUM(CASE WHEN l.condicion_actividad LIKE 'Desempleo%' THEN f.cantidad_poblacion ELSE 0 END) / 
            NULLIF(SUM(CASE WHEN l.condicion_actividad NOT IN ('Inactivo', 'No aplica') THEN f.cantidad_poblacion ELSE 0 END), 0), 
            2
        ) as "Tasa Desempleo"
    FROM fact_estadisticas_laborales f
    JOIN dim_geografia g ON f.id_geografia = g.id_geografia
    JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
    JOIN dim_laboral l ON f.id_laboral = l.id_laboral
    GROUP BY g.provincia, t.anio
),
query_vivienda AS (
    SELECT 
        g.provincia,
        t.anio::text AS "Año",
        ROUND(SUM(f.cantidad_hogares)) as "Total Hogares",
        ROUND(SUM(f.habitantes_totales_expandidos) / NULLIF(SUM(f.dormitorios_totales_expandidos), 0), 2) as "Personas por Dormitorio",
        ROUND(100.0 * SUM(CASE WHEN i.fuente_agua = 'Red publica' THEN f.cantidad_hogares ELSE 0 END) / 
              NULLIF(SUM(f.cantidad_hogares), 0), 1) as "Pct Agua Red Publica"
    FROM fact_condiciones_vivienda f
    JOIN dim_geografia g ON f.id_geografia = g.id_geografia
    JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
    JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
    GROUP BY g.provincia, t.anio
)
SELECT 
    l."Año",
    l.provincia AS "Provincia",
    l."Ingreso Promedio",
    l."Tasa Desempleo",
    v."Total Hogares",
    v."Personas por Dormitorio",
    v."Pct Agua Red Publica"
FROM query_laboral l
JOIN query_vivienda v ON l.provincia = v.provincia AND l."Año" = v."Año"
ORDER BY l."Año", l."Ingreso Promedio" DESC
""",
        "mbql_agg": [
            ["avg", ["field", "Ingreso Promedio", {"base-type": "type/Number"}]],
            ["avg", ["field", "Tasa Desempleo", {"base-type": "type/Number"}]],
            ["sum", ["field", "Total Hogares", {"base-type": "type/Number"}]],
            ["avg", ["field", "Personas por Dormitorio", {"base-type": "type/Number"}]],
            ["avg", ["field", "Pct Agua Red Publica", {"base-type": "type/Number"}]]
        ],
        "mbql_breakout": [
            ["field", "Año", {"base-type": "type/Text"}],
            ["field", "Provincia", {"base-type": "type/Text"}]
        ],
        "rows": ["Año", "Provincia"],
        "columns": [],
        "values": ["avg", "avg_2", "sum", "avg_3", "avg_4"],
        "chart_type": "line",
        "chart_settings": {
            "graph.x_axis_column_name": "Provincia",
            "graph.y_axis_column_names": ["avg", "avg_2"],
            "graph.dimensions": ["Provincia"],
            "graph.metrics": ["avg", "avg_2"]
        }
    }
]

created_pivot_cards = []
created_chart_cards = []

for q in QUESTIONS_CONFIG:
    print(f"\nProcessing P{q['id']}...")
    
    # 1. Create Base SQL Question
    base_payload = {
        "name": q["name_base"],
        "description": f"Consulta base agregada para la pregunta {q['id']}. {q['desc']}",
        "display": "table",
        "dataset_query": {
            "database": db_id,
            "type": "native",
            "native": {"query": q["sql"].strip(), "template-tags": {}},
        },
        "visualization_settings": {}
    }
    
    r_base = requests.post(f'{BASE}/api/card', headers=h, json=base_payload)
    if r_base.status_code not in (200, 201):
        print(f"  [ERROR] creating base card for P{q['id']}: {r_base.status_code} - {r_base.text}")
        continue
    
    base_id = r_base.json()["id"]
    print(f"  [OK] Created Base SQL card ID: {base_id}")
    
    # 2. Create GUI Pivot card referencing the base card using structured MBQL
    print(f"  Creating Pivot Card...")
    pivot_payload = {
        "name": q["name_pivot"],
        "description": f"Tabla dinámica interactiva para la pregunta {q['id']}. {q['desc']}",
        "display": "pivot",
        "dataset_query": {
            "database": db_id,
            "type": "query",
            "query": {
                "source-table": f"card__{base_id}",
                "aggregation": q["mbql_agg"],
                "breakout": q["mbql_breakout"]
            }
        },
        "visualization_settings": {
            "pivot_table.column_split": {
                "rows": q["rows"],
                "columns": q["columns"],
                "values": q["values"]
            }
        }
    }
    
    r_pivot = requests.post(f'{BASE}/api/card', headers=h, json=pivot_payload)
    if r_pivot.status_code in (200, 201):
        pivot_id = r_pivot.json()["id"]
        print(f"  [OK] Created Pivot card ID: {pivot_id}")
        created_pivot_cards.append(r_pivot.json())
    else:
        print(f"  [ERROR] creating pivot card for P{q['id']}: {r_pivot.status_code} - {r_pivot.text}")
        continue

    # 3. Create GUI Chart card referencing the base card using structured MBQL
    print(f"  Creating Chart Card ({q['chart_type']})...")
    chart_payload = {
        "name": q["name_chart"],
        "description": f"Gráfico visual para la pregunta {q['id']}. {q['desc']}",
        "display": q["chart_type"],
        "dataset_query": {
            "database": db_id,
            "type": "query",
            "query": {
                "source-table": f"card__{base_id}",
                "aggregation": q["mbql_agg"],
                "breakout": q["mbql_breakout"]
            }
        },
        "visualization_settings": q["chart_settings"]
    }
    
    r_chart = requests.post(f'{BASE}/api/card', headers=h, json=chart_payload)
    if r_chart.status_code in (200, 201):
        chart_id = r_chart.json()["id"]
        print(f"  [OK] Created Chart card ID: {chart_id}")
        created_chart_cards.append(r_chart.json())
    else:
        print(f"  [ERROR] creating chart card for P{q['id']}: {r_chart.status_code} - {r_chart.text}")
        created_chart_cards.append(None)

# Find or recreate Dashboard 4 (OLAP Dashboard)
dashes = requests.get(f'{BASE}/api/dashboard', headers=h).json()
dash_4 = None
for d in dashes:
    if "OLAP: Cubos ENEMDU" in d['name']:
        dash_4 = d
        break

if not dash_4:
    print("\nCreating Dashboard 4...")
    r_dash = requests.post(f'{BASE}/api/dashboard', headers=h, json={
        "name": "OLAP: Cubos ENEMDU (Estilo Saiku) 2024-2026",
        "description": "Reportes multidimensionales interactivos (estilo tablas dinámicas) para explorar las 13 preguntas de negocio"
    })
    dash_4 = r_dash.json()

dash_id = dash_4["id"]
print(f"\nDashboard 4 ID: {dash_id}")

# Arrange cards in dashboard side-by-side:
# Column 0: Pivot (width 6, height 6)
# Column 6: Chart (width 6, height 6)
dashcards = []
for i, (pc, cc) in enumerate(zip(created_pivot_cards, created_chart_cards)):
    row = i * 6
    # Add Pivot Card
    dashcards.append({
        "id": -(2 * i + 1),
        "card_id": pc["id"],
        "row": row,
        "col": 0,
        "size_x": 6,
        "size_y": 6,
        "parameter_mappings": [],
        "visualization_settings": {}
    })
    # Add Chart Card if successfully created
    if cc:
        dashcards.append({
            "id": -(2 * i + 2),
            "card_id": cc["id"],
            "row": row,
            "col": 6,
            "size_x": 6,
            "size_y": 6,
            "parameter_mappings": [],
            "visualization_settings": {}
        })

r_update = requests.put(f'{BASE}/api/dashboard/{dash_id}', headers=h, json={
    "dashcards": dashcards
})

if r_update.status_code == 200:
    print(f"\n[SUCCESS] Dashboard 4 successfully updated with side-by-side Pivot Tables & Charts for all 13 questions!")
    print(f"URL: {BASE}/dashboard/{dash_id}")
else:
    print(f"\n[ERROR] Updating dashboard 4: {r_update.status_code} - {r_update.text}")
