import xml.etree.ElementTree as ET
import pandas as pd
import os

ktr_path = 'etl_silver_maestro.ktr'
tree = ET.parse(ktr_path)
root = tree.getroot()

def create_xml_step(step_name, filename, cols_list, x, y):
    step = ET.Element('step')
    ET.SubElement(step, 'name').text = step_name
    ET.SubElement(step, 'type').text = 'getXMLData'
    ET.SubElement(step, 'description')
    distribute = ET.SubElement(step, 'distribute')
    distribute.text = 'Y'
    ET.SubElement(step, 'custom_distribution')
    copies = ET.SubElement(step, 'copies')
    copies.text = '1'
    
    part = ET.SubElement(step, 'partitioning')
    ET.SubElement(part, 'method').text = 'none'
    ET.SubElement(part, 'schema_name')
    
    ET.SubElement(step, 'include').text = 'N'
    ET.SubElement(step, 'include_field')
    ET.SubElement(step, 'rownum').text = 'N'
    ET.SubElement(step, 'addresultfile').text = 'N'
    ET.SubElement(step, 'namespaceaware').text = 'N'
    ET.SubElement(step, 'ignorecomments').text = 'N'
    ET.SubElement(step, 'readurl').text = 'N'
    ET.SubElement(step, 'validating').text = 'N'
    ET.SubElement(step, 'usetoken').text = 'N'
    ET.SubElement(step, 'IsIgnoreEmptyFile').text = 'N'
    ET.SubElement(step, 'doNotFailIfNoFile').text = 'Y'
    ET.SubElement(step, 'rownum_field')
    ET.SubElement(step, 'encoding').text = 'UTF-8'
    
    file_el = ET.SubElement(step, 'file')
    ET.SubElement(file_el, 'name').text = filename
    ET.SubElement(file_el, 'filemask')
    ET.SubElement(file_el, 'exclude_filemask')
    ET.SubElement(file_el, 'file_required').text = 'N'
    ET.SubElement(file_el, 'include_subfolders').text = 'N'
    
    fields_el = ET.SubElement(step, 'fields')
    for col in cols_list:
        field_el = ET.SubElement(fields_el, 'field')
        ET.SubElement(field_el, 'name').text = col
        ET.SubElement(field_el, 'xpath').text = col
        ET.SubElement(field_el, 'element_type').text = 'node'
        ET.SubElement(field_el, 'result_type').text = 'valueof'
        ET.SubElement(field_el, 'type').text = 'String'
        ET.SubElement(field_el, 'format')
        ET.SubElement(field_el, 'currency')
        ET.SubElement(field_el, 'decimal')
        ET.SubElement(field_el, 'group')
        ET.SubElement(field_el, 'length').text = '-1'
        ET.SubElement(field_el, 'precision').text = '-1'
        ET.SubElement(field_el, 'trim_type').text = 'none'
        ET.SubElement(field_el, 'repeat').text = 'N'
        
    ET.SubElement(step, 'limit').text = '0'
    ET.SubElement(step, 'loopxpath').text = '/dataset/row'
    ET.SubElement(step, 'IsInFields').text = 'N'
    ET.SubElement(step, 'IsAFile').text = 'N'
    ET.SubElement(step, 'XmlField')
    ET.SubElement(step, 'prunePath')
    ET.SubElement(step, 'shortFileFieldName')
    ET.SubElement(step, 'pathFieldName')
    ET.SubElement(step, 'hiddenFieldName')
    ET.SubElement(step, 'lastModificationTimeFieldName')
    ET.SubElement(step, 'uriNameFieldName')
    ET.SubElement(step, 'rootUriNameFieldName')
    ET.SubElement(step, 'extensionFieldName')
    ET.SubElement(step, 'sizeFieldName')
    
    gui = ET.SubElement(step, 'GUI')
    ET.SubElement(gui, 'xloc').text = str(x)
    ET.SubElement(gui, 'yloc').text = str(y)
    ET.SubElement(gui, 'draw').text = 'Y'
    
    return step

cols_p = list(pd.read_csv('fuentes/enemdu_persona_2026_I_trimestre.csv', sep=';', nrows=0).columns)
cols_v = list(pd.read_csv('fuentes/enemdu_vivienda_hogar_2026_I_trimestre.csv', sep=';', nrows=0).columns)

cols_p = [c.replace('ï»¿', '') for c in cols_p]
cols_v = [c.replace('ï»¿', '') for c in cols_v]

xml_p = create_xml_step('XML Personas 2026', os.path.abspath('minio_data/bronze/2026/enemdu_personas_2026.xml').replace('\\', '/'), cols_p, 80, 208)
xml_v = create_xml_step('XML Viviendas 2026', os.path.abspath('minio_data/bronze/2026/enemdu_vivienda_2026.xml').replace('\\', '/'), cols_v, 80, 496)

db_p = None
db_v = None

for step in root.findall('step'):
    s_name = step.find('name').text
    if s_name == 'DB Personas 2026': db_p = step
    if s_name == 'DB Viviendas 2026': db_v = step

if db_p is not None: root.remove(db_p)
if db_v is not None: root.remove(db_v)

root.append(xml_p)
root.append(xml_v)

for hop in root.find('order').findall('hop'):
    if hop.find('from').text == 'DB Personas 2026':
        hop.find('from').text = 'XML Personas 2026'
    if hop.find('from').text == 'DB Viviendas 2026':
        hop.find('from').text = 'XML Viviendas 2026'

tree.write(ktr_path, encoding='utf-8', xml_declaration=True)
print("Pentaho configurado para leer XML (2026).")
