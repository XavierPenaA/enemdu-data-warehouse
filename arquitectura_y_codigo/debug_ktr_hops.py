import xml.etree.ElementTree as ET
tree = ET.parse('etl_silver_maestro.ktr')
root = tree.getroot()

print("Tags hijos de root:")
for child in root:
    print(f"  <{child.tag}>")

print()
order = root.find('order')
if order is not None:
    print(f"Hops en <order> ({len(list(order))} elementos):")
    for hop in order:
        frm = hop.find('from')
        to = hop.find('to')
        en = hop.find('enabled')
        if frm is not None and to is not None:
            print(f"  {frm.text} -> {to.text}")
        else:
            print(f"  (hop sin from/to: {hop.tag})")
else:
    print("No hay <order> en root")
    for elem in root.iter('hop'):
        frm = elem.find('from')
        to = elem.find('to')
        if frm is not None:
            print(f"  hop: {frm.text} -> {to.text if to is not None else '?'}")
        break
