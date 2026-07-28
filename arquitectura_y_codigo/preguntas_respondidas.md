# Resultados de Calidad de Datos ENEMDU: Capa Gold

Este documento contiene las respuestas analíticas y consultas exactas para responder las 12 preguntas de negocio.

## 1. Evolución de la PEA y Desempleo por Área, Provincia, Género y Edad

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| anio | provincia | area | sexo | rango_edad | desempleados | pea |
| --- | --- | --- | --- | --- | --- | --- |
| 2024 | Azuay | Rural | Hombre | 15-24 anos | 165.0 | 12064.0 |
| 2024 | Azuay | Rural | Hombre | 25-39 anos | 95.0 | 23315.0 |
| 2024 | Azuay | Rural | Hombre | 40-64 anos | 300.0 | 31401.0 |
| 2024 | Azuay | Rural | Hombre | 65 anos y mas | 0.0 | 12410.0 |
| 2024 | Azuay | Rural | Hombre | Menores de 15 | 0.0 | 0.0 |
| 2024 | Azuay | Rural | Mujer | 15-24 anos | 258.0 | 12901.0 |
| 2024 | Azuay | Rural | Mujer | 25-39 anos | 424.0 | 41387.0 |
| 2024 | Azuay | Rural | Mujer | 40-64 anos | 110.0 | 46050.0 |
| 2024 | Azuay | Rural | Mujer | 65 anos y mas | 0.0 | 20429.0 |
| 2024 | Azuay | Rural | Mujer | Menores de 15 | 0.0 | 0.0 |
| 2024 | Azuay | Urbana | Hombre | 15-24 anos | 1448.0 | 16875.0 |
| 2024 | Azuay | Urbana | Hombre | 25-39 anos | 2684.0 | 50490.0 |
| 2024 | Azuay | Urbana | Hombre | 40-64 anos | 1487.0 | 49850.0 |
| 2024 | Azuay | Urbana | Hombre | 65 anos y mas | 90.0 | 8582.0 |
| 2024 | Azuay | Urbana | Hombre | Menores de 15 | 0.0 | 0.0 |
| 2024 | Azuay | Urbana | Mujer | 15-24 anos | 1457.0 | 12476.0 |
| 2024 | Azuay | Urbana | Mujer | 25-39 anos | 2890.0 | 46611.0 |
| 2024 | Azuay | Urbana | Mujer | 40-64 anos | 1377.0 | 49113.0 |
| 2024 | Azuay | Urbana | Mujer | 65 anos y mas | 27.0 | 7025.0 |
| 2024 | Azuay | Urbana | Mujer | Menores de 15 | 0.0 | 0.0 |


---

## 2. Ingreso Laboral Promedio por Nivel de Instrucción, Rama y Género

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| anio | nivel_instruccion | sexo | ingreso_promedio |
| --- | --- | --- | --- |
| 2024 | Postgrado | Hombre | 1745.51 |
| 2024 | Postgrado | Mujer | 1234.41 |
| 2024 | Superior universitaria | Hombre | 850.21 |
| 2024 | Superior no universitaria | Hombre | 737.1 |
| 2024 | Superior universitaria | Mujer | 714.89 |
| 2024 | Superior no universitaria | Mujer | 580.27 |
| 2024 | Bachillerato | Hombre | 536.5 |
| 2024 | Postbachillerato | Hombre | 389.99 |
| 2024 | Secundaria | Hombre | 365.85 |
| 2024 | Bachillerato | Mujer | 357.22 |
| 2024 | Postbachillerato | Mujer | 322.1 |
| 2024 | Educacion basica | Hombre | 303.74 |
| 2024 | Secundaria | Mujer | 257.23 |
| 2024 | Alfabetizacion | Hombre | 241.13 |
| 2024 | Ninguno | Hombre | 240.49 |
| 2024 | Alfabetizacion | Mujer | 213.23 |
| 2024 | Educacion basica | Mujer | 206.42 |
| 2024 | Ninguno | Mujer | 152.52 |
| 2025 | Postgrado | Hombre | 1638.53 |
| 2025 | Postgrado | Mujer | 1333.83 |


---

## 3. Promedio de Horas Trabajadas Semanales por Categoría Ocupacional y Provincia

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| anio | provincia | categoria_ocupacional | promedio_horas |
| --- | --- | --- | --- |
| 2024 | Orellana | Socio activo | 58.7 |
| 2024 | Galapagos | Socio activo | 55.1 |
| 2024 | Napo | Socio activo | 51.8 |
| 2024 | Cotopaxi | Socio activo | 48.7 |
| 2024 | Chimborazo | Socio activo | 47.9 |
| 2024 | El Oro | Socio activo | 46.9 |
| 2024 | Pastaza | Socio activo | 46.9 |
| 2024 | Morona Santiago | Empleado gobierno | 46.6 |
| 2024 | Zamora Chinchipe | Socio activo | 46.3 |
| 2024 | Loja | Socio activo | 46.2 |
| 2024 | Pastaza | Empleado gobierno | 45.9 |
| 2024 | Tungurahua | Socio activo | 45.8 |
| 2024 | Galapagos | Cuenta propia | 45.8 |
| 2024 | Galapagos | Trabajador no remunerado | 45.5 |
| 2024 | Morona Santiago | Socio activo | 45.4 |
| 2024 | Napo | Empleado gobierno | 44.9 |
| 2024 | Orellana | Empleado gobierno | 44.8 |
| 2024 | Chimborazo | Empleado gobierno | 44.7 |
| 2024 | Orellana | Empleado privado | 44.6 |
| 2024 | Sucumbios | Empleado gobierno | 43.9 |


---

## 4. Proporción de Subempleo y Empleo Adecuado según Estado Civil y Área

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| area | estado_civil | empleo_adecuado | subempleo | total_poblacion |
| --- | --- | --- | --- | --- |
| Rural | Soltero | 425862.0 | 660063.0 | 5457541.0 |
| Rural | Desconocido | 0.0 | 0.0 | 3928027.0 |
| Rural | Unido | 678096.0 | 403365.0 | 3737154.0 |
| Rural | Separado | 484961.0 | 462281.0 | 3012531.0 |
| Rural | Casado | 94470.0 | 159517.0 | 717273.0 |
| Rural | Viudo | 34637.0 | 34071.0 | 713046.0 |
| Rural | Divorciado | 38791.0 | 39482.0 | 189894.0 |
| Urbana | Soltero | 1883298.0 | 1075110.0 | 11773867.0 |
| Urbana | Desconocido | 0.0 | 0.0 | 7628834.0 |
| Urbana | Unido | 2652420.0 | 649390.0 | 7596107.0 |
| Urbana | Separado | 1945442.0 | 873469.0 | 6114794.0 |
| Urbana | Casado | 634568.0 | 482165.0 | 2671545.0 |
| Urbana | Viudo | 98150.0 | 91540.0 | 1339139.0 |
| Urbana | Divorciado | 349976.0 | 114961.0 | 898503.0 |


---

## 5. Impacto del Nivel de Instrucción en el Tiempo de Búsqueda de Empleo

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| nivel_instruccion | promedio_semanas_busqueda | total_desocupados |
| --- | --- | --- |
| Postgrado | 20.5 | 19497.0 |
| Superior universitaria | 16.4 | 236064.0 |
| Superior no universitaria | 16.4 | 69691.0 |
| Bachillerato | 15.1 | 136653.0 |
| Ninguno | 14.4 | 2961.0 |
| Postbachillerato | 14.0 | 280805.0 |
| Secundaria | 12.3 | 55730.0 |
| Educacion basica | 10.4 | 30656.0 |


---

## 6. Distribución de Trabajadores Informales por Rango de Edad e Ingresos

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| rango_edad | trabajadores_informales | ingreso_promedio |
| --- | --- | --- |
| 40-64 anos | 5870060.0 | 247.19 |
| 25-39 anos | 3379861.0 | 238.58 |
| 15-24 anos | 2117928.0 | 124.57 |
| 65 anos y mas | 1649584.0 | 154.5 |


---

## 7. Acceso a Servicios Básicos (Agua, Luz) por Provincia y Área

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| provincia | area | pct_agua_red_publica | pct_luz_electrica | total_hogares |
| --- | --- | --- | --- | --- |
| Azuay | Rural | 90.2 | 99.0 | 301121.0 |
| Azuay | Urbana | 99.7 | 99.8 | 443241.0 |
| Bolivar | Rural | 60.3 | 99.6 | 138116.0 |
| Bolivar | Urbana | 97.3 | 100.0 | 44588.0 |
| Canar | Rural | 69.1 | 99.6 | 156981.0 |
| Canar | Urbana | 98.4 | 99.9 | 73528.0 |
| Carchi | Rural | 70.6 | 96.2 | 72992.0 |
| Carchi | Urbana | 99.9 | 99.9 | 78620.0 |
| Chimborazo | Rural | 11.2 | 99.3 | 261849.0 |
| Chimborazo | Urbana | 92.2 | 100.0 | 165808.0 |
| Cotopaxi | Rural | 11.0 | 98.5 | 305255.0 |
| Cotopaxi | Urbana | 94.3 | 99.8 | 119569.0 |
| El Oro | Rural | 84.9 | 99.0 | 123801.0 |
| El Oro | Urbana | 98.0 | 99.7 | 538272.0 |
| Esmeraldas | Rural | 29.2 | 96.8 | 235389.0 |
| Esmeraldas | Urbana | 88.0 | 99.7 | 366928.0 |
| Galapagos | Rural | 89.7 | 99.9 | 15515.0 |
| Galapagos | Urbana | 100.0 | 99.9 | 11380.0 |
| Guayas | Rural | 39.7 | 98.6 | 438701.0 |
| Guayas | Urbana | 95.7 | 99.9 | 3348357.0 |
| Imbabura | Rural | 76.2 | 97.4 | 166326.0 |
| Imbabura | Urbana | 98.8 | 99.8 | 214833.0 |
| Loja | Rural | 82.5 | 99.5 | 216202.0 |
| Loja | Urbana | 98.9 | 99.7 | 245706.0 |
| Los Rios | Rural | 27.8 | 99.7 | 298471.0 |
| Los Rios | Urbana | 91.9 | 100.0 | 508552.0 |
| Manabi | Rural | 23.7 | 99.4 | 430651.0 |
| Manabi | Urbana | 73.9 | 99.9 | 870146.0 |
| Morona Santiago | Rural | 37.1 | 54.3 | 276160.0 |
| Morona Santiago | Urbana | 99.6 | 99.7 | 20535.0 |
| Napo | Rural | 24.8 | 91.8 | 102833.0 |
| Napo | Urbana | 88.7 | 99.9 | 24897.0 |
| Orellana | Rural | 16.0 | 81.1 | 108610.0 |
| Orellana | Urbana | 95.3 | 99.6 | 42683.0 |
| Pastaza | Rural | 34.9 | 83.9 | 78215.0 |
| Pastaza | Urbana | 99.3 | 99.9 | 25908.0 |
| Pichincha | Rural | 89.6 | 99.6 | 362530.0 |
| Pichincha | Urbana | 99.8 | 99.8 | 2595903.0 |
| Santa Elena | Rural | 79.1 | 99.4 | 23114.0 |
| Santa Elena | Urbana | 98.3 | 99.8 | 370702.0 |
| Santo Domingo | Rural | 30.2 | 99.4 | 80778.0 |
| Santo Domingo | Urbana | 87.7 | 99.8 | 362662.0 |
| Sucumbios | Rural | 54.9 | 93.9 | 128898.0 |
| Sucumbios | Urbana | 96.2 | 99.9 | 59151.0 |
| Tungurahua | Rural | 54.3 | 99.4 | 301578.0 |
| Tungurahua | Urbana | 99.2 | 99.9 | 259036.0 |
| Zamora Chinchipe | Rural | 73.8 | 96.4 | 86462.0 |
| Zamora Chinchipe | Urbana | 98.1 | 99.9 | 35591.0 |


---

## 8. Hogares con Viviendas en Mal Estado según Demografía del Jefe

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| sexo_jefe | rango_edad_jefe | nivel_instruccion_jefe | hogares_en_mal_estado |
| --- | --- | --- | --- |
| Hombre | 40-64 anos | Secundaria | 25806.0 |
| Hombre | 40-64 anos | Bachillerato | 25538.0 |
| Hombre | 65 anos y mas | Secundaria | 16698.0 |
| Mujer | 40-64 anos | Secundaria | 16609.0 |
| Mujer | 40-64 anos | Bachillerato | 13448.0 |
| Hombre | 25-39 anos | Postbachillerato | 12817.0 |
| Mujer | 65 anos y mas | Secundaria | 12295.0 |
| Hombre | 25-39 anos | Bachillerato | 9562.0 |
| Hombre | 25-39 anos | Secundaria | 8449.0 |
| Mujer | 25-39 anos | Bachillerato | 8288.0 |
| Mujer | 25-39 anos | Superior universitaria | 7869.0 |
| Hombre | 40-64 anos | Superior universitaria | 7189.0 |
| Mujer | 25-39 anos | Postbachillerato | 6802.0 |
| Mujer | 25-39 anos | Secundaria | 5811.0 |
| Mujer | 65 anos y mas | Ninguno | 5382.0 |
| Hombre | 65 anos y mas | Bachillerato | 4493.0 |
| Mujer | 15-24 anos | Postbachillerato | 4399.0 |
| Hombre | 65 anos y mas | Ninguno | 3926.0 |
| Mujer | 40-64 anos | Superior universitaria | 3734.0 |
| Hombre | 40-64 anos | Ninguno | 3658.0 |


---

## 9. Nivel de Hacinamiento (Personas por Cuarto) Urbano vs Rural

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| anio | area | total_hogares | personas_por_cuarto | personas_por_dormitorio |
| --- | --- | --- | --- | --- |
| 2024 | Rural | 1564965.0 | 1.15 | 1.65 |
| 2024 | Urbana | 3587388.0 | 1.06 | 1.53 |
| 2025 | Rural | 1605218.0 | 1.1 | 1.59 |
| 2025 | Urbana | 3578167.0 | 1.08 | 1.57 |
| 2026 | Rural | 1540365.0 | 1.17 | 1.63 |
| 2026 | Urbana | 3661041.0 | 1.06 | 1.53 |


---

## 10. Relación entre Tenencia de la Vivienda y Demografía del Jefe a Nivel Provincial

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| provincia | tenencia_vivienda | sexo_jefe | hogares |
| --- | --- | --- | --- |
| Azuay | Prestada/cedida | Hombre | 240475.0 |
| Azuay | Prestada/cedida | Mujer | 180618.0 |
| Azuay | Propia totalmente pagada | Hombre | 107645.0 |
| Azuay | Propia totalmente pagada | Mujer | 69335.0 |
| Azuay | Por servicios | Mujer | 60505.0 |
| Azuay | Por servicios | Hombre | 60441.0 |
| Azuay | Arrendada | Hombre | 11949.0 |
| Azuay | Otro | Hombre | 8568.0 |
| Azuay | Arrendada | Mujer | 3909.0 |
| Azuay | Otro | Mujer | 805.0 |
| Azuay | Propia pagandose | Mujer | 97.0 |
| Azuay | Propia pagandose | Hombre | 15.0 |
| Bolivar | Prestada/cedida | Hombre | 103343.0 |
| Bolivar | Prestada/cedida | Mujer | 44133.0 |
| Bolivar | Por servicios | Mujer | 10600.0 |
| Bolivar | Por servicios | Hombre | 10302.0 |
| Bolivar | Propia totalmente pagada | Hombre | 7719.0 |
| Bolivar | Propia totalmente pagada | Mujer | 5686.0 |
| Bolivar | Arrendada | Hombre | 590.0 |
| Bolivar | Otro | Hombre | 143.0 |


---

## 11. Acceso a Servicios de Alumbrado por Área y Demografía Familiar

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| area | tipo_alumbrado | sexo_jefe | hogares |
| --- | --- | --- | --- |
| Rural | Red empresa electrica | Hombre | 3157828.0 |
| Rural | Red empresa electrica | Mujer | 1332483.0 |
| Rural | Planta/generador | Hombre | 142422.0 |
| Rural | No tiene alumbrado | Hombre | 32822.0 |
| Rural | Panel solar | Hombre | 24070.0 |
| Rural | Planta/generador | Mujer | 15646.0 |
| Rural | Panel solar | Mujer | 2658.0 |
| Rural | No tiene alumbrado | Mujer | 2618.0 |
| Urbana | Red empresa electrica | Hombre | 6715921.0 |
| Urbana | Red empresa electrica | Mujer | 4094596.0 |
| Urbana | Panel solar | Hombre | 5696.0 |
| Urbana | Panel solar | Mujer | 4108.0 |
| Urbana | Planta/generador | Hombre | 3700.0 |
| Urbana | No tiene alumbrado | Hombre | 1294.0 |
| Urbana | No tiene alumbrado | Mujer | 734.0 |
| Urbana | Planta/generador | Mujer | 546.0 |


---

## 12. Hogares con Hacinamiento Crítico (>=3 pers/dorm) y Sin Agua de Red Pública

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| anio | provincia | hogares_criticos | total_hogares |
| --- | --- | --- | --- |
| 2024 | Guayas | 25014.0 | 1266572.0 |
| 2024 | Manabi | 21377.0 | 476510.0 |
| 2024 | Cotopaxi | 21347.0 | 140526.0 |
| 2024 | Esmeraldas | 15136.0 | 169486.0 |
| 2024 | Chimborazo | 13769.0 | 169722.0 |
| 2024 | Canar | 10536.0 | 71124.0 |
| 2024 | Orellana | 9402.0 | 30095.0 |
| 2024 | Los Rios | 9256.0 | 280758.0 |
| 2024 | Morona Santiago | 8930.0 | 43827.0 |
| 2024 | Sucumbios | 5716.0 | 61703.0 |
| 2024 | Azuay | 4718.0 | 257824.0 |
| 2024 | Santo Domingo | 4093.0 | 149564.0 |
| 2024 | Napo | 4025.0 | 31259.0 |
| 2024 | Bolivar | 3839.0 | 63532.0 |
| 2024 | Imbabura | 3236.0 | 141655.0 |
| 2024 | Carchi | 2954.0 | 52148.0 |
| 2024 | Pastaza | 2645.0 | 28095.0 |
| 2024 | Loja | 2496.0 | 169462.0 |
| 2024 | Zamora Chinchipe | 2490.0 | 32889.0 |
| 2024 | El Oro | 2331.0 | 217203.0 |


---

## 13. Análisis Drill-Across: Relación entre Ingresos, Desempleo y Hacinamiento a Nivel Provincial (Cruce de Tablas de Hechos)

### Consulta SQL para Metabase:
```sql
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
        ```

### Resultados Extraídos:

| anio | provincia | ingreso_promedio | tasa_desempleo | total_hogares | personas_por_dormitorio | pct_agua_red_publica |
| --- | --- | --- | --- | --- | --- | --- |
| 2024 | Galapagos | 1215.57 | 2.84 | 5798.0 | 1.5 | 92.8 |
| 2024 | Pichincha | 636.53 | 7.35 | 1000920.0 | 1.37 | 98.0 |
| 2024 | Azuay | 524.08 | 2.91 | 257824.0 | 1.32 | 92.5 |
| 2024 | El Oro | 504.46 | 4.76 | 217203.0 | 1.57 | 94.2 |
| 2024 | Tungurahua | 496.04 | 2.13 | 196320.0 | 1.3 | 74.2 |
| 2024 | Guayas | 470.53 | 2.79 | 1266572.0 | 1.75 | 88.5 |
| 2024 | Zamora Chinchipe | 464.74 | 2.61 | 32889.0 | 1.69 | 71.5 |
| 2024 | Los Rios | 453.0 | 1.91 | 280758.0 | 1.62 | 75.0 |
| 2024 | Loja | 452.4 | 3.55 | 169462.0 | 1.47 | 90.4 |
| 2024 | Pastaza | 444.14 | 2.38 | 28095.0 | 1.61 | 51.1 |
| 2024 | Santo Domingo | 434.29 | 1.82 | 149564.0 | 1.58 | 74.2 |
| 2024 | Carchi | 432.34 | 4.91 | 52148.0 | 1.71 | 83.2 |
| 2024 | Cotopaxi | 424.09 | 1.34 | 140526.0 | 1.66 | 37.2 |
| 2024 | Imbabura | 415.36 | 6.27 | 141655.0 | 1.49 | 86.5 |
| 2024 | Manabi | 413.64 | 2.36 | 476510.0 | 1.53 | 64.4 |
| 2024 | Canar | 411.36 | 1.18 | 71124.0 | 1.74 | 52.6 |
| 2024 | Chimborazo | 408.03 | 1.55 | 169722.0 | 1.35 | 41.9 |
| 2024 | Esmeraldas | 385.64 | 8.63 | 169486.0 | 1.85 | 61.5 |
| 2024 | Bolivar | 378.76 | 0.51 | 63532.0 | 1.6 | 72.2 |
| 2024 | Sucumbios | 378.57 | 4.68 | 61703.0 | 1.93 | 67.3 |


---

