import os
from minio import Minio
import pandas as pd

# Config MinIO
client = Minio(
    "127.0.0.1:9000", # Puerto de API por defecto
    access_key="minioadmin",
    secret_key="minioadmin",
    secure=False
)

def setup_minio():
    print("=== CONFIGURANDO BUCKETS EN MINIO ===")
    buckets = ["enemdu-bronze", "enemdu-silver"]
    for b in buckets:
        if not client.bucket_exists(b):
            client.make_bucket(b)
            print(f"  [OK] Bucket creado: {b}")
        else:
            print(f"  [INFO] Bucket ya existe: {b}")

def upload_bronze_data():
    print("\n=== SUBIENDO DATOS A LA CAPA BRONCE (MINIO) ===")
    fuentes_dir = "fuentes"
    
    # 1. Subir 2025 (CSV)
    archivos_2025 = [
        "BDDenemdu_personas_2025_anual.csv",
        "BDDenemdu_vivienda_2025_anual.csv"
    ]
    for filename in archivos_2025:
        filepath = os.path.join(fuentes_dir, filename)
        if os.path.exists(filepath):
            client.fput_object("enemdu-bronze", f"2025/{filename}", filepath)
            print(f"  [OK] Archivo subido: 2025/{filename}")
            
    # 2. Subir 2024 (Excel - Si ya acabo el proceso paralelo)
    archivos_2024 = [
        "BDDenemdu_personas_2024_anual.xlsx",
        "BDDenemdu_vivienda_2024_anual.xlsx"
    ]
    for filename in archivos_2024:
        filepath = os.path.join(fuentes_dir, filename)
        if os.path.exists(filepath):
            client.fput_object("enemdu-bronze", f"2024/{filename}", filepath)
            print(f"  [OK] Archivo subido: 2024/{filename}")
        else:
            print(f"  [INFO] 2024 Excel aun generandose, se subirá despues: {filename}")

    # 3. Extraer 2026 de Postgres y Subir (Centralizando el Data Lake)
    print("\n--- Extrayendo 2026 de Postgres a MinIO ---")
    try:
        from sqlalchemy import create_engine
        engine = create_engine("postgresql://postgres:admin@localhost:5432/enemdu_raw")
        
        df_p_26 = pd.read_sql("SELECT * FROM raw_persona_2026", engine)
        df_p_26.to_csv("fuentes/raw_persona_2026_postgres.csv", index=False)
        client.fput_object("enemdu-bronze", "2026/raw_persona_2026_postgres.csv", "fuentes/raw_persona_2026_postgres.csv")
        print("  [OK] 2026 Personas (de Postgres) subido a MinIO")
        
        df_v_26 = pd.read_sql("SELECT * FROM raw_vivienda_hogar_2026", engine)
        df_v_26.to_csv("fuentes/raw_vivienda_hogar_2026_postgres.csv", index=False)
        client.fput_object("enemdu-bronze", "2026/raw_vivienda_hogar_2026_postgres.csv", "fuentes/raw_vivienda_hogar_2026_postgres.csv")
        print("  [OK] 2026 Viviendas (de Postgres) subido a MinIO")
    except Exception as e:
        print(f"  [ERROR] No se pudo extraer 2026 de postgres: {e}")

def profile_data():
    print("\n=== PERFILADO DE DATOS (DATA PROFILING) PARA PENTAHO ===")
    print("Analizando muestra de BDDenemdu_personas_2025_anual.csv para encontrar reglas de limpieza...")
    try:
        df = pd.read_csv("fuentes/BDDenemdu_personas_2025_anual.csv", sep=";", encoding="latin1", low_memory=False)
        print(f"-> Total de registros (Personas): {len(df)}")
        
        print("\n[Reglas de Limpieza Detectadas para Pentaho]:")
        
        # 1. Analisis de llaves (Overflow)
        if 'id_hogar' in df.columns:
            ejemplo_id = str(df['id_hogar'].iloc[0])
            longitud = len(ejemplo_id)
            print(f"  1. LLAVES RELACIONALES: El campo id_hogar tiene {longitud} digitos (Ej: {ejemplo_id}).")
            print("     REGLA PENTAHO: Forzar lectura de id_vivienda, id_hogar e id_persona como tipo 'String'. Si se lee como 'Integer' causará desbordamiento en PostgreSQL.")
            
        # 2. Analisis de p04 (Jefe de Hogar)
        if 'p04' in df.columns:
            jefes = df[df['p04'] == 1]
            print(f"  2. MERGE JOIN: Para aislar la demografía del Jefe de Hogar, hay {len(jefes)} jefes en total.")
            print("     REGLA PENTAHO: Usar paso 'Filter Rows' con la condicion p04 = 1 ANTES de hacer el Merge Join con Viviendas.")

        # 3. Nulos en Ingresos
        if 'ingrl' in df.columns:
            nulos = df['ingrl'].isna().sum()
            print(f"  3. TRATAMIENTO DE NULOS: La columna de ingreso laboral (ingrl) tiene {nulos} valores nulos.")
            print("     REGLA PENTAHO: Usar el paso 'If field value is null' para reemplazar Nulos en ingrl por 0, o borrarlos si no tienen trabajo.")

    except Exception as e:
        print(f"Error analizando datos: {e}")

if __name__ == "__main__":
    setup_minio()
    upload_bronze_data()
    profile_data()
