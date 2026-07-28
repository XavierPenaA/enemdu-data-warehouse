"""
Limpia el KTR definitivamente:
1. Elimina el paso 'Calcula Prov' completamente del XML
2. Verifica que todos los hops correctos existan
3. Imprime el flujo final
"""
import xml.etree.ElementTree as ET
import shutil
from datetime import datetime

KTR = 'etl_silver_maestro.ktr'
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(KTR, f'etl_silver_maestro.ktr.bak_{ts}')

tree = ET.parse(KTR)
root = tree.getroot()
order = root.find('order')

# -------------------------------------------------------
# 1. Eliminar el step 'Calcula Prov' del XML
# -------------------------------------------------------
steps_to_remove = []
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'Calcula Prov':
        steps_to_remove.append(step)

for step in steps_to_remove:
    root.remove(step)
    print("  Eliminado step: Calcula Prov")

# -------------------------------------------------------
# 2. Eliminar cualquier hop que referencie 'Calcula Prov'
# -------------------------------------------------------
hops_to_remove = []
for hop in order.findall('hop'):
    frm = hop.find('from')
    to  = hop.find('to')
    if frm is not None and to is not None:
        if 'Calcula Prov' in (frm.text or '') or 'Calcula Prov' in (to.text or ''):
            hops_to_remove.append(hop)
            print(f"  Eliminado hop con Calcula Prov: {frm.text} -> {to.text}")

for hop in hops_to_remove:
    order.remove(hop)

# -------------------------------------------------------
# 3. Verificar hops criticos existan
# -------------------------------------------------------
existing = {(h.find('from').text, h.find('to').text)
            for h in order.findall('hop')
            if h.find('from') is not None and h.find('to') is not None}

required_hops = [
    ('Excel Personas 2026', 'SV DB Personas 2026'),
    ('Unificar Personas',   'JS Limpieza Laboral'),
    ('JS Limpieza Laboral', 'Output Silver Personas'),
    ('Unificar Personas',   'Filter Jefes (p04=1)'),
    ('Sort Jefes',          'Merge Join'),
    ('Sort Viviendas',      'Merge Join'),
    ('Merge Join',          'Traduccion Diccionarios'),
    ('Traduccion Diccionarios', 'Output PostgreSQL Silver'),
]

print("\n  Verificando hops requeridos:")
for (f, t) in required_hops:
    if (f, t) in existing:
        print(f"    [OK] {f} -> {t}")
    else:
        # Agregar el hop faltante
        hop = ET.SubElement(order, 'hop')
        ET.SubElement(hop, 'from').text    = f
        ET.SubElement(hop, 'to').text      = t
        ET.SubElement(hop, 'enabled').text = 'Y'
        print(f"    [AGREGADO] {f} -> {t}")

# -------------------------------------------------------
# 4. Flujo final completo
# -------------------------------------------------------
print("\n=== FLUJO FINAL ===")
for hop in order.findall('hop'):
    frm = hop.find('from')
    to  = hop.find('to')
    if frm is not None and to is not None:
        print(f"  {frm.text} -> {to.text}")

tree.write(KTR, encoding='utf-8', xml_declaration=True)
print("\n[OK] KTR limpio y listo.")
