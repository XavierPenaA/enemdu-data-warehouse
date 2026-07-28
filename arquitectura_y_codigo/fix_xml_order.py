import xml.etree.ElementTree as ET

ktr_path = 'etl_silver_maestro.ktr'
tree = ET.parse(ktr_path)
root = tree.getroot()

for step in root.findall('step'):
    s_name = step.find('name').text
    if s_name in ['JSON Personas 2024', 'JSON Viviendas 2024']:
        copies = step.find('copies')
        distribute = step.find('distribute')
        custom_dist = step.find('custom_distribution')
        desc = step.find('description')
        part = step.find('partitioning')
        
        for el in [copies, distribute, custom_dist, desc, part]:
            if el is not None:
                step.remove(el)
        
        type_idx = 0
        for i, child in enumerate(list(step)):
            if child.tag == 'type':
                type_idx = i
                break
                
        if desc is None: desc = ET.Element('description')
        if distribute is None: distribute = ET.Element('distribute'); distribute.text = 'Y'
        if custom_dist is None: custom_dist = ET.Element('custom_distribution')
        if copies is None: copies = ET.Element('copies'); copies.text = '1'
        if part is None: 
            part = ET.Element('partitioning')
            ET.SubElement(part, 'method').text = 'none'
            ET.SubElement(part, 'schema_name')
            
        step.insert(type_idx + 1, desc)
        step.insert(type_idx + 2, distribute)
        step.insert(type_idx + 3, custom_dist)
        step.insert(type_idx + 4, copies)
        step.insert(type_idx + 5, part)

tree.write(ktr_path, encoding='utf-8', xml_declaration=True)
print("Orden del XML corregido.")
