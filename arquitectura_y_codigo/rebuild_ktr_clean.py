"""
Construye el KTR Silver desde el original limpio aplicando TODOS los fixes correctos:

FIXES APLICADOS:
  1. Calcula Prov: entre Excel Personas 2026 y SV DB Personas 2026 (replace=N, crea prov desde ciudad)
  2. SV DB Personas 2026: prov en seccion BASICA (no en meta), sin duplicados
  3. Merge Join: INNER (solo viviendas CON jefe)
  4. Merge Join: claves id_hogar + periodo (evita cruces entre meses)
  5. Output PostgreSQL Silver: truncate_table = Y (limpia antes de insertar)
  6. Output Silver Personas: truncate_table = Y (limpia antes de insertar)

El flujo de personas queda:
  JSON 2024 → SV Excel Personas 2024 → Unificar Personas → JS Limpieza Laboral → Output Silver Personas
  CSV 2025  → SV CSV Personas 2025  → Unificar Personas
  Excel 2026 → [Calcula Prov] → SV DB Personas 2026 → Unificar Personas

El flujo del consolidado queda:
  Unificar Personas → Filter Jefes (p04=1) → Sort Jefes → Merge Join (INNER, id_hogar+periodo) → Traduccion → Output PostgreSQL Silver
  Unificar Viviendas → Sort Viviendas → Merge Join
"""
import xml.etree.ElementTree as ET
import shutil
from datetime import datetime
import re

ORIGINAL = 'etl_silver_maestro.ktr.bak_20260614_125136'
OUTPUT   = 'etl_silver_maestro.ktr'

# Backup del estado actual
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(OUTPUT, f'etl_silver_maestro.ktr.bak_{ts}')
print(f"Backup actual: etl_silver_maestro.ktr.bak_{ts}")

# Cargar el KTR original limpio
shutil.copy2(ORIGINAL, OUTPUT)
print(f"Restaurado desde: {ORIGINAL}")

tree = ET.parse(OUTPUT)
root = tree.getroot()
order = root.find('order')

# ===========================================================
# FIX 1: Agregar step "Calcula Prov" entre Excel 2026 y SV DB Personas 2026
# ===========================================================
# Verificar si ya existe
calcula_exists = any(
    step.find('name') is not None and step.find('name').text == 'Calcula Prov'
    for step in root.findall('step')
)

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
    print("  [FIX 1] Step 'Calcula Prov' agregado")

# Actualizar hops para Calcula Prov
existing_hops = {(h.find('from').text, h.find('to').text)
                 for h in order.findall('hop')
                 if h.find('from') is not None and h.find('to') is not None}

# Verificar si existe: Excel Personas 2026 -> Calcula Prov (en KTR original si estaba)
# En el original era: Excel Personas 2026 -> Calcula Prov 2026 -> SV DB Personas 2026
# Pero nuestro step se llama 'Calcula Prov', buscar variantes
print("\n  Hops actuales relevantes:")
for h in order.findall('hop'):
    frm = h.find('from')
    to  = h.find('to')
    if frm is not None and to is not None:
        if 'Prov' in (frm.text or '') or 'Prov' in (to.text or '') or 'Excel Personas' in (frm.text or '') or 'SV DB Personas' in (to.text or ''):
            print(f"    {frm.text} -> {to.text}")

# Asegurar el flujo correcto: Excel 2026 → Calcula Prov → SV DB Personas 2026
# Primero limpiar cualquier hop directo o con nombre viejo
for hop in list(order.findall('hop')):
    frm = hop.find('from')
    to  = hop.find('to')
    if frm is None or to is None:
        continue
    # Eliminar hops viejos de Calcula Prov 2026
    if 'Calcula Prov 2026' in (frm.text or '') or 'Calcula Prov 2026' in (to.text or ''):
        order.remove(hop)
        print(f"  Eliminado hop con nombre viejo: {frm.text} -> {to.text}")
    # Eliminar hop directo Excel 2026 → SV DB Personas 2026
    if frm.text == 'Excel Personas 2026' and to.text == 'SV DB Personas 2026':
        order.remove(hop)
        print(f"  Eliminado hop directo: {frm.text} -> {to.text}")

def add_hop_if_missing(from_name, to_name):
    existing = {(h.find('from').text, h.find('to').text)
                for h in order.findall('hop')
                if h.find('from') is not None and h.find('to') is not None}
    if (from_name, to_name) not in existing:
        hop = ET.SubElement(order, 'hop')
        ET.SubElement(hop, 'from').text    = from_name
        ET.SubElement(hop, 'to').text      = to_name
        ET.SubElement(hop, 'enabled').text = 'Y'
        print(f"  Hop agregado: {from_name} -> {to_name}")

add_hop_if_missing('Excel Personas 2026', 'Calcula Prov')
add_hop_if_missing('Calcula Prov', 'SV DB Personas 2026')

# ===========================================================
# FIX 2: SV DB Personas 2026 - prov en basica, NO en meta
# ===========================================================
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'SV DB Personas 2026':
        fields = step.find('fields')
        if fields is not None:
            # Quitar prov del meta (campos con <type>)
            for f in list(fields.findall('field')):
                fname = f.find('name')
                ftype = f.find('type')
                if fname is not None and fname.text == 'prov' and ftype is not None:
                    fields.remove(f)
                    print("  [FIX 2] Eliminado prov del meta de SV DB Personas 2026")

            # Agregar prov a seccion basica si no existe
            basic_names = [f.find('name').text for f in fields.findall('field')
                           if f.find('name') is not None and f.find('type') is None]
            if 'prov' not in basic_names:
                su = fields.find('select_unspecified')
                idx = list(fields).index(su) if su is not None else len(list(fields))
                new_f = ET.Element('field')
                ET.SubElement(new_f, 'name').text = 'prov'
                fields.insert(idx, new_f)
                print("  [FIX 2] prov agregado a seccion basica de SV DB Personas 2026")

# ===========================================================
# FIX 3 + 4: Merge Join - INNER y clave id_hogar + periodo
# ===========================================================
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'Merge Join':
        # INNER join
        join_type = step.find('join_type')
        if join_type is not None:
            old = join_type.text
            join_type.text = 'INNER'
            print(f"  [FIX 3] Merge Join: {old} -> INNER")

        # Agregar periodo como segunda clave
        for keys_tag in ['keys_1', 'keys_2']:
            keys = step.find(keys_tag)
            if keys is not None:
                existing_keys = [k.text for k in keys.findall('key')]
                if 'periodo' not in existing_keys:
                    k = ET.SubElement(keys, 'key')
                    k.text = 'periodo'
                    print(f"  [FIX 4] {keys_tag}: agregada clave 'periodo'")

# ===========================================================
# FIX 5 + 6: Truncate en ambos outputs
# ===========================================================
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text in ['Output PostgreSQL Silver', 'Output Silver Personas']:
        trunc = step.find('truncate_table')
        if trunc is None:
            trunc = ET.SubElement(step, 'truncate_table')
        trunc.text = 'Y'
        table = step.find('table')
        tabla = table.text if table is not None else '?'
        print(f"  [FIX 5/6] {name_el.text} ({tabla}): truncate_table = Y")

# ===========================================================
# Flujo final
# ===========================================================
print("\n=== FLUJO FINAL ===")
for hop in order.findall('hop'):
    frm = hop.find('from')
    to  = hop.find('to')
    if frm is not None and to is not None:
        print(f"  {frm.text} -> {to.text}")

tree.write(OUTPUT, encoding='utf-8', xml_declaration=True)
print(f"\n[OK] KTR reconstruido y guardado en {OUTPUT}")
print("     Cierra y reabre el KTR en Pentaho, luego ejecuta.")
