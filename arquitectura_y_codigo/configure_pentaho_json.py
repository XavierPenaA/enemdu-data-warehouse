import xml.etree.ElementTree as ET
import pandas as pd
import os

ktr_path = 'etl_silver_maestro.ktr'
tree = ET.parse(ktr_path)
root = tree.getroot()

def create_json_step(step_name, filename, cols_list, x, y):
    step = ET.Element('step')
    ET.SubElement(step, 'name').text = step_name
    ET.SubElement(step, 'type').text = 'JsonInput'
    ET.SubElement(step, 'include').text = 'N'
    ET.SubElement(step, 'include_field')
    ET.SubElement(step, 'rownum').text = 'N'
    ET.SubElement(step, 'addresultfile').text = 'N'
    ET.SubElement(step, 'readurl').text = 'N'
    ET.SubElement(step, 'removeSourceField').text = 'N'
    ET.SubElement(step, 'IsIgnoreEmptyFile').text = 'N'
    ET.SubElement(step, 'doNotFailIfNoFile').text = 'Y'
    ET.SubElement(step, 'ignoreMissingPath').text = 'Y'
    ET.SubElement(step, 'defaultPathLeafToNull').text = 'Y'
    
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
        ET.SubElement(field_el, 'path').text = f"$[*].{col}"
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
    ET.SubElement(step, 'IsInFields').text = 'N'
    ET.SubElement(step, 'IsAFile').text = 'N'
    ET.SubElement(step, 'valueField')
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

cols_p = list(pd.read_csv('fuentes/BDDenemdu_personas_2024_anual.csv', sep=';', nrows=0).columns)
cols_v = list(pd.read_csv('fuentes/BDDenemdu_vivienda_2024_anual.csv', sep=';', nrows=0).columns)

json_p = create_json_step('JSON Personas 2024', os.path.abspath('minio_data/bronze/2024/enemdu_personas_2024.json').replace('\\', '/'), cols_p, 80, 112)
json_v = create_json_step('JSON Viviendas 2024', os.path.abspath('minio_data/bronze/2024/enemdu_vivienda_2024.json').replace('\\', '/'), cols_v, 80, 400)

excel_p = None
excel_v = None

for step in root.findall('step'):
    s_name = step.find('name').text
    if s_name == 'Excel Personas 2024': excel_p = step
    if s_name == 'Excel Viviendas 2024': excel_v = step
    
    if s_name == 'CSV Personas 2025':
        filename = step.find('filename')
        if filename is not None:
            filename.text = os.path.abspath('minio_data/bronze/2025/enemdu_personas_2025.csv').replace('\\', '/')
    if s_name == 'CSV Viviendas 2025':
        filename = step.find('filename')
        if filename is not None:
            filename.text = os.path.abspath('minio_data/bronze/2025/enemdu_vivienda_2025.csv').replace('\\', '/')

if excel_p is not None:
    root.remove(excel_p)
if excel_v is not None:
    root.remove(excel_v)

root.append(json_p)
root.append(json_v)

for hop in root.find('order').findall('hop'):
    if hop.find('from').text == 'Excel Personas 2024':
        hop.find('from').text = 'JSON Personas 2024'
    if hop.find('from').text == 'Excel Viviendas 2024':
        hop.find('from').text = 'JSON Viviendas 2024'

tree.write(ktr_path, encoding='utf-8', xml_declaration=True)
print("Pentaho reconfigurado exitosamente con MinIO.")
