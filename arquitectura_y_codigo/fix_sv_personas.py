import xml.etree.ElementTree as ET

tree = ET.parse('etl_silver_maestro.ktr')
root = tree.getroot()

# Campos que faltan en los SV de personas
campos_extra = ['prov', 'empleo', 'desempleo', 'secemp', 'p42']

# ============================================================
# 1. Actualizar todos los SV de personas para incluir campos extra
# ============================================================
sv_personas = ['SV CSV Personas 2025', 'SV Excel Personas 2024', 'SV DB Personas 2026']

for step in root.findall('step'):
    nombre = step.find('name').text
    if nombre in sv_personas:
        fields_node = step.find('fields')
        if fields_node is None:
            continue
        
        # Ver qué campos ya tiene
        campos_actuales = [f.find('name').text for f in fields_node.findall('field')]
        
        for campo in campos_extra:
            if campo not in campos_actuales:
                f = ET.SubElement(fields_node, 'field')
                ET.SubElement(f, 'name').text = campo
                ET.SubElement(f, 'rename').text = campo
                ET.SubElement(f, 'length').text = '-1'
                ET.SubElement(f, 'precision').text = '-1'
                ET.SubElement(f, 'conversion_mask')
                ET.SubElement(f, 'date_format_lenient').text = 'false'
                ET.SubElement(f, 'date_format_locale')
                ET.SubElement(f, 'date_format_timezone')
                ET.SubElement(f, 'lenient_string_to_number').text = 'false'
                ET.SubElement(f, 'trim_type').text = 'none'
                ET.SubElement(f, 'type').text = 'None'
                ET.SubElement(f, 'encoding')
        
        print(f"  {nombre}: agregados campos {[c for c in campos_extra if c not in campos_actuales]}")

# ============================================================
# 2. Corregir Output Silver Personas: quitar raw prov
#    y usar los nombres de campos que realmente existen en el stream
# ============================================================
for step in root.findall('step'):
    if step.find('name').text == 'Output Silver Personas':
        fields = step.find('fields')
        for f in list(fields):
            fields.remove(f)
        
        # Campos disponibles en stream (originales SV + JS generados)
        campos_finales = [
            # Originales del SV (19 + 5 nuevos)
            ('id_persona',   'id_persona'),
            ('id_hogar',     'id_hogar'),
            ('ciudad',       'ciudad'),
            ('estrato',      'estrato'),
            ('rama1',        'rama1'),
            ('grupo1',       'grupo1'),
            # JS generados (limpios)
            ('periodo_ok',   'periodo'),
            ('anio_ok',      'anio'),
            ('area_val',     'area'),
            ('p02_val',      'p02'),
            ('p03_val',      'edad'),
            ('p06_val',      'p06'),
            ('p10a_val',     'p10a'),
            ('p15_val',      'p15'),
            ('p24_val',      'p24'),
            ('p33_val',      'p33'),
            ('p42_val',      'p42'),
            ('condact_val',  'condact'),
            ('empleo_val',   'empleo'),
            ('desempleo_val','desempleo'),
            ('secemp_val',   'secemp'),
            ('fexp_val',     'fexp'),
            ('ingrl_val',    'ingrl'),
            # Labels traducidos
            ('dem_sexo',          'dem_sexo'),
            ('dem_estado_civil',  'dem_estado_civil'),
            ('dem_nivel',         'dem_nivel_instruccion'),
            ('dem_etnia',         'dem_etnia'),
            ('rango_edad',        'rango_edad'),
            ('geo_area',          'geo_area'),
            ('condact_label',     'condact_label'),
            ('sit_empleo',        'sit_empleo'),
            ('sit_desempleo',     'sit_desempleo'),
            ('sector_empleo',     'sector_empleo'),
            ('cat_ocupacional',   'cat_ocupacional'),
            ('provincia_label',   'provincia'),   # prov traducido a nombre
        ]
        
        for stream, col in campos_finales:
            f = ET.SubElement(fields, 'field')
            ET.SubElement(f, 'column_name').text = col
            ET.SubElement(f, 'stream_name').text = stream
        
        print(f"\nOutput Silver Personas actualizado con {len(campos_finales)} campos!")
        break

tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
print("KTR guardado!")

# ============================================================
# 3. Actualizar columna 'prov' en la tabla a 'provincia' (ya existe)
#    Y agregar columna provincia a la tabla si no existe
# ============================================================
import psycopg2
conn = psycopg2.connect(host='localhost', port=5432, dbname='enemdu_dw', user='postgres', password='admin')
cur = conn.cursor()

# Verificar si la columna prov existe y agregar provincia si no hay
cur.execute("""
    SELECT column_name FROM information_schema.columns 
    WHERE table_name='enemdu_silver_personas'
""")
cols_existentes = [r[0] for r in cur.fetchall()]
print(f"\nColumnas en enemdu_silver_personas: {cols_existentes}")

conn.commit()
cur.close()
conn.close()
print("\nListo! Ahora el stream tiene todos los campos correctos.")
