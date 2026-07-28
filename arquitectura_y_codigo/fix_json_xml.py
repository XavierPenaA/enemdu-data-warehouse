import xml.etree.ElementTree as ET

ktr_path = 'etl_silver_maestro.ktr'
tree = ET.parse(ktr_path)

for step in tree.getroot().findall('step'):
    s_name = step.find('name').text
    if s_name in ['JSON Personas 2024', 'JSON Viviendas 2024']:
        if step.find('copies') is None:
            ET.SubElement(step, 'copies').text = '1'
        if step.find('distribute') is None:
            ET.SubElement(step, 'distribute').text = 'Y'
        if step.find('custom_distribution') is None:
            ET.SubElement(step, 'custom_distribution')
        if step.find('description') is None:
            ET.SubElement(step, 'description')
        if step.find('partitioning') is None:
            part = ET.SubElement(step, 'partitioning')
            ET.SubElement(part, 'method').text = 'none'
            ET.SubElement(part, 'schema_name')

tree.write(ktr_path, encoding='utf-8', xml_declaration=True)
print("Etiquetas copies y partitioning agregadas con exito.")
