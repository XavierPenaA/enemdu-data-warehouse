from sqlalchemy import create_engine, text

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
engine = create_engine(DB_URL)

with engine.connect() as conn:
    print("=== ESTADO ACTUAL DEL SILVER ===\n")

    # Conteos generales
    for tabla in ['enemdu_silver_personas', 'enemdu_silver_consolidado']:
        r = conn.execute(text(f"SELECT COUNT(*) FROM {tabla}")).scalar()
        print(f"  {tabla}: {r:,} filas")

    print()

    # Personas: distribucion por anio
    print("  Silver Personas - Filas por anio:")
    rows = conn.execute(text("""
        SELECT anio, COUNT(*) as n FROM enemdu_silver_personas
        GROUP BY anio ORDER BY anio
    """)).fetchall()
    for row in rows:
        print(f"    {row[0]}: {row[1]:,}")

    print()

    # Personas: prov en 2026
    print("  prov en 2026 (top 10):")
    rows = conn.execute(text("""
        SELECT prov, COUNT(*) as n FROM enemdu_silver_personas
        WHERE anio = 2026
        GROUP BY prov ORDER BY n DESC LIMIT 10
    """)).fetchall()
    if rows:
        for row in rows:
            print(f"    prov='{row[0]}': {row[1]:,}")
    else:
        print("    (sin datos 2026)")

    print()

    # Personas: nulos en prov
    r_null = conn.execute(text("""
        SELECT COUNT(*) FROM enemdu_silver_personas
        WHERE (prov IS NULL OR prov = '' OR CAST(prov AS TEXT) = 'None') AND anio = 2026
    """)).scalar()
    r_total_2026 = conn.execute(text("""
        SELECT COUNT(*) FROM enemdu_silver_personas WHERE anio = 2026
    """)).scalar()
    print(f"  prov nulo en 2026: {r_null:,} / {r_total_2026:,}")

    print()

    # Consolidado: filas por anio
    print("  Silver Consolidado - Filas por anio:")
    rows = conn.execute(text("""
        SELECT anio, COUNT(*) as n FROM enemdu_silver_consolidado
        GROUP BY anio ORDER BY anio
    """)).fetchall()
    for row in rows:
        print(f"    {row[0]}: {row[1]:,}")
