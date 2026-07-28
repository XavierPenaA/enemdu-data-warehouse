import xml.etree.ElementTree as ET

KTR = 'etl_silver_maestro.ktr'
tree = ET.parse(KTR)
root = tree.getroot()

for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'SV DB Personas 2026':
        fields = step.find('fields')
        if fields is not None:
            # Encontrar todos los elementos field con name=prov
            prov_fields = []
            for f in fields.findall('field'):
                fname = f.find('name')
                if fname is not None and fname.text == 'prov':
                    prov_fields.append(f)

            print(f"Encontrados {len(prov_fields)} elementos 'prov':")
            for pf in prov_fields:
                has_type = pf.find('type') is not None
                print(f"  - tiene type/meta: {has_type}")

            # Eliminar los que tienen metadata (tipo) -- el meta es el duplicado
            removed = 0
            for pf in list(prov_fields):
                if pf.find('type') is not None:
                    fields.remove(pf)
                    removed += 1
                    print("  -> Eliminado el prov con metadata (era duplicado)")

            # Verificar
            remaining = [f.find('name').text for f in fields.findall('field') if f.find('name') is not None]
            prov_count = remaining.count('prov')
            print(f"prov aparece {prov_count} veces ahora en SelectValues")

tree.write(KTR, encoding='utf-8', xml_declaration=True)
print("[OK] KTR guardado - vuelve a ejecutar Pentaho")
