"""
Script para ejecutar el SQL del Gold ETL directamente en PostgreSQL desde Python.
Esto es instantáneo comparado con el procesamiento fila por fila de Pentaho, 
y ejecuta exactamente la misma consulta que está guardada en ETL_Gold_Maestro.ktr.
"""
import xml.etree.ElementTree as ET
from sqlalchemy import create_engine, text
import time

DB_URL = "postgresql://postgres:admin@localhost:5432/enemdu_dw"
KTR_FILE = "ETL_Gold_Maestro.ktr"

def run_gold():
    print("=== INICIANDO EJECUCIÓN DEL GOLD DESDE PYTHON ===")
    
    # 1. Extraer el SQL del KTR
    try:
        tree = ET.parse(KTR_FILE)
        root = tree.getroot()
        sql_query = None
        for step in root.findall('.//step'):
            if step.find('name') is not None and step.find('name').text == 'Generar DW (Constelacion)':
                sql_query = step.find('sql').text
                break
        
        if not sql_query:
            print("ERROR: No se encontró el step 'Generar DW (Constelacion)' o su SQL en el KTR.")
            return
            
        print("  - SQL extraído con éxito desde ETL_Gold_Maestro.ktr.")
    except Exception as e:
        print(f"ERROR al leer el KTR: {e}")
        return

    # 2. Conectar a PostgreSQL y ejecutar el SQL
    engine = create_engine(DB_URL)
    start_time = time.time()
    
    print("\nEjecutando el script SQL en la base de datos (creación de dimensiones y hechos)...")
    try:
        with engine.connect() as conn:
            # PostgreSQL no permite ejecutar múltiples sentencias separadas por punto y coma 
            # en un solo text() si hay bloques complejos o transacciones de forma limpia, 
            # pero al usar la conexión directa podemos ejecutar el script completo 
            # dividiéndolo por bloques o usando la conexión raw de psycopg2.
            raw_conn = engine.raw_connection()
            cursor = raw_conn.cursor()
            cursor.execute(sql_query)
            raw_conn.commit()
            cursor.close()
            raw_conn.close()
            
        elapsed = time.time() - start_time
        print(f"\n[OK] ¡ÉXITO! El DW (Capa Gold) se generó en {elapsed:.2f} segundos.")
        
        # 3. Mostrar auditoría de las tablas cargadas
        print("\n=== AUDITORÍA CAPA GOLD ===")
        with engine.connect() as conn:
            tablas = [
                'dim_geografia', 'dim_tiempo', 
                'dim_demografia_trabajador', 'dim_laboral',
                'dim_demografia_jefe', 'dim_infraestructura',
                'fact_estadisticas_laborales', 'fact_condiciones_vivienda'
            ]
            for t in tablas:
                cnt = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
                print(f"  {t}: {cnt:,} registros")
                
    except Exception as e:
        print(f"\n[ERROR] Durante la ejecución del SQL: {e}")

if __name__ == "__main__":
    run_gold()
