from sqlalchemy import create_engine, text

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
engine = create_engine(DB_URL)

tables = [
    'enemdu_silver_personas',
    'enemdu_silver_consolidado',
    'fact_estadisticas_laborales',
    'fact_condiciones_vivienda',
    'dim_geografia',
    'dim_tiempo'
]

print("=== VALIDACION DEL DATA WAREHOUSE ===")
with engine.connect() as conn:
    for t in tables:
        result = conn.execute(text(f"SELECT COUNT(*) FROM {t}"))
        count = result.scalar()
        print(f"  {t}: {count} registros")

    print()
    print("=== PERIODOS EN FACT_ESTADISTICAS_LABORALES ===")
    result = conn.execute(text("""
        SELECT dt.anio, dt.periodo, COUNT(*) as registros
        FROM fact_estadisticas_laborales f
        JOIN dim_tiempo dt ON f.id_tiempo = dt.id_tiempo
        GROUP BY dt.anio, dt.periodo
        ORDER BY dt.anio, dt.periodo
    """))
    for row in result:
        print(f"  Anio: {row[0]}, Periodo: {row[1]}, Registros: {row[2]}")

    print()
    print("=== PERIODOS EN FACT_CONDICIONES_VIVIENDA ===")
    result = conn.execute(text("""
        SELECT dt.anio, dt.periodo, COUNT(*) as registros
        FROM fact_condiciones_vivienda f
        JOIN dim_tiempo dt ON f.id_tiempo = dt.id_tiempo
        GROUP BY dt.anio, dt.periodo
        ORDER BY dt.anio, dt.periodo
    """))
    for row in result:
        print(f"  Anio: {row[0]}, Periodo: {row[1]}, Registros: {row[2]}")

print()
print("VALIDACION COMPLETADA OK")
