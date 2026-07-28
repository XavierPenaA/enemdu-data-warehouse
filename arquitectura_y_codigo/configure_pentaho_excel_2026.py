import xml.etree.ElementTree as ET
import copy

src_tree = ET.parse('ETL_Silver_Maestro_Excel.ktr')
src_root = src_tree.getroot()

tgt_tree = ET.parse('etl_silver_maestro.ktr')
tgt_root = tgt_tree.getroot()

excel_personas = None
excel_viviendas = None

for step in src_root.findall('step'):
    if step.find('name').text == 'Excel Personas 2024':
        excel_personas = step
    elif step.find('name').text == 'Excel Viviendas 2024':
        excel_viviendas = step

xml_personas = None
xml_viviendas = None
for step in tgt_root.findall('step'):
    if step.find('name').text == 'XML Personas 2026':
        xml_personas = step
    elif step.find('name').text == 'XML Viviendas 2026':
        xml_viviendas = step

if xml_personas is not None:
    idx = list(tgt_root).index(xml_personas)
    tgt_root.remove(xml_personas)
    new_p = copy.deepcopy(excel_personas)
    new_p.find('name').text = 'Excel Personas 2026'
    
    file_node = new_p.find('file')
    if file_node is None:
        file_node = ET.SubElement(new_p, 'file')
    else:
        for child in list(file_node):
            file_node.remove(child)
    
    ET.SubElement(file_node, 'name').text = 'http://localhost:9000/lake-bronze/2026/enemdu_personas_2026.xlsx'
    ET.SubElement(file_node, 'filemask')
    ET.SubElement(file_node, 'exclude_filemask')
    ET.SubElement(file_node, 'file_required').text = 'N'
    ET.SubElement(file_node, 'include_subfolders').text = 'N'
    
    st_node = new_p.find('spreadsheet_type')
    if st_node is None:
        ET.SubElement(new_p, 'spreadsheet_type').text = 'SAX_POI'
    else:
        st_node.text = 'SAX_POI'
        
    tgt_root.insert(idx, new_p)

if xml_viviendas is not None:
    idx = list(tgt_root).index(xml_viviendas)
    tgt_root.remove(xml_viviendas)
    new_v = copy.deepcopy(excel_viviendas)
    new_v.find('name').text = 'Excel Viviendas 2026'
    
    file_node = new_v.find('file')
    if file_node is None:
        file_node = ET.SubElement(new_v, 'file')
    else:
        for child in list(file_node):
            file_node.remove(child)
    
    ET.SubElement(file_node, 'name').text = 'http://localhost:9000/lake-bronze/2026/enemdu_vivienda_2026.xlsx'
    ET.SubElement(file_node, 'filemask')
    ET.SubElement(file_node, 'exclude_filemask')
    ET.SubElement(file_node, 'file_required').text = 'N'
    ET.SubElement(file_node, 'include_subfolders').text = 'N'
    
    st_node = new_v.find('spreadsheet_type')
    if st_node is None:
        ET.SubElement(new_v, 'spreadsheet_type').text = 'SAX_POI'
    else:
        st_node.text = 'SAX_POI'
        
    tgt_root.insert(idx, new_v)

for hop in tgt_root.findall('order/hop'):
    if hop.find('from').text == 'XML Personas 2026':
        hop.find('from').text = 'Excel Personas 2026'
    elif hop.find('from').text == 'XML Viviendas 2026':
        hop.find('from').text = 'Excel Viviendas 2026'

tgt_tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
print("Pentaho reconfigurado para Excel 2026 con SAX_POI")
