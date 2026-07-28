import os
import pandas as pd
from sqlalchemy import create_engine, text

# Database configuration
DB_URL_POSTGRES = "postgresql://postgres:admin@localhost:5432/postgres"
DB_URL_ENEMDU = "postgresql://postgres:admin@localhost:5432/enemdu_dw"

# Source file paths
PERSONA_PATH = "../1_BDD_ENEMDU_2026_04_SPSS/enemdu_persona_2026_04.csv"
VIVIENDA_PATH = "../1_BDD_ENEMDU_2026_04_SPSS/enemdu_vivienda_hogar_2026_04.csv"

# Ecuador Province Codes Mapping
PROVINCIA_MAPPING = {
    "01": "Azuay", "02": "Bolivar", "03": "Canar", "04": "Carchi", "05": "Cotopaxi",
    "06": "Chimborazo", "07": "El Oro", "08": "Esmeraldas", "09": "Guayas", "10": "Imbabura",
    "11": "Loja", "12": "Los Rios", "13": "Manabi", "14": "Morona Santiago", "15": "Napo",
    "16": "Pastaza", "17": "Pichincha", "18": "Tungurahua", "19": "Zamora Chinchipe",
    "20": "Galapagos", "21": "Sucumbios", "22": "Orellana", "23": "Santo Domingo de los Tsachilas",
    "24": "Santa Elena", "90": "Zonas no Delimitadas"
}

def get_provincia(ciudad_code):
    code_str = str(ciudad_code).zfill(6)
    prov_code = code_str[:2]
    return PROVINCIA_MAPPING.get(prov_code, f"Provincia {prov_code}")

def map_area(code):
    return "Urbana" if code == 1 else "Rural" if code == 2 else "Desconocido"

def map_sexo(code):
    return "Hombre" if code == 1 else "Mujer" if code == 2 else "Desconocido"

def map_estado_civil(code):
    mapping = {
        1: "Unido", 2: "Casado", 3: "Divorciado", 4: "Viudo", 5: "Separado", 6: "Soltero"
    }
    return mapping.get(code, "Desconocido")

def map_etnia(code):
    mapping = {
        1: "Indígena", 2: "Afroecuatoriano", 3: "Negro", 4: "Mulato", 
        5: "Montubio", 6: "Mestizo", 7: "Blanco", 8: "Otro"
    }
    return mapping.get(code, "Desconocido")

def map_nivel_instruccion(code):
    mapping = {
        1: "Ninguno", 2: "Centro de alfabetización", 3: "Primaria", 4: "Secundaria", 
        5: "Educación básica", 6: "Bachillerato", 7: "Postbachillerato", 
        8: "Superior no universitaria", 9: "Superior universitaria", 10: "Postgrado"
    }
    return mapping.get(code, "Desconocido")

def get_rango_edad(edad):
    if pd.isna(edad):
        return "Desconocido"
    edad = int(edad)
    if edad < 15:
        return "Menores de 15"
    elif edad < 25:
        return "15-24 años"
    elif edad < 40:
        return "25-39 años"
    elif edad < 65:
        return "40-64 años"
    else:
        return "65 años y más"

def map_condicion_actividad(code):
    mapping = {
        1: "PEA - Empleo Adecuado", 
        2: "PEA - Subempleo por horas", 
        3: "PEA - Subempleo por ingresos", 
        4: "PEA - Otro empleo inadecuado", 
        5: "PEA - Empleo no remunerado", 
        6: "PEA - Empleo no clasificado", 
        7: "PEA - Desempleo abierto", 
        8: "PEA - Desempleo oculto", 
        9: "PEI - Inactivo"
    }
    return mapping.get(code, "Inactivo / Otro")

def map_tipo_vivienda(code):
    mapping = {
        1: "Casa", 2: "Departamento", 3: "Cuarto inquilinato", 4: "Choza", 5: "Otro"
    }
    return mapping.get(code, "Otro")

def map_tenencia(code):
    mapping = {
        1: "Propia totalmente pagada", 2: "Propia pagándose", 3: "Arrendada", 
        4: "Prestada o por servicios", 5: "Herencia o donación", 6: "Otro"
    }
    return mapping.get(code, "Otro")

def main():
    print("Iniciando creación de la base de datos...")
    
    # 1. Crear Base de Datos
    pg_engine = create_engine(DB_URL_POSTGRES)
    with pg_engine.connect() as conn:
        conn.execute(text("COMMIT;"))
        # Check if DB exists
        res = conn.execute(text("SELECT 1 FROM pg_database WHERE datname='enemdu_dw'"))
        if not res.scalar():
            conn.execute(text("CREATE DATABASE enemdu_dw;"))
            print("Base de datos 'enemdu_dw' creada.")
        else:
            print("Base de datos 'enemdu_dw' ya existe.")
            
    # 2. Conectar a enemdu_dw y crear tablas
    engine = create_engine(DB_URL_ENEMDU)
    with engine.connect() as conn:
        conn.execute(text("COMMIT;"))
        
        # Eliminar tablas en orden para recrear
        print("Recreando esquema de tablas...")
        conn.execute(text("DROP TABLE IF EXISTS fact_estadisticas_laborales CASCADE;"))
        conn.execute(text("DROP TABLE IF EXISTS fact_condiciones_vivienda CASCADE;"))
        conn.execute(text("DROP TABLE IF EXISTS dim_geografia CASCADE;"))
        conn.execute(text("DROP TABLE IF EXISTS dim_tiempo CASCADE;"))
        conn.execute(text("DROP TABLE IF EXISTS dim_demografia CASCADE;"))
        conn.execute(text("DROP TABLE IF EXISTS dim_laboral CASCADE;"))
        conn.execute(text("DROP TABLE IF EXISTS dim_infraestructura CASCADE;"))
        
        # Crear Dimensiones
        conn.execute(text("""
            CREATE TABLE dim_geografia (
                id_geografia SERIAL PRIMARY KEY,
                area VARCHAR(20),
                ciudad VARCHAR(50),
                estrato VARCHAR(50),
                provincia VARCHAR(50)
            );
        """))
        conn.execute(text("""
            CREATE TABLE dim_tiempo (
                id_tiempo SERIAL PRIMARY KEY,
                periodo VARCHAR(10),
                anio INT,
                semestre VARCHAR(20),
                trimestre VARCHAR(20),
                mes VARCHAR(20)
            );
        """))
        conn.execute(text("""
            CREATE TABLE dim_demografia (
                id_demografia SERIAL PRIMARY KEY,
                sexo VARCHAR(15),
                edad INT,
                rango_edad VARCHAR(25),
                nivel_instruccion VARCHAR(50),
                estado_civil VARCHAR(30),
                autoidentificacion_etnica VARCHAR(50)
            );
        """))
        conn.execute(text("""
            CREATE TABLE dim_laboral (
                id_laboral SERIAL PRIMARY KEY,
                condicion_actividad VARCHAR(100),
                situacion_empleo VARCHAR(50),
                situacion_desempleo VARCHAR(50),
                rama_actividad VARCHAR(150),
                grupo_ocupacional VARCHAR(150),
                sector_empleo VARCHAR(50),
                categoria_ocupacional VARCHAR(50)
            );
        """))
        conn.execute(text("""
            CREATE TABLE dim_infraestructura (
                id_infraestructura SERIAL PRIMARY KEY,
                tipo_vivienda VARCHAR(50),
                via_acceso VARCHAR(50),
                material_techo VARCHAR(50),
                estado_techo VARCHAR(50),
                material_piso VARCHAR(50),
                estado_piso VARCHAR(50),
                material_paredes VARCHAR(50),
                estado_paredes VARCHAR(50),
                num_cuartos INT,
                num_dormitorios INT,
                espacio_cocina VARCHAR(50),
                material_cocinar VARCHAR(50),
                servicio_higienico VARCHAR(50),
                instalaciones_sanitarias VARCHAR(50),
                fuente_agua VARCHAR(50),
                medidor_agua VARCHAR(10),
                junta_agua VARCHAR(10),
                tipo_recepcion_agua VARCHAR(50),
                servicio_ducha VARCHAR(10),
                sistema_basura VARCHAR(50),
                tenencia_vivienda VARCHAR(50),
                tipo_alumbrado VARCHAR(50)
            );
        """))
        
        # Crear Tablas de Hechos
        conn.execute(text("""
            CREATE TABLE fact_estadisticas_laborales (
                id_geografia INT REFERENCES dim_geografia(id_geografia),
                id_tiempo INT REFERENCES dim_tiempo(id_tiempo),
                id_demografia INT REFERENCES dim_demografia(id_demografia),
                id_laboral INT REFERENCES dim_laboral(id_laboral),
                id_persona_encuesta VARCHAR(50),
                cantidad_poblacion NUMERIC,
                ingreso_total_expandido NUMERIC,
                horas_totales_expandidas NUMERIC,
                tiempo_busqueda_total_expandido NUMERIC,
                PRIMARY KEY (id_geografia, id_tiempo, id_demografia, id_laboral, id_persona_encuesta)
            );
        """))
        conn.execute(text("""
            CREATE TABLE fact_condiciones_vivienda (
                id_geografia INT REFERENCES dim_geografia(id_geografia),
                id_tiempo INT REFERENCES dim_tiempo(id_tiempo),
                id_demografia_jefe INT REFERENCES dim_demografia(id_demografia),
                id_infraestructura INT REFERENCES dim_infraestructura(id_infraestructura),
                id_vivienda_encuesta VARCHAR(50),
                cantidad_hogares NUMERIC,
                habitantes_totales_expandidos NUMERIC,
                cuartos_totales_expandidos NUMERIC,
                dormitorios_totales_expandidos NUMERIC,
                PRIMARY KEY (id_geografia, id_tiempo, id_demografia_jefe, id_infraestructura, id_vivienda_encuesta)
            );
        """))
        print("Tablas creadas con éxito.")

    # 3. Cargar Datos y Procesar ETL
    print("Cargando microdatos desde los archivos CSV...")
    p_df = pd.read_csv(PERSONA_PATH, sep=";", low_memory=False)
    v_df = pd.read_csv(VIVIENDA_PATH, sep=";", low_memory=False)
    
    print(f"Cargados {len(p_df)} registros de personas y {len(v_df)} de viviendas.")
    
    # Limpiar columnas numéricas (convertir decimales con coma a punto)
    def clean_numeric(series):
        return pd.to_numeric(series.astype(str).str.replace(',', '.'), errors='coerce')
        
    p_df['fexp'] = clean_numeric(p_df['fexp']).fillna(0)
    p_df['ingrl'] = clean_numeric(p_df['ingrl']).fillna(0)
    p_df['p24'] = clean_numeric(p_df['p24']).fillna(0)
    p_df['p33'] = clean_numeric(p_df['p33']).fillna(0)
    
    v_df['fexp'] = clean_numeric(v_df['fexp']).fillna(0)
    v_df['vi06'] = clean_numeric(v_df['vi06']).fillna(1).astype(int)
    v_df['vi07'] = clean_numeric(v_df['vi07']).fillna(1).astype(int)
    
    # 4. Verificar Llaves Relacionales de Hogar
    # Se utiliza la columna 'id_hogar' provista en la encuesta, la cual es única a nivel nacional.
        
    # 5. Obtener Demografía de Jefes de Hogar
    print("Consolidando demografía de jefes de hogar para viviendas...")
    jefes_df = p_df[p_df['p04'] == 1][['id_hogar', 'p02', 'p03', 'p06', 'p10a', 'p15']].copy()
    jefes_df.rename(columns={
        'p02': 'jefe_sexo',
        'p03': 'jefe_edad',
        'p06': 'jefe_estado_civil',
        'p10a': 'jefe_nivel_instruccion',
        'p15': 'jefe_etnia'
    }, inplace=True)
    
    v_df = v_df.merge(jefes_df, on='id_hogar', how='left')
    
    # 6. Mapear Variables a Etiquetas Limpias
    print("Mapeando variables transaccionales...")
    
    # Geografía Común
    for df in [p_df, v_df]:
        df['geo_area'] = df['area'].apply(map_area)
        df['geo_ciudad'] = df['ciudad'].astype(str)
        df['geo_estrato'] = df['estrato'].astype(str)
        df['geo_provincia'] = df['ciudad'].apply(get_provincia)
        
    # Tiempo Común
    p_df['periodo_str'] = p_df['periodo'].astype(str)
    v_df['periodo_str'] = v_df['periodo'].astype(str)
    
    # Demografía Persona
    p_df['dem_sexo'] = p_df['p02'].apply(map_sexo)
    p_df['dem_edad'] = p_df['p03'].fillna(0).astype(int)
    p_df['dem_rango_edad'] = p_df['p03'].apply(get_rango_edad)
    p_df['dem_nivel_instruccion'] = p_df['p10a'].apply(map_nivel_instruccion)
    p_df['dem_estado_civil'] = p_df['p06'].apply(map_estado_civil)
    p_df['dem_etnia'] = p_df['p15'].apply(map_etnia)
    
    # Demografía Jefe Hogar (para vivienda)
    v_df['dem_sexo'] = v_df['jefe_sexo'].apply(map_sexo)
    v_df['dem_edad'] = v_df['jefe_edad'].fillna(0).astype(int)
    v_df['dem_rango_edad'] = v_df['jefe_edad'].apply(get_rango_edad)
    v_df['dem_nivel_instruccion'] = v_df['jefe_nivel_instruccion'].apply(map_nivel_instruccion)
    v_df['dem_estado_civil'] = v_df['jefe_estado_civil'].apply(map_estado_civil)
    v_df['dem_etnia'] = v_df['jefe_etnia'].apply(map_etnia)
    
    # Laboral
    p_df['lab_condact'] = p_df['condact'].apply(map_condicion_actividad)
    p_df['lab_sit_empleo'] = p_df['condact'].apply(lambda x: "Empleado" if x in [1,2,3,4,5,6] else "No Empleado")
    p_df['lab_sit_desempleo'] = p_df['condact'].apply(lambda x: "Desempleado" if x in [7,8] else "No Desempleado")
    p_df['lab_rama'] = p_df['rama1'].fillna("N/A").astype(str)
    p_df['lab_grupo'] = p_df['grupo1'].fillna("N/A").astype(str)
    p_df['lab_sector'] = p_df['secemp'].fillna("N/A").astype(str)
    p_df['lab_categoria'] = p_df['p42'].fillna("N/A").astype(str)
    
    # Infraestructura
    v_df['inf_tipo'] = v_df['vi02'].apply(map_tipo_vivienda)
    v_df['inf_acceso'] = v_df['vi01'].fillna("N/A").astype(str)
    v_df['inf_techo_mat'] = v_df['vi03a'].fillna("N/A").astype(str)
    v_df['inf_techo_est'] = v_df['vi03b'].fillna("N/A").astype(str)
    v_df['inf_piso_mat'] = v_df['vi04a'].fillna("N/A").astype(str)
    v_df['inf_piso_est'] = v_df['vi04b'].fillna("N/A").astype(str)
    v_df['inf_pared_mat'] = v_df['vi05a'].fillna("N/A").astype(str)
    v_df['inf_pared_est'] = v_df['vi05b'].fillna("N/A").astype(str)
    v_df['inf_cuartos'] = v_df['vi06'].fillna(1).astype(int)
    v_df['inf_dormitorios'] = v_df['vi07'].fillna(1).astype(int)
    v_df['inf_cocina_esp'] = v_df['vi07b'].fillna("N/A").astype(str)
    v_df['inf_cocina_mat'] = v_df['vi08'].fillna("N/A").astype(str)
    v_df['inf_shigienico'] = v_df['vi09'].fillna("N/A").astype(str)
    v_df['inf_isanitarias'] = v_df['vi09a'].fillna("N/A").astype(str)
    v_df['inf_fagua'] = v_df['vi10'].fillna("N/A").astype(str)
    v_df['inf_medidor'] = v_df['vi101'].fillna("N/A").astype(str)
    v_df['inf_jagua'] = v_df['vi102'].fillna("N/A").astype(str)
    v_df['inf_recep_agua'] = v_df['vi10a'].fillna("N/A").astype(str)
    v_df['inf_ducha'] = v_df['vi11'].fillna("N/A").astype(str)
    v_df['inf_basura'] = v_df['vi13'].fillna("N/A").astype(str)
    v_df['inf_tenencia'] = v_df['vi14'].apply(map_tenencia)
    v_df['inf_alumbrado'] = v_df['vi12'].fillna("N/A").astype(str)

    # 7. Poblar Dimensiones en la BD
    print("Insertando registros en las tablas de dimensiones...")
    
    # 7.1 DIM_GEOGRAFIA
    geo_p = p_df[['geo_area', 'geo_ciudad', 'geo_estrato', 'geo_provincia']].copy()
    geo_v = v_df[['geo_area', 'geo_ciudad', 'geo_estrato', 'geo_provincia']].copy()
    dim_geo = pd.concat([geo_p, geo_v]).drop_duplicates().reset_index(drop=True)
    dim_geo.columns = ['area', 'ciudad', 'estrato', 'provincia']
    dim_geo.to_sql('dim_geografia', engine, if_exists='append', index=False)
    
    # 7.2 DIM_TIEMPO
    time_p = p_df[['periodo_str']].copy()
    time_v = v_df[['periodo_str']].copy()
    dim_time = pd.concat([time_p, time_v]).drop_duplicates().reset_index(drop=True)
    dim_time.columns = ['periodo']
    dim_time['anio'] = dim_time['periodo'].apply(lambda x: int(x[:4]))
    dim_time['mes'] = dim_time['periodo'].apply(lambda x: "Abril" if x[4:6] == "04" else "Mes " + x[4:6])
    dim_time['semestre'] = "Semestre 1"
    dim_time['trimestre'] = "Trimestre 2"
    dim_time.to_sql('dim_tiempo', engine, if_exists='append', index=False)
    
    # 7.3 DIM_DEMOGRAFIA
    dem_p = p_df[['dem_sexo', 'dem_edad', 'dem_rango_edad', 'dem_nivel_instruccion', 'dem_estado_civil', 'dem_etnia']].copy()
    dem_v = v_df[['dem_sexo', 'dem_edad', 'dem_rango_edad', 'dem_nivel_instruccion', 'dem_estado_civil', 'dem_etnia']].copy()
    dim_dem = pd.concat([dem_p, dem_v]).drop_duplicates().reset_index(drop=True)
    dim_dem.columns = ['sexo', 'edad', 'rango_edad', 'nivel_instruccion', 'estado_civil', 'autoidentificacion_etnica']
    dim_dem.to_sql('dim_demografia', engine, if_exists='append', index=False)
    
    # 7.4 DIM_LABORAL
    dim_lab = p_df[['lab_condact', 'lab_sit_empleo', 'lab_sit_desempleo', 'lab_rama', 'lab_grupo', 'lab_sector', 'lab_categoria']].drop_duplicates().reset_index(drop=True)
    dim_lab.columns = ['condicion_actividad', 'situacion_empleo', 'situacion_desempleo', 'rama_actividad', 'grupo_ocupacional', 'sector_empleo', 'categoria_ocupacional']
    dim_lab.to_sql('dim_laboral', engine, if_exists='append', index=False)
    
    # 7.5 DIM_INFRAESTRUCTURA
    dim_inf = v_df[[
        'inf_tipo', 'inf_acceso', 'inf_techo_mat', 'inf_techo_est', 'inf_piso_mat', 'inf_piso_est', 
        'inf_pared_mat', 'inf_pared_est', 'inf_cuartos', 'inf_dormitorios', 'inf_cocina_esp', 
        'inf_cocina_mat', 'inf_shigienico', 'inf_isanitarias', 'inf_fagua', 'inf_medidor', 
        'inf_jagua', 'inf_recep_agua', 'inf_ducha', 'inf_basura', 'inf_tenencia', 'inf_alumbrado'
    ]].drop_duplicates().reset_index(drop=True)
    dim_inf.columns = [
        'tipo_vivienda', 'via_acceso', 'material_techo', 'estado_techo', 'material_piso', 'estado_piso', 
        'material_paredes', 'estado_paredes', 'num_cuartos', 'num_dormitorios', 'espacio_cocina', 
        'material_cocinar', 'servicio_higienico', 'instalaciones_sanitarias', 'fuente_agua', 'medidor_agua', 
        'junta_agua', 'tipo_recepcion_agua', 'servicio_ducha', 'sistema_basura', 'tenencia_vivienda', 'tipo_alumbrado'
    ]
    dim_inf.to_sql('dim_infraestructura', engine, if_exists='append', index=False)
    
    print("Tablas de dimensiones pobladas en base de datos.")

    # 8. Recuperar Llaves Subrogadas de la BD
    print("Recuperando llaves primarias desde la base de datos para mapear hechos...")
    db_geo = pd.read_sql("SELECT id_geografia, area, ciudad, estrato, provincia FROM dim_geografia", engine)
    db_time = pd.read_sql("SELECT id_tiempo, periodo FROM dim_tiempo", engine)
    db_dem = pd.read_sql("SELECT id_demografia, sexo, edad, rango_edad, nivel_instruccion, estado_civil, autoidentificacion_etnica FROM dim_demografia", engine)
    db_lab = pd.read_sql("SELECT id_laboral, condicion_actividad, situacion_empleo, situacion_desempleo, rama_actividad, grupo_ocupacional, sector_empleo, categoria_ocupacional FROM dim_laboral", engine)
    db_inf = pd.read_sql("SELECT id_infraestructura, tipo_vivienda, via_acceso, material_techo, estado_techo, material_piso, estado_piso, material_paredes, estado_paredes, num_cuartos, num_dormitorios, espacio_cocina, material_cocinar, servicio_higienico, instalaciones_sanitarias, fuente_agua, medidor_agua, junta_agua, tipo_recepcion_agua, servicio_ducha, sistema_basura, tenencia_vivienda, tipo_alumbrado FROM dim_infraestructura", engine)

    # 9. Preparar y cargar hechos laborales
    print("Procesando y cargando Hechos Laborales...")
    facts_lab = p_df.merge(
        db_geo, left_on=['geo_area', 'geo_ciudad', 'geo_estrato', 'geo_provincia'], right_on=['area', 'ciudad', 'estrato', 'provincia'], how='inner'
    ).merge(
        db_time, left_on='periodo_str', right_on='periodo', how='inner'
    ).merge(
        db_dem, left_on=['dem_sexo', 'dem_edad', 'dem_rango_edad', 'dem_nivel_instruccion', 'dem_estado_civil', 'dem_etnia'], right_on=['sexo', 'edad', 'rango_edad', 'nivel_instruccion', 'estado_civil', 'autoidentificacion_etnica'], how='inner'
    ).merge(
        db_lab, left_on=['lab_condact', 'lab_sit_empleo', 'lab_sit_desempleo', 'lab_rama', 'lab_grupo', 'lab_sector', 'lab_categoria'], right_on=['condicion_actividad', 'situacion_empleo', 'situacion_desempleo', 'rama_actividad', 'grupo_ocupacional', 'sector_empleo', 'categoria_ocupacional'], how='inner'
    )
    
    # Operar a nivel de fila individual para mantener la granularidad
    facts_lab['id_persona_encuesta'] = facts_lab.index.astype(str)
    facts_lab['cantidad_poblacion'] = facts_lab['fexp']
    facts_lab['ingreso_total_expandido'] = facts_lab['ingrl'] * facts_lab['fexp']
    facts_lab['horas_totales_expandidas'] = facts_lab['p24'] * facts_lab['fexp']
    facts_lab['tiempo_busqueda_total_expandido'] = facts_lab['p33'] * facts_lab['fexp']
    
    f_lab_final = facts_lab[['id_geografia', 'id_tiempo', 'id_demografia', 'id_laboral', 'id_persona_encuesta', 
                             'cantidad_poblacion', 'ingreso_total_expandido', 'horas_totales_expandidas', 'tiempo_busqueda_total_expandido']]
    
    f_lab_final.to_sql('fact_estadisticas_laborales', engine, if_exists='append', index=False)
    print(f"Cargados {len(f_lab_final)} registros de hechos laborales.")

    # 10. Preparar y cargar hechos de vivienda
    print("Procesando y cargando Hechos de Vivienda...")
    
    # Calculate household sizes for crowding index
    hh_sizes = p_df.groupby('id_hogar').size().reset_index(name='num_personas_hogar')
    v_df = v_df.merge(hh_sizes, on='id_hogar', how='left')
    v_df['num_personas_hogar'] = v_df['num_personas_hogar'].fillna(1)
    
    facts_viv = v_df.merge(
        db_geo, left_on=['geo_area', 'geo_ciudad', 'geo_estrato', 'geo_provincia'], right_on=['area', 'ciudad', 'estrato', 'provincia'], how='inner'
    ).merge(
        db_time, left_on='periodo_str', right_on='periodo', how='inner'
    ).merge(
        db_dem, left_on=['dem_sexo', 'dem_edad', 'dem_rango_edad', 'dem_nivel_instruccion', 'dem_estado_civil', 'dem_etnia'], right_on=['sexo', 'edad', 'rango_edad', 'nivel_instruccion', 'estado_civil', 'autoidentificacion_etnica'], how='inner'
    ).merge(
        db_inf, left_on=[
            'inf_tipo', 'inf_acceso', 'inf_techo_mat', 'inf_techo_est', 'inf_piso_mat', 'inf_piso_est', 
            'inf_pared_mat', 'inf_pared_est', 'inf_cuartos', 'inf_dormitorios', 'inf_cocina_esp', 
            'inf_cocina_mat', 'inf_shigienico', 'inf_isanitarias', 'inf_fagua', 'inf_medidor', 
            'inf_jagua', 'inf_recep_agua', 'inf_ducha', 'inf_basura', 'inf_tenencia', 'inf_alumbrado'
        ], right_on=[
            'tipo_vivienda', 'via_acceso', 'material_techo', 'estado_techo', 'material_piso', 'estado_piso', 
            'material_paredes', 'estado_paredes', 'num_cuartos', 'num_dormitorios', 'espacio_cocina', 
            'material_cocinar', 'servicio_higienico', 'instalaciones_sanitarias', 'fuente_agua', 'medidor_agua', 
            'junta_agua', 'tipo_recepcion_agua', 'servicio_ducha', 'sistema_basura', 'tenencia_vivienda', 'tipo_alumbrado'
        ], how='inner'
    )
    
    # Operar a nivel de fila individual
    facts_viv['id_vivienda_encuesta'] = facts_viv['id_hogar'].astype(str)
    facts_viv['cantidad_hogares'] = facts_viv['fexp']
    facts_viv['habitantes_totales_expandidos'] = facts_viv['num_personas_hogar'] * facts_viv['fexp']
    facts_viv['cuartos_totales_expandidos'] = facts_viv['num_cuartos'] * facts_viv['fexp']
    facts_viv['dormitorios_totales_expandidos'] = facts_viv['num_dormitorios'] * facts_viv['fexp']
    
    f_viv_final = facts_viv[['id_geografia', 'id_tiempo', 'id_demografia', 'id_infraestructura', 'id_vivienda_encuesta', 
                             'cantidad_hogares', 'habitantes_totales_expandidos', 'cuartos_totales_expandidos', 'dormitorios_totales_expandidos']].copy()
    
    f_viv_final.rename(columns={'id_demografia': 'id_demografia_jefe'}, inplace=True)
    f_viv_final.to_sql('fact_condiciones_vivienda', engine, if_exists='append', index=False)
    print(f"Cargados {len(f_viv_final)} registros de hechos de vivienda.")

    print("\n¡ETL Completado Exitosamente!")
    print("La base de datos 'enemdu_dw' se encuentra completamente poblada con datos analíticos.")

if __name__ == "__main__":
    main()
