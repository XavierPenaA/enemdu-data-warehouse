import os
import shutil
import pandas as pd
from sqlalchemy import create_engine
from minio import Minio

# Configuración de rutas
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATALAKE_SILVER_DIR = os.path.join(BASE_DIR, "datalake", "silver")
MINIO_SILVER_DIR = os.path.join(BASE_DIR, "minio_data", "enemdu-silver")

os.makedirs(DATALAKE_SILVER_DIR, exist_ok=True)
os.makedirs(MINIO_SILVER_DIR, exist_ok=True)

# Conexión a la base de datos en el puerto 5432
DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
engine = create_engine(DB_URL)

tablas = ['enemdu_silver_personas', 'enemdu_silver_consolidado']

print("=== INICIANDO EXTRACCIÓN DE LA CAPA SILVER DESDE EL PUERTO 5432 ===")

for tabla in tablas:
    csv_filename = f"{tabla}.csv"
    local_path = os.path.join(DATALAKE_SILVER_DIR, csv_filename)
    
    print(f"\nLeyendo tabla {tabla} desde PostgreSQL (puerto 5432)...")
    try:
        # Usamos chunking para evitar desbordamiento de memoria
        chunks = []
        chunk_size = 100000
        for chunk in pd.read_sql(f"SELECT * FROM {tabla}", engine, chunksize=chunk_size):
            chunks.append(chunk)
            print(f"  [Procesando] Cargando chunk... ({len(chunks) * chunk_size:,} filas aprox)")
            
        df = pd.concat(chunks, ignore_index=True)
        print(f"  [OK] Tabla leída exitosamente. Total de filas: {len(df):,}")
        
        # Guardar localmente en datalake/silver
        print(f"  [Guardando] Escribiendo CSV en datalake/silver/{csv_filename}...")
        df.to_csv(local_path, index=False, encoding='utf-8')
        print(f"  [OK] CSV guardado en: {local_path}")
        
    except Exception as e:
        print(f"  [ERROR] Ocurrió un error al procesar {tabla}: {e}")

# Eliminar archivos existentes en minio_data/enemdu-silver para evitar conflictos de permisos de sobreescritura
print("\n=== LIMPIANDO CONFLICTOS DE PERMISOS EN STORAGE LOCAL DE MINIO ===")
for tabla in tablas:
    csv_filename = f"{tabla}.csv"
    minio_local_path = os.path.join(MINIO_SILVER_DIR, csv_filename)
    if os.path.exists(minio_local_path):
        try:
            os.remove(minio_local_path)
            print(f"  [OK] Eliminado archivo conflictivo previo: {minio_local_path}")
        except Exception as e:
            print(f"  [ERROR] No se pudo eliminar {minio_local_path}: {e}")

# Subir por API de MinIO
print("\n=== SUBIENDO ARCHIVOS A MINIO API (localhost:9000) ===")
try:
    client = Minio(
        "localhost:9000",
        access_key="minioadmin",
        secret_key="minioadmin",
        secure=False
    )
    
    bucket_name = "enemdu-silver"
    if not client.bucket_exists(bucket_name):
        client.make_bucket(bucket_name)
        print(f"  [OK] Bucket '{bucket_name}' creado en MinIO.")
    else:
        print(f"  [INFO] Bucket '{bucket_name}' ya existe.")
        
    for tabla in tablas:
        csv_filename = f"{tabla}.csv"
        local_path = os.path.join(DATALAKE_SILVER_DIR, csv_filename)
        if os.path.exists(local_path):
            file_size = os.path.getsize(local_path)
            print(f"  [Subiendo] Subiendo {csv_filename} ({file_size / (1024*1024):.2f} MB) a MinIO...")
            client.fput_object(bucket_name, csv_filename, local_path)
            print(f"  [OK] {csv_filename} subido exitosamente a MinIO S3 y visible en consola.")
            
except Exception as e:
    print(f"  [ERROR] No se pudo subir por API: {e}")

print("\n=== PROCESO TERMINADO ===")
