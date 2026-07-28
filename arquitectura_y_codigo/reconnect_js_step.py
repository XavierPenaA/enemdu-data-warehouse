import xml.etree.ElementTree as ET

tree = ET.parse('etl_silver_maestro.ktr')
root = tree.getroot()
order_node = root.find('order')

# 1. Encontrar y modificar el hop Merge Join -> Output PostgreSQL Silver
fixed = False
for hop in order_node.findall('hop'):
    from_text = hop.find('from').text
    to_text = hop.find('to').text
    if from_text == 'Merge Join' and to_text == 'Output PostgreSQL Silver':
        hop.find('to').text = 'Traduccion Diccionarios'
        fixed = True
        print("Hop modificado: Merge Join -> Traduccion Diccionarios")
        break

if not fixed:
    print("ERROR: No se encontro el hop Merge Join -> Output PostgreSQL Silver")
    # Mostrar todos los hops para debug
    for hop in order_node.findall('hop'):
        print(f"  {hop.find('from').text} -> {hop.find('to').text}")
else:
    # 2. Agregar el nuevo hop Traduccion Diccionarios -> Output PostgreSQL Silver
    new_hop = ET.SubElement(order_node, 'hop')
    ET.SubElement(new_hop, 'from').text = 'Traduccion Diccionarios'
    ET.SubElement(new_hop, 'to').text = 'Output PostgreSQL Silver'
    ET.SubElement(new_hop, 'enabled').text = 'Y'
    print("Hop agregado: Traduccion Diccionarios -> Output PostgreSQL Silver")
    
    tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
    print("\nConexion completa del flujo:")
    print("  Merge Join -> Traduccion Diccionarios -> Output PostgreSQL Silver")
    print("\nGuardado OK.")
