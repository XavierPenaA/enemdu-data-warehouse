"""
Agrega un segundo flujo paralelo en etl_silver_maestro.ktr:
- Toma TODAS las personas (sin filtro p04) de 'Unificar Personas'
- Les aplica limpieza JS (laboral)
- Las guarda en 'enemdu_silver_personas' para fact_estadisticas_laborales
"""
import xml.etree.ElementTree as ET

tree = ET.parse('etl_silver_maestro.ktr')
root = tree.getroot()

# ============================================================
# 1. Cambiar 'Unificar Personas' a modo COPIA (no round-robin)
#    Asi envia las filas a TODOS los hops de salida
# ============================================================
for step in root.findall('step'):
    if step.find('name').text == 'Unificar Personas':
        step.find('distribute').text = 'N'
        print("Unificar Personas cambiado a modo COPIA (broadcast)")
        break

# ============================================================
# 2. Agregar hop: Unificar Personas → JS Limpieza Laboral
# ============================================================
order_node = root.find('order')
hop1 = ET.SubElement(order_node, 'hop')
ET.SubElement(hop1, 'from').text = 'Unificar Personas'
ET.SubElement(hop1, 'to').text = 'JS Limpieza Laboral'
ET.SubElement(hop1, 'enabled').text = 'Y'

# ============================================================
# 3. Agregar hop: JS Limpieza Laboral → Output Silver Personas
# ============================================================
hop2 = ET.SubElement(order_node, 'hop')
ET.SubElement(hop2, 'from').text = 'JS Limpieza Laboral'
ET.SubElement(hop2, 'to').text = 'Output Silver Personas'
ET.SubElement(hop2, 'enabled').text = 'Y'

# ============================================================
# 4. Crear el paso JavaScript de limpieza LABORAL (solo personas)
# ============================================================
js_laboral = """
// === LIMPIEZA CAMPOS NUMERICOS (solo laborales, sin vi_*) ===
var p02_val = (p02 == null || String(p02).trim() == '') ? 0 : parseInt(String(p02).trim());
var p03_val = (p03 == null || String(p03).trim() == '') ? 0 : parseInt(String(p03).trim());
var p06_val = (p06 == null || String(p06).trim() == '') ? 0 : parseInt(String(p06).trim());
var p10a_val = (p10a == null || String(p10a).trim() == '') ? 0 : parseInt(String(p10a).trim());
var p15_val = (p15 == null || String(p15).trim() == '') ? 0 : parseInt(String(p15).trim());
var p24_val = (p24 == null || String(p24).trim() == '') ? 0 : parseFloat(String(p24).trim().replace(',','.'));
var p33_val = (p33 == null || String(p33).trim() == '') ? 0 : parseFloat(String(p33).trim().replace(',','.'));
var p42_val = (p42 == null || String(p42).trim() == '') ? 0 : parseInt(String(p42).trim());
var area_val = (area == null || String(area).trim() == '') ? 0 : parseInt(String(area).trim());
var condact_val = (condact == null || String(condact).trim() == '') ? 0 : parseInt(String(condact).trim());
var empleo_val = (empleo == null || String(empleo).trim() == '') ? 0 : parseInt(String(empleo).trim());
var desempleo_val = (desempleo == null || String(desempleo).trim() == '') ? 0 : parseInt(String(desempleo).trim());
var secemp_val = (secemp == null || String(secemp).trim() == '') ? 0 : parseInt(String(secemp).trim());
var fexp_val = (fexp == null) ? 0 : parseFloat(String(fexp).trim().replace(',','.'));
if (isNaN(fexp_val)) fexp_val = 0;
var ingrl_val = (ingrl == null) ? 0 : parseFloat(String(ingrl).trim().replace(',','.'));
if (isNaN(ingrl_val)) ingrl_val = 0;

// Periodo
var periodo_str = (periodo == null) ? '' : String(periodo).trim();
var periodo_ok = (periodo_str.length == 6 && !isNaN(parseInt(periodo_str))) ? periodo_str : null;
var anio_ok = (periodo_ok != null) ? parseInt(periodo_ok.substring(0,4)) : null;

// === DICCIONARIOS ===
var dem_sexo = (p02_val==1)?'Hombre':(p02_val==2)?'Mujer':'Desconocido';

var dem_estado_civil = 'Desconocido';
if (p06_val==1) dem_estado_civil='Unido';
else if (p06_val==2) dem_estado_civil='Casado';
else if (p06_val==3) dem_estado_civil='Divorciado';
else if (p06_val==4) dem_estado_civil='Viudo';
else if (p06_val==5) dem_estado_civil='Separado';
else if (p06_val==6) dem_estado_civil='Soltero';

var dem_nivel = 'Desconocido';
if (p10a_val==1) dem_nivel='Ninguno';
else if (p10a_val==2) dem_nivel='Alfabetizacion';
else if (p10a_val==3) dem_nivel='Primaria';
else if (p10a_val==4) dem_nivel='Secundaria';
else if (p10a_val==5) dem_nivel='Educacion basica';
else if (p10a_val==6) dem_nivel='Bachillerato';
else if (p10a_val==7) dem_nivel='Postbachillerato';
else if (p10a_val==8) dem_nivel='Superior no universitaria';
else if (p10a_val==9) dem_nivel='Superior universitaria';
else if (p10a_val==10) dem_nivel='Postgrado';

var dem_etnia = 'Otro';
if (p15_val==1) dem_etnia='Indigena';
else if (p15_val==2) dem_etnia='Afroecuatoriano';
else if (p15_val==3) dem_etnia='Negro';
else if (p15_val==4) dem_etnia='Mulato';
else if (p15_val==5) dem_etnia='Montubio';
else if (p15_val==6) dem_etnia='Mestizo';
else if (p15_val==7) dem_etnia='Blanco';

var rango_edad = 'Desconocido';
if (p03_val > 0) {
  if (p03_val < 15) rango_edad='Menores de 15';
  else if (p03_val < 25) rango_edad='15-24 anos';
  else if (p03_val < 40) rango_edad='25-39 anos';
  else if (p03_val < 65) rango_edad='40-64 anos';
  else rango_edad='65 anos y mas';
}

var geo_area = (area_val==1)?'Urbana':(area_val==2)?'Rural':'Desconocido';

var condact_label = 'Inactivo';
if (condact_val==1) condact_label='Empleo Adecuado';
else if (condact_val==2) condact_label='Subempleo por horas';
else if (condact_val==3) condact_label='Subempleo por ingresos';
else if (condact_val==4) condact_label='Otro empleo inadecuado';
else if (condact_val==5) condact_label='Empleo no remunerado';
else if (condact_val==6) condact_label='Empleo no clasificado';
else if (condact_val==7) condact_label='Desempleo abierto';
else if (condact_val==8) condact_label='Desempleo oculto';
else if (condact_val==9) condact_label='Inactivo';

var sit_empleo = 'No en PEA';
if (empleo_val==1) sit_empleo='Empleado adecuado';
else if (empleo_val==2) sit_empleo='Subempleado';
else if (empleo_val==3) sit_empleo='Otro empleo inadecuado';

var sit_desempleo = 'No desempleado';
if (desempleo_val==1) sit_desempleo='Desempleado abierto';
else if (desempleo_val==2) sit_desempleo='Desempleado oculto';

var sector_empleo = (secemp_val==1)?'Formal':(secemp_val==2)?'Informal':'No aplica';

var cat_ocupacional = 'No aplica';
if (p42_val==1) cat_ocupacional='Empleado gobierno';
else if (p42_val==2) cat_ocupacional='Empleado privado';
else if (p42_val==3) cat_ocupacional='Jornalero/peon';
else if (p42_val==4) cat_ocupacional='Patrono';
else if (p42_val==5) cat_ocupacional='Socio activo';
else if (p42_val==6) cat_ocupacional='Cuenta propia';
else if (p42_val==7) cat_ocupacional='Trabajador no remunerado';
else if (p42_val==8) cat_ocupacional='Empleado domestico';

var prov_str = (prov == null || String(prov).trim() == '') ? '00' : String(prov).trim().padStart(2,'0');
var provincia_label = 'Desconocido';
if (prov_str=='01') provincia_label='Azuay';
else if (prov_str=='02') provincia_label='Bolivar';
else if (prov_str=='03') provincia_label='Canar';
else if (prov_str=='04') provincia_label='Carchi';
else if (prov_str=='05') provincia_label='Cotopaxi';
else if (prov_str=='06') provincia_label='Chimborazo';
else if (prov_str=='07') provincia_label='El Oro';
else if (prov_str=='08') provincia_label='Esmeraldas';
else if (prov_str=='09') provincia_label='Guayas';
else if (prov_str=='10') provincia_label='Imbabura';
else if (prov_str=='11') provincia_label='Loja';
else if (prov_str=='12') provincia_label='Los Rios';
else if (prov_str=='13') provincia_label='Manabi';
else if (prov_str=='14') provincia_label='Morona Santiago';
else if (prov_str=='15') provincia_label='Napo';
else if (prov_str=='16') provincia_label='Pastaza';
else if (prov_str=='17') provincia_label='Pichincha';
else if (prov_str=='18') provincia_label='Tungurahua';
else if (prov_str=='19') provincia_label='Zamora Chinchipe';
else if (prov_str=='20') provincia_label='Galapagos';
else if (prov_str=='21') provincia_label='Sucumbios';
else if (prov_str=='22') provincia_label='Orellana';
else if (prov_str=='23') provincia_label='Santo Domingo';
else if (prov_str=='24') provincia_label='Santa Elena';
"""

# Crear paso JS
js_step = ET.Element('step')
ET.SubElement(js_step, 'name').text = 'JS Limpieza Laboral'
ET.SubElement(js_step, 'type').text = 'ScriptValueMod'
ET.SubElement(js_step, 'description')
ET.SubElement(js_step, 'distribute').text = 'Y'
ET.SubElement(js_step, 'custom_distribution')
ET.SubElement(js_step, 'copies').text = '1'
part = ET.SubElement(js_step, 'partitioning')
ET.SubElement(part, 'method').text = 'none'
ET.SubElement(part, 'schema_name')
ET.SubElement(js_step, 'compatible').text = 'N'
ET.SubElement(js_step, 'optimizationLevel').text = '9'

jsScripts = ET.SubElement(js_step, 'jsScripts')
jsScript = ET.SubElement(jsScripts, 'jsScript')
ET.SubElement(jsScript, 'jsScript_type').text = '0'
ET.SubElement(jsScript, 'jsScript_name').text = 'Script 1'
ET.SubElement(jsScript, 'jsScript_script').text = js_laboral

fields = ET.SubElement(js_step, 'fields')
output_vars = [
    ('periodo_ok','String'), ('anio_ok','Integer'),
    ('p02_val','Integer'), ('p03_val','Integer'), ('p06_val','Integer'),
    ('p10a_val','Integer'), ('p15_val','Integer'), ('p24_val','Number'),
    ('p33_val','Number'), ('p42_val','Integer'), ('area_val','Integer'),
    ('condact_val','Integer'), ('empleo_val','Integer'), ('desempleo_val','Integer'),
    ('secemp_val','Integer'), ('fexp_val','Number'), ('ingrl_val','Number'),
    ('dem_sexo','String'), ('dem_estado_civil','String'), ('dem_nivel','String'),
    ('dem_etnia','String'), ('rango_edad','String'), ('geo_area','String'),
    ('condact_label','String'), ('sit_empleo','String'), ('sit_desempleo','String'),
    ('sector_empleo','String'), ('cat_ocupacional','String'), ('provincia_label','String'),
]
for nombre, tipo in output_vars:
    f = ET.SubElement(fields, 'field')
    ET.SubElement(f, 'name').text = nombre
    ET.SubElement(f, 'rename').text = nombre
    ET.SubElement(f, 'type').text = tipo
    ET.SubElement(f, 'length').text = '-1'
    ET.SubElement(f, 'precision').text = '-1'
    ET.SubElement(f, 'replace').text = 'N'

gui = ET.SubElement(js_step, 'GUI')
ET.SubElement(gui, 'xloc').text = '200'
ET.SubElement(gui, 'yloc').text = '450'
ET.SubElement(gui, 'draw').text = 'Y'

root.append(js_step)
print(f"Paso 'JS Limpieza Laboral' creado con {len(output_vars)} variables")

# ============================================================
# 5. Crear el paso TableOutput para Silver Personas
# ============================================================
table_step = ET.Element('step')
ET.SubElement(table_step, 'name').text = 'Output Silver Personas'
ET.SubElement(table_step, 'type').text = 'TableOutput'
ET.SubElement(table_step, 'description')
ET.SubElement(table_step, 'distribute').text = 'Y'
ET.SubElement(table_step, 'custom_distribution')
ET.SubElement(table_step, 'copies').text = '1'
part2 = ET.SubElement(table_step, 'partitioning')
ET.SubElement(part2, 'method').text = 'none'
ET.SubElement(part2, 'schema_name')

# Conexion a la misma BD
ET.SubElement(table_step, 'connection').text = 'postgres_dw'
ET.SubElement(table_step, 'schema')
ET.SubElement(table_step, 'table').text = 'enemdu_silver_personas'
ET.SubElement(table_step, 'commit').text = '1000'
ET.SubElement(table_step, 'truncate').text = 'Y'
ET.SubElement(table_step, 'ignore_errors').text = 'N'
ET.SubElement(table_step, 'use_batch').text = 'Y'
ET.SubElement(table_step, 'specify_fields').text = 'Y'
ET.SubElement(table_step, 'partitioning_enabled').text = 'N'
ET.SubElement(table_step, 'partitioning_field')
ET.SubElement(table_step, 'partitioning_daily').text = 'N'
ET.SubElement(table_step, 'partitioning_monthly').text = 'Y'
ET.SubElement(table_step, 'tablename_in_field').text = 'N'
ET.SubElement(table_step, 'tablename_field')
ET.SubElement(table_step, 'tablename_in_table').text = 'Y'
ET.SubElement(table_step, 'return_keys').text = 'N'
ET.SubElement(table_step, 'return_field')

# Campos a guardar
campos_personas = [
    ('id_persona','id_persona'), ('id_hogar','id_hogar'),
    ('ciudad','ciudad'), ('estrato','estrato'), ('prov','prov'),
    ('rama1','rama1'), ('grupo1','grupo1'),
    ('periodo_ok','periodo'), ('anio_ok','anio'),
    ('area_val','area'), ('p02_val','p02'), ('p03_val','edad'),
    ('p06_val','p06'), ('p10a_val','p10a'), ('p15_val','p15'),
    ('p24_val','p24'), ('p33_val','p33'), ('p42_val','p42'),
    ('condact_val','condact'), ('empleo_val','empleo'),
    ('desempleo_val','desempleo'), ('secemp_val','secemp'),
    ('fexp_val','fexp'), ('ingrl_val','ingrl'),
    ('dem_sexo','dem_sexo'), ('dem_estado_civil','dem_estado_civil'),
    ('dem_nivel','dem_nivel_instruccion'), ('dem_etnia','dem_etnia'),
    ('rango_edad','rango_edad'), ('geo_area','geo_area'),
    ('condact_label','condact_label'), ('sit_empleo','sit_empleo'),
    ('sit_desempleo','sit_desempleo'), ('sector_empleo','sector_empleo'),
    ('cat_ocupacional','cat_ocupacional'), ('provincia_label','provincia'),
]
fields_out = ET.SubElement(table_step, 'fields')
for stream, col in campos_personas:
    f = ET.SubElement(fields_out, 'field')
    ET.SubElement(f, 'column_name').text = col
    ET.SubElement(f, 'stream_name').text = stream

gui2 = ET.SubElement(table_step, 'GUI')
ET.SubElement(gui2, 'xloc').text = '400'
ET.SubElement(gui2, 'yloc').text = '450'
ET.SubElement(gui2, 'draw').text = 'Y'

root.append(table_step)
print(f"Paso 'Output Silver Personas' creado con {len(campos_personas)} columnas")

tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
print("\nKTR guardado correctamente!")
print("\nFLUJO COMPLETO:")
print("  FLUJO 1 (Vivienda):")
print("    Unificar Personas → Filter Jefes(p04=1) → Merge Join → Traduccion Diccionarios → Output PostgreSQL Silver")
print("  FLUJO 2 (Laboral - NUEVO):")
print("    Unificar Personas → JS Limpieza Laboral → Output Silver Personas")
