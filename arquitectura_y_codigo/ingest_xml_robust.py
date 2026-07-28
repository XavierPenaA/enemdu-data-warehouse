import pandas as pd
from sqlalchemy import create_engine
import os

engine = create_engine('postgresql://postgres:admin@localhost:5432/enemdu_raw')
minio_2026 = "minio_data/bronze/2026"
os.makedirs(minio_2026, exist_ok=True)

def df_to_xml(df, filename):
    with open(filename, 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write('<dataset>\n')
        
        valid_cols = []
        for c in df.columns:
            c = str(c).replace('ï»¿', '').replace('\ufeff', '').replace(' ', '_').replace('/', '_').replace('-', '_').replace('(', '_').replace(')', '_')
            if c and c[0].isdigit():
                c = '_' + c
            valid_cols.append(c)
        df.columns = valid_cols
        
        for _, row in df.iterrows():
            f.write('  <row>\n')
            for col, val in row.items():
                if pd.notna(val):
                    f.write(f'    <{col}>{val}</{col}>\n')
                else:
                    f.write(f'    <{col}></{col}>\n')
            f.write('  </row>\n')
        f.write('</dataset>\n')

print("Extrayendo Personas 2026 a XML...")
df_p = pd.read_sql_table('raw_persona_2026', engine)
df_to_xml(df_p, os.path.join(minio_2026, 'enemdu_personas_2026.xml'))

print("Extrayendo Viviendas 2026 a XML...")
df_v = pd.read_sql_table('raw_vivienda_hogar_2026', engine)
df_to_xml(df_v, os.path.join(minio_2026, 'enemdu_vivienda_2026.xml'))

print("Extraccion a XML completada exitosamente!")
