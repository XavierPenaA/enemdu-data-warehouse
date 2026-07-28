# -*- coding: utf-8 -*-
"""
Abre Pentaho Spoon con los archivos KTR y toma capturas de pantalla.
"""
import os, sys, subprocess, time
os.environ['PYTHONIOENCODING'] = 'utf-8'

try:
    import mss
    from PIL import Image
except ImportError:
    subprocess.run([sys.executable, '-m', 'pip', 'install', 'mss', 'Pillow', '-q'])
    import mss
    from PIL import Image

OUT_DIR = r'C:\Users\xavit\.gemini\antigravity-ide\brain\42e384f9-c4cd-4903-8622-9e2e55e7ed18'
SPOON = r'C:\Users\xavit\Desktop\pdi-ce-11.0.0.0-237\data-integration\Spoon.bat'
PROJECT_DIR = r'C:\Users\xavit\Desktop\Sebas\Universidad\Octavo Ciclo\Data mining\Trabajo_Creacion_de_un_DataWarehouse'

KTR_SILVER = os.path.join(PROJECT_DIR, 'etl_silver_maestro.ktr')
KTR_GOLD = os.path.join(PROJECT_DIR, 'ETL_Gold_Maestro.ktr')

def capturar(filename, wait=3):
    time.sleep(wait)
    with mss.mss() as sct:
        monitor = sct.monitors[1]
        shot = sct.grab(monitor)
        img = Image.frombytes('RGB', shot.size, shot.bgra, 'raw', 'BGRX')
        path = os.path.join(OUT_DIR, filename)
        img.save(path, 'PNG')
    print(f"OK: {filename}")
    return path

print(f"Spoon encontrado: {SPOON}")
print(f"Abriendo ETL Silver: {KTR_SILVER}")

# Verificar que existe el KTR
if not os.path.exists(KTR_SILVER):
    # Ajustar nombre del directorio (con tilde vs sin tilde)
    alt_dir = r'C:\Users\xavit\Desktop\Sebas\Universidad\Octavo Ciclo\Data mining\Trabajo_Creación_de_un_DataWarehouse'
    KTR_SILVER = os.path.join(alt_dir, 'etl_silver_maestro.ktr')
    KTR_GOLD = os.path.join(alt_dir, 'ETL_Gold_Maestro.ktr')
    print(f"Usando directorio alternativo: {alt_dir}")

print(f"KTR Silver existe: {os.path.exists(KTR_SILVER)}")
print(f"KTR Gold existe: {os.path.exists(KTR_GOLD)}")

# Abrir Spoon con el KTR Silver
print("\nAbriendo Pentaho Spoon con ETL Silver...")
proc = subprocess.Popen([SPOON, KTR_SILVER], 
                         cwd=os.path.dirname(SPOON),
                         stdout=subprocess.DEVNULL, 
                         stderr=subprocess.DEVNULL)

print("Esperando 45s para que Spoon abra y cargue el KTR...")
time.sleep(45)

capturar('captura_pentaho_spoon_silver.png', wait=3)
print("Captura Silver tomada.")

print("\nCerrando Spoon y abriendo con ETL Gold...")
proc.terminate()
time.sleep(3)

proc2 = subprocess.Popen([SPOON, KTR_GOLD],
                          cwd=os.path.dirname(SPOON),
                          stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL)

print("Esperando 45s para ETL Gold...")
time.sleep(45)

capturar('captura_pentaho_spoon_gold.png', wait=3)
print("Captura Gold tomada.")

proc2.terminate()
print("\nHecho. Capturas de Pentaho completadas.")
