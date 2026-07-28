# 🚀 Guía de Presentación para tu Defensa: Schema Workbench y Pentaho BI Server

Esta guía práctica te explica paso a paso qué hacer, qué mostrar y qué decir durante la presentación final para defender el diseño de tu Data Warehouse (Capa Gold) utilizando **Pentaho Schema Workbench** y **Pentaho BI Server**.

---

## 1. Pentaho Schema Workbench (El Modelo Multidimensional)

### ¿Qué es y qué hace aquí?
Es la herramienta de Pentaho diseñada para definir el **Esquema Mondrian (XML)**. Actúa como una capa de metadatos (traductor) que le dice al servidor OLAP cómo convertir las tablas relacionales de PostgreSQL en un cubo multidimensional interactivo (Cubes, Dimensions, Hierarchies, Levels, Measures).

### Paso a Paso para la Presentación:
1. **Abrir Schema Workbench** (ejecutando `workbench.bat` desde su carpeta).
2. **Cargar el archivo XML:** Ve a `File -> Open` y abre tu archivo [enemdu_mondrian_schema.xml](file:///c:/Users/xavit/Desktop/Sebas/Universidad/Octavo%20Ciclo/Data%20mining/Trabajo_Creaci%C3%B3n_de_un_DataWarehouse/arquitectura_y_codigo/enemdu_mondrian_schema.xml).
3. **Configurar la conexión a la Base de Datos:**
   * Ve a `Options -> Connection...`
   * **Connection Name:** `enemdu_dw`
   * **Driver Class:** `org.postgresql.Driver`
   * **Connection URL:** `jdbc:postgresql://localhost:5432/enemdu_dw`
   * **User:** `postgres` / **Password:** `admin`
   * _Nota de examen:_ Asegúrate de tener el driver JDBC de PostgreSQL (el archivo `.jar`) dentro de la carpeta `drivers/` de Schema Workbench para que no dé error de conexión.
4. **Validar el esquema:** Una vez conectado, haz clic en el botón con el icono de un check verde para validar. Schema Workbench comprobará en tiempo real si las tablas y columnas mapeadas en el XML existen físicamente en PostgreSQL.

### Qué Explicar al Profesor (Tu Defensa):
* **Esquema de Constelación:** Explica que creaste un modelo en constelación (Galaxy Schema) porque tienes **dos cubos independientes** (`EstadisticasLaborales` y `CondicionesVivienda`).
* **Dimensiones Compartidas (Conformadas):** Muestra que `Geografia` y `Tiempo` son utilizadas por ambos cubos. Esto es lo que permite hacer análisis cruzado de tipo **Drill-Across** (ej. ver cómo se relaciona el empleo informal y la tenencia de la vivienda en una misma provincia y año).
* **Dimensiones Específicas:** Explica que separaste la demografía en `Demografia Trabajador` (para empleo) y `Demografia Jefe Hogar` (para vivienda) para evitar redundancias y errores en la granularidad.
* **Medidas Calculadas en MDX (Fórmulas):** Destaca el uso de **MDX** para calcular los promedios ponderados. Explica que como la ENEMDU usa muestreo, no puedes hacer un promedio simple (`AVG`). Tienes que dividir la métrica expandida (`ingreso_total_expandido`) para la población expandida (`Poblacion Expandida`). Muestra las fórmulas en el XML:
  ```mdx
  IIF([Measures].[Poblacion Expandida] = 0, NULL, [Measures].[Ingreso Total Expandido] / [Measures].[Poblacion Expandida])
  ```

---

## 2. Pentaho BI Server (Despliegue y Explotación)

Para explotar el cubo OLAP de manera interactiva en la web, debes desplegar el esquema Mondrian dentro del **Pentaho BI Server** (normalmente accesible en `http://localhost:8080/pentaho` o el puerto que tengas configurado).

### Paso a Paso para la Presentación:
1. **Acceder a la Consola de Pentaho (User Console):**
   * Abre tu navegador e ingresa a tu servidor de Pentaho (ej. `http://localhost:8080/pentaho`).
   * Inicia sesión con tus credenciales de administrador (ej. `admin` / `password` o `passwordAdmin`).
2. **Crear la Conexión JDBC a la Base de Datos:**
   * En la barra de herramientas superior, ve a `File -> Manage Data Sources...` (o al botón de administración de fuentes de datos).
   * Haz clic en el botón de agregar (`+` o `New Connection`).
   * Configura la base de datos:
     * **Name:** `enemdu_dw`
     * **Database Type:** `PostgreSQL`
     * **Host:** `localhost`
     * **Port:** `5432`
     * **Database Name:** `enemdu_dw`
     * **User / Password:** `postgres` / `admin`
   * Haz clic en **Test** para comprobar la conexión y guárdala.
3. **Subir el Esquema Mondrian XML:**
   * En la misma ventana de `Manage Data Sources`, haz clic en la flecha de agregar (`+`) y selecciona **Mondrian Schema** (o Analysis).
   * Importa tu archivo XML: [enemdu_mondrian_schema.xml](file:///c:/Users/xavit/Desktop/Sebas/Universidad/Octavo%20Ciclo/Data%20mining/Trabajo_Creaci%C3%B3n_de_un_DataWarehouse/arquitectura_y_codigo/enemdu_mondrian_schema.xml).
   * **Asociar la conexión:** Elige el origen de datos `enemdu_dw` que creaste en el paso anterior.
   * Haz clic en **Import** o **Save**. ¡Tu cubo ya está desplegado en el servidor!

4. **Explotar con Saiku Analytics o Pivot4J:**
   * En el menú principal de Pentaho, haz clic en **Create New** (Crear Nuevo) y selecciona **Saiku Analytics** o **Pivot4J**.
   * Selecciona el esquema `ENEMDU_OLAP` y el cubo que quieras explotar (ej. `EstadisticasLaborales` o `CondicionesVivienda`).
   * Muestra las operaciones OLAP en vivo ante el profesor:
     * **Slice & Dice:** Arrastra `Provincia` a las Filas y `Anio` a las Columnas.
     * **Medidas:** Arrastra `Ingreso Promedio Ponderado` para ver cómo calcula dinámicamente los valores en base al Factor de Expansión.
     * **Drill-down:** Haz doble clic en una provincia para expandirla en ciudades o cantones en tiempo real.
vienda[dormitorios_totales_expandidos])
     )
     ```

---

## 3. Discurso de Defensa (Alineación con Metodología Hefesto)

Para ganarte al profesor, estructura tu discurso alrededor de las fases de la metodología **Hefesto**:

*   **Fase I (Requerimientos):** *"Partimos de 12 preguntas de negocio críticas sobre estadísticas laborales y calidad de vivienda en Ecuador. De allí dedujimos los indicadores (médidas) y perspectivas (dimensiones)."*
*   **Fase II (Sistemas OLTP):** *"Analizamos los microdatos del INEC de 2024, 2025 y 2026. Identificamos que la granularidad de la encuesta requiere el uso estricto del factor de expansión ($fexp$) para ponderar los totales a nivel nacional. Además, filtramos estrictamente por Jefes de Hogar para los hechos de vivienda para evitar duplicaciones cartesianas."*
*   **Fase III (Modelo Lógico):** *"Diseñamos un Esquema de Constelación con dimensiones conformadas. Este diseño lógico es el que plasmamos en el esquema XML de Mondrian y el que ve en la vista de relaciones de Power BI."*
*   **Fase IV (Integración de Datos):** *"Implementamos una arquitectura Medallion en tres capas (Bronce, Silver, Gold). La limpieza se hizo con Pentaho Spoon (PDI) procesando formatos JSON (2024), CSV (2025) y Excel (2026) hacia la base analítica. Finalmente, explotamos esta información interactiva en dashboards para dar respuesta visual y dinámica a las 12 preguntas."*
