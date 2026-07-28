"""
Reconstruye el paso de limpieza en etl_silver_maestro.ktr:
1. Actualiza el JavaScript para limpiar TODOS los problemas detectados
2. Agrega las nuevas columnas limpias al TableOutput
"""
import xml.etree.ElementTree as ET

tree = ET.parse('etl_silver_maestro.ktr')
root = tree.getroot()

# ====================================================================
# 1. NUEVO JAVASCRIPT: limpieza completa
# ====================================================================
new_js_code = (
    # --- Limpiar periodo: solo aceptar formato YYYYMM (6 digitos) ---
    "var periodo_str = (periodo == null) ? '' : String(periodo).trim();\n"
    "var periodo_ok = (periodo_str.length == 6 && !isNaN(parseInt(periodo_str))) ? periodo_str : null;\n"
    "var anio_ok = (periodo_ok != null) ? parseInt(periodo_ok.substring(0, 4)) : null;\n"
    "\n"
    # --- Limpiar p02 (sexo): reemplazar espacio por null ---
    "var p02_val = (p02 == null || String(p02).trim() == '') ? 0 : parseInt(String(p02).trim());\n"
    # --- Limpiar p03 (edad): reemplazar espacio por null ---
    "var p03_val = (p03 == null || String(p03).trim() == '') ? null : parseInt(String(p03).trim());\n"
    # --- Limpiar p06 (estado civil) ---
    "var p06_val = (p06 == null || String(p06).trim() == '') ? 0 : parseInt(String(p06).trim());\n"
    # --- Limpiar p10a (nivel instruccion) ---
    "var p10a_val = (p10a == null || String(p10a).trim() == '') ? 0 : parseInt(String(p10a).trim());\n"
    # --- Limpiar p15 (etnia) ---
    "var p15_val = (p15 == null || String(p15).trim() == '') ? 0 : parseInt(String(p15).trim());\n"
    # --- Limpiar area ---
    "var area_val = (area == null || String(area).trim() == '') ? 0 : parseInt(String(area).trim());\n"
    # --- Limpiar condact ---
    "var condact_val = (condact == null || String(condact).trim() == '') ? 0 : parseInt(String(condact).trim());\n"
    # --- Limpiar fexp: reemplazar coma por punto (decimal europeo) ---
    "var fexp_str = (fexp == null) ? '0' : String(fexp).trim().replace(',', '.');\n"
    "var fexp_val = parseFloat(fexp_str);\n"
    "if (isNaN(fexp_val)) fexp_val = 0.0;\n"
    # --- Limpiar ingrl: igual que fexp ---
    "var ingrl_str = (ingrl == null) ? '0' : String(ingrl).trim().replace(',', '.');\n"
    "var ingrl_val = parseFloat(ingrl_str);\n"
    "if (isNaN(ingrl_val)) ingrl_val = 0.0;\n"
    # --- Limpiar vi06, vi07 (cuartos y dormitorios) ---
    "var vi06_val = (vi06 == null || String(vi06).trim() == '') ? 0 : parseInt(String(vi06).trim());\n"
    "var vi07_val = (vi07 == null || String(vi07).trim() == '') ? 0 : parseInt(String(vi07).trim());\n"
    "\n"
    # --- TRADUCCIONES DICCIONARIO ---
    "var dem_sexo = 'Desconocido';\n"
    "if (p02_val == 1) dem_sexo = 'Hombre';\n"
    "else if (p02_val == 2) dem_sexo = 'Mujer';\n"
    "\n"
    "var dem_estado_civil = 'Desconocido';\n"
    "if (p06_val == 1) dem_estado_civil = 'Unido';\n"
    "else if (p06_val == 2) dem_estado_civil = 'Casado';\n"
    "else if (p06_val == 3) dem_estado_civil = 'Divorciado';\n"
    "else if (p06_val == 4) dem_estado_civil = 'Viudo';\n"
    "else if (p06_val == 5) dem_estado_civil = 'Separado';\n"
    "else if (p06_val == 6) dem_estado_civil = 'Soltero';\n"
    "\n"
    "var dem_nivel_instruccion = 'Desconocido';\n"
    "if (p10a_val == 1) dem_nivel_instruccion = 'Ninguno';\n"
    "else if (p10a_val == 2) dem_nivel_instruccion = 'Centro de alfabetizacion';\n"
    "else if (p10a_val == 3) dem_nivel_instruccion = 'Primaria';\n"
    "else if (p10a_val == 4) dem_nivel_instruccion = 'Secundaria';\n"
    "else if (p10a_val == 5) dem_nivel_instruccion = 'Educacion basica';\n"
    "else if (p10a_val == 6) dem_nivel_instruccion = 'Bachillerato';\n"
    "else if (p10a_val == 7) dem_nivel_instruccion = 'Postbachillerato';\n"
    "else if (p10a_val == 8) dem_nivel_instruccion = 'Superior no universitaria';\n"
    "else if (p10a_val == 9) dem_nivel_instruccion = 'Superior universitaria';\n"
    "else if (p10a_val == 10) dem_nivel_instruccion = 'Postgrado';\n"
    "\n"
    "var dem_etnia = 'Otro';\n"
    "if (p15_val == 1) dem_etnia = 'Indigena';\n"
    "else if (p15_val == 2) dem_etnia = 'Afroecuatoriano';\n"
    "else if (p15_val == 3) dem_etnia = 'Negro';\n"
    "else if (p15_val == 4) dem_etnia = 'Mulato';\n"
    "else if (p15_val == 5) dem_etnia = 'Montubio';\n"
    "else if (p15_val == 6) dem_etnia = 'Mestizo';\n"
    "else if (p15_val == 7) dem_etnia = 'Blanco';\n"
    "\n"
    "var geo_area = (area_val == 1) ? 'Urbana' : 'Rural';\n"
    "\n"
    "var condact_label = 'Inactivo';\n"
    "if (condact_val == 1) condact_label = 'Empleo Adecuado';\n"
    "else if (condact_val == 2) condact_label = 'Subempleo por horas';\n"
    "else if (condact_val == 3) condact_label = 'Subempleo por ingresos';\n"
    "else if (condact_val == 4) condact_label = 'Otro empleo inadecuado';\n"
    "else if (condact_val == 5) condact_label = 'Empleo no remunerado';\n"
    "else if (condact_val == 7) condact_label = 'Desempleo abierto';\n"
    "else if (condact_val == 8) condact_label = 'Desempleo oculto';\n"
    "else if (condact_val == 9) condact_label = 'Inactivo';\n"
    "\n"
    # --- Rango edad ---
    "var rango_edad = 'Desconocido';\n"
    "if (p03_val != null) {\n"
    "  if (p03_val < 15) rango_edad = 'Menores de 15';\n"
    "  else if (p03_val < 25) rango_edad = '15-24 anos';\n"
    "  else if (p03_val < 40) rango_edad = '25-39 anos';\n"
    "  else if (p03_val < 65) rango_edad = '40-64 anos';\n"
    "  else rango_edad = '65 anos y mas';\n"
    "}\n"
    "\n"
    # --- prov como texto ---
    "var prov_str = (prov == null || String(prov).trim() == '') ? '00' : String(prov).trim().padStart(2,'0');\n"
    "var prov_nombre = 'Desconocido';\n"
    "if (prov_str=='01') prov_nombre='Azuay';\n"
    "else if (prov_str=='02') prov_nombre='Bolivar';\n"
    "else if (prov_str=='03') prov_nombre='Canar';\n"
    "else if (prov_str=='04') prov_nombre='Carchi';\n"
    "else if (prov_str=='05') prov_nombre='Cotopaxi';\n"
    "else if (prov_str=='06') prov_nombre='Chimborazo';\n"
    "else if (prov_str=='07') prov_nombre='El Oro';\n"
    "else if (prov_str=='08') prov_nombre='Esmeraldas';\n"
    "else if (prov_str=='09') prov_nombre='Guayas';\n"
    "else if (prov_str=='10') prov_nombre='Imbabura';\n"
    "else if (prov_str=='11') prov_nombre='Loja';\n"
    "else if (prov_str=='12') prov_nombre='Los Rios';\n"
    "else if (prov_str=='13') prov_nombre='Manabi';\n"
    "else if (prov_str=='14') prov_nombre='Morona Santiago';\n"
    "else if (prov_str=='15') prov_nombre='Napo';\n"
    "else if (prov_str=='16') prov_nombre='Pastaza';\n"
    "else if (prov_str=='17') prov_nombre='Pichincha';\n"
    "else if (prov_str=='18') prov_nombre='Tungurahua';\n"
    "else if (prov_str=='19') prov_nombre='Zamora Chinchipe';\n"
    "else if (prov_str=='20') prov_nombre='Galapagos';\n"
    "else if (prov_str=='21') prov_nombre='Sucumbios';\n"
    "else if (prov_str=='22') prov_nombre='Orellana';\n"
    "else if (prov_str=='23') prov_nombre='Santo Domingo';\n"
    "else if (prov_str=='24') prov_nombre='Santa Elena';\n"
)

# ====================================================================
# 2. Actualizar el código del paso JS existente
# ====================================================================
for step in root.findall('step'):
    if step.find('name').text == 'Traduccion Diccionarios':
        for script in step.findall('.//jsScript_script'):
            script.text = new_js_code

        # Actualizar fields del JS step
        fields = step.find('fields')
        if fields is not None:
            # Eliminar todos y reescribir con los campos nuevos
            for f in list(fields):
                fields.remove(f)
        else:
            fields = ET.SubElement(step, 'fields')

        nuevos_campos = [
            'periodo_ok', 'anio_ok', 'fexp_val', 'ingrl_val', 'vi06_val', 'vi07_val',
            'dem_sexo', 'dem_estado_civil', 'dem_nivel_instruccion', 'dem_etnia',
            'geo_area', 'condact_label', 'rango_edad', 'prov_nombre',
            'p02_val', 'p03_val', 'p06_val', 'p10a_val', 'p15_val',
            'condact_val', 'area_val'
        ]
        tipos = {
            'anio_ok': 'Integer', 'p02_val': 'Integer', 'p03_val': 'Integer',
            'p06_val': 'Integer', 'p10a_val': 'Integer', 'p15_val': 'Integer',
            'condact_val': 'Integer', 'area_val': 'Integer',
            'vi06_val': 'Integer', 'vi07_val': 'Integer',
            'fexp_val': 'Number', 'ingrl_val': 'Number',
        }
        for campo in nuevos_campos:
            f = ET.SubElement(fields, 'field')
            ET.SubElement(f, 'name').text = campo
            ET.SubElement(f, 'rename').text = campo
            ET.SubElement(f, 'type').text = tipos.get(campo, 'String')
            ET.SubElement(f, 'length').text = '-1'
            ET.SubElement(f, 'precision').text = '-1'
            ET.SubElement(f, 'replace').text = 'N'

        print("JavaScript actualizado con limpieza COMPLETA!")
        break

# ====================================================================
# 3. Actualizar TableOutput para guardar los campos limpios
# ====================================================================
for step in root.findall('step'):
    if step.find('name').text == 'Output PostgreSQL Silver':
        fields = step.find('fields')
        # Eliminar todos los campos actuales
        for f in list(fields):
            fields.remove(f)

        # Columnas originales que si tienen datos limpios
        campos_originales = [
            'id_hogar', 'id_persona', 'ciudad', 'estrato', 'prov',
            'rama1', 'grupo1', 'vi09', 'vi10', 'vi11', 'vi12', 'vi14',
            'vi01', 'vi02', 'vi03a', 'vi04a',
        ]
        # Campos limpios generados por JS (con mapeo nombre_stream -> columna_bd)
        campos_limpios = {
            'periodo_ok': 'periodo',
            'anio_ok': 'anio',
            'area_val': 'area',
            'p02_val': 'p02',
            'p03_val': 'edad',
            'p06_val': 'p06',
            'p10a_val': 'p10a',
            'p15_val': 'p15',
            'condact_val': 'condact',
            'fexp_val': 'fexp',
            'ingrl_val': 'ingrl',
            'vi06_val': 'vi06',
            'vi07_val': 'vi07',
            'dem_sexo': 'dem_sexo',
            'dem_estado_civil': 'dem_estado_civil',
            'dem_nivel_instruccion': 'dem_nivel_instruccion',
            'dem_etnia': 'dem_etnia',
            'geo_area': 'geo_area',
            'condact_label': 'condact_label',
            'rango_edad': 'rango_edad',
            'prov_nombre': 'provincia',
        }

        # Agregar campos originales
        for col in campos_originales:
            f = ET.SubElement(fields, 'field')
            ET.SubElement(f, 'column_name').text = col
            ET.SubElement(f, 'stream_name').text = col

        # Agregar campos limpios con mapeo
        for stream, col in campos_limpios.items():
            f = ET.SubElement(fields, 'field')
            ET.SubElement(f, 'column_name').text = col
            ET.SubElement(f, 'stream_name').text = stream

        print("TableOutput actualizado con TODOS los campos limpios!")
        break

tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
print("\nKTR guardado correctamente.")
print("Campos que se guardaran en Silver:")
campos_todo = list(campos_originales) + list(campos_limpios.values())
for c in sorted(campos_todo):
    print(f"  - {c}")
