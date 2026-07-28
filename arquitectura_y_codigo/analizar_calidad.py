import pandas as pd
from sqlalchemy import create_engine, text

# ===== 1. ANALIZAR CSVs ORIGINALES =====
print("=" * 60)
print("ANALISIS FUENTES ORIGINALES")
print("=" * 60)

# CSV Personas 2025 (muestra)
print("\n--- Personas 2025 - primeras filas y tipos ---")
p25 = pd.read_csv('fuentes/BDDenemdu_personas_2025_anual.csv', sep=';', low_memory=False, nrows=5)
print("Columnas:", list(p25.columns)[:20])
print("Periodo:", p25['periodo'].unique() if 'periodo' in p25.columns else 'NO EXISTE')
print("p02 (sexo):", p25['p02'].unique() if 'p02' in p25.columns else 'NO EXISTE')
print("p03 (edad):", p25['p03'].unique() if 'p03' in p25.columns else 'NO EXISTE')
print("p04 (parentesco):", p25['p04'].unique() if 'p04' in p25.columns else 'NO EXISTE')
print("p06:", p25['p06'].unique() if 'p06' in p25.columns else 'NO EXISTE')
print("p10a:", p25['p10a'].unique() if 'p10a' in p25.columns else 'NO EXISTE')
print("p15:", p25['p15'].unique() if 'p15' in p25.columns else 'NO EXISTE')
print("area:", p25['area'].unique() if 'area' in p25.columns else 'NO EXISTE')
print("condact:", p25['condact'].unique() if 'condact' in p25.columns else 'NO EXISTE')
print("ingrl:", p25['ingrl'].unique() if 'ingrl' in p25.columns else 'NO EXISTE')
print("fexp:", p25['fexp'].unique() if 'fexp' in p25.columns else 'NO EXISTE')

# Analisis de nulos en una muestra grande
print("\n--- NULOS en 10,000 filas de Personas 2025 ---")
p25_big = pd.read_csv('fuentes/BDDenemdu_personas_2025_anual.csv', sep=';', low_memory=False, nrows=10000)
campos_clave = ['periodo','p02','p03','p04','p06','p10a','p15','area','condact','ingrl','fexp','ciudad','prov']
for campo in campos_clave:
    if campo in p25_big.columns:
        nulos = p25_big[campo].isna().sum()
        vacios = (p25_big[campo].astype(str).str.strip() == '').sum()
        print(f"  {campo:<20} nulos={nulos:>5}  vacios={vacios:>5}  ejemplo={p25_big[campo].dropna().iloc[0] if len(p25_big[campo].dropna()) > 0 else 'N/A'}")

print("\n--- Valores unicos de campos de diccionario (Personas 2025) ---")
for campo in ['p02', 'p06', 'p10a', 'p15', 'area', 'condact', 'periodo']:
    if campo in p25_big.columns:
        vals = sorted(p25_big[campo].dropna().unique())
        print(f"  {campo}: {vals[:20]}")

# ===== 2. ANALIZAR CSV VIVIENDAS =====
print("\n--- Vivienda 2025 - muestra ---")
v25 = pd.read_csv('fuentes/BDDenemdu_vivienda_2025_anual.csv', sep=';', low_memory=False, nrows=5)
print("Columnas:", list(v25.columns)[:20])

# ===== 3. VER QUE COLUMNAS TIENE SILVER REALMENTE =====
print("\n\n" + "=" * 60)
print("COLUMNAS REALES EN SILVER (PostgreSQL)")
print("=" * 60)

engine = create_engine('postgresql://postgres:admin@localhost:5432/enemdu_dw')
with engine.connect() as conn:
    cols = conn.execute(text("""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name='enemdu_silver_consolidado' 
        ORDER BY ordinal_position
    """)).fetchall()
    for col in cols:
        print(f"  {col[0]:<30} {col[1]}")
    
    count = conn.execute(text("SELECT COUNT(*) FROM enemdu_silver_consolidado")).scalar()
    print(f"\nTotal filas: {count:,}")
    
    # Sample de periodo y area
    sample = conn.execute(text("""
        SELECT periodo, area, p02, p03, p06, p10a, p15, condact, ingrl, fexp
        FROM enemdu_silver_consolidado 
        WHERE p02 IS NOT NULL
        LIMIT 5
    """)).fetchall()
    print("\nMuestra de datos:")
    for row in sample:
        print(f"  periodo={row[0]}, area={row[1]}, p02={row[2]}, p03={row[3]}, p06={row[4]}, p10a={row[5]}, p15={row[6]}, condact={row[7]}, ingrl={row[8]}, fexp={row[9]}")
    
    distinct_periodo = conn.execute(text("SELECT DISTINCT periodo FROM enemdu_silver_consolidado LIMIT 10")).fetchall()
    print(f"\nPeriodos distintos: {[r[0] for r in distinct_periodo]}")
    
    distinct_area = conn.execute(text("SELECT DISTINCT area FROM enemdu_silver_consolidado LIMIT 10")).fetchall()
    print(f"Area distintos: {[r[0] for r in distinct_area]}")

print("\nAnalisis completo!")
