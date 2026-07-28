import xml.etree.ElementTree as ET

KTR = 'etl_silver_maestro.ktr'
tree = ET.parse(KTR)
root = tree.getroot()

pasos_a_revisar = [
    'SV Excel Personas 2024',
    'SV CSV Personas 2025',
    'SV DB Personas 2026',
    'Calcula Prov',
    'Calcula Prov 2026',
]

print("=== CAMPOS SELECCIONADOS EN CADA STEP ===\n")
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is None or name_el.text not in pasos_a_revisar:
        continue
    print(f"[{name_el.text}]")
    fields = step.find('fields')
    if fields is None:
        print("  (sin fields)")
        continue
    basic = []
    meta  = []
    for f in fields.findall('field'):
        fname = f.find('name')
        ftype = f.find('type')
        if fname is None:
            continue
        if ftype is not None:
            meta.append(f"{fname.text} (meta/tipo={ftype.text})")
        else:
            basic.append(fname.text)
    su = fields.find('select_unspecified')
    print(f"  select_unspecified: {su.text if su is not None else 'N/A'}")
    print(f"  BASICOS ({len(basic)}): {basic}")
    if meta:
        print(f"  META    ({len(meta)}): {meta}")
    print()

# Ver todos los steps que existen
print("\n=== STEPS EXISTENTES EN EL KTR ===")
for step in root.findall('step'):
    name_el = step.find('name')
    tipo = step.find('type')
    if name_el is not None:
        print(f"  {name_el.text} [{tipo.text if tipo is not None else '?'}]")

# Verificar hops de Calcula Prov y 2026
print("\n=== HOPS RELACIONADOS CON 2026 / PROV ===")
order = root.find('order')
for hop in order.findall('hop'):
    frm = hop.find('from')
    to  = hop.find('to')
    if frm is not None and to is not None:
        if '2026' in (frm.text or '') or '2026' in (to.text or '') or 'Prov' in (frm.text or '') or 'Prov' in (to.text or ''):
            print(f"  {frm.text} -> {to.text}")
