"""
Rebuild COMPLETO de etl_silver_maestro.ktr con todos los fixes correctos de calidad:
1. Rutas relativas y robustas con variables de Pentaho para 2026:
   - Excel Personas 2026: ${Internal.Entry.Current.Directory}/minio_data/bronze/2026/enemdu_personas_2026.xlsx
   - Excel Viviendas 2026: ${Internal.Entry.Current.Directory}/minio_data/bronze/2026/enemdu_vivienda_2026.xlsx
   - Ambos con file_required = Y para fallar explícitamente en Spoon si hay error.
2. SelectValues de Viviendas (2024, 2025, 2026):
   - Agrega los campos de infraestructura vi07b, vi08, vi101, vi13 a la selección básica.
   - Esto evita que los diccionarios de cocina, cocina-combustible, medidor de agua y basura queden como "Desconocido".
3. Calcula Prov (2026):
   - Restaura el paso 'Calcula Prov' entre Excel Personas 2026 y SV DB Personas 2026.
   - Calcula prov desde ciudad de manera robusta.
   - Asegura prov en sección básica de SV DB Personas 2026 (y sin duplicar en meta).
4. Traduccion Diccionarios (JS):
   - Script JS completo con todas las traducciones demográficas, laborales, de provincia y de infraestructura.
   - Declaración de campos de salida en el JS.
5. Merge Join:
   - INNER Join por id_hogar + periodo para evitar cruces incorrectos entre meses.
6. Mapeo de campos de salida:
   - Output PostgreSQL Silver (consolidado): Mapea todas las columnas. Truncate activado.
   - Output Silver Personas: Mapea todas las columnas de personas incluyendo 'prov' (stream_name='prov'). Truncate activado.
"""
import xml.etree.ElementTree as ET
import shutil
from datetime import datetime

ORIGINAL = 'etl_silver_maestro.ktr.bak_20260614_125136'
KTR = 'etl_silver_maestro.ktr'

# 1. Crear backup del KTR actual antes de sobreescribir
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(KTR, f'etl_silver_maestro.ktr.bak_{ts}')
print(f"Backup del KTR actual creado en: etl_silver_maestro.ktr.bak_{ts}")

# 2. Restaurar desde el backup original limpio
shutil.copy2(ORIGINAL, KTR)
print(f"Restaurado KTR original limpio de: {ORIGINAL}")

tree = ET.parse(KTR)
root = tree.getroot()
order = root.find('order')

# ====================================================================
# [FIX 1] Rutas relativas con variables y file_required = Y para 2026
# ====================================================================
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'Excel Personas 2026':
        file_node = step.find('file')
        if file_node is not None:
            name_node = file_node.find('name')
            if name_node is not None:
                name_node.text = '${Internal.Entry.Current.Directory}/minio_data/bronze/2026/enemdu_personas_2026.xlsx'
            freq_node = file_node.find('file_required')
            if freq_node is None:
                freq_node = ET.SubElement(file_node, 'file_required')
            freq_node.text = 'Y'
        print("  - Excel Personas 2026: Actualizado a ruta relativa y file_required = Y")

    elif name_el is not None and name_el.text == 'Excel Viviendas 2026':
        file_node = step.find('file')
        if file_node is not None:
            name_node = file_node.find('name')
            if name_node is not None:
                name_node.text = '${Internal.Entry.Current.Directory}/minio_data/bronze/2026/enemdu_vivienda_2026.xlsx'
            freq_node = file_node.find('file_required')
            if freq_node is None:
                freq_node = ET.SubElement(file_node, 'file_required')
            freq_node.text = 'Y'
        print("  - Excel Viviendas 2026: Actualizado a ruta relativa y file_required = Y")

# ====================================================================
# [FIX 2] SelectValues Viviendas (2024, 2025, 2026) - agregar vi07b, vi08, vi101, vi13
# ====================================================================
steps_viviendas = ['SV Excel Viviendas 2024', 'SV CSV Viviendas 2025', 'SV DB Viviendas 2026']
campos_infra = ['vi07b', 'vi08', 'vi101', 'vi13']

for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text in steps_viviendas:
        fields = step.find('fields')
        if fields is not None:
            # Obtener nombres ya seleccionados
            existing_fields = [f.find('name').text for f in fields.findall('field') if f.find('name') is not None]
            su = fields.find('select_unspecified')
            idx = list(fields).index(su) if su is not None else len(list(fields))
            
            for c in campos_infra:
                if c not in existing_fields:
                    new_f = ET.Element('field')
                    ET.SubElement(new_f, 'name').text = c
                    fields.insert(idx, new_f)
                    idx += 1
            print(f"  - {name_el.text}: Agregados campos de infraestructura {campos_infra}")

# ====================================================================
# [FIX 3] Calcula Prov (2026) y hops asociados
# ====================================================================
# Verificar si Calcula Prov existe, si no, crearlo
calcula_exists = any(step.find('name') is not None and step.find('name').text == 'Calcula Prov' for step in root.findall('step'))
if not calcula_exists:
    calcula_xml = """<step>
  <name>Calcula Prov</name>
  <type>ScriptValueMod</type>
  <description/>
  <distribute>Y</distribute>
  <custom_distribution/>
  <copies>1</copies>
  <partitioning><method>none</method><schema_name/></partitioning>
  <compatible>N</compatible>
  <optimizationLevel>9</optimizationLevel>
  <jsScripts>
    <jsScript>
      <jsScript_type>0</jsScript_type>
      <jsScript_name>Script 1</jsScript_name>
      <jsScript_script>var prov = "";
if (ciudad != null &amp;&amp; String(ciudad).trim() != "") {
    var c_str = String(ciudad).split(".")[0];
    while (c_str.length &lt; 6) { c_str = "0" + c_str; }
    prov = c_str.substring(0, 2);
}</jsScript_script>
    </jsScript>
  </jsScripts>
  <fields>
    <field><name>prov</name><rename>prov</rename><type>String</type><length>-1</length><precision>-1</precision><replace>N</replace></field>
  </fields>
  <attributes/>
  <cluster_schema/>
  <remotesteps><input/><output/></remotesteps>
  <GUI><xloc>200</xloc><yloc>240</yloc><draw>Y</draw></GUI>
</step>"""
    root.append(ET.fromstring(calcula_xml))
    print("  - Calcula Prov: Creado step")

# Limpiar hops viejos relacionados con 2026/Calcula Prov
for hop in list(order.findall('hop')):
    frm = hop.find('from')
    to = hop.find('to')
    if frm is None or to is None:
        continue
    # Quitar directos o viejos
    if frm.text == 'Excel Personas 2026' and to.text == 'SV DB Personas 2026':
        order.remove(hop)
    if 'Calcula Prov 2026' in frm.text or 'Calcula Prov 2026' in to.text:
        order.remove(hop)

# Agregar hops correctos
def add_hop(frm, to):
    existing = {(h.find('from').text, h.find('to').text) for h in order.findall('hop') if h.find('from') is not None and h.find('to') is not None}
    if (frm, to) not in existing:
        h = ET.SubElement(order, 'hop')
        ET.SubElement(h, 'from').text = frm
        ET.SubElement(h, 'to').text = to
        ET.SubElement(h, 'enabled').text = 'Y'
        print(f"  - Hop agregado: {frm} -> {to}")

add_hop('Excel Personas 2026', 'Calcula Prov')
add_hop('Calcula Prov', 'SV DB Personas 2026')

# Asegurar prov en sección básica de SV DB Personas 2026 (y quitar del meta)
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'SV DB Personas 2026':
        fields = step.find('fields')
        if fields is not None:
            # Quitar de la sección meta
            for f in list(fields.findall('field')):
                fname = f.find('name')
                ftype = f.find('type')
                if fname is not None and fname.text == 'prov' and ftype is not None:
                    fields.remove(f)
            
            # Asegurar en básica
            existing_fields = [f.find('name').text for f in fields.findall('field') if f.find('name') is not None and f.find('type') is None]
            if 'prov' not in existing_fields:
                su = fields.find('select_unspecified')
                idx = list(fields).index(su) if su is not None else len(list(fields))
                new_f = ET.Element('field')
                ET.SubElement(new_f, 'name').text = 'prov'
                fields.insert(idx, new_f)
            print("  - SV DB Personas 2026: prov asegurado en sección básica sin duplicados")

# ====================================================================
# [FIX 4] Traduccion Diccionarios (JS) y declaración de variables
# ====================================================================
js_code = """
// ===== LIMPIAR CAMPOS NUMERICOS =====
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

// Decimales con coma a punto
var fexp_val = (fexp == null) ? 0 : parseFloat(String(fexp).trim().replace(',','.'));
if (isNaN(fexp_val)) fexp_val = 0;
var ingrl_val = (ingrl == null) ? 0 : parseFloat(String(ingrl).trim().replace(',','.'));
if (isNaN(ingrl_val)) ingrl_val = 0;

// Vivienda numericos
var vi06_val = (vi06 == null || String(vi06).trim() == '') ? 0 : parseInt(String(vi06).trim());
var vi07_val = (vi07 == null || String(vi07).trim() == '') ? 0 : parseInt(String(vi07).trim());
var vi01_val = (vi01 == null || String(vi01).trim() == '') ? 0 : parseInt(String(vi01).trim());
var vi02_val = (vi02 == null || String(vi02).trim() == '') ? 0 : parseInt(String(vi02).trim());
var vi03a_val = (vi03a == null || String(vi03a).trim() == '') ? 0 : parseInt(String(vi03a).trim());
var vi04a_val = (vi04a == null || String(vi04a).trim() == '') ? 0 : parseInt(String(vi04a).trim());
var vi07b_val = (vi07b == null || String(vi07b).trim() == '') ? 0 : parseInt(String(vi07b).trim());
var vi08_val = (vi08 == null || String(vi08).trim() == '') ? 0 : parseInt(String(vi08).trim());
var vi09_val = (vi09 == null || String(vi09).trim() == '') ? 0 : parseInt(String(vi09).trim());
var vi10_val = (vi10 == null || String(vi10).trim() == '') ? 0 : parseInt(String(vi10).trim());
var vi11_val = (vi11 == null || String(vi11).trim() == '') ? 0 : parseInt(String(vi11).trim());
var vi12_val = (vi12 == null || String(vi12).trim() == '') ? 0 : parseInt(String(vi12).trim());
var vi13_val = (vi13 == null || String(vi13).trim() == '') ? 0 : parseInt(String(vi13).trim());
var vi14_val = (vi14 == null || String(vi14).trim() == '') ? 0 : parseInt(String(vi14).trim());
var vi10_101 = (vi101 == null || String(vi101).trim() == '') ? 0 : parseInt(String(vi101).trim());

// Periodo: solo YYYYMM de 6 digitos
var periodo_str = (periodo == null) ? '' : String(periodo).trim();
var periodo_ok = (periodo_str.length == 6 && !isNaN(parseInt(periodo_str))) ? periodo_str : null;
var anio_ok = (periodo_ok != null) ? parseInt(periodo_ok.substring(0,4)) : null;

// ===== DICCIONARIO: DEMOGRAFIA =====
var dem_sexo = (p02_val == 1) ? 'Hombre' : (p02_val == 2) ? 'Mujer' : 'Desconocido';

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

// ===== DICCIONARIO: LABORAL =====
var geo_area = (area_val == 1) ? 'Urbana' : (area_val == 2) ? 'Rural' : 'Desconocido';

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

var sector_empleo = (secemp_val==1) ? 'Formal' : (secemp_val==2) ? 'Informal' : 'No aplica';

var cat_ocupacional = 'No aplica';
if (p42_val==1) cat_ocupacional='Empleado gobierno';
else if (p42_val==2) cat_ocupacional='Empleado privado';
else if (p42_val==3) cat_ocupacional='Jornalero/peon';
else if (p42_val==4) cat_ocupacional='Patrono';
else if (p42_val==5) cat_ocupacional='Socio activo';
else if (p42_val==6) cat_ocupacional='Cuenta propia';
else if (p42_val==7) cat_ocupacional='Trabajador no remunerado';
else if (p42_val==8) cat_ocupacional='Empleado domestico';

// ===== DICCIONARIO: PROVINCIA =====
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

// ===== DICCIONARIO: INFRAESTRUCTURA VIVIENDA =====
var tipo_vivienda = 'Otro';
if (vi02_val==1) tipo_vivienda='Casa';
else if (vi02_val==2) tipo_vivienda='Departamento';
else if (vi02_val==3) tipo_vivienda='Cuarto inquilinato';
else if (vi02_val==4) tipo_vivienda='Choza';
else if (vi02_val==5) tipo_vivienda='Otro';

var via_acceso = 'Desconocido';
if (vi01_val==1) via_acceso='Calle';
else if (vi01_val==2) via_acceso='Camino';
else if (vi01_val==3) via_acceso='Camino de herradura';
else if (vi01_val==4) via_acceso='Sendero';
else if (vi01_val==5) via_acceso='Rio/Mar';

var mat_techo = 'Otro';
if (vi03a_val==1) mat_techo='Hormigon/losa';
else if (vi03a_val==2) mat_techo='Asbesto';
else if (vi03a_val==3) mat_techo='Zinc';
else if (vi03a_val==4) mat_techo='Teja';
else if (vi03a_val==5) mat_techo='Paja/hoja palma';
else if (vi03a_val==6) mat_techo='Otro';

var mat_piso = 'Otro';
if (vi04a_val==1) mat_piso='Duela/parquet';
else if (vi04a_val==2) mat_piso='Tabla/tablon';
else if (vi04a_val==3) mat_piso='Ceramica/baldosa';
else if (vi04a_val==4) mat_piso='Ladrillo';
else if (vi04a_val==5) mat_piso='Cemento';
else if (vi04a_val==6) mat_piso='Tierra';
else if (vi04a_val==7) mat_piso='Cana';
else if (vi04a_val==8) mat_piso='Otro';

var esp_cocina = 'Desconocido';
if (vi07b_val==1) esp_cocina='Cuarto exclusivo';
else if (vi07b_val==2) esp_cocina='Espacio dormitorio/comedor';
else if (vi07b_val==3) esp_cocina='Sin cocina';

var mat_cocinar = 'Desconocido';
if (vi08_val==1) mat_cocinar='Gas';
else if (vi08_val==2) mat_cocinar='Lena/carbon';
else if (vi08_val==3) mat_cocinar='Electricidad';
else if (vi08_val==4) mat_cocinar='Residuos vegetales/animales';
else if (vi08_val==5) mat_cocinar='No cocina';

var srv_higienico = 'Desconocido';
if (vi09_val==1) srv_higienico='Inodoro y alcantarillado';
else if (vi09_val==2) srv_higienico='Inodoro y pozo septico';
else if (vi09_val==3) srv_higienico='Inodoro y pozo ciego';
else if (vi09_val==4) srv_higienico='Letrina';
else if (vi09_val==5) srv_higienico='No tiene';

var fuente_agua = 'Desconocido';
if (vi10_val==1) fuente_agua='Red publica';
else if (vi10_val==2) fuente_agua='Pila/pileta publica';
else if (vi10_val==3) fuente_agua='Ojo de agua/vertiente';
else if (vi10_val==4) fuente_agua='Rio/quebrada';
else if (vi10_val==5) fuente_agua='Agua lluvia';
else if (vi10_val==6) fuente_agua='Carro repartidor';
else if (vi10_val==7) fuente_agua='Otro';

var medidor_agua = (vi10_101 == 1) ? 'Si' : 'No';

var srv_ducha = 'No tiene';
if (vi11_val==1) srv_ducha='Dentro de la vivienda';
else if (vi11_val==2) srv_ducha='Fuera de la vivienda';

var tipo_alumbrado = 'No tiene';
if (vi12_val==1) tipo_alumbrado='Red empresa electrica';
else if (vi12_val==2) tipo_alumbrado='Panel solar';
else if (vi12_val==3) tipo_alumbrado='Planta/generador';
else if (vi12_val==4) tipo_alumbrado='No tiene alumbrado';

var sistema_basura = 'Desconocido';
if (vi13_val==1) sistema_basura='Carro recolector';
else if (vi13_val==2) sistema_basura='Terreno baldio';
else if (vi13_val==3) sistema_basura='Quema';
else if (vi13_val==4) sistema_basura='Entierra';
else if (vi13_val==5) sistema_basura='Arroja al rio';
else if (vi13_val==6) sistema_basura='Otro';

var tenencia_vivienda = 'Otro';
if (vi14_val==1) tenencia_vivienda='Propia totalmente pagada';
else if (vi14_val==2) tenencia_vivienda='Propia pagandose';
else if (vi14_val==3) tenencia_vivienda='Arrendada';
else if (vi14_val==4) tenencia_vivienda='Prestada/cedida';
else if (vi14_val==5) tenencia_vivienda='Por servicios';
else if (vi14_val==6) tenencia_vivienda='Otra';
"""

nuevas_variables_js = [
    ('periodo_ok', 'String'), ('anio_ok', 'Integer'),
    ('p02_val', 'Integer'), ('p03_val', 'Integer'), ('p06_val', 'Integer'),
    ('p10a_val', 'Integer'), ('p15_val', 'Integer'), ('p24_val', 'Number'),
    ('p33_val', 'Number'), ('p42_val', 'Integer'),
    ('condact_val', 'Integer'), ('empleo_val', 'Integer'), ('desempleo_val', 'Integer'),
    ('secemp_val', 'Integer'), ('area_val', 'Integer'),
    ('fexp_val', 'Number'), ('ingrl_val', 'Number'),
    ('vi06_val', 'Integer'), ('vi07_val', 'Integer'),
    # Labels
    ('dem_sexo', 'String'), ('dem_estado_civil', 'String'), ('dem_nivel', 'String'),
    ('dem_etnia', 'String'), ('rango_edad', 'String'), ('geo_area', 'String'),
    ('condact_label', 'String'), ('sit_empleo', 'String'), ('sit_desempleo', 'String'),
    ('sector_empleo', 'String'), ('cat_ocupacional', 'String'), ('provincia_label', 'String'),
    # Infraestructura labels
    ('tipo_vivienda', 'String'), ('via_acceso', 'String'), ('mat_techo', 'String'),
    ('mat_piso', 'String'), ('esp_cocina', 'String'), ('mat_cocinar', 'String'),
    ('srv_higienico', 'String'), ('fuente_agua', 'String'), ('medidor_agua', 'String'),
    ('srv_ducha', 'String'), ('tipo_alumbrado', 'String'), ('sistema_basura', 'String'),
    ('tenencia_vivienda', 'String'),
]

for step in root.findall('step'):
    if step.find('name').text == 'Traduccion Diccionarios':
        for script in step.findall('.//jsScript_script'):
            script.text = js_code
        
        fields = step.find('fields')
        if fields is not None:
            for f in list(fields): fields.remove(f)
        else:
            fields = ET.SubElement(step, 'fields')
        
        for nombre, tipo in nuevas_variables_js:
            f = ET.SubElement(fields, 'field')
            ET.SubElement(f, 'name').text = nombre
            ET.SubElement(f, 'rename').text = nombre
            ET.SubElement(f, 'type').text = tipo
            ET.SubElement(f, 'length').text = '-1'
            ET.SubElement(f, 'precision').text = '-1'
            ET.SubElement(f, 'replace').text = 'N'
        print("  - Traduccion Diccionarios (JS): Actualizado con script y campos de salida")
        break

# ====================================================================
# [FIX 5] Merge Join - INNER y claves id_hogar + periodo
# ====================================================================
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'Merge Join':
        join_type = step.find('join_type')
        if join_type is not None:
            join_type.text = 'INNER'
        
        # Claves de union
        for keys_tag in ['keys_1', 'keys_2']:
            keys = step.find(keys_tag)
            if keys is not None:
                for k in list(keys): keys.remove(k)
                for k_val in ['id_hogar', 'periodo']:
                    k = ET.SubElement(keys, 'key')
                    k.text = k_val
        print("  - Merge Join: Actualizado a INNER con claves id_hogar + periodo")

# ====================================================================
# [FIX 6] Output PostgreSQL Silver (consolidado)
# ====================================================================
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'Output PostgreSQL Silver':
        trunc = step.find('truncate_table')
        if trunc is None:
            trunc = ET.SubElement(step, 'truncate_table')
        trunc.text = 'Y'
        
        fields = step.find('fields')
        if fields is not None:
            for f in list(fields): fields.remove(f)
        else:
            fields = ET.SubElement(step, 'fields')

        campos_consolidado = [
            ('id_hogar', 'id_hogar'), ('id_persona', 'id_persona'),
            ('ciudad', 'ciudad'), ('estrato', 'estrato'), ('prov', 'prov'),
            ('rama1', 'rama1'), ('grupo1', 'grupo1'),
            ('periodo_ok', 'periodo'), ('anio_ok', 'anio'),
            ('area_val', 'area'), ('p02_val', 'p02'), ('p03_val', 'edad'),
            ('p06_val', 'p06'), ('p10a_val', 'p10a'), ('p15_val', 'p15'),
            ('p24_val', 'p24'), ('p33_val', 'p33'),
            ('condact_val', 'condact'), ('empleo_val', 'empleo'),
            ('desempleo_val', 'desempleo'), ('secemp_val', 'secemp'),
            ('p42_val', 'p42'),
            ('fexp_val', 'fexp'), ('ingrl_val', 'ingrl'),
            ('vi06_val', 'vi06'), ('vi07_val', 'vi07'),
            ('dem_sexo', 'dem_sexo'), ('dem_estado_civil', 'dem_estado_civil'),
            ('dem_nivel', 'dem_nivel_instruccion'), ('dem_etnia', 'dem_etnia'),
            ('rango_edad', 'rango_edad'), ('geo_area', 'geo_area'),
            ('condact_label', 'condact_label'), ('sit_empleo', 'sit_empleo'),
            ('sit_desempleo', 'sit_desempleo'), ('sector_empleo', 'sector_empleo'),
            ('cat_ocupacional', 'cat_ocupacional'), ('provincia_label', 'provincia'),
            ('tipo_vivienda', 'tipo_vivienda'), ('via_acceso', 'via_acceso'),
            ('mat_techo', 'mat_techo'), ('mat_piso', 'mat_piso'),
            ('esp_cocina', 'esp_cocina'), ('mat_cocinar', 'mat_cocinar'),
            ('srv_higienico', 'srv_higienico'), ('fuente_agua', 'fuente_agua'),
            ('medidor_agua', 'medidor_agua'), ('srv_ducha', 'srv_ducha'),
            ('tipo_alumbrado', 'tipo_alumbrado'), ('sistema_basura', 'sistema_basura'),
            ('tenencia_vivienda', 'tenencia_vivienda'),
        ]
        for stream, col in campos_consolidado:
            f = ET.SubElement(fields, 'field')
            ET.SubElement(f, 'column_name').text = col
            ET.SubElement(f, 'stream_name').text = stream
        print("  - Output PostgreSQL Silver: Truncate=Y y mappings recreados")

# ====================================================================
# [FIX 7] Output Silver Personas
# ====================================================================
# Primero, necesitamos que la salida de Unificar Personas pase por un JS Limpieza Laboral
# que calcule todas las variables traducidas e intermedias.
# Vamos a ver qué JS tiene "JS Limpieza Laboral.0" o "JS Limpieza Laboral"
js_personas_code = """
// ===== LIMPIAR CAMPOS NUMERICOS =====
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

// Periodo: solo YYYYMM de 6 digitos
var periodo_str = (periodo == null) ? '' : String(periodo).trim();
var periodo_ok = (periodo_str.length == 6 && !isNaN(parseInt(periodo_str))) ? periodo_str : null;
var anio_ok = (periodo_ok != null) ? parseInt(periodo_ok.substring(0,4)) : null;

// ===== DICCIONARIO: DEMOGRAFIA =====
var dem_sexo = (p02_val == 1) ? 'Hombre' : (p02_val == 2) ? 'Mujer' : 'Desconocido';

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

// ===== DICCIONARIO: LABORAL =====
var geo_area = (area_val == 1) ? 'Urbana' : (area_val == 2) ? 'Rural' : 'Desconocido';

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

var sector_empleo = (secemp_val==1) ? 'Formal' : (secemp_val==2) ? 'Informal' : 'No aplica';

var cat_ocupacional = 'No aplica';
if (p42_val==1) cat_ocupacional='Empleado gobierno';
else if (p42_val==2) cat_ocupacional='Empleado privado';
else if (p42_val==3) cat_ocupacional='Jornalero/peon';
else if (p42_val==4) cat_ocupacional='Patrono';
else if (p42_val==5) cat_ocupacional='Socio activo';
else if (p42_val==6) cat_ocupacional='Cuenta propia';
else if (p42_val==7) cat_ocupacional='Trabajador no remunerado';
else if (p42_val==8) cat_ocupacional='Empleado domestico';

// ===== DICCIONARIO: PROVINCIA =====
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

nuevas_variables_personas_js = [
    ('periodo_ok', 'String'), ('anio_ok', 'Integer'),
    ('p02_val', 'Integer'), ('p03_val', 'Integer'), ('p06_val', 'Integer'),
    ('p10a_val', 'Integer'), ('p15_val', 'Integer'), ('p24_val', 'Number'),
    ('p33_val', 'Number'), ('p42_val', 'Integer'),
    ('condact_val', 'Integer'), ('empleo_val', 'Integer'), ('desempleo_val', 'Integer'),
    ('secemp_val', 'Integer'), ('area_val', 'Integer'),
    ('fexp_val', 'Number'), ('ingrl_val', 'Number'),
    # Labels
    ('dem_sexo', 'String'), ('dem_estado_civil', 'String'), ('dem_nivel', 'String'),
    ('dem_etnia', 'String'), ('rango_edad', 'String'), ('geo_area', 'String'),
    ('condact_label', 'String'), ('sit_empleo', 'String'), ('sit_desempleo', 'String'),
    ('sector_empleo', 'String'), ('cat_ocupacional', 'String'), ('provincia_label', 'String'),
]

# Configurar el JS de Personas
for step in root.findall('step'):
    if step.find('name').text in ['JS Limpieza Laboral', 'JS Limpieza Laboral.0']:
        for script in step.findall('.//jsScript_script'):
            script.text = js_personas_code
        
        fields = step.find('fields')
        if fields is not None:
            for f in list(fields): fields.remove(f)
        else:
            fields = ET.SubElement(step, 'fields')
            
        for nombre, tipo in nuevas_variables_personas_js:
            f = ET.SubElement(fields, 'field')
            ET.SubElement(f, 'name').text = nombre
            ET.SubElement(f, 'rename').text = nombre
            ET.SubElement(f, 'type').text = tipo
            ET.SubElement(f, 'length').text = '-1'
            ET.SubElement(f, 'precision').text = '-1'
            ET.SubElement(f, 'replace').text = 'N'
        print(f"  - {step.find('name').text}: JS de personas actualizado con traducciones y campos de salida")
        break

# Mapear el Output Silver Personas
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'Output Silver Personas':
        trunc = step.find('truncate_table')
        if trunc is None:
            trunc = ET.SubElement(step, 'truncate_table')
        trunc.text = 'Y'
        
        fields = step.find('fields')
        if fields is not None:
            for f in list(fields): fields.remove(f)
        else:
            fields = ET.SubElement(step, 'fields')

        campos_personas = [
            ('id_persona', 'id_persona'), ('id_hogar', 'id_hogar'),
            ('ciudad', 'ciudad'), ('estrato', 'estrato'), ('prov', 'prov'),
            ('rama1', 'rama1'), ('grupo1', 'grupo1'),
            ('periodo_ok', 'periodo'), ('anio_ok', 'anio'),
            ('area_val', 'area'), ('p02_val', 'p02'), ('p03_val', 'edad'),
            ('p06_val', 'p06'), ('p10a_val', 'p10a'), ('p15_val', 'p15'),
            ('p24_val', 'p24'), ('p33_val', 'p33'),
            ('condact_val', 'condact'), ('empleo_val', 'empleo'),
            ('desempleo_val', 'desempleo'), ('secemp_val', 'secemp'),
            ('p42_val', 'p42'),
            ('fexp_val', 'fexp'), ('ingrl_val', 'ingrl'),
            ('dem_sexo', 'dem_sexo'), ('dem_estado_civil', 'dem_estado_civil'),
            ('dem_nivel', 'dem_nivel_instruccion'), ('dem_etnia', 'dem_etnia'),
            ('rango_edad', 'rango_edad'), ('geo_area', 'geo_area'),
            ('condact_label', 'condact_label'), ('sit_empleo', 'sit_empleo'),
            ('sit_desempleo', 'sit_desempleo'), ('sector_empleo', 'sector_empleo'),
            ('cat_ocupacional', 'cat_ocupacional'), ('provincia_label', 'provincia'),
        ]
        for stream, col in campos_personas:
            f = ET.SubElement(fields, 'field')
            ET.SubElement(f, 'column_name').text = col
            ET.SubElement(f, 'stream_name').text = stream
        print("  - Output Silver Personas: Truncate=Y y mappings recreados (incluido prov)")

# Guardar cambios en el KTR
tree.write(KTR, encoding='utf-8', xml_declaration=True)
print(f"\n[OK] KTR '{KTR}' reconstruido con todos los fixes aplicados exitosamente.")
print("Por favor, cierra Spoon (si está abierto), reabre la transformación y ejecútala.")
