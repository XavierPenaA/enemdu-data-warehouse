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

# Archive all existing pivot and base SQL cards to start completely clean and prevent duplicates
all_cards = requests.get(f'{BASE}/api/card', headers=h).json()
for c in all_cards:
    name = c['name']
    if any(p in name for p in ['[Pivot] P', '[Base SQL] P', 'OLAP-', 'TEST-OLAP-', 'TEST-MBQL-']):
        if not c.get('archived'):
            print(f"Archiving old card: {name} (id={c['id']})")
            requests.put(f'{BASE}/api/card/{c["id"]}', headers=h, json={"archived": True})

# 12 Analytical Questions with SQL queries and corresponding MBQL pivot configs
QUESTIONS_CONFIG = [
    {
        "id": 1,
        "name_base": "[Base SQL] P1: PEA y Desempleo",
        "name_pivot": "[Pivot] P1: PEA y Desempleo por Año/Provincia/Área",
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
        "values": ["PEA", "Desempleados"]
    },
    {
        "id": 2,
        "name_base": "[Base SQL] P2: Ingreso Promedio",
        "name_pivot": "[Pivot] P2: Ingreso Promedio por Instrucción/Sexo/Año",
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
        "values": ["Ingreso Promedio USD"]
    },
    {
        "id": 3,
        "name_base": "[Base SQL] P3: Horas Semanales",
        "name_pivot": "[Pivot] P3: Horas Semanales por Categoría/Sexo/Año",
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
        "values": ["Promedio Horas Semanales"]
    },
    {
        "id": 4,
        "name_base": "[Base SQL] P4: Tipo de Empleo",
        "name_pivot": "[Pivot] P4: Empleo Adecuado vs Subempleo por Área/Estado Civil/Año",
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
        "values": ["Población"]
    },
    {
        "id": 5,
        "name_base": "[Base SQL] P5: Tiempo de Búsqueda",
        "name_pivot": "[Pivot] P5: Tiempo de Búsqueda por Nivel Instrucción/Sexo/Año",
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
        "values": ["Promedio Semanas Búsqueda"]
    },
    {
        "id": 6,
        "name_base": "[Base SQL] P6: Informalidad",
        "name_pivot": "[Pivot] P6: Trabajadores Informales por Edad/Sector/Año",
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
        "values": ["Trabajadores"]
    },
    {
        "id": 7,
        "name_base": "[Base SQL] P7: Cobertura Agua Luz",
        "name_pivot": "[Pivot] P7: Cobertura de Agua y Luz por Provincia/Área/Año",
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
        "values": ["Pct Agua Pública", "Pct Luz Eléctrica"]
    },
    {
        "id": 8,
        "name_base": "[Base SQL] P8: Piso de Tierra",
        "name_pivot": "[Pivot] P8: Piso de Tierra por Demografía del Jefe/Provincia/Año",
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
        "values": ["Hogares Piso Tierra"]
    },
    {
        "id": 9,
        "name_base": "[Base SQL] P9: Hacinamiento",
        "name_pivot": "[Pivot] P9: Cuartos y Dormitorios por Hogar por Área/Provincia/Año",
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
        "values": ["Cuartos por Hogar", "Dormitorios por Hogar"]
    },
    {
        "id": 10,
        "name_base": "[Base SQL] P10: Tenencia de Vivienda",
        "name_pivot": "[Pivot] P10: Tenencia de Vivienda por Provincia/Área/Año",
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
        "values": ["Hogares"]
    },
    {
        "id": 11,
        "name_base": "[Base SQL] P11: Tipo de Alumbrado",
        "name_pivot": "[Pivot] P11: Tipo de Alumbrado por Área/Provincia/Año",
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
ORDER BY t.anio, g.provincia, "Hogares" DESC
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
        "values": ["Hogares"]
    },
    {
        "id": 12,
        "name_base": "[Base SQL] P12: Hacinamiento Crítico Sin Agua",
        "name_pivot": "[Pivot] P12: Hacinamiento Crítico Sin Agua por Provincia/Área/Año",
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
        "values": ["Hogares Críticos"]
    }
]

created_pivot_cards = []

for q in QUESTIONS_CONFIG:
    print(f"\nCreating Base SQL Card for P{q['id']}...")
    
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
    
    # 2. Create GUI Pivot card referencing the base card using structured MBQL with aggregations & breakouts
    print(f"Creating Pivot Card for P{q['id']}...")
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
    if r_pivot.status_code not in (200, 201):
        print(f"  [ERROR] creating pivot card for P{q['id']}: {r_pivot.status_code} - {r_pivot.text}")
        continue
        
    pivot_id = r_pivot.json()["id"]
    print(f"  [OK] Created Pivot card ID: {pivot_id}")
    created_pivot_cards.append(r_pivot.json())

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
        "description": "Reportes multidimensionales interactivos (estilo tablas dinámicas) para explorar las 12 preguntas de negocio"
    })
    dash_4 = r_dash.json()

dash_id = dash_4["id"]
print(f"\nDashboard 4 ID: {dash_id}")

# Arrange cards in dashboard (1 column layout, each card full width [size_x: 12] and tall [size_y: 6])
dashcards = []
for i, pc in enumerate(created_pivot_cards):
    row = i * 6
    dashcards.append({
        "id": -(i+1),
        "card_id": pc["id"],
        "row": row,
        "col": 0,
        "size_x": 12,
        "size_y": 6,
        "parameter_mappings": [],
        "visualization_settings": {}
    })

r_update = requests.put(f'{BASE}/api/dashboard/{dash_id}', headers=h, json={
    "dashcards": dashcards
})

if r_update.status_code == 200:
    print(f"\n[SUCCESS] Dashboard 4 successfully updated with all 12 pivot tables answering the report questions!")
    print(f"URL: {BASE}/dashboard/{dash_id}")
else:
    print(f"\n[ERROR] Updating dashboard 4: {r_update.status_code} - {r_update.text}")
