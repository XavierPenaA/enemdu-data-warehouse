"""
Script que ejecuta las 12 preguntas de negocio del DW ENEMDU
y guarda los resultados en un archivo de texto legible.
"""
import sys
sys.stdout.reconfigure(encoding='utf-8')

from sqlalchemy import create_engine, text
import pandas as pd

engine = create_engine('postgresql://postgres:admin@localhost:5432/enemdu_dw')

PREGUNTAS = {
    "P01 - Evolucion PEA y Desempleo por Area, Provincia, Genero y Edad": """
        SELECT 
            t.anio,
            g.provincia,
            g.area,
            d.sexo,
            d.rango_edad,
            ROUND(SUM(CASE WHEN l.condicion_actividad LIKE 'Desempleo%' THEN f.cantidad_poblacion ELSE 0 END)) as desempleados,
            ROUND(SUM(CASE WHEN l.condicion_actividad NOT IN ('Inactivo', 'No aplica') THEN f.cantidad_poblacion ELSE 0 END)) as pea
        FROM fact_estadisticas_laborales f
        JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
        JOIN dim_geografia g ON f.id_geografia = g.id_geografia
        JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
        JOIN dim_laboral l ON f.id_laboral = l.id_laboral
        GROUP BY t.anio, g.provincia, g.area, d.sexo, d.rango_edad
        ORDER BY t.anio, g.provincia, g.area, d.sexo, d.rango_edad
        LIMIT 20
    """,

    "P02 - Ingreso Promedio por Nivel de Instruccion, Rama y Genero": """
        SELECT 
            t.anio,
            d.nivel_instruccion,
            d.sexo,
            ROUND(SUM(f.ingreso_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 2) as ingreso_promedio
        FROM fact_estadisticas_laborales f
        JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
        JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
        WHERE f.ingreso_total_expandido > 0
        GROUP BY t.anio, d.nivel_instruccion, d.sexo
        ORDER BY t.anio, ingreso_promedio DESC
        LIMIT 20
    """,

    "P03 - Horas Trabajadas Semanales por Categoria Ocupacional y Provincia": """
        SELECT 
            t.anio,
            g.provincia,
            l.categoria_ocupacional,
            ROUND(SUM(f.horas_totales_expandidas) / NULLIF(SUM(f.cantidad_poblacion), 0), 1) as promedio_horas
        FROM fact_estadisticas_laborales f
        JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
        JOIN dim_geografia g ON f.id_geografia = g.id_geografia
        JOIN dim_laboral l ON f.id_laboral = l.id_laboral
        WHERE f.horas_totales_expandidas > 0
        GROUP BY t.anio, g.provincia, l.categoria_ocupacional
        ORDER BY t.anio, promedio_horas DESC
        LIMIT 20
    """,

    "P04 - Subempleo y Empleo Adecuado por Estado Civil y Area": """
        SELECT 
            g.area,
            d.estado_civil,
            ROUND(SUM(CASE WHEN l.condicion_actividad = 'Empleo Adecuado' THEN f.cantidad_poblacion ELSE 0 END)) as empleo_adecuado,
            ROUND(SUM(CASE WHEN l.condicion_actividad LIKE 'Subempleo%' THEN f.cantidad_poblacion ELSE 0 END)) as subempleo,
            ROUND(SUM(f.cantidad_poblacion)) as total_poblacion
        FROM fact_estadisticas_laborales f
        JOIN dim_geografia g ON f.id_geografia = g.id_geografia
        JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
        JOIN dim_laboral l ON f.id_laboral = l.id_laboral
        GROUP BY g.area, d.estado_civil
        ORDER BY g.area, total_poblacion DESC
    """,

    "P05 - Nivel de Instruccion vs Tiempo de Busqueda de Empleo": """
        SELECT 
            d.nivel_instruccion,
            ROUND(SUM(f.tiempo_busqueda_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 1) as promedio_semanas_busqueda,
            ROUND(SUM(f.cantidad_poblacion)) as total_desocupados
        FROM fact_estadisticas_laborales f
        JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
        JOIN dim_laboral l ON f.id_laboral = l.id_laboral
        WHERE l.condicion_actividad LIKE 'Desempleo%' AND f.tiempo_busqueda_total_expandido > 0
        GROUP BY d.nivel_instruccion
        ORDER BY promedio_semanas_busqueda DESC
    """,

    "P06 - Trabajadores Informales por Rango Edad e Ingresos": """
        SELECT 
            d.rango_edad,
            ROUND(SUM(f.cantidad_poblacion)) as trabajadores_informales,
            ROUND(SUM(f.ingreso_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 2) as ingreso_promedio
        FROM fact_estadisticas_laborales f
        JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
        JOIN dim_laboral l ON f.id_laboral = l.id_laboral
        WHERE l.sector_empleo = 'Informal'
        GROUP BY d.rango_edad
        ORDER BY trabajadores_informales DESC
    """,

    "P07 - Acceso a Servicios Basicos (Agua, Luz) por Provincia y Area": """
        SELECT 
            g.provincia,
            g.area,
            ROUND(100.0 * SUM(CASE WHEN i.fuente_agua = 'Red publica' THEN f.cantidad_hogares ELSE 0 END) / NULLIF(SUM(f.cantidad_hogares), 0), 1) as pct_agua_red_publica,
            ROUND(100.0 * SUM(CASE WHEN i.tipo_alumbrado = 'Red empresa electrica' THEN f.cantidad_hogares ELSE 0 END) / NULLIF(SUM(f.cantidad_hogares), 0), 1) as pct_luz_electrica,
            ROUND(SUM(f.cantidad_hogares)) as total_hogares
        FROM fact_condiciones_vivienda f
        JOIN dim_geografia g ON f.id_geografia = g.id_geografia
        JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
        GROUP BY g.provincia, g.area
        ORDER BY g.provincia, g.area
        LIMIT 20
    """,

    "P08 - Hogares con Viviendas en Mal Estado por Demografia del Jefe": """
        SELECT 
            dj.sexo_jefe,
            dj.rango_edad_jefe,
            dj.nivel_instruccion_jefe,
            ROUND(SUM(f.cantidad_hogares)) as hogares_en_mal_estado
        FROM fact_condiciones_vivienda f
        JOIN dim_demografia_jefe dj ON f.id_demografia_jefe = dj.id_demografia_jefe
        JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
        WHERE i.material_techo = 'Otro' OR i.material_piso = 'Tierra'
        GROUP BY dj.sexo_jefe, dj.rango_edad_jefe, dj.nivel_instruccion_jefe
        ORDER BY hogares_en_mal_estado DESC
        LIMIT 20
    """,

    "P09 - Hacinamiento (Personas por Cuarto) Urbano vs Rural": """
        SELECT 
            t.anio,
            g.area,
            ROUND(SUM(f.cantidad_hogares)) as total_hogares,
            ROUND(SUM(f.habitantes_totales_expandidos) / NULLIF(SUM(f.cuartos_totales_expandidos), 0), 2) as personas_por_cuarto,
            ROUND(SUM(f.habitantes_totales_expandidos) / NULLIF(SUM(f.dormitorios_totales_expandidos), 0), 2) as personas_por_dormitorio
        FROM fact_condiciones_vivienda f
        JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
        JOIN dim_geografia g ON f.id_geografia = g.id_geografia
        GROUP BY t.anio, g.area
        ORDER BY t.anio, g.area
    """,

    "P10 - Tenencia de Vivienda y Demografia del Jefe por Provincia": """
        SELECT 
            g.provincia,
            i.tenencia_vivienda,
            dj.sexo_jefe,
            ROUND(SUM(f.cantidad_hogares)) as hogares
        FROM fact_condiciones_vivienda f
        JOIN dim_geografia g ON f.id_geografia = g.id_geografia
        JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
        JOIN dim_demografia_jefe dj ON f.id_demografia_jefe = dj.id_demografia_jefe
        GROUP BY g.provincia, i.tenencia_vivienda, dj.sexo_jefe
        ORDER BY g.provincia, hogares DESC
        LIMIT 20
    """,

    "P11 - Acceso a Alumbrado por Area y Demografia Familiar": """
        SELECT 
            g.area,
            i.tipo_alumbrado,
            dj.sexo_jefe,
            ROUND(SUM(f.cantidad_hogares)) as hogares
        FROM fact_condiciones_vivienda f
        JOIN dim_geografia g ON f.id_geografia = g.id_geografia
        JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
        JOIN dim_demografia_jefe dj ON f.id_demografia_jefe = dj.id_demografia_jefe
        GROUP BY g.area, i.tipo_alumbrado, dj.sexo_jefe
        ORDER BY g.area, hogares DESC
    """,

    "P12 - Hogares sin Agua de Red Publica con Alto Hacinamiento por Provincia": """
        SELECT 
            t.anio,
            g.provincia,
            ROUND(SUM(CASE WHEN i.fuente_agua != 'Red publica' 
                          AND f.dormitorios_totales_expandidos > 0 
                          AND (f.habitantes_totales_expandidos / NULLIF(f.dormitorios_totales_expandidos, 0)) >= 3.0
                     THEN f.cantidad_hogares ELSE 0 END)) as hogares_criticos,
            ROUND(SUM(f.cantidad_hogares)) as total_hogares
        FROM fact_condiciones_vivienda f
        JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
        JOIN dim_geografia g ON f.id_geografia = g.id_geografia
        JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
        GROUP BY t.anio, g.provincia
        ORDER BY t.anio, hogares_criticos DESC
        LIMIT 20
    """,
}

print("=" * 80)
print("RESPUESTAS A LAS 12 PREGUNTAS DE NEGOCIO - ENEMDU DATA WAREHOUSE")
print("=" * 80)

resultados = {}
for nombre, sql in PREGUNTAS.items():
    print(f"\n{'='*80}")
    print(f"  {nombre}")
    print(f"{'='*80}")
    try:
        df = pd.read_sql(text(sql), engine)
        resultados[nombre] = df
        print(df.to_string(index=False))
        print(f"\n  --> {len(df)} filas")
    except Exception as e:
        print(f"  ERROR: {e}")
        resultados[nombre] = None

print("\n\n=== RESUMEN ===")
ok = sum(1 for v in resultados.values() if v is not None)
total = len(resultados)
print(f"Preguntas respondidas correctamente: {ok}/{total}")
