"""
Script final con TODOS los queries corregidos para Metabase.
Los errores de 'immutabledict is not a sequence' ocurren cuando el SQL tiene
CASE WHEN en pandas read_sql. Solución: usar engine.connect() + fetchall()
"""
import pandas as pd
from sqlalchemy import create_engine, text

engine = create_engine('postgresql://postgres:admin@localhost:5432/enemdu_dw')

def run_query(title, sql):
    print(f"\n{'='*70}")
    print(f"Q: {title}")
    print('='*70)
    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            rows = result.fetchall()
            cols = result.keys()
            df = pd.DataFrame(rows, columns=list(cols))
        print(df.to_string(index=False))
        return df
    except Exception as e:
        print(f"ERROR: {e}")
        return None

# ─────────────────────────────────────────────────────────────────────────────
# PREGUNTA 1: Evolución PEA y Desempleo
# ─────────────────────────────────────────────────────────────────────────────
run_query("1. Evolución PEA y Desempleo por Año y Área", """
SELECT 
    t.anio,
    g.area,
    ROUND(SUM(CASE WHEN l.condicion_actividad ILIKE '%desemple%' THEN f.cantidad_poblacion ELSE 0 END)) AS desempleados,
    ROUND(SUM(CASE WHEN l.condicion_actividad NOT ILIKE '%inactiv%' AND l.condicion_actividad NOT ILIKE '%no aplica%' THEN f.cantidad_poblacion ELSE 0 END)) AS pea,
    ROUND(SUM(f.cantidad_poblacion)) AS total
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
GROUP BY t.anio, g.area
ORDER BY t.anio, g.area
""")

run_query("1b. Condición de actividad valores", """
SELECT condicion_actividad, COUNT(*) AS cnt FROM dim_laboral GROUP BY condicion_actividad ORDER BY cnt DESC
""")

# ─────────────────────────────────────────────────────────────────────────────
# PREGUNTA 2: Ingreso laboral promedio
# ─────────────────────────────────────────────────────────────────────────────
run_query("2. Ingreso Promedio por Nivel Instrucción y Sexo", """
SELECT 
    t.anio,
    d.nivel_instruccion,
    d.sexo,
    ROUND(SUM(f.ingreso_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 2) AS ingreso_promedio
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
WHERE f.ingreso_total_expandido > 0
GROUP BY t.anio, d.nivel_instruccion, d.sexo
ORDER BY t.anio, ingreso_promedio DESC
LIMIT 20
""")

# ─────────────────────────────────────────────────────────────────────────────
# PREGUNTA 3: Horas trabajadas
# ─────────────────────────────────────────────────────────────────────────────
run_query("3. Horas Semanales por Categoría Ocupacional", """
SELECT 
    t.anio,
    l.categoria_ocupacional,
    ROUND(SUM(f.horas_totales_expandidas) / NULLIF(SUM(f.cantidad_poblacion), 0), 1) AS promedio_horas
FROM fact_estadisticas_laborales f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
WHERE f.horas_totales_expandidas > 0
GROUP BY t.anio, l.categoria_ocupacional
ORDER BY t.anio, promedio_horas DESC
LIMIT 20
""")

# ─────────────────────────────────────────────────────────────────────────────
# PREGUNTA 4: Empleo Adecuado vs Subempleo  
# ─────────────────────────────────────────────────────────────────────────────
run_query("4. Empleo Adecuado vs Subempleo por Área", """
SELECT 
    g.area,
    l.condicion_actividad,
    ROUND(SUM(f.cantidad_poblacion)) AS poblacion
FROM fact_estadisticas_laborales f
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
WHERE l.condicion_actividad ILIKE '%empleo%' OR l.condicion_actividad ILIKE '%subempleo%'
GROUP BY g.area, l.condicion_actividad
ORDER BY g.area, poblacion DESC
""")

# ─────────────────────────────────────────────────────────────────────────────
# PREGUNTA 5: Tiempo búsqueda empleo
# ─────────────────────────────────────────────────────────────────────────────
run_query("5. Tiempo Búsqueda Empleo por Nivel Instrucción", """
SELECT 
    d.nivel_instruccion,
    ROUND(SUM(f.tiempo_busqueda_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 1) AS promedio_semanas,
    ROUND(SUM(f.cantidad_poblacion)) AS total_desocupados
FROM fact_estadisticas_laborales f
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
WHERE f.tiempo_busqueda_total_expandido > 0
GROUP BY d.nivel_instruccion
ORDER BY promedio_semanas DESC
""")

# ─────────────────────────────────────────────────────────────────────────────
# PREGUNTA 6: Trabajadores informales
# ─────────────────────────────────────────────────────────────────────────────
run_query("6. Trabajadores Informales por Rango de Edad", """
SELECT 
    d.rango_edad,
    ROUND(SUM(f.cantidad_poblacion)) AS trabajadores_informales,
    ROUND(SUM(f.ingreso_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 2) AS ingreso_promedio
FROM fact_estadisticas_laborales f
JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
JOIN dim_laboral l ON f.id_laboral = l.id_laboral
WHERE l.sector_empleo = 'Informal'
GROUP BY d.rango_edad
ORDER BY trabajadores_informales DESC
""")

# ─────────────────────────────────────────────────────────────────────────────
# PREGUNTA 7: Servicios básicos
# ─────────────────────────────────────────────────────────────────────────────
run_query("7. Acceso a Agua Pública y Luz Eléctrica por Provincia", """
SELECT 
    g.provincia,
    g.area,
    ROUND(100.0 * SUM(CASE WHEN i.fuente_agua = 'Red publica' THEN f.cantidad_hogares ELSE 0 END) / NULLIF(SUM(f.cantidad_hogares), 0), 1) AS pct_agua_publica,
    ROUND(100.0 * SUM(CASE WHEN i.tipo_alumbrado = 'Red empresa electrica' THEN f.cantidad_hogares ELSE 0 END) / NULLIF(SUM(f.cantidad_hogares), 0), 1) AS pct_luz_electrica,
    ROUND(SUM(f.cantidad_hogares)) AS total_hogares
FROM fact_condiciones_vivienda f
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
GROUP BY g.provincia, g.area
ORDER BY pct_agua_publica ASC
LIMIT 30
""")

# ─────────────────────────────────────────────────────────────────────────────
# PREGUNTA 8: Viviendas en mal estado
# ─────────────────────────────────────────────────────────────────────────────
run_query("8. Hogares en Mal Estado por Demografía del Jefe", """
SELECT 
    dj.sexo_jefe,
    dj.rango_edad_jefe,
    i.material_piso,
    ROUND(SUM(f.cantidad_hogares)) AS hogares_mal_estado
FROM fact_condiciones_vivienda f
JOIN dim_demografia_jefe dj ON f.id_demografia_jefe = dj.id_demografia_jefe
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
WHERE i.material_piso = 'Tierra'
GROUP BY dj.sexo_jefe, dj.rango_edad_jefe, i.material_piso
ORDER BY hogares_mal_estado DESC
LIMIT 15
""")

# ─────────────────────────────────────────────────────────────────────────────
# PREGUNTA 9: Hacinamiento
# ─────────────────────────────────────────────────────────────────────────────
run_query("9. Hacinamiento: Cuartos y Dormitorios por Hogar", """
SELECT 
    t.anio,
    g.area,
    ROUND(SUM(f.cuartos_totales_expandidos) / NULLIF(SUM(f.cantidad_hogares), 0), 2) AS cuartos_por_hogar,
    ROUND(SUM(f.dormitorios_totales_expandidos) / NULLIF(SUM(f.cantidad_hogares), 0), 2) AS dormitorios_por_hogar,
    ROUND(SUM(f.cantidad_hogares)) AS total_hogares
FROM fact_condiciones_vivienda f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
GROUP BY t.anio, g.area
ORDER BY t.anio, g.area
""")

# ─────────────────────────────────────────────────────────────────────────────
# PREGUNTA 10: Tenencia vivienda
# ─────────────────────────────────────────────────────────────────────────────
run_query("10. Tenencia de Vivienda por Provincia y Sexo del Jefe", """
SELECT 
    g.provincia,
    i.tenencia_vivienda,
    dj.sexo_jefe,
    ROUND(SUM(f.cantidad_hogares)) AS hogares
FROM fact_condiciones_vivienda f
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
JOIN dim_demografia_jefe dj ON f.id_demografia_jefe = dj.id_demografia_jefe
GROUP BY g.provincia, i.tenencia_vivienda, dj.sexo_jefe
ORDER BY hogares DESC
LIMIT 20
""")

# ─────────────────────────────────────────────────────────────────────────────
# PREGUNTA 11: Alumbrado
# ─────────────────────────────────────────────────────────────────────────────
run_query("11. Alumbrado por Área y Sexo del Jefe", """
SELECT 
    g.area,
    i.tipo_alumbrado,
    dj.sexo_jefe,
    ROUND(SUM(f.cantidad_hogares)) AS hogares
FROM fact_condiciones_vivienda f
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
JOIN dim_demografia_jefe dj ON f.id_demografia_jefe = dj.id_demografia_jefe
GROUP BY g.area, i.tipo_alumbrado, dj.sexo_jefe
ORDER BY hogares DESC
LIMIT 20
""")

# ─────────────────────────────────────────────────────────────────────────────
# PREGUNTA 12: Hacinamiento crítico (1 dormitorio, sin agua pública)
# ─────────────────────────────────────────────────────────────────────────────
run_query("12. Hacinamiento Crítico Sin Agua Pública por Provincia", """
SELECT 
    t.anio,
    g.provincia,
    ROUND(SUM(f.cantidad_hogares)) AS hogares_criticos
FROM fact_condiciones_vivienda f
JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
JOIN dim_geografia g ON f.id_geografia = g.id_geografia
JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
WHERE i.num_dormitorios <= 1
  AND i.fuente_agua != 'Red publica'
GROUP BY t.anio, g.provincia
ORDER BY t.anio, hogares_criticos DESC
LIMIT 30
""")

print("\n\n=== LISTO: TODAS LAS 12 PREGUNTAS RESPONDIDAS ===")
