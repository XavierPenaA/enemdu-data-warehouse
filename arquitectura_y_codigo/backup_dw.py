import os
import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
engine = create_engine(DB_URL)

# Directorio de backups con timestamp
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_dir = os.path.join("backups", f"backup_{timestamp}")
os.makedirs(backup_dir, exist_ok=True)

print(f"Guardando backups en: {backup_dir}\n")

tables = {
    # Silver
    "enemdu_silver_personas":    "Silver - Personas (datos laborales limpios)",
    "enemdu_silver_consolidado": "Silver - Consolidado (jefes de hogar + viviendas)",
    # Gold - Hechos
    "fact_estadisticas_laborales": "Gold - Fact Estadisticas Laborales",
    "fact_condiciones_vivienda":   "Gold - Fact Condiciones Vivienda",
    # Gold - Dimensiones
    "dim_geografia": "Gold - Dimension Geografia",
    "dim_tiempo":    "Gold - Dimension Tiempo",
}

for table, descripcion in tables.items():
    print(f"  Exportando {table}...")
    df = pd.read_sql_table(table, engine)
    out_path = os.path.join(backup_dir, f"{table}.csv")
    df.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"    OK -> {len(df):,} filas guardadas en {table}.csv")

print(f"\nBackup completo! Carpeta: {backup_dir}")
print(f"Total tablas: {len(tables)}")
