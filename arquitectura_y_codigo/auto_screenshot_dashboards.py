# -*- coding: utf-8 -*-
import os
import sys
import subprocess
import time

os.environ['PYTHONIOENCODING'] = 'utf-8'

try:
    import mss
    from PIL import Image
except ImportError:
    subprocess.run([sys.executable, '-m', 'pip', 'install', 'mss', 'Pillow', '-q'])
    import mss
    from PIL import Image

OUT_DIR = r'C:\Users\xavit\.gemini\antigravity-ide\brain\42e384f9-c4cd-4903-8622-9e2e55e7ed18'

DASHBOARDS = [
    ('http://localhost:3000/dashboard/2', 'captura_dashboard_laborales.png', 'Dashboard Laborales'),
    ('http://localhost:3000/dashboard/3', 'captura_dashboard_vivienda.png', 'Dashboard Vivienda'),
    ('http://localhost:3000/dashboard/4', 'captura_dashboard_olap.png', 'Dashboard OLAP'),
]

OLAP_CARDS = [
    ('http://localhost:3000/question/74', 'captura_pivot_p1_pea.png', 'Pivot P1 PEA'),
    ('http://localhost:3000/question/76', 'captura_pivot_p2_ingreso.png', 'Pivot P2 Ingreso'),
    ('http://localhost:3000/question/86', 'captura_pivot_p7_agua.png', 'Pivot P7 Agua y Luz'),
    ('http://localhost:3000/question/90', 'captura_pivot_p9_hacinamiento.png', 'Pivot P9 Hacinamiento'),
]


def navegar_y_capturar(url, filename, titulo, wait=10):
    """Abre URL y captura la pantalla."""
    print(f"\nCapturando: {titulo}")
    print(f"  URL: {url}")
    
    # Abrir en el navegador por defecto
    subprocess.Popen(['powershell', '-Command', f'Start-Process "{url}"'],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    print(f"  Esperando {wait}s...")
    time.sleep(wait)
    
    with mss.mss() as sct:
        monitor = sct.monitors[1]
        screenshot = sct.grab(monitor)
        img = Image.frombytes('RGB', screenshot.size, screenshot.bgra, 'raw', 'BGRX')
        path = os.path.join(OUT_DIR, filename)
        img.save(path, 'PNG')
    
    print(f"  OK: {filename}")
    return path


print("=== Captura de Dashboards Metabase ===")
captured = []

print("--- Dashboards principales ---")
for url, fname, titulo in DASHBOARDS:
    try:
        path = navegar_y_capturar(url, fname, titulo, wait=12)
        captured.append((titulo, path))
    except Exception as e:
        print(f"  ERROR: {e}")

print("\n--- Cards OLAP individuales ---")
for url, fname, titulo in OLAP_CARDS:
    try:
        path = navegar_y_capturar(url, fname, titulo, wait=12)
        captured.append((titulo, path))
    except Exception as e:
        print(f"  ERROR: {e}")

print(f"\n=== Completado: {len(captured)} capturas ===")
for titulo, path in captured:
    print(f"  - {titulo}: {os.path.basename(path)}")
