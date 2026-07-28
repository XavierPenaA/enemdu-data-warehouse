from sqlalchemy import create_engine, text
import pandas as pd

engine = create_engine('postgresql://postgres:admin@localhost:5432/enemdu_dw')
conn = engine.connect()

# Check columns of fact tables
for table in ['fact_condiciones_vivienda', 'fact_estadisticas_laborales', 'dim_infraestructura']:
    df = pd.read_sql(f"""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name='{table}' 
        ORDER BY ordinal_position
    """, engine)
    print(f"\n=== {table} ===")
    for _, row in df.iterrows():
        print(f"  {row['column_name']} - {row['data_type']}")

# Sample from fact_condiciones_vivienda
print("\n=== Sample fact_condiciones_vivienda ===")
df = pd.read_sql("SELECT * FROM fact_condiciones_vivienda LIMIT 3", engine)
print(df.to_string())

# Sample queries to verify
print("\n=== Hacinamiento query (corrected) ===")
q = """
SELECT t.anio, g.area,
    ROUND(SUM(f.num_personas_hogar_total) / NULLIF(SUM(f.num_cuartos_total), 0), 2) AS personas_por_cuarto,
    ROUND(SUM(f.num_personas_hogar_total) / NULLIF(SUM(f.num_dormitorios_total), 0), 2) AS personas_por_dormitorio
FROM fact_condiciones_vivienda f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
GROUP BY t.anio, g.area
ORDER BY t.anio, g.area
"""
try:
    df = pd.read_sql(q, engine)
    print(df.to_string())
except Exception as e:
    print(f"ERROR: {e}")
