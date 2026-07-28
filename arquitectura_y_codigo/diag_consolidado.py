from sqlalchemy import create_engine, text

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
engine = create_engine(DB_URL)

with engine.connect() as conn:
    print("=== DIAGNOSTICO SILVER CONSOLIDADO ===\n")

    # 1. Filas por anio y periodo
    print("[1] Filas por anio en consolidado:")
    rows = conn.execute(text("""
        SELECT anio, COUNT(*) as n FROM enemdu_silver_consolidado
        GROUP BY anio ORDER BY anio
    """)).fetchall()
    for row in rows:
        print(f"    {row[0]}: {row[1]:,}")

    print()

    # 2. Cuantos id_hogar duplicados hay (deberia ser 1 fila por hogar)
    print("[2] Hogares con mas de 1 fila en consolidado (deberia ser 0):")
    rows = conn.execute(text("""
        SELECT anio, COUNT(*) as hogares_dup FROM (
            SELECT id_hogar, anio, COUNT(*) as c
            FROM enemdu_silver_consolidado
            GROUP BY id_hogar, anio
            HAVING COUNT(*) > 1
        ) t
        GROUP BY anio ORDER BY anio
    """)).fetchall()
    if rows:
        for row in rows:
            print(f"    Anio {row[0]}: {row[1]:,} id_hogar con duplicados")
    else:
        print("    Sin duplicados de id_hogar")

    print()

    # 3. Verificar: hay id_hogar que aparece 2+ veces en personas con p04=1?
    print("[3] Hogares con mas de 1 jefe (p04=1) en silver_personas:")
    rows = conn.execute(text("""
        SELECT anio, COUNT(*) as hogares_multi_jefe FROM (
            SELECT id_hogar, anio, SUM(CASE WHEN p04 = 1 THEN 1 ELSE 0 END) as jefes
            FROM enemdu_silver_personas
            GROUP BY id_hogar, anio
            HAVING SUM(CASE WHEN p04 = 1 THEN 1 ELSE 0 END) > 1
        ) t
        GROUP BY anio ORDER BY anio
    """)).fetchall()
    if rows:
        for row in rows:
            print(f"    Anio {row[0]}: {row[1]:,} hogares con 2+ jefes")
    else:
        print("    OK - cada hogar tiene max 1 jefe")

    print()

    # 4. Comparar conteo de viviendas vs jefes por anio
    print("[4] Viviendas vs Jefes (p04=1) en silver_personas por anio:")
    rows = conn.execute(text("""
        SELECT anio,
            COUNT(DISTINCT id_hogar) as hogares_total,
            SUM(CASE WHEN p04 = 1 THEN 1 ELSE 0 END) as jefes_p04
        FROM enemdu_silver_personas
        GROUP BY anio ORDER BY anio
    """)).fetchall()
    for row in rows:
        print(f"    Anio {row[0]}: hogares={row[1]:,}, jefes_p04={row[2]:,}")

    print()

    # 5. Muestra de filas duplicadas en consolidado
    print("[5] Ejemplo de id_hogar duplicados en consolidado 2026:")
    rows = conn.execute(text("""
        SELECT id_hogar, COUNT(*) as c
        FROM enemdu_silver_consolidado
        WHERE anio = 2026
        GROUP BY id_hogar
        HAVING COUNT(*) > 1
        LIMIT 5
    """)).fetchall()
    if rows:
        for row in rows:
            print(f"    id_hogar={row[0]}: {row[1]} filas")
    else:
        print("    Sin duplicados en 2026")
