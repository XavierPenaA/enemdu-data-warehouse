"""
Crea reportes tipo OLAP en Metabase con pivot tables y filtros interactivos,
equivalentes al ejemplo de Saiku del PDF del prof. Saquicela (UCuenca).
- Reporte 1: PEA total por provincia (tipo "monto de ventas por ciudades")
- Reporte 2: Ingreso promedio por año y nivel instruccion (tipo drill-down)
- Reporte 3: Hogares por provincia y tipo tenencia (tipo cubo 2)
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import requests

BASE = "http://localhost:3000"
token = requests.post(f'{BASE}/api/session',
    json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}).json()['id']
h = {'X-Metabase-Session': token, 'Content-Type': 'application/json'}

# Obtener DB id
dbs = requests.get(f'{BASE}/api/database', headers=h).json()
db_id = None
for db in dbs.get('data', dbs if isinstance(dbs, list) else []):
    if 'enemdu' in db.get('name', '').lower() or 'ENEMDU' in db.get('name', ''):
        db_id = db['id']
        break
if not db_id:
    # Tomar el ultimo que no sea el de sample
    for db in (dbs.get('data', dbs) if isinstance(dbs, dict) else dbs):
        if db.get('name') != 'Sample Database':
            db_id = db['id']
print(f'Usando DB id={db_id}')

SAIKU_CARDS = [
    {
        "name": "OLAP-1: PEA Total por Provincia (Cubo Laboral)",
        "display": "pivot",
        "description": "Equivalente al reporte de monto por ciudades en Saiku. Muestra PEA expandida por provincia y año con drill-down.",
        "sql": """
SELECT
    t.anio                                          AS "Año",
    t.trimestre                                     AS "Trimestre",
    g.provincia                                     AS "Provincia",
    g.area                                          AS "Área",
    ROUND(SUM(CASE WHEN l.condicion_actividad NOT ILIKE '%inactiv%'
                   AND l.condicion_actividad NOT ILIKE '%no aplica%'
              THEN f.cantidad_poblacion ELSE 0 END)) AS "PEA Total",
    ROUND(SUM(CASE WHEN l.condicion_actividad ILIKE '%desemple%'
              THEN f.cantidad_poblacion ELSE 0 END)) AS "Desempleados",
    ROUND(SUM(f.cantidad_poblacion))                AS "Poblacion Total"
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
GROUP BY t.anio, t.trimestre, g.provincia, g.area
ORDER BY t.anio, t.trimestre, g.provincia, g.area
""",
        "visualization_settings": {
            "pivot_table.column_split": {
                "rows": ["Año", "Trimestre", "Provincia"],
                "columns": ["Área"],
                "values": ["PEA Total", "Desempleados"]
            }
        }
    },
    {
        "name": "OLAP-2: Ingreso Promedio por Año e Instruccion (Drill-Down)",
        "display": "pivot",
        "description": "Drill-down Año → Nivel de Instruccion → Sexo para analizar ingresos, analogo a la jerarquia Año-Mes-Dia de Saiku.",
        "sql": """
SELECT
    t.anio                                AS "Año",
    d.nivel_instruccion                   AS "Nivel de Instrucción",
    d.sexo                                AS "Sexo",
    ROUND(SUM(f.cantidad_poblacion))      AS "Personas Ocupadas",
    ROUND(SUM(f.ingreso_total_expandido) /
          NULLIF(SUM(f.cantidad_poblacion), 0), 2) AS "Ingreso Promedio USD"
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
WHERE f.ingreso_total_expandido > 0
GROUP BY t.anio, d.nivel_instruccion, d.sexo
ORDER BY t.anio, d.nivel_instruccion, d.sexo
""",
        "visualization_settings": {
            "pivot_table.column_split": {
                "rows": ["Año", "Nivel de Instrucción"],
                "columns": ["Sexo"],
                "values": ["Ingreso Promedio USD", "Personas Ocupadas"]
            }
        }
    },
    {
        "name": "OLAP-3: Hogares por Provincia y Tenencia (Cubo Vivienda)",
        "display": "pivot",
        "description": "Equivalente al Reporte Cubo 2 del PDF. Hogares segun tipo de tenencia y provincia con jerarquia Año → Provincia → Área.",
        "sql": """
SELECT
    t.anio                            AS "Año",
    g.provincia                       AS "Provincia",
    g.area                            AS "Área",
    i.tenencia_vivienda               AS "Tenencia de Vivienda",
    ROUND(SUM(f.cantidad_hogares))    AS "Total Hogares"
FROM fact_condiciones_vivienda f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
GROUP BY t.anio, g.provincia, g.area, i.tenencia_vivienda
ORDER BY t.anio, g.provincia, g.area, "Total Hogares" DESC
""",
        "visualization_settings": {
            "pivot_table.column_split": {
                "rows": ["Año", "Provincia", "Área"],
                "columns": ["Tenencia de Vivienda"],
                "values": ["Total Hogares"]
            }
        }
    },
    {
        "name": "OLAP-4: Informalidad por Sector y Categoria (Multi-Cubo)",
        "display": "pivot",
        "description": "Schema con varios cubos: cruza sector de empleo con categoria ocupacional y rango de edad.",
        "sql": """
SELECT
    t.anio                                                AS "Año",
    l.sector_empleo                                       AS "Sector",
    l.categoria_ocupacional                               AS "Categoría Ocupacional",
    d.rango_edad                                          AS "Rango de Edad",
    ROUND(SUM(f.cantidad_poblacion))                      AS "Trabajadores",
    ROUND(SUM(f.ingreso_total_expandido) /
          NULLIF(SUM(f.cantidad_poblacion), 0), 2)        AS "Ingreso Promedio",
    ROUND(SUM(f.horas_totales_expandidas) /
          NULLIF(SUM(f.cantidad_poblacion), 0), 1)        AS "Horas/Semana"
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
WHERE l.sector_empleo IN ('Formal', 'Informal')
GROUP BY t.anio, l.sector_empleo, l.categoria_ocupacional, d.rango_edad
ORDER BY t.anio, l.sector_empleo, "Trabajadores" DESC
""",
        "visualization_settings": {
            "pivot_table.column_split": {
                "rows": ["Año", "Sector", "Categoría Ocupacional"],
                "columns": ["Rango de Edad"],
                "values": ["Trabajadores", "Ingreso Promedio"]
            }
        }
    }
]

# Crear las cards OLAP
created_cards = []
for card_def in SAIKU_CARDS:
    card = {
        "name": card_def["name"],
        "description": card_def["description"],
        "display": card_def["display"],
        "dataset_query": {
            "type": "native",
            "native": {"query": card_def["sql"].strip(), "template-tags": {}},
            "database": db_id
        },
        "visualization_settings": card_def["visualization_settings"]
    }
    r = requests.post(f'{BASE}/api/card', headers=h, json=card)
    if r.status_code in (200, 201):
        cid = r.json()['id']
        print(f'  [OK] Card creada: {card_def["name"]} (id={cid})')
        created_cards.append({'id': cid, 'name': card_def['name']})
    else:
        print(f'  [ERROR] {r.status_code}: {r.text[:200]}')

# Crear Dashboard OLAP
print('\nCreando Dashboard OLAP (estilo Saiku)...')
r = requests.post(f'{BASE}/api/dashboard', headers=h, json={
    "name": "OLAP: Cubos ENEMDU (Estilo Saiku) 2024-2026",
    "description": "Reportes tipo cubo multidimensional con pivot tables y drill-down, equivalente a los reportes Saiku del DW de ventas"
})
if r.status_code in (200, 201):
    dash_id = r.json()['id']
    print(f'  [OK] Dashboard OLAP creado (id={dash_id})')

    # Agregar todas las cards en layout 2x2
    dashcards = []
    positions = [(0,0,12,5), (5,0,12,5), (10,0,12,5), (15,0,12,5)]
    for i, (card, pos) in enumerate(zip(created_cards, positions)):
        row, col, sx, sy = pos[0], pos[1], pos[2], pos[3]
        dashcards.append({
            'id': -(i+1),
            'card_id': card['id'],
            'row': row, 'col': col,
            'size_x': sx, 'size_y': sy,
            'parameter_mappings': [],
            'visualization_settings': {}
        })

    r2 = requests.put(f'{BASE}/api/dashboard/{dash_id}', headers=h,
        json={'dashcards': dashcards})
    if r2.status_code == 200:
        added = len(r2.json().get('dashcards', []))
        print(f'  [OK] {added} pivot tables agregadas')
    else:
        print(f'  [ERROR] {r2.status_code}')

    print(f'\n{"="*60}')
    print(f'Dashboard OLAP: {BASE}/dashboard/{dash_id}')
    print(f'{"="*60}')
else:
    print(f'[ERROR] {r.status_code}: {r.text[:200]}')
