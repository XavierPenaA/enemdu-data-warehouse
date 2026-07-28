import pandas as pd
import os

# Paths
base_dir = r"c:\Users\xavit\Desktop\Sebas\Universidad\Octavo Ciclo\Data mining\Trabajo_Creación_de_un_DataWarehouse\fuentes"
personas_2024_csv = os.path.join(base_dir, "BDDenemdu_personas_2024_anual.csv")
vivienda_2024_csv = os.path.join(base_dir, "BDDenemdu_vivienda_2024_anual.csv")

personas_2024_xlsx = os.path.join(base_dir, "BDDenemdu_personas_2024_anual.xlsx")
vivienda_2024_xlsx = os.path.join(base_dir, "BDDenemdu_vivienda_2024_anual.xlsx")

def convert_to_excel(csv_path, xlsx_path):
    print(f"Leyendo {csv_path}...")
    # The files might be huge, but for this assignment we'll process them in chunks or fully if memory allows
    try:
        df = pd.read_csv(csv_path, sep=';', encoding='latin1', low_memory=False)
        print(f"Archivo cargado. Dimensiones: {df.shape}. Guardando a Excel...")
        
        # Save to excel
        df.to_excel(xlsx_path, index=False, engine='openpyxl')
        print(f"Guardado exitosamente en: {xlsx_path}")
    except Exception as e:
        print(f"Error procesando {csv_path}: {e}")

if __name__ == "__main__":
    if not os.path.exists(vivienda_2024_xlsx):
        convert_to_excel(vivienda_2024_csv, vivienda_2024_xlsx)
    else:
        print(f"El archivo {vivienda_2024_xlsx} ya existe.")
        
    if not os.path.exists(personas_2024_xlsx):
        convert_to_excel(personas_2024_csv, personas_2024_xlsx)
    else:
        print(f"El archivo {personas_2024_xlsx} ya existe.")

    print("Proceso de conversion a Excel completado.")
