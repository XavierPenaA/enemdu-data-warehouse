from sqlalchemy import create_engine, text

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
engine = create_engine(DB_URL)

print("=" * 60)
print("  AUDITORIA DE CALIDAD DE DATOS")
print("=" * 60)

with engine.connect() as conn:

    # 1. Nulls criticos en Silver Personas
    print("\n[1] Nulos criticos en Silver Personas:")
    r = conn.execute(text("""
        SELECT
            SUM(CASE WHEN prov IS NULL OR prov = '' THEN 1 ELSE 0 END) AS nulos_prov,
            SUM(CASE WHEN ciudad IS NULL THEN 1 ELSE 0 END) AS nulos_ciudad,
            SUM(CASE WHEN periodo IS NULL THEN 1 ELSE 0 END) AS nulos_periodo,
            SUM(CASE WHEN anio IS NULL THEN 1 ELSE 0 END) AS nulos_anio,
            SUM(CASE WHEN dem_sexo IN ('Desconocido','') THEN 1 ELSE 0 END) AS sexo_desconocido,
            COUNT(*) AS total
        FROM enemdu_silver_personas
    """)).fetchone()
    print(f"  prov nulos      : {r[0]} / {r[5]}")
    print(f"  ciudad nulos    : {r[1]} / {r[5]}")
    print(f"  periodo nulos   : {r[2]} / {r[5]}")
    print(f"  anio nulos      : {r[3]} / {r[5]}")
    print(f"  sexo desconocido: {r[4]} / {r[5]}")

    # 2. Distribucion de prov en 2026
    print("\n[2] Distribucion 'prov' en 2026 (muestra que se calculo bien):")
    rows = conn.execute(text("""
        SELECT prov, COUNT(*) as cnt
        FROM enemdu_silver_personas
        WHERE anio = 2026
        GROUP BY prov ORDER BY cnt DESC LIMIT 10
    """)).fetchall()
    for row in rows:
        print(f"  prov='{row[0]}': {row[1]:,}")

    # 3. Periodos: que no falte ninguno
    print("\n[3] Periodos disponibles (debe ser 27):")
    r = conn.execute(text("SELECT COUNT(*) FROM dim_tiempo")).scalar()
    status = "OK" if r == 27 else f"ADVERTENCIA: {r} periodos"
    print(f"  dim_tiempo: {r} periodos -> [{status}]")

    # 4. Fact Laborales: valores extraños
    print("\n[4] Valores negativos en fact_estadisticas_laborales:")
    r = conn.execute(text("""
        SELECT
            SUM(CASE WHEN cantidad_poblacion < 0 THEN 1 ELSE 0 END) AS pob_neg,
            SUM(CASE WHEN ingreso_total_expandido < 0 THEN 1 ELSE 0 END) AS ing_neg,
            COUNT(*) AS total
        FROM fact_estadisticas_laborales
    """)).fetchone()
    print(f"  poblacion negativa: {r[0]} / {r[2]}")
    print(f"  ingresos negativos: {r[1]} / {r[2]}")

    # 5. Fact Vivienda: valores extraños
    print("\n[5] Nulos en fact_condiciones_vivienda:")
    r = conn.execute(text("""
        SELECT
            SUM(CASE WHEN id_geografia IS NULL THEN 1 ELSE 0 END) AS geo_null,
            SUM(CASE WHEN id_infraestructura IS NULL THEN 1 ELSE 0 END) AS infra_null,
            SUM(CASE WHEN cantidad_hogares <= 0 THEN 1 ELSE 0 END) AS hogares_neg,
            COUNT(*) AS total
        FROM fact_condiciones_vivienda
    """)).fetchone()
    print(f"  geografia nula   : {r[0]} / {r[3]}")
    print(f"  infraestructura nula: {r[1]} / {r[3]}")
    print(f"  hogares <= 0     : {r[2]} / {r[3]}")

    # 6. Cobertura de geografia: provincias presentes
    print("\n[6] Provincias en dim_geografia (debe haber 24):")
    r = conn.execute(text("SELECT COUNT(DISTINCT provincia) FROM dim_geografia")).scalar()
    status = "OK" if r == 24 else f"REVISAR: solo {r}"
    print(f"  Provincias distintas: {r} -> [{status}]")

    # 7. Duplicados en dimensiones clave
    print("\n[7] Integridad de dimensiones (sin duplicados):")
    for dim, key in [
        ("dim_tiempo", "periodo"),
        ("dim_geografia", "area, ciudad, estrato, provincia"),
    ]:
        r = conn.execute(text(f"""
            SELECT COUNT(*) - COUNT(DISTINCT ({key})) FROM {dim}
        """)).scalar()
        status = "OK" if r == 0 else f"DUPLICADOS: {r}"
        print(f"  {dim}: [{status}]")

    # 8. Rango de ingresos promedio en laborales (sanity check)
    print("\n[8] Sanity check de ingresos (promedio por persona):")
    r = conn.execute(text("""
        SELECT
            ROUND(SUM(ingreso_total_expandido) / NULLIF(SUM(cantidad_poblacion), 0), 2) AS ingreso_prom
        FROM fact_estadisticas_laborales
        WHERE ingreso_total_expandido > 0
    """)).scalar()
    print(f"  Ingreso promedio ponderado: ${r}")

print("\n" + "=" * 60)
print("  AUDITORIA COMPLETADA")
print("=" * 60)
