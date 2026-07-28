"""
Genera capturas de pantalla de Metabase usando Selenium/pyautogui como alternativa al browser subagent.
Si no está disponible, usa el módulo 'mss' para captura directa de pantalla.
"""
import subprocess
import sys
import os

# Verificar qué librerías de screenshot están disponibles
try:
    import mss
    print("mss disponible - usando captura de pantalla directa")
    HAS_MSS = True
except ImportError:
    HAS_MSS = False
    print("mss no disponible")

try:
    from PIL import Image, ImageGrab
    print("PIL/Pillow disponible")
    HAS_PIL = True
except ImportError:
    HAS_PIL = False
    print("PIL no disponible")

# Intentar instalar mss si no está
if not HAS_MSS:
    print("Instalando mss...")
    subprocess.run([sys.executable, '-m', 'pip', 'install', 'mss', '-q'], check=False)
    try:
        import mss
        HAS_MSS = True
        print("mss instalado correctamente")
    except:
        print("No se pudo instalar mss")

if not HAS_PIL:
    print("Instalando Pillow...")
    subprocess.run([sys.executable, '-m', 'pip', 'install', 'Pillow', '-q'], check=False)
    try:
        from PIL import Image, ImageGrab
        HAS_PIL = True
        print("Pillow instalado correctamente")
    except:
        print("No se pudo instalar Pillow")

print("\nLibrerías disponibles:")
print(f"  mss: {HAS_MSS}")
print(f"  PIL: {HAS_PIL}")
