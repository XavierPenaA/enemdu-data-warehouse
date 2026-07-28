"""
Script de configuracion automatica de Metabase.
Configura la base de datos PostgreSQL y crea los dashboards con los 12 indicadores.
Requiere que Metabase este corriendo en http://localhost:3000
"""
import requests
import json
import time
import sys
import io

# Fix encoding for Windows cp1252 consoles
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

BASE_URL = "http://localhost:3000"
ADMIN_EMAIL = "xavitan10@gmail.com"
ADMIN_PASSWORD = "admin3000"

# ─────────────────────────────────────────────────────────────────────────────
# 1. SETUP INICIAL (si Metabase es primera vez)
# ─────────────────────────────────────────────────────────────────────────────
def do_first_time_setup():
    """Realiza el setup inicial de Metabase via API si aun no tiene admin."""
    # Obtener setup token
    try:
        r = requests.get(f"{BASE_URL}/api/session/properties", timeout=10)
        props = r.json()
        setup_token = props.get("setup-token")
        if not setup_token:
            print("  [INFO] No hay setup-token, Metabase ya fue configurado antes")
            return False
    except:
        return False

    print(f"  [INFO] Setup token encontrado, realizando setup inicial...")
    payload = {
        "token": setup_token,
        "prefs": {"site_name": "ENEMDU Data Warehouse", "allow_tracking": False},
        "database": None,
        "user": {
            "first_name": "Admin",
            "last_name": "ENEMDU",
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD,
            "site_name": "ENEMDU DW"
        }
    }
    r = requests.post(f"{BASE_URL}/api/setup", json=payload, timeout=30)
    if r.status_code in (200, 201):
        print("  [OK] Setup inicial completado")
        return True
    else:
        print(f"  [WARN] Setup response: {r.status_code} - {r.text[:200]}")
        return False

def get_session_token():
    """Obtiene el token de sesion. Si es primera vez, hace el setup."""
    print("Conectando a Metabase...")
    
    # Verificar si Metabase está listo
    for i in range(30):
        try:
            r = requests.get(f"{BASE_URL}/api/health", timeout=5)
            if r.status_code == 200:
                print(f"  [OK] Metabase responde")
                break
        except:
            pass
        print(f"  Esperando que Metabase inicie... ({i+1}/30)")
        time.sleep(5)
    
    # Intentar setup inicial
    try:
        do_first_time_setup()
        time.sleep(3)
    except Exception as e:
        print(f"  [INFO] Setup check: {e}")
    
    # Intentar login
    for creds in [
        {"username": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
        {"username": "admin@admin.com", "password": "admin123"},
    ]:
        try:
            r = requests.post(f"{BASE_URL}/api/session", json=creds)
            if r.status_code == 200:
                token = r.json()["id"]
                print(f"  [OK] Login exitoso como {creds['username']}")
                return token
        except:
            pass
    
    print("  [ERROR] No se pudo hacer login. Necesitas hacer el setup inicial primero.")
    print("   Ve a http://localhost:3000 y crea una cuenta, luego ejecuta este script de nuevo.")
    print("   Credenciales sugeridas: admin@enemdu.ec / Admin1234!")
    sys.exit(1)

# ─────────────────────────────────────────────────────────────────────────────
# 2. CONFIGURAR BASE DE DATOS
# ─────────────────────────────────────────────────────────────────────────────
def setup_database(headers):
    """Conecta PostgreSQL enemdu_dw a Metabase."""
    print("\nConfigurando base de datos PostgreSQL...")
    
    # Verificar si ya existe
    r = requests.get(f"{BASE_URL}/api/database", headers=headers)
    databases = r.json().get("data", [])
    for db in databases:
        if db.get("name") == "ENEMDU Data Warehouse":
            print(f"  ✅ Base de datos ya existe (id={db['id']})")
            return db["id"]
    
    # Crear la conexión
    db_config = {
        "name": "ENEMDU Data Warehouse",
        "engine": "postgres",
        "details": {
            "host": "localhost",
            "port": 5432,
            "dbname": "enemdu_dw",
            "user": "postgres",
            "password": "admin",
            "schema-filters-type": "all",
            "ssl": False
        }
    }
    r = requests.post(f"{BASE_URL}/api/database", headers=headers, json=db_config)
    if r.status_code in (200, 201):
        db_id = r.json()["id"]
        print(f"  ✅ Base de datos creada (id={db_id})")
        # Esperar sincronización
        print("  Sincronizando tablas (30s)...")
        time.sleep(30)
        return db_id
    else:
        print(f"  ❌ Error creando BD: {r.status_code} - {r.text[:200]}")
        return None

# ─────────────────────────────────────────────────────────────────────────────
# 3. CREAR DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────
def create_dashboard(headers, name, description):
    """Crea un dashboard y retorna su ID."""
    # Verificar si ya existe
    r = requests.get(f"{BASE_URL}/api/dashboard", headers=headers)
    if r.status_code == 200:
        for d in r.json():
            if d.get("name") == name:
                print(f"  📊 Dashboard '{name}' ya existe (id={d['id']})")
                return d["id"]
    
    r = requests.post(f"{BASE_URL}/api/dashboard", headers=headers, json={
        "name": name,
        "description": description
    })
    if r.status_code in (200, 201):
        dash_id = r.json()["id"]
        print(f"  ✅ Dashboard '{name}' creado (id={dash_id})")
        return dash_id
    else:
        print(f"  ❌ Error: {r.status_code} - {r.text[:200]}")
        return None

# ─────────────────────────────────────────────────────────────────────────────
# 4. CREAR PREGUNTA (CARD)
# ─────────────────────────────────────────────────────────────────────────────
def create_card(headers, db_id, name, sql, display="table", description=""):
    """Crea una pregunta SQL en Metabase."""
    card = {
        "name": name,
        "description": description,
        "display": display,
        "dataset_query": {
            "type": "native",
            "native": {
                "query": sql,
                "template-tags": {}
            },
            "database": db_id
        },
        "visualization_settings": {}
    }
    r = requests.post(f"{BASE_URL}/api/card", headers=headers, json=card)
    if r.status_code in (200, 201):
        card_id = r.json()["id"]
        return card_id
    else:
        print(f"    ❌ Error creando card '{name}': {r.status_code}")
        return None

# ─────────────────────────────────────────────────────────────────────────────
# 5. AGREGAR CARD AL DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────
def add_card_to_dashboard(headers, dash_id, card_id, row, col, size_x=6, size_y=4):
    """Agrega una card al dashboard en posición específica."""
    r = requests.post(
        f"{BASE_URL}/api/dashboard/{dash_id}/cards",
        headers=headers,
        json={
            "cardId": card_id,
            "row": row,
            "col": col,
            "size_x": size_x,
            "size_y": size_y
        }
    )
    return r.status_code in (200, 201)

# ─────────────────────────────────────────────────────────────────────────────
# QUERIES Y VISUALIZACIONES
# ─────────────────────────────────────────────────────────────────────────────
LABOR_QUERIES = [
    {
        "name": "P1. PEA y Desempleo por Año y Área",
        "display": "bar",
        "description": "Evolución de la PEA y desempleo por área geográfica (urbana/rural) 2024-2026",
        "sql": """
SELECT 
    t.anio::text AS anio,
    g.area,
    ROUND(SUM(CASE WHEN l.condicion_actividad ILIKE '%desemple%' THEN f.cantidad_poblacion ELSE 0 END)) AS desempleados,
    ROUND(SUM(CASE WHEN l.condicion_actividad NOT ILIKE '%inactiv%' AND l.condicion_actividad NOT ILIKE '%no aplica%' THEN f.cantidad_poblacion ELSE 0 END)) AS pea
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
GROUP BY t.anio, g.area
ORDER BY t.anio, g.area
"""
    },
    {
        "name": "P2. Ingreso Promedio por Instrucción y Sexo",
        "display": "bar",
        "description": "Ingreso laboral promedio por nivel de instrucción y sexo",
        "sql": """
SELECT 
    t.anio::text AS anio,
    d.nivel_instruccion,
    d.sexo,
    ROUND(SUM(f.ingreso_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 2) AS ingreso_promedio
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
WHERE f.ingreso_total_expandido > 0
GROUP BY t.anio, d.nivel_instruccion, d.sexo
ORDER BY t.anio, ingreso_promedio DESC
LIMIT 30
"""
    },
    {
        "name": "P3. Horas Semanales por Categoría Ocupacional",
        "display": "bar",
        "description": "Promedio de horas trabajadas por categoría ocupacional 2024-2026",
        "sql": """
SELECT 
    t.anio::text AS anio,
    l.categoria_ocupacional,
    ROUND(SUM(f.horas_totales_expandidas) / NULLIF(SUM(f.cantidad_poblacion), 0), 1) AS promedio_horas
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
WHERE f.horas_totales_expandidas > 0
GROUP BY t.anio, l.categoria_ocupacional
ORDER BY t.anio, promedio_horas DESC
"""
    },
    {
        "name": "P4. Empleo Adecuado vs Subempleo por Área",
        "display": "bar",
        "description": "Distribución de condiciones de empleo por área geográfica",
        "sql": """
SELECT 
    g.area,
    l.condicion_actividad,
    ROUND(SUM(f.cantidad_poblacion)) AS poblacion
FROM fact_estadisticas_laborales f
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
WHERE l.condicion_actividad ILIKE '%empleo%' OR l.condicion_actividad ILIKE '%subempleo%'
GROUP BY g.area, l.condicion_actividad
ORDER BY g.area, poblacion DESC
"""
    },
    {
        "name": "P5. Tiempo de Búsqueda de Empleo",
        "display": "bar",
        "description": "Semanas promedio buscando empleo según nivel de instrucción",
        "sql": """
SELECT 
    d.nivel_instruccion,
    ROUND(SUM(f.tiempo_busqueda_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 1) AS promedio_semanas,
    ROUND(SUM(f.cantidad_poblacion)) AS total_desocupados
FROM fact_estadisticas_laborales f
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
WHERE f.tiempo_busqueda_total_expandido > 0
GROUP BY d.nivel_instruccion
ORDER BY promedio_semanas DESC
"""
    },
    {
        "name": "P6. Trabajadores Informales por Rango de Edad",
        "display": "bar",
        "description": "Distribución del empleo informal por rango de edad e ingreso promedio",
        "sql": """
SELECT 
    d.rango_edad,
    ROUND(SUM(f.cantidad_poblacion)) AS trabajadores_informales,
    ROUND(SUM(f.ingreso_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 2) AS ingreso_promedio
FROM fact_estadisticas_laborales f
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
WHERE l.sector_empleo = 'Informal'
GROUP BY d.rango_edad
ORDER BY trabajadores_informales DESC
"""
    },
]

HOUSING_QUERIES = [
    {
        "name": "P7. Acceso a Agua y Luz por Provincia",
        "display": "table",
        "description": "Cobertura de agua de red pública y alumbrado eléctrico por provincia",
        "sql": """
SELECT 
    g.provincia,
    g.area,
    ROUND(100.0 * SUM(CASE WHEN i.fuente_agua = 'Red publica' THEN f.cantidad_hogares ELSE 0 END) / NULLIF(SUM(f.cantidad_hogares), 0), 1) AS pct_agua_publica,
    ROUND(100.0 * SUM(CASE WHEN i.tipo_alumbrado = 'Red empresa electrica' THEN f.cantidad_hogares ELSE 0 END) / NULLIF(SUM(f.cantidad_hogares), 0), 1) AS pct_luz_electrica,
    ROUND(SUM(f.cantidad_hogares)) AS total_hogares
FROM fact_condiciones_vivienda f
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
GROUP BY g.provincia, g.area
ORDER BY pct_agua_publica ASC
"""
    },
    {
        "name": "P8. Hogares con Piso de Tierra por Demografía del Jefe",
        "display": "bar",
        "description": "Hogares con condiciones precarias (piso tierra) por sexo y edad del jefe de hogar",
        "sql": """
SELECT 
    dj.sexo_jefe,
    dj.rango_edad_jefe,
    ROUND(SUM(f.cantidad_hogares)) AS hogares_piso_tierra
FROM fact_condiciones_vivienda f
JOIN dim_demografia_jefe dj ON f.id_demografia_jefe = dj.id_demografia_jefe
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
WHERE i.material_piso = 'Tierra'
GROUP BY dj.sexo_jefe, dj.rango_edad_jefe
ORDER BY hogares_piso_tierra DESC
"""
    },
    {
        "name": "P9. Hacinamiento: Cuartos por Hogar Urbano vs Rural",
        "display": "line",
        "description": "Índice de hacinamiento (cuartos/dormitorios por hogar) 2024-2026 por área",
        "sql": """
SELECT 
    t.anio::text AS anio,
    g.area,
    ROUND(SUM(f.cuartos_totales_expandidos) / NULLIF(SUM(f.cantidad_hogares), 0), 2) AS cuartos_por_hogar,
    ROUND(SUM(f.dormitorios_totales_expandidos) / NULLIF(SUM(f.cantidad_hogares), 0), 2) AS dormitorios_por_hogar,
    ROUND(SUM(f.cantidad_hogares)) AS total_hogares
FROM fact_condiciones_vivienda f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
GROUP BY t.anio, g.area
ORDER BY t.anio, g.area
"""
    },
    {
        "name": "P10. Tenencia de Vivienda por Provincia y Sexo del Jefe",
        "display": "table",
        "description": "Modalidad de tenencia de vivienda (propia, arrendada, prestada) por provincia y sexo",
        "sql": """
SELECT 
    g.provincia,
    i.tenencia_vivienda,
    dj.sexo_jefe,
    ROUND(SUM(f.cantidad_hogares)) AS hogares
FROM fact_condiciones_vivienda f
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
JOIN dim_demografia_jefe dj ON f.id_demografia_jefe = dj.id_demografia_jefe
GROUP BY g.provincia, i.tenencia_vivienda, dj.sexo_jefe
ORDER BY hogares DESC
LIMIT 50
"""
    },
    {
        "name": "P11. Tipo de Alumbrado por Área y Sexo del Jefe",
        "display": "pie",
        "description": "Distribución del tipo de alumbrado en hogares urbanos y rurales",
        "sql": """
SELECT 
    g.area,
    i.tipo_alumbrado,
    ROUND(SUM(f.cantidad_hogares)) AS hogares
FROM fact_condiciones_vivienda f
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
GROUP BY g.area, i.tipo_alumbrado
ORDER BY hogares DESC
"""
    },
    {
        "name": "P12. Hacinamiento Crítico Sin Agua Pública por Provincia",
        "display": "bar",
        "description": "Hogares con 1 dormitorio y sin acceso a agua de red pública",
        "sql": """
SELECT 
    t.anio::text AS anio,
    g.provincia,
    ROUND(SUM(f.cantidad_hogares)) AS hogares_criticos
FROM fact_condiciones_vivienda f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
WHERE i.num_dormitorios <= 1
  AND i.fuente_agua != 'Red publica'
GROUP BY t.anio, g.provincia
ORDER BY t.anio, hogares_criticos DESC
LIMIT 40
"""
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main():
    token = get_session_token()
    headers = {
        "X-Metabase-Session": token,
        "Content-Type": "application/json"
    }
    
    # Configurar BD
    db_id = setup_database(headers)
    if not db_id:
        print("❌ No se pudo configurar la base de datos. Abortando.")
        sys.exit(1)
    
    # ── Dashboard 1: Estadísticas Laborales ──────────────────────────────────
    print("\n📊 Creando Dashboard 1: Estadísticas Laborales ENEMDU...")
    dash1_id = create_dashboard(
        headers,
        "Estadísticas Laborales ENEMDU 2024-2026",
        "Indicadores de mercado laboral: PEA, desempleo, ingresos, subempleo e informalidad"
    )
    
    if dash1_id:
        for i, q in enumerate(LABOR_QUERIES):
            print(f"  Creando card: {q['name']}...")
            card_id = create_card(headers, db_id, q["name"], q["sql"].strip(), q["display"], q["description"])
            if card_id:
                row = (i // 2) * 4
                col = (i % 2) * 6
                ok = add_card_to_dashboard(headers, dash1_id, card_id, row, col)
                print(f"    {'✅' if ok else '❌'} Agregado al dashboard")
    
    # ── Dashboard 2: Condiciones de Vivienda ──────────────────────────────────
    print("\n🏠 Creando Dashboard 2: Condiciones de Vivienda...")
    dash2_id = create_dashboard(
        headers,
        "Condiciones de Vivienda ENEMDU 2024-2026",
        "Indicadores de vivienda: acceso a servicios, hacinamiento, tenencia y calidad de infraestructura"
    )
    
    if dash2_id:
        for i, q in enumerate(HOUSING_QUERIES):
            print(f"  Creando card: {q['name']}...")
            card_id = create_card(headers, db_id, q["name"], q["sql"].strip(), q["display"], q["description"])
            if card_id:
                row = (i // 2) * 4
                col = (i % 2) * 6
                ok = add_card_to_dashboard(headers, dash2_id, card_id, row, col)
                print(f"    {'✅' if ok else '❌'} Agregado al dashboard")
    
    print(f"\n{'='*60}")
    print("✅ CONFIGURACIÓN COMPLETA")
    print(f"  Dashboard Laboral: {BASE_URL}/dashboard/{dash1_id}")
    print(f"  Dashboard Vivienda: {BASE_URL}/dashboard/{dash2_id}")
    print(f"  Todas las preguntas: {BASE_URL}/question")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
