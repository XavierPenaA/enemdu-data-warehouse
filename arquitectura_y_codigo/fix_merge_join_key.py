"""
Fix: Agregar 'periodo' como segunda clave al Merge Join en etl_silver_maestro.ktr
Esto evita que id_hogar del mismo hogar en distintos meses se crucen entre si.
"""
import xml.etree.ElementTree as ET
import shutil
from datetime import datetime

KTR = 'etl_silver_maestro.ktr'

# Backup
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(KTR, f'etl_silver_maestro.ktr.bak_{ts}')
print(f"Backup guardado: etl_silver_maestro.ktr.bak_{ts}")

tree = ET.parse(KTR)
root = tree.getroot()

for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'Merge Join':
        keys1 = step.find('keys_1')
        keys2 = step.find('keys_2')

        # Ver claves actuales
        print("\nClaves actuales del Merge Join:")
        print(f"  keys_1: {[k.text for k in keys1.findall('key')]}")
        print(f"  keys_2: {[k.text for k in keys2.findall('key')]}")

        # Verificar si periodo ya esta como clave
        existing_keys1 = [k.text for k in keys1.findall('key')]
        if 'periodo' not in existing_keys1:
            # Agregar periodo como segunda clave en ambos lados
            k1 = ET.SubElement(keys1, 'key')
            k1.text = 'periodo'
            k2 = ET.SubElement(keys2, 'key')
            k2.text = 'periodo'
            print("\n  -> Agregado 'periodo' como segunda clave del join")
        else:
            print("\n  -> 'periodo' ya estaba como clave")

        # Verificar resultado
        print(f"\nClaves finales:")
        print(f"  keys_1: {[k.text for k in keys1.findall('key')]}")
        print(f"  keys_2: {[k.text for k in keys2.findall('key')]}")
        break

tree.write(KTR, encoding='utf-8', xml_declaration=True)
print("\n[OK] KTR guardado - ahora el join es por id_hogar + periodo")
print("     Vuelve a ejecutar el Silver en Pentaho.")
