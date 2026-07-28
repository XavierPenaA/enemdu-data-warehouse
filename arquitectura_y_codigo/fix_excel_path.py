import xml.etree.ElementTree as ET
import os

tree = ET.parse('etl_silver_maestro.ktr')
root = tree.getroot()

base_path = os.path.abspath('minio_data/bronze/2026')

for step in root.findall('step'):
    if step.find('type').text == 'ExcelInput':
        file_node = step.find('file')
        if file_node is not None:
            for name_node in file_node.findall('name'):
                if 'enemdu_personas_2026' in name_node.text:
                    name_node.text = os.path.join(base_path, 'enemdu_personas_2026.xlsx').replace('\\', '/')
                elif 'enemdu_vivienda_2026' in name_node.text:
                    name_node.text = os.path.join(base_path, 'enemdu_vivienda_2026.xlsx').replace('\\', '/')

tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
print("Archivos Excel mapeados a ruta local absoluta!")
