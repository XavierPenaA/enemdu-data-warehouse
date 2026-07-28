import pandas as pd
from sqlalchemy import create_engine
import os

DB_USER = "postgres"
DB_PASS = "admin"
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "enemdu_raw"
uri = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(uri)

minio_2026 = "minio_data/bronze/2026"
os.makedirs(minio_2026, exist_ok=True)

print("Extrayendo Personas 2026 a XML...")
df_p = pd.read_sql_table('raw_persona_2026', engine)
df_p.columns = [c.replace('\ufeff', '') for c in df_p.columns]
df_p.to_xml(os.path.join(minio_2026, 'enemdu_personas_2026.xml'), index=False, root_name='dataset', row_name='row', parser='etree')

print("Extrayendo Viviendas 2026 a XML...")
df_v = pd.read_sql_table('raw_vivienda_hogar_2026', engine)
df_v.columns = [c.replace('\ufeff', '') for c in df_v.columns]
df_v.to_xml(os.path.join(minio_2026, 'enemdu_vivienda_2026.xml'), index=False, root_name='dataset', row_name='row', parser='etree')

print("Extraccion a XML completada!")
