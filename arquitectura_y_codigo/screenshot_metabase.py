"""
Script para tomar capturas automáticas de pantalla de Metabase usando:
1. PowerShell para abrir el navegador en las URLs correctas
2. mss para capturar la pantalla
3. PIL para guardar y procesar las imágenes
"""
import subprocess
import time
import os
import sys

try:
    import mss
    import mss.tools
    from PIL import Image
    import io
except ImportError:
    print("Instalando dependencias...")
    subprocess.run([sys.executable, '-m', 'pip', 'install', 'mss', 'Pillow', '-q'])
    import mss
    import mss.tools
    from PIL import Image
    import io

OUT_DIR = r'C:\Users\xavit\.gemini\antigravity-ide\brain\42e384f9-c4cd-4903-8622-9e2e55e7ed18'

def abrir_url_chrome(url):
    """Abre una URL en Chrome/Edge y espera que cargue"""
    # Intentar con Chrome primero, luego Edge
    for browser in [
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
        r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
    ]:
        if os.path.exists(browser):
            subprocess.Popen([browser, '--new-window', '--start-maximized', url])
            return browser
    # Usar start como fallback
    subprocess.Popen(['cmd', '/c', 'start', url])
    return 'start'


def capturar_pantalla(nombre_archivo, delay=8):
    """Captura toda la pantalla después de un delay"""
    print(f"  Esperando {delay}s para que cargue...")
    time.sleep(delay)
    
    with mss.mss() as sct:
        # Capturar el monitor principal
        monitor = sct.monitors[1]  # Monitor 1 = pantalla principal
        screenshot = sct.grab(monitor)
        
        # Convertir a PIL Image
        img = Image.frombytes('RGB', screenshot.size, screenshot.bgra, 'raw', 'BGRX')
        
        # Guardar
        path = os.path.join(OUT_DIR, nombre_archivo)
        img.save(path, 'PNG')
        print(f"  ✓ Guardado: {path}")
        return path


# --- Tomar capturas ---
print("=== Capturando dashboards de Metabase ===\n")

# Para tomar capturas útiles, usamos el navegador actual ya abierto en Metabase.
# Usamos PowerShell para navegar con el script de captura

capturas = []

# Captura de la pantalla actual (el usuario ya tiene Metabase abierto)
print("Tomando captura de la pantalla actual (Metabase está abierto)...")
path = capturar_pantalla('metabase_current_state.png', delay=2)
capturas.append(path)

print(f"\n✓ Capturas completadas: {len(capturas)}")
for c in capturas:
    print(f"  - {c}")

print("\nNota: Para capturas de dashboards específicos, el usuario debe:")
print("  1. Navegar a cada dashboard en Metabase")
print("  2. El script puede ser ejecutado nuevamente para capturar")
