import xml.etree.ElementTree as ET
tree = ET.parse('etl_silver_maestro.ktr')
root = tree.getroot()

new_code = (
    "var p02_val = (p02 == null || p02 == '') ? 0 : parseInt(p02);\n"
    "var p06_val = (p06 == null || p06 == '') ? 0 : parseInt(p06);\n"
    "var p10a_val = (p10a == null || p10a == '') ? 0 : parseInt(p10a);\n"
    "var p15_val = (p15 == null || p15 == '') ? 0 : parseInt(p15);\n"
    "var area_val = (area == null || area == '') ? 0 : parseInt(area);\n\n"

    "var dem_sexo = 'Desconocido';\n"
    "if (p02_val == 1) dem_sexo = 'Hombre';\n"
    "else if (p02_val == 2) dem_sexo = 'Mujer';\n\n"

    "var dem_estado_civil = 'Desconocido';\n"
    "if (p06_val == 1) dem_estado_civil = 'Unido';\n"
    "else if (p06_val == 2) dem_estado_civil = 'Casado';\n"
    "else if (p06_val == 3) dem_estado_civil = 'Divorciado';\n"
    "else if (p06_val == 4) dem_estado_civil = 'Viudo';\n"
    "else if (p06_val == 5) dem_estado_civil = 'Separado';\n"
    "else if (p06_val == 6) dem_estado_civil = 'Soltero';\n\n"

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
    "else if (p10a_val == 10) dem_nivel_instruccion = 'Postgrado';\n\n"

    "var dem_etnia = 'Otro';\n"
    "if (p15_val == 1) dem_etnia = 'Indigena';\n"
    "else if (p15_val == 2) dem_etnia = 'Afroecuatoriano';\n"
    "else if (p15_val == 3) dem_etnia = 'Negro';\n"
    "else if (p15_val == 4) dem_etnia = 'Mulato';\n"
    "else if (p15_val == 5) dem_etnia = 'Montubio';\n"
    "else if (p15_val == 6) dem_etnia = 'Mestizo';\n"
    "else if (p15_val == 7) dem_etnia = 'Blanco';\n\n"

    "var geo_area = (area_val == 1) ? 'Urbana' : 'Rural';\n"
)

for step in root.findall('step'):
    if step.find('name').text == 'Traduccion Diccionarios':
        for script in step.findall('.//jsScript_script'):
            script.text = new_code
        print('Script actualizado con manejo de nulos!')
        break

tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
print('Guardado OK.')
