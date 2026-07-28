"""
Fix definitivo del KTR:
1. Elimina el paso 'Calcula Prov' y sus hops (ya no sirve donde esta)
2. Restaura hop: Unificar Personas -> JS Limpieza Laboral
3. Modifica JS Limpieza Laboral para calcular prov desde ciudad cuando es null (2026)
"""
import xml.etree.ElementTree as ET
import shutil
from datetime import datetime
import re

KTR = 'etl_silver_maestro.ktr'
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(KTR, f'etl_silver_maestro.ktr.bak_{ts}')

tree = ET.parse(KTR)
root = tree.getroot()
order = root.find('order')

# -------------------------------------------------------
# 1. Eliminar hops de Calcula Prov
# -------------------------------------------------------
remove_pairs = [
    ('Unificar Personas', 'Calcula Prov'),
    ('Calcula Prov', 'JS Limpieza Laboral'),
]
for hop in list(order.findall('hop')):
    frm = hop.find('from')
    to  = hop.find('to')
    if frm is not None and to is not None:
        for rf, rt in remove_pairs:
            if frm.text == rf and to.text == rt:
                order.remove(hop)
                print(f"  Eliminado hop: {frm.text} -> {to.text}")

# -------------------------------------------------------
# 2. Restaurar hop: Unificar Personas -> JS Limpieza Laboral
# -------------------------------------------------------
# Verificar que no exista ya
existing = [(h.find('from').text, h.find('to').text)
            for h in order.findall('hop')
            if h.find('from') is not None and h.find('to') is not None]
if ('Unificar Personas', 'JS Limpieza Laboral') not in existing:
    hop = ET.SubElement(order, 'hop')
    ET.SubElement(hop, 'from').text = 'Unificar Personas'
    ET.SubElement(hop, 'to').text   = 'JS Limpieza Laboral'
    ET.SubElement(hop, 'enabled').text = 'Y'
    print("  Restaurado hop: Unificar Personas -> JS Limpieza Laboral")

# -------------------------------------------------------
# 3. Modificar JS Limpieza Laboral: calcular prov desde ciudad si es null
# -------------------------------------------------------
OLD_PROV = "prov_str = (prov==null||String(prov).trim()=='')?'00':String(prov).trim().padStart(2,'0');"
NEW_PROV = """var prov_raw = (prov==null||String(prov).trim()==''||String(prov).trim()=='None')?null:String(prov).trim();
if (prov_raw==null && ciudad!=null && String(ciudad).trim()!='') {
    var c_str=String(ciudad).split('.')[0];
    while(c_str.length<6) c_str='0'+c_str;
    prov_raw=c_str.substring(0,2);
}
prov_str = (prov_raw==null)?'00':prov_raw.padStart(2,'0');"""

for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'JS Limpieza Laboral':
        for js in step.findall('.//jsScript_script'):
            if 'prov_str' in (js.text or ''):
                if OLD_PROV in js.text:
                    js.text = js.text.replace(OLD_PROV, NEW_PROV)
                    print("  JS Limpieza Laboral: prov_str actualizado para calcular desde ciudad si es null")
                else:
                    print(f"  AVISO: no se encontro el patron exacto, buscando alternativo...")
                    # Buscar y reemplazar la linea con prov_str
                    lines = js.text.split('\n')
                    new_lines = []
                    replaced = False
                    for line in lines:
                        if 'prov_str' in line and 'padStart' in line and not replaced:
                            # Reemplazar esta linea
                            indent = len(line) - len(line.lstrip())
                            new_lines.append(' ' * indent + 'var prov_raw = (prov==null||String(prov).trim()==\'\'||String(prov).trim()==\'None\')?null:String(prov).trim();')
                            new_lines.append(' ' * indent + 'if (prov_raw==null && ciudad!=null && String(ciudad).trim()!=\'\') {')
                            new_lines.append(' ' * indent + '    var c_str=String(ciudad).split(\'.\')[0];')
                            new_lines.append(' ' * indent + '    while(c_str.length<6) c_str=\'0\'+c_str;')
                            new_lines.append(' ' * indent + '    prov_raw=c_str.substring(0,2);')
                            new_lines.append(' ' * indent + '}')
                            new_lines.append(' ' * indent + 'prov_str = (prov_raw==null)?\'00\':prov_raw.padStart(2,\'0\');')
                            replaced = True
                            print(f"  Reemplazada linea: {line.strip()}")
                        else:
                            new_lines.append(line)
                    js.text = '\n'.join(new_lines)

# -------------------------------------------------------
# 4. Verificar flujo final
# -------------------------------------------------------
print("\n=== FLUJO FINAL ===")
for hop in order.findall('hop'):
    frm = hop.find('from')
    to  = hop.find('to')
    if frm is not None and to is not None:
        print(f"  {frm.text} -> {to.text}")

tree.write(KTR, encoding='utf-8', xml_declaration=True)
print("\n[OK] KTR listo. prov se calcula para TODOS los anios dentro de JS Limpieza Laboral.")
print("     Ejecuta el Silver en Pentaho.")
