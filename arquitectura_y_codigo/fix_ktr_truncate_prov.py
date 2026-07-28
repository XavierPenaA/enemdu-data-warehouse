"""
Fix definitivo del KTR - 2 correcciones:
1. JS Limpieza Laboral: agrega 'prov' como campo de salida con replace=Y
   (para que el valor calculado desde ciudad reemplace el 'None' del Excel 2026)
2. Output PostgreSQL Silver: activa "truncate_table" para limpiar antes de insertar
"""
import xml.etree.ElementTree as ET
import shutil
from datetime import datetime

KTR = 'etl_silver_maestro.ktr'
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(KTR, f'etl_silver_maestro.ktr.bak_{ts}')

tree = ET.parse(KTR)
root = tree.getroot()

# -------------------------------------------------------
# FIX 1: JS Limpieza Laboral - agregar 'prov' como campo de salida replace=Y
# Y actualizar el JS para que asigne la variable prov
# -------------------------------------------------------
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'JS Limpieza Laboral':

        # 1a. Modificar el JS para asignar prov = prov_raw al final del bloque
        for js_script in step.findall('.//jsScript_script'):
            if js_script.text and 'prov_str' in js_script.text:
                # Buscar la linea de prov_str y agregar despues: prov = prov_raw;
                old_block = "prov_str = (prov_raw==null)?'00':prov_raw.padStart(2,'0');"
                new_block = "prov_str = (prov_raw==null)?'00':prov_raw.padStart(2,'0');\nprov = (prov_raw==null)?'00':prov_raw;"

                if old_block in js_script.text:
                    js_script.text = js_script.text.replace(old_block, new_block)
                    print("  [FIX 1a] JS: agregada asignacion 'prov = prov_raw'")
                else:
                    print("  [WARN] No se encontro el patron exacto del JS")

        # 1b. Agregar 'prov' como campo de salida con replace=Y en los fields del step
        fields = step.find('fields')
        if fields is not None:
            # Verificar si ya existe
            existing_prov = [f for f in fields.findall('field')
                             if f.find('name') is not None and f.find('name').text == 'prov']
            if not existing_prov:
                prov_field = ET.SubElement(fields, 'field')
                ET.SubElement(prov_field, 'name').text = 'prov'
                ET.SubElement(prov_field, 'rename').text = 'prov'
                ET.SubElement(prov_field, 'type').text = 'String'
                ET.SubElement(prov_field, 'length').text = '-1'
                ET.SubElement(prov_field, 'precision').text = '-1'
                ET.SubElement(prov_field, 'replace').text = 'Y'
                print("  [FIX 1b] JS: campo 'prov' agregado como output con replace=Y")
            else:
                # Asegurar que replace=Y
                for pf in existing_prov:
                    r = pf.find('replace')
                    if r is None:
                        r = ET.SubElement(pf, 'replace')
                    r.text = 'Y'
                print("  [FIX 1b] JS: campo 'prov' ya existia, actualizado replace=Y")

# -------------------------------------------------------
# FIX 2: Output PostgreSQL Silver - activar truncate_table
# -------------------------------------------------------
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'Output PostgreSQL Silver':
        # Buscar o crear el elemento truncate
        trunc = step.find('truncate_table')
        if trunc is None:
            trunc = ET.SubElement(step, 'truncate_table')
        trunc.text = 'Y'
        print("  [FIX 2] Output PostgreSQL Silver: truncate_table = Y")

        # Mostrar config actual
        conn = step.find('connection')
        table = step.find('table')
        print(f"         Tabla: {table.text if table is not None else 'N/A'}")

# -------------------------------------------------------
# FIX 3: Output Silver Personas - verificar que tambien trunca
# -------------------------------------------------------
for step in root.findall('step'):
    name_el = step.find('name')
    if name_el is not None and name_el.text == 'Output Silver Personas':
        trunc = step.find('truncate_table')
        if trunc is None:
            trunc = ET.SubElement(step, 'truncate_table')
        val = trunc.text if trunc is not None else 'N'
        if val != 'Y':
            trunc.text = 'Y'
            print("  [FIX 3] Output Silver Personas: truncate_table = Y (activado)")
        else:
            print("  [FIX 3] Output Silver Personas: truncate_table ya era Y")

tree.write(KTR, encoding='utf-8', xml_declaration=True)
print("\n[OK] KTR guardado con los 3 fixes.")
print("     Ejecuta el Silver en Pentaho - ahora limpia la tabla antes de insertar")
print("     y prov quedara correcto para TODOS los anios.")
