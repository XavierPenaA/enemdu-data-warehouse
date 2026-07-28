import xml.etree.ElementTree as ET

ktr_path = 'etl_silver_maestro.ktr'
tree = ET.parse(ktr_path)
root = tree.getroot()

for step in root.findall('step'):
    s_type = step.find('type').text
    
    if s_type == 'getXMLData':
        f_name = step.find('file/name')
        if f_name is not None:
            if 'personas' in f_name.text:
                f_name.text = 'http://localhost:9000/lake-bronze/2026/enemdu_personas_2026.xml'
            else:
                f_name.text = 'http://localhost:9000/lake-bronze/2026/enemdu_vivienda_2026.xml'
    
    elif s_type == 'JsonInput':
        f_name = step.find('file/name')
        if f_name is not None:
            if 'personas' in f_name.text:
                f_name.text = 'http://localhost:9000/lake-bronze/2024/enemdu_personas_2024.json'
            else:
                f_name.text = 'http://localhost:9000/lake-bronze/2024/enemdu_vivienda_2024.json'
    
    elif s_type == 'CsvInput':
        step.find('type').text = 'TextFileInput'
        filename_el = step.find('filename')
        filename_val = filename_el.text
        if 'personas' in filename_val:
            url = 'http://localhost:9000/lake-bronze/2025/enemdu_personas_2025.csv'
        else:
            url = 'http://localhost:9000/lake-bronze/2025/enemdu_vivienda_2025.csv'
        
        step.remove(filename_el)
        
        file_el = ET.Element('file')
        ET.SubElement(file_el, 'name').text = url
        ET.SubElement(file_el, 'filemask')
        ET.SubElement(file_el, 'exclude_filemask')
        ET.SubElement(file_el, 'file_required').text = 'N'
        ET.SubElement(file_el, 'include_subfolders').text = 'N'
        ET.SubElement(file_el, 'type').text = 'CSV'
        
        idx = 0
        for i, child in enumerate(list(step)):
            if child.tag == 'partitioning':
                idx = i + 1
                break
        step.insert(idx, file_el)
        
        ET.SubElement(step, 'format').text = 'mixed'
        ET.SubElement(step, 'compression').text = 'None'
        ET.SubElement(step, 'encoding').text = 'UTF-8'
        ET.SubElement(step, 'separator').text = ';'
        ET.SubElement(step, 'enclosure').text = '"'
        ET.SubElement(step, 'header').text = 'Y'

tree.write(ktr_path, encoding='utf-8', xml_declaration=True)
print("Pentaho HTTP configuration completed!")
