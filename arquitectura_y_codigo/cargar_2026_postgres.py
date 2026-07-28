import pandas as pd
from sqlalchemy import create_engine, text
import os

DB_USER = "postgres"
DB_PASS = "admin"
DB_HOST = "localhost"
DB_PORT = "5432"
DEFAULT_DB = "postgres"
NEW_DB_NAME = "enemdu_raw"

base_dir = r"c:\Users\xavit\Desktop\Sebas\Universidad\Octavo Ciclo\Data mining\Trabajo_Creación_de_un_DataWarehouse\fuentes"
personas_2026_csv = os.path.join(base_dir, "enemdu_persona_2026_I_trimestre.csv")
vivienda_2026_csv = os.path.join(base_dir, "enemdu_vivienda_hogar_2026_I_trimestre.csv")

def create_database():
    print(f"Conectando a {DEFAULT_DB} para crear la base de datos {NEW_DB_NAME}...")
    default_uri = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DEFAULT_DB}"
    engine = create_engine(default_uri, isolation_level='AUTOCOMMIT')
    
    with engine.connect() as conn:
        # Check if exists
        result = conn.execute(text(f"SELECT 1 FROM pg_database WHERE datname = '{NEW_DB_NAME}'"))
        if not result.fetchone():
            conn.execute(text(f"CREATE DATABASE {NEW_DB_NAME}"))
            print(f"Base de datos {NEW_DB_NAME} creada exitosamente.")
        else:
            print(f"La base de datos {NEW_DB_NAME} ya existe.")

def upload_to_postgres(csv_path, table_name, engine):
    print(f"Leyendo {csv_path}...")
    try:
        df = pd.read_csv(csv_path, sep=';', encoding='latin1', low_memory=False)
        
        # Las IDs de la ENEMDU (como id_persona) pueden tener 21 digitos, 
        # lo que supera el limite de BIGINT de PostgreSQL (19 digitos).
        # Forzamos su tipo a string (texto)
        for col in ['id_persona', 'id_vivienda', 'id_hogar', 'upm']:
            if col in df.columns:
                df[col] = df[col].astype(str)
                
        print(f"Archivo cargado. Dimensiones: {df.shape}. Subiendo a tabla: {table_name}...")
        df.to_sql(table_name, engine, if_exists='replace', index=False)
        print(f"Tabla '{table_name}' cargada exitosamente.")
    except Exception as e:
        print(f"Error procesando {csv_path}: {e}")

if __name__ == "__main__":
    try:
        create_database()
        
        target_uri = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{NEW_DB_NAME}"
        target_engine = create_engine(target_uri)
        
        if os.path.exists(vivienda_2026_csv):
            upload_to_postgres(vivienda_2026_csv, 'raw_vivienda_hogar_2026', target_engine)
        else:
            print(f"No se encontro {vivienda_2026_csv}")
            
        if os.path.exists(personas_2026_csv):
            upload_to_postgres(personas_2026_csv, 'raw_persona_2026', target_engine)
        else:
            print(f"No se encontro {personas_2026_csv}")
            
        print("Proceso de carga a PostgreSQL completado.")
    except Exception as e:
        print(f"Error general: {e}")
