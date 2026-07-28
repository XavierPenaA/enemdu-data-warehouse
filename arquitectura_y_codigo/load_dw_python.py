import os
import pandas as pd
from sqlalchemy import create_engine, text
import time

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
engine = create_engine(DB_URL)

personas_cols = [
    'id_persona', 'id_hogar', 'ciudad', 'estrato', 'prov', 'rama1', 'grupo1', 'periodo', 'anio', 'area',
    'p02', 'edad', 'p06', 'p10a', 'p15', 'p24', 'p33', 'p42', 'condact', 'empleo', 'desempleo', 'secemp',
    'fexp', 'ingrl', 'dem_sexo', 'dem_estado_civil', 'dem_nivel_instruccion', 'dem_etnia', 'rango_edad',
    'geo_area', 'condact_label', 'sit_empleo', 'sit_desempleo', 'sector_empleo', 'cat_ocupacional', 'provincia'
]

consolidado_cols = [
    'id_hogar', 'id_persona', 'ciudad', 'estrato', 'prov', 'rama1', 'grupo1', 'periodo', 'anio', 'area',
    'p02', 'edad', 'p06', 'p10a', 'p15', 'p24', 'p33', 'p42', 'condact', 'empleo', 'desempleo', 'secemp',
    'fexp', 'ingrl', 'vi06', 'vi07', 'vi01', 'vi02', 'vi03a', 'vi04a', 'vi07b', 'vi08', 'vi09', 'vi10',
    'vi101', 'vi11', 'vi12', 'vi13', 'vi14', 'dem_sexo', 'dem_estado_civil', 'dem_nivel_instruccion',
    'dem_etnia', 'rango_edad', 'geo_area', 'condact_label', 'sit_empleo', 'sit_desempleo', 'sector_empleo',
    'cat_ocupacional', 'provincia', 'tipo_vivienda', 'via_acceso', 'mat_techo', 'mat_piso', 'esp_cocina',
    'mat_cocinar', 'srv_higienico', 'fuente_agua', 'medidor_agua', 'srv_ducha', 'tipo_alumbrado', 'sistema_basura',
    'tenencia_vivienda'
]

PROVINCIA_MAPPING = {
    '01': 'Azuay', '02': 'Bolivar', '03': 'Canar', '04': 'Carchi', '05': 'Cotopaxi',
    '06': 'Chimborazo', '07': 'El Oro', '08': 'Esmeraldas', '09': 'Guayas', '10': 'Imbabura',
    '11': 'Loja', '12': 'Los Rios', '13': 'Manabi', '14': 'Morona Santiago', '15': 'Napo',
    '16': 'Pastaza', '17': 'Pichincha', '18': 'Tungurahua', '19': 'Zamora Chinchipe',
    '20': 'Galapagos', '21': 'Sucumbios', '22': 'Orellana', '23': 'Santo Domingo', '24': 'Santa Elena'
}

def clean_numeric(df, col, default_val=0, is_float=False):
    if col in df.columns:
        s = df[col]
        # Check if the series is not numeric (e.g. string or object) and replace commas with dots
        if not pd.api.types.is_numeric_dtype(s):
            s_cleaned = s.astype(str).str.strip().str.replace(',', '.')
            s_cleaned = s_cleaned.replace('', str(default_val))
            s = pd.to_numeric(s_cleaned, errors='coerce').fillna(default_val)
        else:
            s = pd.to_numeric(s, errors='coerce').fillna(default_val)
        return s.astype(float) if is_float else s.astype(int)
    else:
        return pd.Series(default_val, index=df.index, dtype=float if is_float else int)

def clean_string(df, col, default_val=''):
    if col in df.columns:
        return df[col].astype(str).fillna(default_val).str.strip().apply(
            lambda x: x.split('.')[0] if '.' in x and x.split('.')[1] == '0' else x
        )
    else:
        return pd.Series(default_val, index=df.index, dtype=str)

def clean_periodo_val(s):
    if pd.isna(s) or str(s).strip() == '': return None
    try:
        val = int(float(str(s).strip()))
        s_str = str(val)
        if len(s_str) == 6 and s_str.isdigit():
            return s_str
    except Exception:
        pass
    return None

def map_dem_sexo(s):
    return s.map({1: 'Hombre', 2: 'Mujer'}).fillna('Desconocido')

def map_dem_estado_civil(s):
    return s.map({1: 'Unido', 2: 'Casado', 3: 'Divorciado', 4: 'Viudo', 5: 'Separado', 6: 'Soltero'}).fillna('Desconocido')

def map_dem_nivel(s):
    return s.map({
        1: 'Ninguno', 2: 'Alfabetizacion', 3: 'Primaria', 4: 'Secundaria', 5: 'Educacion basica',
        6: 'Bachillerato', 7: 'Postbachillerato', 8: 'Superior no universitaria',
        9: 'Superior universitaria', 10: 'Postgrado'
    }).fillna('Desconocido')

def map_dem_etnia(s):
    return s.map({
        1: 'Indigena', 2: 'Afroecuatoriano', 3: 'Negro', 4: 'Mulato', 5: 'Montubio', 6: 'Mestizo', 7: 'Blanco'
    }).fillna('Otro')

def map_rango_edad(s):
    def get_rango(x):
        if pd.isna(x) or x <= 0: return 'Desconocido'
        if x < 15: return 'Menores de 15'
        elif x < 25: return '15-24 anos'
        elif x < 40: return '25-39 anos'
        elif x < 65: return '40-64 anos'
        else: return '65 anos y mas'
    return s.apply(get_rango)

def map_geo_area(s):
    return s.map({1: 'Urbana', 2: 'Rural'}).fillna('Desconocido')

def map_condact_label(s):
    return s.map({
        1: 'Empleo Adecuado', 2: 'Subempleo por horas', 3: 'Subempleo por ingresos',
        4: 'Otro empleo inadecuado', 5: 'Empleo no remunerado', 7: 'Desempleo abierto',
        8: 'Desempleo oculto', 9: 'Inactivo'
    }).fillna('Inactivo')

def map_sit_empleo(s):
    return s.map({1: 'Empleado adecuado', 2: 'Subempleado'}).fillna('No en PEA')

def map_sit_desempleo(s):
    return s.map({1: 'Desempleo abierto', 2: 'Desempleo oculto'}).fillna('No desempleado')

def map_sector_empleo(s):
    return s.map({1: 'Formal', 2: 'Informal'}).fillna('No aplica')

def map_cat_ocupacional(s):
    return s.map({
        1: 'Empleado gobierno', 2: 'Empleado privado', 3: 'Jornalero/peon', 4: 'Patrono',
        5: 'Socio activo', 6: 'Cuenta propia', 7: 'Trabajador no remunerado', 8: 'Empleado domestico'
    }).fillna('No aplica')

def map_provincia_label(s):
    def get_prov(x):
        if pd.isna(x) or str(x).strip() == '': return 'Desconocido'
        code = str(x).split('.')[0].zfill(2)
        return PROVINCIA_MAPPING.get(code, 'Desconocido')
    return s.apply(get_prov)

def map_tipo_vivienda(s):
    return s.map({1: 'Casa', 2: 'Departamento', 3: 'Cuarto inquilinato', 4: 'Choza'}).fillna('Otro')

def map_via_acceso(s):
    return s.map({1: 'Calle', 2: 'Camino', 3: 'Camino de herradura', 4: 'Sendero', 5: 'Rio/Mar'}).fillna('Desconocido')

def map_mat_techo(s):
    return s.map({1: 'Hormigon/losa', 2: 'Asbesto', 3: 'Zinc', 4: 'Teja', 5: 'Paja/hoja palma'}).fillna('Otro')

def map_mat_piso(s):
    return s.map({
        1: 'Duela/parquet', 2: 'Tabla/tablon', 3: 'Ceramica/baldosa', 4: 'Ladrillo',
        5: 'Cemento', 6: 'Tierra', 7: 'Cana'
    }).fillna('Otro')

def map_esp_cocina(s):
    return s.map({1: 'Cuarto exclusivo', 2: 'Espacio dormitorio/comedor', 3: 'Sin cocina'}).fillna('Desconocido')

def map_mat_cocinar(s):
    return s.map({1: 'Gas', 2: 'Lena/carbon', 3: 'Electricidad', 4: 'Residuos vegetales', 5: 'No cocina'}).fillna('Desconocido')

def map_srv_higienico(s):
    return s.map({
        1: 'Inodoro y alcantarillado', 2: 'Inodoro y pozo septico', 3: 'Inodoro y pozo ciego',
        4: 'Letrina', 5: 'No tiene'
    }).fillna('Desconocido')

def map_fuente_agua(s):
    return s.map({
        1: 'Red publica', 2: 'Pila/pileta publica', 3: 'Ojo de agua/vertiente',
        4: 'Rio/quebrada', 5: 'Agua lluvia', 6: 'Carro repartidor'
    }).fillna('Desconocido')

def map_medidor_agua(s):
    return s.map({1: 'Si'}).fillna('No')

def map_srv_ducha(s):
    return s.map({1: 'Dentro de la vivienda', 2: 'Fuera de la vivienda'}).fillna('No tiene')

def map_tipo_alumbrado(s):
    return s.map({
        1: 'Red empresa electrica', 2: 'Panel solar', 3: 'Planta/generador', 4: 'No tiene alumbrado'
    }).fillna('No tiene')

def map_sistema_basura(s):
    return s.map({
        1: 'Carro recolector', 2: 'Terreno baldio', 3: 'Quema', 4: 'Entierra', 5: 'Arroja al rio'
    }).fillna('Desconocido')

def map_tenencia_vivienda(s):
    return s.map({
        1: 'Propia totalmente pagada', 2: 'Propia pagandose', 3: 'Arrendada',
        4: 'Prestada/cedida', 5: 'Por servicios'
    }).fillna('Otro')

def clean_personas_df(df):
    clean_df = pd.DataFrame(index=df.index)
    
    # Standard columns
    clean_df['id_persona'] = clean_string(df, 'id_persona')
    clean_df['id_hogar'] = clean_string(df, 'id_hogar')
    clean_df['ciudad'] = clean_string(df, 'ciudad')
    clean_df['estrato'] = clean_string(df, 'estrato')
    clean_df['prov'] = clean_string(df, 'prov')
    if 'prov' not in df.columns or clean_df['prov'].str.strip().eq('').all():
        clean_df['prov'] = clean_df['ciudad'].apply(lambda x: str(x).split('.')[0].zfill(6)[:2] if x else '')
    clean_df['rama1'] = clean_string(df, 'rama1')
    clean_df['grupo1'] = clean_string(df, 'grupo1')
    
    # Period & Year
    clean_df['periodo'] = df['periodo'].apply(clean_periodo_val)
    clean_df['anio'] = clean_df['periodo'].apply(lambda x: int(x[:4]) if x else None)
    
    # Numeric variables
    clean_df['area'] = clean_numeric(df, 'area')
    clean_df['p02'] = clean_numeric(df, 'p02')
    clean_df['edad'] = clean_numeric(df, 'p03') # p03 is age
    clean_df['p06'] = clean_numeric(df, 'p06')
    clean_df['p10a'] = clean_numeric(df, 'p10a')
    clean_df['p15'] = clean_numeric(df, 'p15')
    clean_df['p24'] = clean_numeric(df, 'p24', is_float=True)
    clean_df['p33'] = clean_numeric(df, 'p33', is_float=True)
    clean_df['p42'] = clean_numeric(df, 'p42')
    clean_df['condact'] = clean_numeric(df, 'condact')
    clean_df['empleo'] = clean_numeric(df, 'empleo')
    clean_df['desempleo'] = clean_numeric(df, 'desempleo')
    clean_df['secemp'] = clean_numeric(df, 'secemp')
    clean_df['fexp'] = clean_numeric(df, 'fexp', is_float=True)
    clean_df['ingrl'] = clean_numeric(df, 'ingrl', is_float=True)
    # Exclude non-response code (999999) and negative values
    clean_df.loc[clean_df['ingrl'] == 999999, 'ingrl'] = 0
    clean_df.loc[clean_df['ingrl'] < 0, 'ingrl'] = 0
    
    # Mapped demographic/labor labels
    clean_df['dem_sexo'] = map_dem_sexo(clean_df['p02'])
    clean_df['dem_estado_civil'] = map_dem_estado_civil(clean_df['p06'])
    clean_df['dem_nivel_instruccion'] = map_dem_nivel(clean_df['p10a'])
    clean_df['dem_etnia'] = map_dem_etnia(clean_df['p15'])
    clean_df['rango_edad'] = map_rango_edad(clean_df['edad'])
    clean_df['geo_area'] = map_geo_area(clean_df['area'])
    clean_df['condact_label'] = map_condact_label(clean_df['condact'])
    clean_df['sit_empleo'] = map_sit_empleo(clean_df['empleo'])
    clean_df['sit_desempleo'] = map_sit_desempleo(clean_df['desempleo'])
    clean_df['sector_empleo'] = map_sector_empleo(clean_df['secemp'])
    clean_df['cat_ocupacional'] = map_cat_ocupacional(clean_df['p42'])
    clean_df['provincia'] = map_provincia_label(clean_df['prov'])
    
    return clean_df

def clean_consolidado_df(merged_df):
    clean_df = clean_personas_df(merged_df)
    
    # Add housing fields
    clean_df['vi06'] = clean_numeric(merged_df, 'vi06')
    clean_df['vi07'] = clean_numeric(merged_df, 'vi07')
    clean_df['vi01'] = clean_numeric(merged_df, 'vi01')
    clean_df['vi02'] = clean_numeric(merged_df, 'vi02')
    clean_df['vi03a'] = clean_numeric(merged_df, 'vi03a')
    clean_df['vi04a'] = clean_numeric(merged_df, 'vi04a')
    clean_df['vi07b'] = clean_numeric(merged_df, 'vi07b')
    clean_df['vi08'] = clean_numeric(merged_df, 'vi08')
    clean_df['vi09'] = clean_numeric(merged_df, 'vi09')
    clean_df['vi10'] = clean_numeric(merged_df, 'vi10')
    clean_df['vi101'] = clean_numeric(merged_df, 'vi101')
    clean_df['vi11'] = clean_numeric(merged_df, 'vi11')
    clean_df['vi12'] = clean_numeric(merged_df, 'vi12')
    clean_df['vi13'] = clean_numeric(merged_df, 'vi13')
    clean_df['vi14'] = clean_numeric(merged_df, 'vi14')
    
    # Map housing labels
    clean_df['tipo_vivienda'] = map_tipo_vivienda(clean_df['vi02'])
    clean_df['via_acceso'] = map_via_acceso(clean_df['vi01'])
    clean_df['mat_techo'] = map_mat_techo(clean_df['vi03a'])
    clean_df['mat_piso'] = map_mat_piso(clean_df['vi04a'])
    clean_df['esp_cocina'] = map_esp_cocina(clean_df['vi07b'])
    clean_df['mat_cocinar'] = map_mat_cocinar(clean_df['vi08'])
    clean_df['srv_higienico'] = map_srv_higienico(clean_df['vi09'])
    clean_df['fuente_agua'] = map_fuente_agua(clean_df['vi10'])
    clean_df['medidor_agua'] = map_medidor_agua(clean_df['vi101'])
    clean_df['srv_ducha'] = map_srv_ducha(clean_df['vi11'])
    clean_df['tipo_alumbrado'] = map_tipo_alumbrado(clean_df['vi12'])
    clean_df['sistema_basura'] = map_sistema_basura(clean_df['vi13'])
    clean_df['tenencia_vivienda'] = map_tenencia_vivienda(clean_df['vi14'])
    
    return clean_df

def main():
    print("=== RECREANDO Y CARGANDO EL DW COMPLETO EN POSTGRESQL ===")
    
    # 1. Recrear Tablas de la Capa Silver
    print("\n1. Recreando tablas de la Capa Silver (enemdu_silver_personas, enemdu_silver_consolidado)...")
    with engine.connect() as conn:
        conn.execute(text("COMMIT;"))
        conn.execute(text("DROP TABLE IF EXISTS enemdu_silver_personas CASCADE;"))
        conn.execute(text("DROP TABLE IF EXISTS enemdu_silver_consolidado CASCADE;"))
        
        conn.execute(text("""
            CREATE TABLE enemdu_silver_personas (
                id_persona TEXT, id_hogar TEXT, ciudad TEXT, estrato TEXT, prov TEXT, rama1 TEXT, grupo1 TEXT,
                periodo TEXT, anio INTEGER, area INTEGER, p02 INTEGER, edad INTEGER, p06 INTEGER, p10a INTEGER, p15 INTEGER,
                p24 NUMERIC, p33 NUMERIC, p42 INTEGER, condact INTEGER, empleo INTEGER, desempleo INTEGER, secemp INTEGER,
                fexp NUMERIC, ingrl NUMERIC, dem_sexo TEXT, dem_estado_civil TEXT, dem_nivel_instruccion TEXT,
                dem_etnia TEXT, rango_edad TEXT, geo_area TEXT, condact_label TEXT, sit_empleo TEXT, sit_desempleo TEXT,
                sector_empleo TEXT, cat_ocupacional TEXT, provincia TEXT
            );
        """))
        
        conn.execute(text("""
            CREATE TABLE enemdu_silver_consolidado (
                id_hogar TEXT, id_persona TEXT, ciudad TEXT, estrato TEXT, prov TEXT, rama1 TEXT, grupo1 TEXT,
                periodo TEXT, anio INTEGER, area INTEGER, p02 INTEGER, edad INTEGER, p06 INTEGER, p10a INTEGER, p15 INTEGER,
                p24 NUMERIC, p33 NUMERIC, p42 INTEGER, condact INTEGER, empleo INTEGER, desempleo INTEGER, secemp INTEGER,
                fexp NUMERIC, ingrl NUMERIC, vi06 INTEGER, vi07 INTEGER, vi01 INTEGER, vi02 INTEGER, vi03a INTEGER, vi04a INTEGER,
                vi07b INTEGER, vi08 INTEGER, vi09 INTEGER, vi10 INTEGER, vi101 INTEGER, vi11 INTEGER, vi12 INTEGER, vi13 INTEGER, vi14 INTEGER,
                dem_sexo TEXT, dem_estado_civil TEXT, dem_nivel_instruccion TEXT, dem_etnia TEXT, rango_edad TEXT, geo_area TEXT,
                condact_label TEXT, sit_empleo TEXT, sit_desempleo TEXT, sector_empleo TEXT, cat_ocupacional TEXT, provincia TEXT,
                tipo_vivienda TEXT, via_acceso TEXT, mat_techo TEXT, mat_piso TEXT, esp_cocina TEXT, mat_cocinar TEXT,
                srv_higienico TEXT, fuente_agua TEXT, medidor_agua TEXT, srv_ducha TEXT, tipo_alumbrado TEXT, sistema_basura TEXT,
                tenencia_vivienda TEXT
            );
        """))
        conn.execute(text("COMMIT;"))
    print("Tablas Silver recreadas vacías.")

    # 2. Cargar Personas 2024 (desde JSON)
    t0 = time.time()
    print("\n2. Leyendo y procesando Personas 2024 desde JSON (~561MB)...")
    p2024_raw = pd.read_json('minio_data/bronze/2024/enemdu_personas_2024.json')
    p2024_raw.columns = [c.lower() for c in p2024_raw.columns]
    print(f"  - Leídos {len(p2024_raw)} registros de personas en {time.time()-t0:.2f}s. Limpiando...")
    p2024_clean = clean_personas_df(p2024_raw)
    p2024_clean = p2024_clean[personas_cols]
    print("  - Insertando Personas 2024 en enemdu_silver_personas...")
    p2024_clean.to_sql('enemdu_silver_personas', engine, if_exists='append', index=False, chunksize=10000)
    print("  - Personas 2024 cargadas exitosamente.")

    # 3. Cargar Personas 2026 (desde Excel)
    t0 = time.time()
    print("\n3. Leyendo y procesando Personas 2026 desde Excel (~40MB)...")
    p2026_raw = pd.read_excel('minio_data/bronze/2026/enemdu_personas_2026.xlsx')
    p2026_raw.columns = [c.lower() for c in p2026_raw.columns]
    print(f"  - Leídos {len(p2026_raw)} registros de personas en {time.time()-t0:.2f}s. Limpiando...")
    p2026_clean = clean_personas_df(p2026_raw)
    p2026_clean = p2026_clean[personas_cols]
    print("  - Insertando Personas 2026 en enemdu_silver_personas...")
    p2026_clean.to_sql('enemdu_silver_personas', engine, if_exists='append', index=False, chunksize=10000)
    print("  - Personas 2026 cargadas exitosamente.")

    # 4. Consolidar Viviendas 2024 (desde JSON)
    t0 = time.time()
    print("\n4. Leyendo y procesando Viviendas 2024 desde JSON...")
    import json
    with open('minio_data/bronze/2024/enemdu_vivienda_2024.json', 'r') as f:
        v2024_data = json.load(f)
    v2024_raw = pd.DataFrame(v2024_data)
    v2024_raw.columns = [c.lower() for c in v2024_raw.columns]
    print(f"  - Leídos {len(v2024_raw)} registros de viviendas en {time.time()-t0:.2f}s. Extrayendo jefes de hogar 2024...")
    
    # Extraer jefes de hogar 2024 desde el dataframe limpio de personas
    jefes_2024 = p2024_clean[p2024_clean['id_persona'].str.strip().str.endswith('01')].copy()
    jefes_2024['id_hogar'] = jefes_2024['id_hogar'].astype(str).str.strip()
    v2024_raw['id_hogar'] = v2024_raw['id_hogar'].astype(str).str.strip()
    
    print("  - Realizando join de viviendas y jefes 2024...")
    merged_2024 = pd.merge(v2024_raw, jefes_2024, on='id_hogar', suffixes=('_v', ''))
    c2024_clean = clean_consolidado_df(merged_2024)
    c2024_clean = c2024_clean[consolidado_cols]
    
    print("  - Insertando Consolidado 2024 en enemdu_silver_consolidado...")
    c2024_clean.to_sql('enemdu_silver_consolidado', engine, if_exists='append', index=False, chunksize=10000)
    print("  - Consolidado 2024 cargado exitosamente.")

    # 5. Consolidar Viviendas 2026 (desde Excel)
    t0 = time.time()
    print("\n5. Leyendo y procesando Viviendas 2026 desde Excel...")
    v2026_raw = pd.read_excel('minio_data/bronze/2026/enemdu_vivienda_2026.xlsx')
    v2026_raw.columns = [c.lower() for c in v2026_raw.columns]
    print(f"  - Leídos {len(v2026_raw)} registros de viviendas en {time.time()-t0:.2f}s. Extrayendo jefes de hogar 2026...")
    
    jefes_2026 = p2026_raw[p2026_raw['p04'] == 1]
    jefes_2026['id_hogar'] = jefes_2026['id_hogar'].astype(str).str.strip()
    v2026_raw['id_hogar'] = v2026_raw['id_hogar'].astype(str).str.strip()
    
    print("  - Realizando join de viviendas y jefes 2026...")
    merged_2026 = pd.merge(v2026_raw, jefes_2026, on='id_hogar', suffixes=('', '_p'))
    c2026_clean = clean_consolidado_df(merged_2026)
    c2026_clean = c2026_clean[consolidado_cols]
    
    print("  - Insertando Consolidado 2026 en enemdu_silver_consolidado...")
    c2026_clean.to_sql('enemdu_silver_consolidado', engine, if_exists='append', index=False, chunksize=10000)
    print("  - Consolidado 2026 cargado exitosamente.")

    # 6. Ejecutar Capa Gold (Construcción del Data Warehouse)
    print("\n6. Ejecutando Capa Gold (Creación de dimensiones, hechos y carga de datos)...")
    from update_gold_final import gold_sql
    
    with engine.connect() as conn:
        conn.execute(text("COMMIT;"))
        statements = gold_sql.split(';')
        for stmt in statements:
            lines = [line for line in stmt.split('\n') if not line.strip().startswith('--')]
            stmt_clean = '\n'.join(lines).strip()
            if stmt_clean:
                conn.execute(text(stmt_clean))
        conn.execute(text("COMMIT;"))
    print("[OK] Capa Gold generada y cargada con éxito!")

    # 7. Auditoría
    print("\n=== AUDITORÍA CAPA GOLD ===")
    with engine.connect() as conn:
        tablas = [
            'dim_geografia', 'dim_tiempo', 
            'dim_demografia_trabajador', 'dim_laboral',
            'dim_demografia_jefe', 'dim_infraestructura',
            'fact_estadisticas_laborales', 'fact_condiciones_vivienda'
        ]
        for t in tablas:
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
            print(f"  {t}: {cnt:,} registros")

if __name__ == "__main__":
    main()
