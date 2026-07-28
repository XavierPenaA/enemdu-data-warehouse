import xml.etree.ElementTree as ET

def insert_js_step():
    print("Reading etl_silver_maestro.ktr...")
    tree = ET.parse('etl_silver_maestro.ktr')
    root = tree.getroot()
    
    # 1. Update order/hop
    print("Updating hops...")
    order_node = root.find('order')
    hop_to_remove = None
    for hop in order_node.findall('hop'):
        from_node = hop.find('from').text
        to_node = hop.find('to').text
        if from_node == 'Excel Personas 2026' and to_node == 'SV DB Personas 2026':
            hop_to_remove = hop
            break
            
    if hop_to_remove is not None:
        order_node.remove(hop_to_remove)
        
        # Add new hops
        hop1 = ET.SubElement(order_node, 'hop')
        ET.SubElement(hop1, 'from').text = 'Excel Personas 2026'
        ET.SubElement(hop1, 'to').text = 'Calcula Prov 2026'
        ET.SubElement(hop1, 'enabled').text = 'Y'
        
        hop2 = ET.SubElement(order_node, 'hop')
        ET.SubElement(hop2, 'from').text = 'Calcula Prov 2026'
        ET.SubElement(hop2, 'to').text = 'SV DB Personas 2026'
        ET.SubElement(hop2, 'enabled').text = 'Y'
        print("Hops updated successfully.")
    else:
        print("Target hop not found or already modified.")
        
    # 2. Add the Calcula Prov 2026 step
    # Check if step already exists
    exists = False
    for step in root.findall('step'):
        if step.find('name').text == 'Calcula Prov 2026':
            exists = True
            break
            
    if not exists:
        print("Adding Calcula Prov 2026 step...")
        step = ET.SubElement(root, 'step')
        ET.SubElement(step, 'name').text = 'Calcula Prov 2026'
        ET.SubElement(step, 'type').text = 'ScriptValueMod'
        ET.SubElement(step, 'description')
        ET.SubElement(step, 'distribute').text = 'Y'
        ET.SubElement(step, 'custom_distribution')
        ET.SubElement(step, 'copies').text = '1'
        
        part = ET.SubElement(step, 'partitioning')
        ET.SubElement(part, 'method').text = 'none'
        ET.SubElement(part, 'schema_name')
        
        ET.SubElement(step, 'compatible').text = 'N'
        ET.SubElement(step, 'optimizationLevel').text = '9'
        
        scripts = ET.SubElement(step, 'jsScripts')
        script = ET.SubElement(scripts, 'jsScript')
        ET.SubElement(script, 'jsScript_type').text = '0'
        ET.SubElement(script, 'jsScript_name').text = 'Script 1'
        ET.SubElement(script, 'jsScript_script').text = """
var prov = "";
if (ciudad != null && String(ciudad).trim() != "") {
    var c_str = String(ciudad).split(".")[0];
    while (c_str.length < 6) {
        c_str = "0" + c_str;
    }
    prov = c_str.substring(0, 2);
}
"""
        fields = ET.SubElement(step, 'fields')
        f = ET.SubElement(fields, 'field')
        ET.SubElement(f, 'name').text = 'prov'
        ET.SubElement(f, 'rename').text = 'prov'
        ET.SubElement(f, 'type').text = 'String'
        ET.SubElement(f, 'length').text = '-1'
        ET.SubElement(f, 'precision').text = '-1'
        ET.SubElement(f, 'replace').text = 'N'
        
        ET.SubElement(step, 'attributes')
        ET.SubElement(step, 'cluster_schema')
        ET.SubElement(step, 'remotesteps')
        
        gui = ET.SubElement(step, 'GUI')
        ET.SubElement(gui, 'xloc').text = '200'
        ET.SubElement(gui, 'yloc').text = '200'
        ET.SubElement(gui, 'draw').text = 'Y'
        print("Step added successfully.")
    else:
        print("Step already exists.")
        
    tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
    print("Done!")

if __name__ == "__main__":
    insert_js_step()
