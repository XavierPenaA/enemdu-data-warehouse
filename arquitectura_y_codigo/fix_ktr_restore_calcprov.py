"""
Fix correcto y definitivo:
1. Restaura "Calcula Prov" entre Excel Personas 2026 y SV DB Personas 2026
   (replace=N: crea prov desde ciudad para 2026)
2. Agrega prov a la seccion basica de SV DB Personas 2026
   (para que pase al stream correctamente)
3. Elimina prov como output del JS Limpieza Laboral
   (ya no necesita calcularlo, llega correcto de la fuente)
"""
import xml.etree.ElementTree as ET
import shutil
from datetime import datetime

KTR = 'etl_silver_maestro.ktr'
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(KTR, f'etl_silver_maestro.ktr.bak_{ts}')

tree = ET.parse(KTR)
root = tree.getroot()
order = root.find('order')

# -------------------------------------------------------
# 1. Agregar el step "Calcula Prov" de vuelta al XML
# -------------------------------------------------------
calcula_prov_xml = """<step>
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
      <jsScript_script>
var prov = "";
if (ciudad != null &amp;&amp; String(ciudad).trim() != "") {
    var c_str = String(ciudad).split(".")[0];
    while (c_str.length &lt; 6) { c_str = "0" + c_str; }
    prov = c_str.substring(0, 2);
}
      </jsScript_script>
    </jsScript>
  </jsScripts>
  <fields>
    <field><name>prov</name><rename>prov</rename><type>String</type><length>-1</length><precision>-1</precision><replace>N</replace></field>
  </fields>
  <attributes/>
  <cluster_schema/>
  <remotesteps><input/><output/></remotesteps>
  <GUI><xloc>180</xloc><yloc>280</yloc><draw>Y</draw></GUI>
</step>"""

calcula_step = ET.fromstring(calcula_prov_xml)
root.append(calcula_step)
print("  [1] Step 'Calcula Prov' agregado al XML")

# -------------------------------------------------------
# 2. Actualizar hops: Excel 2026 -> Calcula Prov -> SV DB Personas 2026
# -------------------------------------------------------
# Eliminar: Excel Personas 2026 -> SV DB Personas 2026 (directa)
for hop in list(order.findall('hop')):
    frm = hop.find('from')
    to  = hop.find('to')
    if frm is not None and to is not None:
        if frm.text == 'Excel Personas 2026' and to.text == 'SV DB Personas 2026':
            order.remove(hop)
            print("  [2] Eliminado hop: Excel Personas 2026 -> SV DB Personas 2026")

# Agregar: Excel 2026 -> Calcula Prov -> SV DB Personas 2026
def add_hop(frm, to):
    hop = ET.SubElement(order, 'hop')
    ET.SubElement(hop, 'from').text = frm
    ET.SubElement(hop, 'to').text = to
    ET.SubElement(hop, 'enabled').text = 'Y'
    print(f"  [2] Agregado hop: {frm} -> {to}")

add_hop('Excel Personas 2026', 'Calcula Prov')
add_hop('Calcula Prov', 'SV DB Personas 2026')

# -------------------------------------------------------
# 3. SV DB Personas 2026: agregar prov a seccion basica, quitar del meta
# -------------------------------------------------------
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'SV DB Personas 2026':
        fields = step.find('fields')
        if fields is not None:
            # Quitar prov del meta (tiene type element)
            for f in list(fields.findall('field')):
                fname = f.find('name')
                ftype = f.find('type')
                if fname is not None and fname.text == 'prov' and ftype is not None:
                    fields.remove(f)
                    print("  [3] Eliminado 'prov' del meta de SV DB Personas 2026")

            # Agregar prov a seccion basica (antes de select_unspecified)
            existing_basic = [f.find('name').text for f in fields.findall('field')
                              if f.find('name') is not None and f.find('type') is None]
            if 'prov' not in existing_basic:
                su = fields.find('select_unspecified')
                idx = list(fields).index(su) if su is not None else len(list(fields))
                new_f = ET.Element('field')
                ET.SubElement(new_f, 'name').text = 'prov'
                fields.insert(idx, new_f)
                print("  [3] Agregado 'prov' a seccion basica de SV DB Personas 2026")

# -------------------------------------------------------
# 4. JS Limpieza Laboral: quitar 'prov' como campo de salida (ya no lo reemplaza)
# -------------------------------------------------------
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'JS Limpieza Laboral':
        fields = step.find('fields')
        if fields is not None:
            for f in list(fields.findall('field')):
                fname = f.find('name')
                if fname is not None and fname.text == 'prov':
                    fields.remove(f)
                    print("  [4] Eliminado 'prov' como output del JS Limpieza Laboral")

tree.write(KTR, encoding='utf-8', xml_declaration=True)
print("\n[OK] KTR corregido:")
print("  Excel 2026 -> Calcula Prov (crea prov desde ciudad) -> SV DB Personas 2026 -> Unificar Personas")
print("  prov llega correcto al JS Limpieza Laboral sin conflictos")
print("  Ejecuta el Silver en Pentaho.")
