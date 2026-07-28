import pandas as pd
from sqlalchemy import create_engine
import os
from minio import Minio

engine = create_engine('postgresql://postgres:admin@localhost:5432/enemdu_raw')

client = Minio(
    "localhost:9000",
    access_key="minioadmin",
    secret_key="minioadmin",
    secure=False
)
bucket_name = "lake-bronze"

os.makedirs('minio_data/bronze/2024', exist_ok=True)

def process_pipeline(csv_path, table_name, json_name, obj_name):
    print(f"--- INICIANDO PIPELINE PARA {table_name} ---")
    
    print(f"1. Leyendo {csv_path}...")
    df = pd.read_csv(csv_path, sep=';', encoding='utf-8', low_memory=False)
    
    valid_cols = []
    for c in df.columns:
        c = str(c).replace('ï»¿', '').replace('\ufeff', '')
        valid_cols.append(c)
    df.columns = valid_cols
    
    for col in df.columns:
        if col.startswith('id_'):
            df[col] = df[col].astype(str)
    
    print(f"2. Cargando a PostgreSQL en la tabla {table_name}...")
    df.to_sql(table_name, engine, if_exists='replace', index=False, chunksize=10000)
    
    print("3. Extrayendo datos insertados desde PostgreSQL...")
    df_db = pd.read_sql_table(table_name, engine)
    
    print(f"4. Convirtiendo a JSON ({json_name})...")
    local_path = os.path.join('minio_data/bronze/2024', json_name)
    df_db.to_json(local_path, orient='records')
    
    print("5. Subiendo JSON a MinIO via S3 API...")
    client.fput_object(bucket_name, obj_name, local_path)
    
    print(f"--- PIPELINE COMPLETADO PARA {table_name} ---\n")

process_pipeline('fuentes/BDDenemdu_vivienda_2024_anual.csv', 'raw_vivienda_2024', 'enemdu_vivienda_2024.json', '2024/enemdu_vivienda_2024.json')
process_pipeline('fuentes/BDDenemdu_personas_2024_anual.csv', 'raw_persona_2024', 'enemdu_personas_2024.json', '2024/enemdu_personas_2024.json')

print("¡Demostracion Completa: CSV -> BD -> JSON (MinIO) finalizada con exito!")
