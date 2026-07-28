import xml.etree.ElementTree as ET

ktr_file = 'etl_silver_maestro.ktr'
tree = ET.parse(ktr_file)
root = tree.getroot()

# Encontrar los hops
order_node = root.find('order')
hop_to_modify = None
for hop in order_node.findall('hop'):
    if hop.find('from').text == 'Merge Join (Vivienda + Jefe)' and hop.find('to').text == 'Output PostgreSQL Silver':
        hop_to_modify = hop
        break

if hop_to_modify is not None:
    # Modificar el hop existente
    hop_to_modify.find('to').text = 'Traduccion Diccionarios'
    
    # Crear un nuevo hop
    new_hop = ET.Element('hop')
    from_node = ET.SubElement(new_hop, 'from')
    from_node.text = 'Traduccion Diccionarios'
    to_node = ET.SubElement(new_hop, 'to')
    to_node.text = 'Output PostgreSQL Silver'
    enabled_node = ET.SubElement(new_hop, 'enabled')
    enabled_node.text = 'Y'
    order_node.append(new_hop)

# Crear el paso de JavaScript
js_step = ET.Element('step')
name_node = ET.SubElement(js_step, 'name')
name_node.text = 'Traduccion Diccionarios'
type_node = ET.SubElement(js_step, 'type')
type_node.text = 'ScriptValueMod'

# Dummy tags
ET.SubElement(js_step, 'description')
dist_node = ET.SubElement(js_step, 'distribute')
dist_node.text = 'Y'
ET.SubElement(js_step, 'custom_distribution')
copies_node = ET.SubElement(js_step, 'copies')
copies_node.text = '1'
part_node = ET.SubElement(js_step, 'partitioning')
method_node = ET.SubElement(part_node, 'method')
method_node.text = 'none'
ET.SubElement(part_node, 'schema_name')
compat_node = ET.SubElement(js_step, 'compatible')
compat_node.text = 'N'
opt_node = ET.SubElement(js_step, 'optimizationLevel')
opt_node.text = '9'

# Scripts
jsScripts = ET.SubElement(js_step, 'jsScripts')
jsScript = ET.SubElement(jsScripts, 'jsScript')
ET.SubElement(jsScript, 'jsScript_type').text = '0'
ET.SubElement(jsScript, 'jsScript_name').text = 'Script 1'
script_code = """
var dem_sexo = "Desconocido";
if (p02 == 1) dem_sexo = "Hombre";
else if (p02 == 2) dem_sexo = "Mujer";

var dem_estado_civil = "Desconocido";
if (p06 == 1) dem_estado_civil = "Unido";
else if (p06 == 2) dem_estado_civil = "Casado";
else if (p06 == 3) dem_estado_civil = "Divorciado";
else if (p06 == 4) dem_estado_civil = "Viudo";
else if (p06 == 5) dem_estado_civil = "Separado";
else if (p06 == 6) dem_estado_civil = "Soltero";

var dem_nivel_instruccion = "Desconocido";
if (p10a == 1) dem_nivel_instruccion = "Ninguno";
else if (p10a == 2) dem_nivel_instruccion = "Centro de alfabetización";
else if (p10a == 3) dem_nivel_instruccion = "Primaria";
else if (p10a == 4) dem_nivel_instruccion = "Secundaria";
else if (p10a == 5) dem_nivel_instruccion = "Educación básica";
else if (p10a == 6) dem_nivel_instruccion = "Bachillerato";
else if (p10a == 7) dem_nivel_instruccion = "Postbachillerato";
else if (p10a == 8) dem_nivel_instruccion = "Superior no universitaria";
else if (p10a == 9) dem_nivel_instruccion = "Superior universitaria";
else if (p10a == 10) dem_nivel_instruccion = "Postgrado";

var dem_etnia = "Otro";
if (p15 == 1) dem_etnia = "Indígena";
else if (p15 == 2) dem_etnia = "Afroecuatoriano";
else if (p15 == 3) dem_etnia = "Negro";
else if (p15 == 4) dem_etnia = "Mulato";
else if (p15 == 5) dem_etnia = "Montubio";
else if (p15 == 6) dem_etnia = "Mestizo";
else if (p15 == 7) dem_etnia = "Blanco";

var geo_area = "Desconocido";
if (area == 1) geo_area = "Urbana";
else if (area == 2) geo_area = "Rural";
"""
ET.SubElement(jsScript, 'jsScript_script').text = script_code

# Fields
fields = ET.SubElement(js_step, 'fields')
def add_field(name):
    field = ET.SubElement(fields, 'field')
    ET.SubElement(field, 'name').text = name
    ET.SubElement(field, 'rename').text = name
    ET.SubElement(field, 'type').text = 'String'
    ET.SubElement(field, 'length').text = '-1'
    ET.SubElement(field, 'precision').text = '-1'
    ET.SubElement(field, 'replace').text = 'N'

add_field('dem_sexo')
add_field('dem_estado_civil')
add_field('dem_nivel_instruccion')
add_field('dem_etnia')
add_field('geo_area')

# GUI
gui_node = ET.SubElement(js_step, 'GUI')
ET.SubElement(gui_node, 'xloc').text = '550'
ET.SubElement(gui_node, 'yloc').text = '250'
ET.SubElement(gui_node, 'draw').text = 'Y'

root.append(js_step)

tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
print("Se inyecto la caja Modified JavaScript Value a etl_silver_maestro.ktr")
