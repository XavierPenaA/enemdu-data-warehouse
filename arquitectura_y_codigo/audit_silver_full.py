from sqlalchemy import create_engine, text

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
engine = create_engine(DB_URL)

with engine.connect() as conn:
    print("=== AUDITORIA COMPLETA SILVER PERSONAS ===\n")

    # 1. Nulos en prov por anio
    print("[1] Nulos en 'prov' por anio:")
    rows = conn.execute(text("""
        SELECT anio,
            COUNT(*) as total,
            SUM(CASE WHEN prov IS NULL OR CAST(prov AS TEXT) IN ('','None','0','00') THEN 1 ELSE 0 END) as prov_nulos
        FROM enemdu_silver_personas
        GROUP BY anio ORDER BY anio
    """)).fetchall()
    for row in rows:
        pct = (row[2]/row[1]*100) if row[1] > 0 else 0
        status = "OK" if row[2] == 0 else f"PROBLEMA ({pct:.1f}%)"
        print(f"    {row[0]}: total={row[1]:,}, prov_nulos={row[2]:,} -> [{status}]")

    print()

    # 2. Provincias distintas por anio (deben ser ~24)
    print("[2] Provincias distintas por anio:")
    rows = conn.execute(text("""
        SELECT anio, COUNT(DISTINCT prov) as provincias
        FROM enemdu_silver_personas
        WHERE prov IS NOT NULL AND CAST(prov AS TEXT) NOT IN ('','None')
        GROUP BY anio ORDER BY anio
    """)).fetchall()
    for row in rows:
        status = "OK" if row[1] >= 20 else f"REVISAR - solo {row[1]}"
        print(f"    {row[0]}: {row[1]} provincias -> [{status}]")

    print()

    # 3. Distribucion de prov en 2026 (verificacion)
    print("[3] Top provincias en 2026 (verificacion):")
    rows = conn.execute(text("""
        SELECT prov, COUNT(*) as n
        FROM enemdu_silver_personas
        WHERE anio = 2026 AND prov IS NOT NULL
        GROUP BY prov ORDER BY n DESC LIMIT 12
    """)).fetchall()
    for row in rows:
        print(f"    prov='{row[0]}': {row[1]:,}")

    print()

    # 4. Nulos en campos criticos para el informe
    print("[4] Nulos en campos criticos (todos los anios):")
    campos = ['ciudad', 'periodo', 'anio', 'dem_sexo', 'geo_area', 'provincia']
    for campo in campos:
        try:
            r = conn.execute(text(f"""
                SELECT COUNT(*) FROM enemdu_silver_personas
                WHERE {campo} IS NULL OR CAST({campo} AS TEXT) IN ('', 'Desconocido', 'None')
            """)).scalar()
            total = conn.execute(text("SELECT COUNT(*) FROM enemdu_silver_personas")).scalar()
            pct = r/total*100
            status = "OK" if r == 0 else f"{r:,} ({pct:.1f}%)"
            print(f"    {campo}: {status}")
        except Exception as e:
            print(f"    {campo}: ERROR - {e}")

    print()

    # 5. Verificar provincia_label (nombre de provincia)
    print("[5] Labels de provincia en 2026 (muestra):")
    rows = conn.execute(text("""
        SELECT provincia, COUNT(*) as n
        FROM enemdu_silver_personas
        WHERE anio = 2026 AND provincia IS NOT NULL
        GROUP BY provincia ORDER BY n DESC LIMIT 10
    """)).fetchall()
    for row in rows:
        print(f"    '{row[0]}': {row[1]:,}")
