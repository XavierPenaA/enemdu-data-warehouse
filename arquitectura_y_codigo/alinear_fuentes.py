import pandas as pd
from sqlalchemy import create_engine

print("Conectando a BD...")
engine = create_engine('postgresql://postgres:admin@localhost:5432/enemdu_dw')

# --- PERSONAS ---
print("Alineando Personas...")
df_p24 = pd.read_excel('fuentes/BDDenemdu_personas_2024_anual.xlsx', engine='openpyxl')
df_p25 = pd.read_csv('fuentes/BDDenemdu_personas_2025_anual.csv', sep=';', encoding='utf-8')
df_p26 = pd.read_sql('SELECT * FROM raw_persona_2026', engine)

# Convertir todo a string para evitar problemas en Pentaho
df_p24 = df_p24.astype(str)
df_p25 = df_p25.astype(str)
df_p26 = df_p26.astype(str)

cols_p = list(df_p25.columns)
for c in set(df_p24.columns) | set(df_p26.columns):
    if c not in cols_p:
        cols_p.append(c)

for c in cols_p:
    if c not in df_p24.columns: df_p24[c] = ""
    if c not in df_p25.columns: df_p25[c] = ""
    if c not in df_p26.columns: df_p26[c] = ""

df_p24 = df_p24[cols_p]
df_p25 = df_p25[cols_p]
df_p26 = df_p26[cols_p]

print("Guardando Personas...")
df_p24.to_excel('fuentes/BDDenemdu_personas_2024_anual.xlsx', index=False)
df_p25.to_csv('fuentes/BDDenemdu_personas_2025_anual.csv', sep=';', index=False)
df_p26.to_sql('raw_persona_2026', engine, if_exists='replace', index=False)

# --- VIVIENDAS ---
print("Alineando Viviendas...")
df_v24 = pd.read_excel('fuentes/BDDenemdu_vivienda_2024_anual.xlsx', engine='openpyxl')
df_v25 = pd.read_csv('fuentes/BDDenemdu_vivienda_2025_anual.csv', sep=';', encoding='utf-8')
df_v26 = pd.read_sql('SELECT * FROM raw_vivienda_hogar_2026', engine)

df_v24 = df_v24.astype(str)
df_v25 = df_v25.astype(str)
df_v26 = df_v26.astype(str)

cols_v = list(df_v25.columns)
for c in set(df_v24.columns) | set(df_v26.columns):
    if c not in cols_v:
        cols_v.append(c)

for c in cols_v:
    if c not in df_v24.columns: df_v24[c] = ""
    if c not in df_v25.columns: df_v25[c] = ""
    if c not in df_v26.columns: df_v26[c] = ""

df_v24 = df_v24[cols_v]
df_v25 = df_v25[cols_v]
df_v26 = df_v26[cols_v]

print("Guardando Viviendas...")
df_v24.to_excel('fuentes/BDDenemdu_vivienda_2024_anual.xlsx', index=False)
df_v25.to_csv('fuentes/BDDenemdu_vivienda_2025_anual.csv', sep=';', index=False)
df_v26.to_sql('raw_vivienda_hogar_2026', engine, if_exists='replace', index=False)

print("¡Alineación completada!")
