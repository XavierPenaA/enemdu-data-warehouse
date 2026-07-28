import os
import shutil
import pandas as pd
import gc

minio_base = 'minio_data/bronze'
dir_2024 = os.path.join(minio_base, '2024')
dir_2025 = os.path.join(minio_base, '2025')
dir_2026 = os.path.join(minio_base, '2026')

os.makedirs(dir_2024, exist_ok=True)
os.makedirs(dir_2025, exist_ok=True)
os.makedirs(dir_2026, exist_ok=True)

print("Copiando CSV de 2025 a MinIO...")
shutil.copy('fuentes/BDDenemdu_personas_2025_anual.csv', os.path.join(dir_2025, 'enemdu_personas_2025.csv'))
shutil.copy('fuentes/BDDenemdu_vivienda_2025_anual.csv', os.path.join(dir_2025, 'enemdu_vivienda_2025.csv'))

print("Convirtiendo Viviendas 2024 a JSON...")
df_v = pd.read_csv('fuentes/BDDenemdu_vivienda_2024_anual.csv', sep=';', encoding='utf-8')
df_v.to_json(os.path.join(dir_2024, 'enemdu_vivienda_2024.json'), orient='records')
del df_v
gc.collect()

print("Convirtiendo Personas 2024 a JSON...")
df_p = pd.read_csv('fuentes/BDDenemdu_personas_2024_anual.csv', sep=';', encoding='utf-8')
df_p.to_json(os.path.join(dir_2024, 'enemdu_personas_2024.json'), orient='records')
del df_p
gc.collect()

print("Ingesta a MinIO completada con exito.")
