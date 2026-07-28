"""
Fix del KTR etl_silver_maestro.ktr:
1. Calcula Prov 2026: replace=N -> replace=Y (reemplaza prov en lugar de agregar nuevo)
2. Merge Join: LEFT OUTER -> INNER (solo viviendas CON jefe de hogar p04=1)
"""
import xml.etree.ElementTree as ET
import shutil
from datetime import datetime

KTR = 'etl_silver_maestro.ktr'

# Backup del KTR original
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_name = f'etl_silver_maestro.ktr.bak_{ts}'
shutil.copy2(KTR, backup_name)
print(f"Backup guardado: {backup_name}")

tree = ET.parse(KTR)
root = tree.getroot()

fixes = []

# -------------------------------------------------------
# FIX 1: Calcula Prov 2026 -> replace=Y
# -------------------------------------------------------
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'Calcula Prov 2026':
        fields = step.find('fields')
        if fields is not None:
            for field in fields.findall('field'):
                name_f = field.find('name')
                replace_f = field.find('replace')
                if name_f is not None and name_f.text == 'prov':
                    old_val = replace_f.text if replace_f is not None else 'N/A'
                    if replace_f is None:
                        replace_f = ET.SubElement(field, 'replace')
                    replace_f.text = 'Y'
                    fixes.append(f"  [FIX 1] Calcula Prov 2026 -> prov replace: '{old_val}' -> 'Y'")

# -------------------------------------------------------
# FIX 2: Merge Join -> INNER
# -------------------------------------------------------
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'Merge Join':
        join_type = step.find('join_type')
        if join_type is not None:
            old_val = join_type.text
            join_type.text = 'INNER'
            fixes.append(f"  [FIX 2] Merge Join -> join_type: '{old_val}' -> 'INNER'")

# Guardar
tree.write(KTR, encoding='utf-8', xml_declaration=True)

print("\nFixes aplicados:")
for f in fixes:
    print(f)

if len(fixes) == 2:
    print("\n[OK] KTR corregido exitosamente!")
    print("     Ahora vuelve a ejecutar el Silver en Pentaho.")
else:
    print(f"\n[WARN] Se esperaban 2 fixes, se aplicaron {len(fixes)}")
