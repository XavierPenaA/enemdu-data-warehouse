"""
Reestructura el flujo del Silver KTR para que prov se calcule
para TODAS las personas (2024, 2025, 2026), no solo 2026.

Cambio:
  ANTES: Excel Personas 2026 -> Calcula Prov 2026 -> SV DB Personas 2026 -> Unificar Personas -> JS Limpieza
  AHORA: Todas fuentes -> Unificar Personas -> Calcula Prov (todos) -> JS Limpieza -> Output Silver Personas

El paso "Calcula Prov 2026" se renombra a "Calcula Prov" y se mueve
DESPUES de "Unificar Personas" y ANTES de "JS Limpieza Laboral".
"""
import xml.etree.ElementTree as ET
import shutil
from datetime import datetime

KTR = 'etl_silver_maestro.ktr'
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(KTR, f'etl_silver_maestro.ktr.bak_{ts}')
print(f"Backup: etl_silver_maestro.ktr.bak_{ts}")

tree = ET.parse(KTR)
root = tree.getroot()

# -------------------------------------------------------
# 1. Renombrar "Calcula Prov 2026" -> "Calcula Prov"
# -------------------------------------------------------
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'Calcula Prov 2026':
        name_el.text = 'Calcula Prov'
        print("  [1] Renombrado: 'Calcula Prov 2026' -> 'Calcula Prov'")

# -------------------------------------------------------
# 2. Actualizar hops (conexiones):
#    ELIMINAR: Excel Personas 2026 -> Calcula Prov
#    ELIMINAR: Calcula Prov -> SV DB Personas 2026
#    AGREGAR:  Unificar Personas -> Calcula Prov
#    AGREGAR:  Calcula Prov -> JS Limpieza Laboral
#    ELIMINAR: Unificar Personas -> JS Limpieza Laboral (reemplazado)
#    AGREGAR:  Excel Personas 2026 -> SV DB Personas 2026 (conexion directa)
# -------------------------------------------------------
hops_to_remove = []
hops_container = root.find('order')

for hop in hops_container.findall('hop'):
    frm = hop.find('from')
    to = hop.find('to')
    if frm is None or to is None:
        continue
    f, t = frm.text, to.text

    # Hops a eliminar
    if (f == 'Excel Personas 2026' and t == 'Calcula Prov') or \
       (f == 'Calcula Prov' and t == 'SV DB Personas 2026') or \
       (f == 'Unificar Personas' and t == 'JS Limpieza Laboral'):
        hops_to_remove.append(hop)
        print(f"  [2] Eliminando hop: {f} -> {t}")

for hop in hops_to_remove:
    hops_container.remove(hop)

# Agregar nuevos hops
def add_hop(container, from_name, to_name):
    hop = ET.SubElement(container, 'hop')
    frm = ET.SubElement(hop, 'from')
    frm.text = from_name
    to = ET.SubElement(hop, 'to')
    to.text = to_name
    enabled = ET.SubElement(hop, 'enabled')
    enabled.text = 'Y'
    print(f"  [2] Agregando hop: {from_name} -> {to_name}")

add_hop(hops_container, 'Excel Personas 2026', 'SV DB Personas 2026')  # directa
add_hop(hops_container, 'Unificar Personas', 'Calcula Prov')
add_hop(hops_container, 'Calcula Prov', 'JS Limpieza Laboral')

# -------------------------------------------------------
# 3. Verificar hops en "Calcula Prov" en hops de nombre antiguo
# -------------------------------------------------------
for hop in hops_container.findall('hop'):
    frm = hop.find('from')
    to = hop.find('to')
    if frm is not None and frm.text == 'Calcula Prov 2026':
        frm.text = 'Calcula Prov'
    if to is not None and to.text == 'Calcula Prov 2026':
        to.text = 'Calcula Prov'

# -------------------------------------------------------
# 4. Imprimir flujo final
# -------------------------------------------------------
print("\n=== FLUJO FINAL DE HOPS ===")
for hop in hops_container.findall('hop'):
    frm = hop.find('from')
    to = hop.find('to')
    en = hop.find('enabled')
    if frm and to:
        print(f"  {frm.text} -> {to.text}")

tree.write(KTR, encoding='utf-8', xml_declaration=True)
print("\n[OK] KTR guardado. Calcula Prov ahora aplica a TODAS las personas.")
print("     Vuelve a ejecutar el Silver en Pentaho.")
