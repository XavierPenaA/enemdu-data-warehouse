"""
Script para calcular las respuestas a las 12 preguntas de negocio del informe
directamente desde la base de datos PostgreSQL de la capa Gold.
Genera un archivo markdown detallado con las consultas SQL y los datos resultantes.
"""
from sqlalchemy import create_engine, text
import pandas as pd
import os

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
OUTPUT_FILE = "preguntas_respondidas.md"

queries = {
    "P1": {
        "titulo": "1. Evolución de la PEA y Desempleo por Área, Provincia, Género y Edad",
        "sql": """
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
            LIMIT 20; -- Limitado para muestra en reporte
        """
    },
    "P2": {
        "titulo": "2. Ingreso Laboral Promedio por Nivel de Instrucción, Rama y Género",
        "sql": """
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
            LIMIT 20;
        """
    },
    "P3": {
        "titulo": "3. Promedio de Horas Trabajadas Semanales por Categoría Ocupacional y Provincia",
        "sql": """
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
            LIMIT 20;
        """
    },
    "P4": {
        "titulo": "4. Proporción de Subempleo y Empleo Adecuado según Estado Civil y Área",
        "sql": """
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
            ORDER BY g.area, total_poblacion DESC;
        """
    },
    "P5": {
        "titulo": "5. Impacto del Nivel de Instrucción en el Tiempo de Búsqueda de Empleo",
        "sql": """
            SELECT 
                d.nivel_instruccion,
                ROUND(SUM(f.tiempo_busqueda_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 1) as promedio_semanas_busqueda,
                ROUND(SUM(f.cantidad_poblacion)) as total_desocupados
            FROM fact_estadisticas_laborales f
            JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
            JOIN dim_laboral l ON f.id_laboral = l.id_laboral
            WHERE l.condicion_actividad LIKE 'Desempleo%' AND f.tiempo_busqueda_total_expandido > 0
            GROUP BY d.nivel_instruccion
            ORDER BY promedio_semanas_busqueda DESC;
        """
    },
    "P6": {
        "titulo": "6. Distribución de Trabajadores Informales por Rango de Edad e Ingresos",
        "sql": """
            SELECT 
                d.rango_edad,
                ROUND(SUM(f.cantidad_poblacion)) as trabajadores_informales,
                ROUND(SUM(f.ingreso_total_expandido) / NULLIF(SUM(f.cantidad_poblacion), 0), 2) as ingreso_promedio
            FROM fact_estadisticas_laborales f
            JOIN dim_demografia_trabajador d ON f.id_demografia_trabajador = d.id_demografia_trabajador
            JOIN dim_laboral l ON f.id_laboral = l.id_laboral
            WHERE l.sector_empleo = 'Informal'
            GROUP BY d.rango_edad
            ORDER BY trabajadores_informales DESC;
        """
    },
    "P7": {
        "titulo": "7. Acceso a Servicios Básicos (Agua, Luz) por Provincia y Área",
        "sql": """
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
            ORDER BY g.provincia, g.area;
        """
    },
    "P8": {
        "titulo": "8. Hogares con Viviendas en Mal Estado según Demografía del Jefe",
        "sql": """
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
            LIMIT 20;
        """
    },
    "P9": {
        "titulo": "9. Nivel de Hacinamiento (Personas por Cuarto) Urbano vs Rural",
        "sql": """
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
            ORDER BY t.anio, g.area;
        """
    },
    "P10": {
        "titulo": "10. Relación entre Tenencia de la Vivienda y Demografía del Jefe a Nivel Provincial",
        "sql": """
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
            LIMIT 20;
        """
    },
    "P11": {
        "titulo": "11. Acceso a Servicios de Alumbrado por Área y Demografía Familiar",
        "sql": """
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
            ORDER BY g.area, hogares DESC;
        """
    },
    "P12": {
        "titulo": "12. Hogares con Hacinamiento Crítico (>=3 pers/dorm) y Sin Agua de Red Pública",
        "sql": """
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
            LIMIT 20;
        """
    },
    "P13": {
        "titulo": "13. Análisis Drill-Across: Relación entre Ingresos, Desempleo y Hacinamiento a Nivel Provincial (Cruce de Tablas de Hechos)",
        "sql": """
            WITH query_laboral AS (
                SELECT 
                    g.provincia,
                    t.anio,
                    ROUND(
                        SUM(CASE WHEN f.ingreso_total_expandido > 0 AND f.ingreso_total_expandido < 999999 * f.cantidad_poblacion THEN f.ingreso_total_expandido ELSE 0 END) / 
                        NULLIF(SUM(CASE WHEN f.ingreso_total_expandido > 0 AND f.ingreso_total_expandido < 999999 * f.cantidad_poblacion THEN f.cantidad_poblacion ELSE 0 END), 0), 
                        2
                    ) as ingreso_promedio,
                    ROUND(
                        100.0 * SUM(CASE WHEN l.condicion_actividad LIKE 'Desempleo%' THEN f.cantidad_poblacion ELSE 0 END) / 
                        NULLIF(SUM(CASE WHEN l.condicion_actividad NOT IN ('Inactivo', 'No aplica') THEN f.cantidad_poblacion ELSE 0 END), 0), 
                        2
                    ) as tasa_desempleo
                FROM fact_estadisticas_laborales f
                JOIN dim_geografia g ON f.id_geografia = g.id_geografia
                JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
                JOIN dim_laboral l ON f.id_laboral = l.id_laboral
                GROUP BY g.provincia, t.anio
            ),
            query_vivienda AS (
                SELECT 
                    g.provincia,
                    t.anio,
                    ROUND(SUM(f.cantidad_hogares)) as total_hogares,
                    ROUND(SUM(f.habitantes_totales_expandidos) / NULLIF(SUM(f.dormitorios_totales_expandidos), 0), 2) as personas_por_dormitorio,
                    ROUND(100.0 * SUM(CASE WHEN i.fuente_agua = 'Red publica' THEN f.cantidad_hogares ELSE 0 END) / 
                          NULLIF(SUM(f.cantidad_hogares), 0), 1) as pct_agua_red_publica
                FROM fact_condiciones_vivienda f
                JOIN dim_geografia g ON f.id_geografia = g.id_geografia
                JOIN dim_tiempo t ON f.id_tiempo = t.id_tiempo
                JOIN dim_infraestructura i ON f.id_infraestructura = i.id_infraestructura
                GROUP BY g.provincia, t.anio
            )
            SELECT 
                l.anio,
                l.provincia,
                l.ingreso_promedio,
                l.tasa_desempleo,
                v.total_hogares,
                v.personas_por_dormitorio,
                v.pct_agua_red_publica
            FROM query_laboral l
            JOIN query_vivienda v ON l.provincia = v.provincia AND l.anio = v.anio
            ORDER BY l.anio, l.ingreso_promedio DESC
            LIMIT 20;
        """
    }
}

def df_to_markdown(df):
    headers = df.columns.tolist()
    markdown = "| " + " | ".join(str(h) for h in headers) + " |\n"
    markdown += "| " + " | ".join(["---"] * len(headers)) + " |\n"
    for _, row in df.iterrows():
        markdown += "| " + " | ".join(str(val) for val in row.values) + " |\n"
    return markdown

def resolve():
    engine = create_engine(DB_URL)
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("# Resultados de Calidad de Datos ENEMDU: Capa Gold\n\n")
        f.write("Este documento contiene las respuestas analíticas y consultas exactas para responder las 12 preguntas de negocio.\n\n")
        
        for k, v in queries.items():
            print(f"Resolviendo {k}...")
            f.write(f"## {v['titulo']}\n\n")
            f.write("### Consulta SQL para Metabase:\n")
            f.write("```sql" + v["sql"] + "```\n\n")
            
            try:
                df = pd.read_sql(text(v["sql"]), engine)
                f.write("### Resultados Extraídos:\n\n")
                f.write(df_to_markdown(df) + "\n\n")
            except Exception as e:
                f.write(f"**Error al ejecutar la consulta:** {e}\n\n")
                print(f"Error en {k}: {e}")
            
            f.write("---\n\n")
            
    print(f"OK: Respuestas guardadas en {OUTPUT_FILE}")

if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    resolve()
