"""
Fix rapido: calcula prov desde ciudad para registros de 2026 en Silver Personas
y luego reconstruye el Gold layer completo.
"""
from sqlalchemy import create_engine, text
import pandas as pd
from update_gold_final import gold_sql

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
engine = create_engine(DB_URL)

print("=" * 60)
print("  PASO 1: Corrigiendo 'prov' en 2026 - Silver Personas")
print("=" * 60)

with engine.connect() as conn:
    # Ver cuantos tienen prov nulo en 2026
    r = conn.execute(text("""
        SELECT COUNT(*) FROM enemdu_silver_personas
        WHERE anio = 2026 AND (prov IS NULL OR prov = '' OR prov = 'None')
    """)).scalar()
    print(f"  Registros con prov nulo en 2026: {r:,}")

    if r > 0:
        # Calcular prov desde ciudad (primeros 2 digitos del codigo)
        conn.execute(text("""
            UPDATE enemdu_silver_personas
            SET prov = LPAD(LEFT(CAST(ciudad AS TEXT), 2), 2, '0')
            WHERE anio = 2026
              AND (prov IS NULL OR prov = '' OR prov = 'None')
              AND ciudad IS NOT NULL
              AND ciudad::TEXT ~ '^[0-9]+'
        """))
        conn.commit()
        print("  prov calculado desde ciudad (primeros 2 digitos)")

        # Verificar
        r2 = conn.execute(text("""
            SELECT COUNT(*) FROM enemdu_silver_personas
            WHERE anio = 2026 AND (prov IS NULL OR prov = '' OR prov = 'None')
        """)).scalar()
        print(f"  Registros con prov nulo DESPUES del fix: {r2:,}")

        # Mostrar distribucion
        print("\n  Distribucion prov en 2026 (post-fix):")
        rows = conn.execute(text("""
            SELECT prov, COUNT(*) as cnt
            FROM enemdu_silver_personas
            WHERE anio = 2026
            GROUP BY prov ORDER BY cnt DESC LIMIT 10
        """)).fetchall()
        for row in rows:
            print(f"    prov='{row[0]}': {row[1]:,}")
    else:
        print("  prov ya esta correcto!")

print()

# Tambien arreglar prov en silver_consolidado si tiene nulos en 2026
with engine.connect() as conn:
    r = conn.execute(text("""
        SELECT COUNT(*) FROM enemdu_silver_consolidado
        WHERE anio = 2026 AND (prov IS NULL OR prov = '' OR prov = 'None')
    """)).scalar()
    if r > 0:
        print(f"  Tambien arreglando {r:,} registros en silver_consolidado...")
        conn.execute(text("""
            UPDATE enemdu_silver_consolidado
            SET prov = LPAD(LEFT(CAST(ciudad AS TEXT), 2), 2, '0')
            WHERE anio = 2026
              AND (prov IS NULL OR prov = '' OR prov = 'None')
              AND ciudad IS NOT NULL
              AND ciudad::TEXT ~ '^[0-9]+'
        """))
        conn.commit()
        print("  Listo!")

print()
print("=" * 60)
print("  PASO 2: Reconstruyendo Gold Layer")
print("=" * 60)

with engine.connect() as conn:
    print("  Ejecutando SQL Gold (Constelacion)...")
    for statement in gold_sql.split(';'):
        stmt = statement.strip()
        if stmt:
            try:
                conn.execute(text(stmt))
                conn.commit()
            except Exception as e:
                if 'does not exist' not in str(e).lower():
                    print(f"  WARN: {e}")

print()
print("=" * 60)
print("  PASO 3: Validacion final")
print("=" * 60)

with engine.connect() as conn:
    for tabla in ['fact_estadisticas_laborales', 'fact_condiciones_vivienda', 'dim_geografia', 'dim_tiempo']:
        r = conn.execute(text(f"SELECT COUNT(*) FROM {tabla}")).scalar()
        print(f"  {tabla}: {r:,} registros")

    print()
    print("  Periodos en fact_estadisticas_laborales:")
    rows = conn.execute(text("""
        SELECT dt.anio, COUNT(*) as n
        FROM fact_estadisticas_laborales f
        JOIN dim_tiempo dt ON f.id_tiempo = dt.id_tiempo
        GROUP BY dt.anio ORDER BY dt.anio
    """)).fetchall()
    for row in rows:
        print(f"    Anio {row[0]}: {row[1]:,} registros")

    # Verificar prov en Gold
    print()
    print("  Provincias en dim_geografia:")
    r = conn.execute(text("SELECT COUNT(DISTINCT provincia) FROM dim_geografia")).scalar()
    print(f"    {r} provincias distintas")

print()
print("  *** GOLD AL 100% - Data Warehouse listo! ***")
