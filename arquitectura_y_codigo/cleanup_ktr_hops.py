import xml.etree.ElementTree as ET
import shutil
from datetime import datetime

KTR = 'etl_silver_maestro.ktr'
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(KTR, f'etl_silver_maestro.ktr.bak_{ts}')

tree = ET.parse(KTR)
root = tree.getroot()
order = root.find('order')

# Hops a eliminar (flujo viejo que ya no debe existir)
remove_pairs = [
    ('Excel Personas 2026', 'Calcula Prov'),
    ('Calcula Prov', 'SV DB Personas 2026'),
]

hops_to_remove = []
for hop in order.findall('hop'):
    frm = hop.find('from')
    to = hop.find('to')
    if frm is not None and to is not None:
        for rf, rt in remove_pairs:
            if frm.text == rf and to.text == rt:
                hops_to_remove.append(hop)
                print(f"  Eliminando hop viejo: {frm.text} -> {to.text}")

for hop in hops_to_remove:
    order.remove(hop)

# Mostrar flujo final limpio
print("\n=== FLUJO FINAL LIMPIO ===")
for hop in order.findall('hop'):
    frm = hop.find('from')
    to = hop.find('to')
    if frm is not None and to is not None:
        print(f"  {frm.text} -> {to.text}")

tree.write(KTR, encoding='utf-8', xml_declaration=True)
print("\n[OK] KTR limpio guardado")
