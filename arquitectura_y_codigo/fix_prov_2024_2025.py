from sqlalchemy import create_engine, text

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
engine = create_engine(DB_URL)

print("=== CORRIGIENDO prov en 2024 y 2025 ===\n")

with engine.connect() as conn:
    for anio in [2024, 2025]:
        # Verificar estado actual
        r_null = conn.execute(text(f"""
            SELECT COUNT(*) FROM enemdu_silver_personas
            WHERE anio = {anio} AND (prov IS NULL OR CAST(prov AS TEXT) IN ('','None','0','00'))
        """)).scalar()
        print(f"  {anio}: {r_null:,} registros con prov nulo -> corrigiendo...")

        # Calcular prov desde ciudad (primeros 2 digitos del codigo de 6 digitos)
        conn.execute(text(f"""
            UPDATE enemdu_silver_personas
            SET prov = LPAD(LEFT(CAST(ciudad AS TEXT), 2), 2, '0')
            WHERE anio = {anio}
              AND ciudad IS NOT NULL
              AND ciudad::TEXT ~ '^[0-9]+'
              AND (prov IS NULL OR CAST(prov AS TEXT) IN ('','None','0','00'))
        """))
        conn.commit()

        # Verificar
        r_null2 = conn.execute(text(f"""
            SELECT COUNT(*) FROM enemdu_silver_personas
            WHERE anio = {anio} AND (prov IS NULL OR CAST(prov AS TEXT) IN ('','None','0','00'))
        """)).scalar()
        r_ok = conn.execute(text(f"""
            SELECT COUNT(DISTINCT prov) FROM enemdu_silver_personas WHERE anio = {anio}
        """)).scalar()
        print(f"  {anio}: nulos restantes={r_null2}, provincias distintas={r_ok} -> OK")

    print()
    print("=== VERIFICACION FINAL ===")
    rows = conn.execute(text("""
        SELECT anio,
            COUNT(*) as total,
            SUM(CASE WHEN prov IS NULL OR CAST(prov AS TEXT) IN ('','None','0','00') THEN 1 ELSE 0 END) as prov_nulos,
            COUNT(DISTINCT prov) as provincias
        FROM enemdu_silver_personas
        GROUP BY anio ORDER BY anio
    """)).fetchall()
    for row in rows:
        status = "OK" if row[2] == 0 else f"AUN HAY {row[2]:,} NULOS"
        print(f"  {row[0]}: total={row[1]:,}, prov_nulos={row[2]:,}, provincias={row[3]} -> [{status}]")

print("\n[LISTO] prov corregido en todos los anios")
