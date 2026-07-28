# 🧠 Guía Rápida de Cubos OLAP y Modelado Multidimensional (Caso ENEMDU)

Esta guía explica de manera sencilla y didáctica qué es un **Cubo OLAP**, por qué se estructuró así este Data Warehouse y cómo puedes defender y explicar este diseño en tu sustentación de clase.

---

## 1. ¿Qué es un Cubo OLAP y por qué se llama "Cubo"?

### 📌 OLTP vs. OLAP (La diferencia clave)
*   **OLTP (Sistemas Transaccionales):** Son las bases de datos comunes del día a día (ventas, encuestas individuales). Están diseñadas para insertar, actualizar y borrar registros rápidamente. Tienen cientos de tablas separadas para evitar redundancia (diseño normalizado).
*   **OLAP (Procesamiento Analítico en Línea):** Es el Data Warehouse. Está diseñado exclusivamente para **analizar y resumir grandes volúmenes de datos**. En lugar de leer registro por registro, lee datos resumidos de forma instantánea.

### 📦 ¿Por qué se llama "Cubo"?
Se le llama cubo porque permite analizar datos cruzando múltiples perspectivas o dimensiones.
*   Si haces una tabla normal, tienes **2 dimensiones** (Filas: Provincia, Columnas: Años).
*   Si le agregas una **tercera dimensión** (por ejemplo, el Sexo), se forma un **Cubo tridimensional**.
*   En la práctica, un Data Warehouse analítico tiene muchas más de 3 dimensiones (Tiempo, Geografía, Demografía, Estado Laboral, Infraestructura). Técnicamente se le conoce como **Hipercubo**, pero comercialmente le llamamos simplemente **Cubo OLAP**.

---

## 2. Los Componentes del Cubo

Para explicar el cubo, debes dominar tres conceptos fundamentales:

### A. Hechos y Medidas (¿Qué medimos?)
Son las variables numéricas cuantitativas que queremos analizar. En nuestro proyecto ENEMDU:
*   **Cantidad de Población / Hogares:** La suma expandida de personas o viviendas.
*   **Ingresos Laborales:** Ingresos totales ponderados de la población ocupada.
*   **Horas Trabajadas:** Carga de trabajo semanal acumulada.

> 💡 **El Factor de Expansión ($fexp$):**
> En la ENEMDU, una fila de la encuesta representa a cientos de personas reales (debido al muestreo estadístico del INEC). Por eso, **no hacemos conteos simples**. Si la encuesta tiene 1 fila con $fexp=150$, representa a 150 personas. Nuestro ETL multiplica los ingresos y las horas por el $fexp$ en la base de datos para que Metabase calcule los verdaderos totales y promedios nacionales con validez estadística oficial.

### B. Dimensiones (¿Por dónde filtramos?)
Son las variables cualitativas mediante las cuales queremos filtrar, agrupar o "rebanar" los hechos. En nuestro esquema:
1.  **Tiempo:** Año, Trimestre, Mes.
2.  **Geografía:** Provincia, Ciudad, Área (Urbana/Rural).
3.  **Demografía:** Sexo, Edad, Rango de Edad, Nivel de Instrucción.
4.  **Laboral:** Categoría ocupacional, Sector (Formal/Informal), Condición de actividad.
5.  **Infraestructura:** Material del piso, fuente de agua, tipo de alumbrado, tenencia.

### C. Jerarquías (El camino de navegación)
Es la estructura de orden que permite ir de lo general a lo específico.
*   *Jerarquía Temporal:* Año $\rightarrow$ Trimestre $\rightarrow$ Mes.
*   *Jerarquía Territorial:* Provincia $\rightarrow$ Cantón (Ciudad) $\rightarrow$ Área.

---

## 3. Las 5 Operaciones OLAP (Slicing & Dicing)

Cuando estés frente a Metabase mostrando el Dashboard, estás haciendo operaciones analíticas sobre el cubo en tiempo real. Usa estos términos para impresionar al profesor:

1.  **Drill-down (Profundizar/Desglosar):**
    Ir de lo general a lo específico en una jerarquía.
    *   *Ejemplo:* Hacer clic en el año `2024` para desglosarlo por las provincias de `Azuay`, `Bolívar`, etc.
2.  **Drill-up / Roll-up (Consolidar/Agrupar):**
    Ir de lo específico a lo general.
    *   *Ejemplo:* Colapsar las provincias para ver únicamente el gran total nacional del año `2024`.
3.  **Slice (Rebanar / Filtrar una dimensión):**
    Tomar un "corte" del cubo seleccionando un valor único para una dimensión.
    *   *Ejemplo:* Filtrar el dashboard para ver **únicamente** los datos del año `2025`.
4.  **Dice (Dados / Filtro multidimensional):**
    Cruzar filtros de múltiples dimensiones a la vez para obtener un sub-cubo de datos.
    *   *Ejemplo:* Ver únicamente **Mujeres** ($Dim. Demografía$) de la provincia de **Guayas** ($Dim. Geografía$) en el sector **Informal** ($Dim. Laboral$).
5.  **Pivot (Rotar):**
    Reordenar las filas y columnas para cambiar la orientación visual.
    *   *Ejemplo:* Pasar el "Área" de las filas a las columnas para comparar horizontalmente Urbano vs. Rural.

---

## 4. Arquitectura de Nuestro Cubo (Galaxy Schema / Constelación)

Tu profesor Víctor Saquicela enfatiza mucho el modelado. Explícale que el diseño lógigo del DW no es una tabla plana ni un esquema simple de estrella, sino un **Esquema de Constelación (Galaxy Schema)**:

*   **¿Por qué Constelación?:** Porque tenemos **dos tablas de hechos** independientes (`fact_estadisticas_laborales` y `fact_condiciones_vivienda`) que comparten dimensiones conformadas: **Geografía** y **Tiempo**.
*   **Dimensiones Conformadas:** Permiten hacer consultas de tipo **Drill-Across** (cruzar datos de empleo y vivienda en una sola consulta porque comparten el mismo territorio y el mismo periodo de tiempo).
*   **Integridad Referencial:** Para la tabla de hechos de vivienda, filtramos estrictamente por el Jefe de Hogar en el ETL. Esto evita duplicar los registros de viviendas por cada miembro de la familia, garantizando que el conteo de hogares sea estadísticamente exacto.

---

## 5. Cómo se implementó en Metabase (El truco técnico)

Metabase es una excelente herramienta de visualización, pero tiene una limitación: **no permite hacer Pivot Tables directamente sobre consultas SQL nativas** (porque Metabase necesita controlar la agregación para generar los subtotales dinámicos).

Para solucionarlo, diseñamos una arquitectura en **dos capas**:
1.  **Capa Base (SQL Nativo):** Escribimos la consulta SQL optimizada con índices en Postgres para pre-agrupar la ENEMDU por año, provincia, área y variables demográficas. La guardamos como una pregunta base.
2.  **Capa GUI (Query Builder):** Creamos una nueva pregunta visual en Metabase seleccionando la pregunta base como si fuera una tabla física. Esto "engaña" a Metabase, permitiéndole entender los campos y habilitando el motor de **Tablas Dinámicas** de forma 100% interactiva.

Con esto, el usuario tiene la potencia de cálculo del motor PostgreSQL y la flexibilidad de una tabla dinámica interactiva tipo Saiku al mismo tiempo.
