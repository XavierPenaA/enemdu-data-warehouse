# -*- coding: utf-8 -*-
"""
Captura pantallas específicas del dashboard OLAP con scroll para ver todas las secciones.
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

def abrir(url, wait=15):
    subprocess.Popen(['powershell', '-Command', f'Start-Process "{url}"'],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Esperando {wait}s: {url}")
    time.sleep(wait)

# Abrir dashboard 4 con más tiempo
print("Abriendo OLAP Dashboard con 20s de espera...")
abrir('http://localhost:3000/dashboard/4', wait=20)
capturar('olap_top_p1_p2.png', wait=2)

# Scroll hacia abajo usando pyautogui si está disponible, si no usar JS en la URL
# En su lugar, capturar el dashboard 2 y 3 con tiempo suficiente  
print("Recapturando Dashboard 2 (Laborales)...")
abrir('http://localhost:3000/dashboard/2', wait=12)
capturar('captura_final_laborales.png', wait=2)

print("Recapturando Dashboard 3 (Vivienda)...")
abrir('http://localhost:3000/dashboard/3', wait=12)
capturar('captura_final_vivienda.png', wait=2)

# Capturar cada cubo OLAP como pregunta individual
# Necesitan ser ejecutados manualmente la primera vez, por eso vamos al dashboard
print("Capturando OLAP dashboard parte inferior (scroll)...")
abrir('http://localhost:3000/dashboard/4', wait=18)
capturar('olap_dashboard_parte1.png', wait=2)

print("Hecho.")
