import pandas as pd
from sqlalchemy import create_engine, text

engine = create_engine('postgresql://postgres:admin@localhost:5432/enemdu_dw')

print("=" * 60)
print("ANALISIS DE CALIDAD DE DATOS - SILVER TABLE")
print("=" * 60)

with engine.connect() as conn:
    # Total de filas
    total = conn.execute(text("SELECT COUNT(*) FROM enemdu_silver_consolidado")).scalar()
    print(f"\nTotal de filas en Silver: {total:,}")

    # Campos clave para el Gold
    campos = ['periodo', 'ciudad', 'prov', 'area', 'p02', 'p03', 'p06', 'p10a', 'p15', 
              'fexp', 'condact', 'ingrl', 'vi06', 'vi07', 'geo_area', 'dem_sexo', 
              'dem_estado_civil', 'dem_nivel_instruccion', 'dem_etnia']
    
    print("\n[1] NULOS Y VACIOS POR CAMPO CLAVE:")
    print(f"{'Campo':<30} {'Nulos':>10} {'Vacios':>10} {'%Problema':>12}")
    print("-" * 65)
    for campo in campos:
        try:
            res = conn.execute(text(f"""
                SELECT 
                    COUNT(*) FILTER (WHERE {campo} IS NULL) as nulos,
                    COUNT(*) FILTER (WHERE TRIM(CAST({campo} AS VARCHAR)) = '') as vacios
                FROM enemdu_silver_consolidado
            """)).fetchone()
            problema = (res[0] + res[1]) / total * 100
            print(f"{campo:<30} {res[0]:>10,} {res[1]:>10,} {problema:>11.1f}%")
        except Exception as e:
            print(f"{campo:<30} ERROR: {e}")
    
    print("\n[2] VALORES UNICOS EN CAMPOS DE DICCIONARIO:")
    for campo in ['p02', 'p06', 'p10a', 'p15', 'area', 'condact']:
        try:
            res = conn.execute(text(f"SELECT DISTINCT {campo} FROM enemdu_silver_consolidado ORDER BY {campo} LIMIT 20")).fetchall()
            print(f"  {campo}: {[r[0] for r in res]}")
        except Exception as e:
            print(f"  {campo}: ERROR {e}")
    
    print("\n[3] VERIFICAR CAMPOS JA TRADUCIDOS POR JS (dem_*):")
    for campo in ['dem_sexo', 'dem_estado_civil', 'dem_nivel_instruccion', 'dem_etnia', 'geo_area']:
        try:
            res = conn.execute(text(f"SELECT DISTINCT {campo} FROM enemdu_silver_consolidado ORDER BY {campo} LIMIT 15")).fetchall()
            print(f"  {campo}: {[r[0] for r in res]}")
        except Exception as e:
            print(f"  {campo}: NO EXISTE - {e}")
    
    print("\n[4] MUESTRA DE PERIODO:")
    res = conn.execute(text("SELECT DISTINCT periodo FROM enemdu_silver_consolidado LIMIT 10")).fetchall()
    print(f"  Valores: {[r[0] for r in res]}")
    
    print("\n[5] INGRL (ingresos) - estadisticas:")
    res = conn.execute(text("SELECT MIN(CAST(NULLIF(TRIM(CAST(ingrl AS VARCHAR)),'') AS NUMERIC)), MAX(CAST(NULLIF(TRIM(CAST(ingrl AS VARCHAR)),'') AS NUMERIC)), AVG(CAST(NULLIF(TRIM(CAST(ingrl AS VARCHAR)),'') AS NUMERIC)) FROM enemdu_silver_consolidado WHERE ingrl IS NOT NULL AND TRIM(CAST(ingrl AS VARCHAR)) != ''")).fetchone()
    print(f"  Min: {res[0]}, Max: {res[1]}, Avg: {round(res[2],2) if res[2] else 'N/A'}")

print("\nAnalisis completo!")
