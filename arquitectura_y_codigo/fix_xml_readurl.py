import xml.etree.ElementTree as ET

ktr_path = 'etl_silver_maestro.ktr'
tree = ET.parse(ktr_path)
root = tree.getroot()

changed = False
for step in root.findall('step'):
    s_type = step.find('type').text
    if s_type == 'getXMLData':
        readurl = step.find('readurl')
        if readurl is not None and readurl.text == 'N':
            readurl.text = 'Y'
            changed = True

if changed:
    tree.write(ktr_path, encoding='utf-8', xml_declaration=True)
    print("Fixed readurl to Y in getXMLData steps.")
else:
    print("No changes needed.")
