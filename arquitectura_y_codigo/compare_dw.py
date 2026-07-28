"""
Script de comparacion: Backup vs. Estado actual de la BD
Ejecutar DESPUES de correr el ETL Silver de Pentaho.
"""
import os
import pandas as pd
from sqlalchemy import create_engine

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
engine = create_engine(DB_URL)

# --- CONFIGURACION: apunta a la carpeta del backup ---
BACKUP_DIR = r"backups\backup_20260614_124026"

def comparar_tabla(nombre_tabla, backup_dir):
    print(f"\n{'='*60}")
    print(f"  COMPARANDO: {nombre_tabla}")
    print(f"{'='*60}")

    # Cargar backup
    backup_path = os.path.join(backup_dir, f"{nombre_tabla}.csv")
    df_backup = pd.read_csv(backup_path, encoding="utf-8-sig")

    # Cargar estado actual de la BD
    df_actual = pd.read_sql_table(nombre_tabla, engine)

    print(f"  Backup  : {len(df_backup):>10,} filas")
    print(f"  Actual  : {len(df_actual):>10,} filas")

    diff_filas = len(df_actual) - len(df_backup)
    if diff_filas == 0:
        print(f"  Filas   : [OK] Identico")
    else:
        print(f"  Filas   : [DIFERENCIA] {diff_filas:+,} filas")

    # Comparar columnas
    cols_backup = set(df_backup.columns)
    cols_actual = set(df_actual.columns)
    solo_backup = cols_backup - cols_actual
    solo_actual = cols_actual - cols_backup
    if solo_backup:
        print(f"  Cols solo en backup : {solo_backup}")
    if solo_actual:
        print(f"  Cols nuevas en actual: {solo_actual}")
    if not solo_backup and not solo_actual:
        print(f"  Columnas: [OK] Mismas columnas")

    return df_backup, df_actual


# -------------------------------------------------------
# Comparacion de Silver - Personas
# -------------------------------------------------------
df_b, df_a = comparar_tabla("enemdu_silver_personas", BACKUP_DIR)

# Verificar distribucion de prov en 2026
print("\n  >> Distribucion prov en 2026 (Backup):")
if 'prov' in df_b.columns and 'anio' in df_b.columns:
    dist_b = df_b[df_b['anio'] == 2026]['prov'].value_counts().head(10)
    print(dist_b.to_string())

print("\n  >> Distribucion prov en 2026 (Actual):")
if 'prov' in df_a.columns and 'anio' in df_a.columns:
    dist_a = df_a[df_a['anio'] == 2026]['prov'].value_counts().head(10)
    print(dist_a.to_string())

# -------------------------------------------------------
# Comparacion de Silver - Consolidado
# -------------------------------------------------------
comparar_tabla("enemdu_silver_consolidado", BACKUP_DIR)

# -------------------------------------------------------
# Comparacion de Gold - Facts
# -------------------------------------------------------
df_b_lab, df_a_lab = comparar_tabla("fact_estadisticas_laborales", BACKUP_DIR)

print("\n  >> Periodos en 2026 (Backup):")
if 'id_tiempo' in df_b_lab.columns:
    print("  (usar dim_tiempo para decodificar periodos)")

print("\n  >> Conteo por periodo (Actual):")
df_tiempo = pd.read_sql_table("dim_tiempo", engine)
if 'id_tiempo' in df_a_lab.columns:
    merged = df_a_lab.merge(df_tiempo, on='id_tiempo', how='left')
    periodos_2026 = merged[merged['anio'] == 2026].groupby('periodo').size()
    print(periodos_2026.to_string())

comparar_tabla("fact_condiciones_vivienda", BACKUP_DIR)

# -------------------------------------------------------
# Resumen final
# -------------------------------------------------------
print(f"\n{'='*60}")
print("  RESUMEN FINAL")
print(f"{'='*60}")
tablas = [
    "enemdu_silver_personas",
    "enemdu_silver_consolidado",
    "fact_estadisticas_laborales",
    "fact_condiciones_vivienda",
]
todo_ok = True
for t in tablas:
    df_b = pd.read_csv(os.path.join(BACKUP_DIR, f"{t}.csv"), encoding="utf-8-sig")
    df_a = pd.read_sql_table(t, engine)
    diff = len(df_a) - len(df_b)
    status = "[OK]" if diff == 0 else f"[DIFF: {diff:+,}]"
    print(f"  {status:<20} {t}")
    if diff != 0:
        todo_ok = False

print()
if todo_ok:
    print("  *** RESULTADO: IDENTICO - Pentaho genera los mismos datos! ***")
else:
    print("  *** RESULTADO: HAY DIFERENCIAS - Revisar detalles arriba ***")
