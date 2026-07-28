import xml.etree.ElementTree as ET
import shutil
from datetime import datetime

KTR = 'etl_silver_maestro.ktr'
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(KTR, f'etl_silver_maestro.ktr.bak_{ts}')

tree = ET.parse(KTR)
root = tree.getroot()

# Quitar 'prov' de SV DB Personas 2026 (ya no viene del Excel, se calcula despues)
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'SV DB Personas 2026':
        fields = step.find('fields')
        if fields is not None:
            to_remove = []
            for f in fields.findall('field'):
                fname = f.find('name')
                if fname is not None and fname.text == 'prov':
                    to_remove.append(f)
            for f in to_remove:
                fields.remove(f)
                print(f"  Eliminado 'prov' de SV DB Personas 2026 (se calcula despues en Calcula Prov)")

            # Mostrar campos restantes
            names = [f.find('name').text for f in fields.findall('field') if f.find('name') is not None]
            print(f"  Campos en SV DB Personas 2026: {names}")

tree.write(KTR, encoding='utf-8', xml_declaration=True)
print("\n[OK] KTR guardado - prov se calcula en Calcula Prov para TODOS los anios")
print("     Vuelve a ejecutar el Silver en Pentaho.")
