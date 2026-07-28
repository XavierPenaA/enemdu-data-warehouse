import xml.etree.ElementTree as ET

tree = ET.parse('etl_silver_maestro.ktr')
root = tree.getroot()
for step in root.findall('step'):
    s_name = step.find('name').text
    copies = step.find('copies')
    if copies is None:
        print(f"Step '{s_name}' is MISSING copies tag!")
    else:
        print(f"Step '{s_name}' has copies={copies.text}")
