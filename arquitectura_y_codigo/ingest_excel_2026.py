import pandas as pd
import os
from minio import Minio

client = Minio(
    "localhost:9000",
    access_key="minioadmin",
    secret_key="minioadmin",
    secure=False
)
bucket_name = "lake-bronze"

minio_2026 = "minio_data/bronze/2026"
os.makedirs(minio_2026, exist_ok=True)

def process_csv_to_excel(csv_path, file_name, obj_name):
    print(f"Convirtiendo {csv_path} a Excel...")
    df = pd.read_csv(csv_path, sep=';', encoding='utf-8')
    
    valid_cols = []
    for c in df.columns:
        c = str(c).replace('ï»¿', '').replace('\ufeff', '')
        valid_cols.append(c)
    df.columns = valid_cols
    
    file_path = os.path.join(minio_2026, file_name)
    df.to_excel(file_path, index=False)
    
    print(f"Subiendo {obj_name} a S3...")
    client.fput_object(bucket_name, obj_name, file_path)

process_csv_to_excel('fuentes/enemdu_persona_2026_I_trimestre.csv', 'enemdu_personas_2026.xlsx', '2026/enemdu_personas_2026.xlsx')
process_csv_to_excel('fuentes/enemdu_vivienda_hogar_2026_I_trimestre.csv', 'enemdu_vivienda_2026.xlsx', '2026/enemdu_vivienda_2026.xlsx')

print("Migracion desde CSV original a Excel completada exitosamente!")
