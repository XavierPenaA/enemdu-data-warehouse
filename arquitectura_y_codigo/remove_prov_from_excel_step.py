import xml.etree.ElementTree as ET

def remove_prov():
    print("Reading etl_silver_maestro.ktr...")
    tree = ET.parse('etl_silver_maestro.ktr')
    root = tree.getroot()
    
    step = [s for s in root.findall('step') if s.find('name').text == 'Excel Personas 2026'][0]
    fields = step.find('fields')
    prov_field = [f for f in fields.findall('field') if f.find('name').text == 'prov']
    if prov_field:
        fields.remove(prov_field[0])
        print("Removed prov field from Excel Personas 2026!")
    else:
        print("prov field not found in Excel Personas 2026.")
        
    tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
    print("Done!")

if __name__ == "__main__":
    remove_prov()
