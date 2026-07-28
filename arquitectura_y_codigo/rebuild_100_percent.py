"""
Rebuild COMPLETO del Silver KTR:
- Agrega p24, p33, p42, secemp, empleo, desempleo
- Traduce TODOS los diccionarios de vi01-vi14, condact, p42, secemp
- Actualiza TableOutput con TODOS los campos del informe
- Actualiza Gold SQL con AMBAS tablas de hechos y TODAS las dimensiones
"""
import xml.etree.ElementTree as ET

tree = ET.parse('etl_silver_maestro.ktr')
root = tree.getroot()

# ====================================================================
# JAVASCRIPT COMPLETO - todos los diccionarios del informe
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
if (isNaN(ingrl_val) || ingrl_val == 999999 || ingrl_val < 0) ingrl_val = 0;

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
var vi11_val2 = (vi11 == null || String(vi11).trim() == '') ? 0 : parseInt(String(vi11).trim());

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

# Nuevas variables de salida del JS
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

# ====================================================================
# Actualizar JavaScript step
# ====================================================================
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
        print(f"JS actualizado con {len(nuevas_variables_js)} variables de salida")
        break

# ====================================================================
# Actualizar TableOutput - 100% alineado con el informe
# ====================================================================
for step in root.findall('step'):
    if step.find('name').text == 'Output PostgreSQL Silver':
        fields = step.find('fields')
        for f in list(fields): fields.remove(f)

        # Mapa: stream_name -> column_name
        campos = [
            # Originales sin cambio
            ('id_hogar', 'id_hogar'), ('id_persona', 'id_persona'),
            ('ciudad', 'ciudad'), ('estrato', 'estrato'), ('prov', 'prov'),
            ('rama1', 'rama1'), ('grupo1', 'grupo1'),
            # Limpiados por JS
            ('periodo_ok', 'periodo'), ('anio_ok', 'anio'),
            ('area_val', 'area'), ('p02_val', 'p02'), ('p03_val', 'edad'),
            ('p06_val', 'p06'), ('p10a_val', 'p10a'), ('p15_val', 'p15'),
            ('p24_val', 'p24'), ('p33_val', 'p33'),
            ('condact_val', 'condact'), ('empleo_val', 'empleo'),
            ('desempleo_val', 'desempleo'), ('secemp_val', 'secemp'),
            ('p42_val', 'p42'),
            ('fexp_val', 'fexp'), ('ingrl_val', 'ingrl'),
            ('vi06_val', 'vi06'), ('vi07_val', 'vi07'),
            # Labels
            ('dem_sexo', 'dem_sexo'), ('dem_estado_civil', 'dem_estado_civil'),
            ('dem_nivel', 'dem_nivel_instruccion'), ('dem_etnia', 'dem_etnia'),
            ('rango_edad', 'rango_edad'), ('geo_area', 'geo_area'),
            ('condact_label', 'condact_label'), ('sit_empleo', 'sit_empleo'),
            ('sit_desempleo', 'sit_desempleo'), ('sector_empleo', 'sector_empleo'),
            ('cat_ocupacional', 'cat_ocupacional'), ('provincia_label', 'provincia'),
            # Infraestructura labels
            ('tipo_vivienda', 'tipo_vivienda'), ('via_acceso', 'via_acceso'),
            ('mat_techo', 'mat_techo'), ('mat_piso', 'mat_piso'),
            ('esp_cocina', 'esp_cocina'), ('mat_cocinar', 'mat_cocinar'),
            ('srv_higienico', 'srv_higienico'), ('fuente_agua', 'fuente_agua'),
            ('medidor_agua', 'medidor_agua'), ('srv_ducha', 'srv_ducha'),
            ('tipo_alumbrado', 'tipo_alumbrado'), ('sistema_basura', 'sistema_basura'),
            ('tenencia_vivienda', 'tenencia_vivienda'),
        ]
        for stream, col in campos:
            f = ET.SubElement(fields, 'field')
            ET.SubElement(f, 'column_name').text = col
            ET.SubElement(f, 'stream_name').text = stream
        print(f"TableOutput actualizado con {len(campos)} campos!")
        break

tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
print("\nSilver KTR guardado.")

# ====================================================================
# Actualizar Gold SQL - AMBAS tablas de hechos + TODAS dimensiones
# ====================================================================
gold_sql = """
-- =========================================
-- LIMPIAR TODAS LAS TABLAS PREVIAS
-- =========================================
DROP TABLE IF EXISTS fact_estadisticas_laborales CASCADE;
DROP TABLE IF EXISTS fact_condiciones_vivienda CASCADE;
DROP TABLE IF EXISTS dim_laboral CASCADE;
DROP TABLE IF EXISTS dim_infraestructura CASCADE;
DROP TABLE IF EXISTS dim_demografia_trabajador CASCADE;
DROP TABLE IF EXISTS dim_demografia_jefe CASCADE;
DROP TABLE IF EXISTS dim_tiempo CASCADE;
DROP TABLE IF EXISTS dim_geografia CASCADE;

-- =========================================
-- CREAR DIMENSIONES COMPARTIDAS
-- =========================================
CREATE TABLE dim_geografia (
    id_geografia SERIAL PRIMARY KEY,
    area VARCHAR(50),
    ciudad VARCHAR(255),
    estrato VARCHAR(50),
    provincia VARCHAR(255)
);

CREATE TABLE dim_tiempo (
    id_tiempo SERIAL PRIMARY KEY,
    periodo VARCHAR(10),
    anio INT,
    semestre VARCHAR(20),
    trimestre VARCHAR(20),
    mes VARCHAR(20)
);

-- =========================================
-- DIMENSIONES ESPECIFICAS LABORALES
-- =========================================
CREATE TABLE dim_demografia_trabajador (
    id_demografia_trabajador SERIAL PRIMARY KEY,
    sexo VARCHAR(20),
    edad INT,
    rango_edad VARCHAR(30),
    nivel_instruccion VARCHAR(60),
    estado_civil VARCHAR(30),
    autoidentificacion_etnica VARCHAR(50)
);

CREATE TABLE dim_laboral (
    id_laboral SERIAL PRIMARY KEY,
    condicion_actividad VARCHAR(60),
    situacion_empleo VARCHAR(50),
    situacion_desempleo VARCHAR(50),
    rama_actividad VARCHAR(255),
    grupo_ocupacional VARCHAR(255),
    sector_empleo VARCHAR(20),
    categoria_ocupacional VARCHAR(60)
);

-- =========================================
-- DIMENSIONES ESPECIFICAS VIVIENDA
-- =========================================
CREATE TABLE dim_demografia_jefe (
    id_demografia_jefe SERIAL PRIMARY KEY,
    sexo_jefe VARCHAR(20),
    edad_jefe INT,
    rango_edad_jefe VARCHAR(30),
    nivel_instruccion_jefe VARCHAR(60),
    estado_civil_jefe VARCHAR(30),
    autoidentificacion_etnica_jefe VARCHAR(50)
);

CREATE TABLE dim_infraestructura (
    id_infraestructura SERIAL PRIMARY KEY,
    tipo_vivienda VARCHAR(50),
    via_acceso VARCHAR(60),
    material_techo VARCHAR(60),
    material_piso VARCHAR(60),
    num_cuartos INT,
    num_dormitorios INT,
    espacio_cocina VARCHAR(60),
    material_cocinar VARCHAR(60),
    servicio_higienico VARCHAR(60),
    fuente_agua VARCHAR(60),
    medidor_agua VARCHAR(5),
    servicio_ducha VARCHAR(60),
    sistema_basura VARCHAR(60),
    tenencia_vivienda VARCHAR(60),
    tipo_alumbrado VARCHAR(60)
);

-- =========================================
-- TABLAS DE HECHOS
-- =========================================
CREATE TABLE fact_estadisticas_laborales (
    id_fact SERIAL PRIMARY KEY,
    id_geografia INT REFERENCES dim_geografia(id_geografia),
    id_tiempo INT REFERENCES dim_tiempo(id_tiempo),
    id_demografia_trabajador INT REFERENCES dim_demografia_trabajador(id_demografia_trabajador),
    id_laboral INT REFERENCES dim_laboral(id_laboral),
    cantidad_poblacion NUMERIC,
    ingreso_total_expandido NUMERIC,
    horas_totales_expandidas NUMERIC,
    tiempo_busqueda_total_expandido NUMERIC
);

CREATE TABLE fact_condiciones_vivienda (
    id_fact SERIAL PRIMARY KEY,
    id_geografia INT REFERENCES dim_geografia(id_geografia),
    id_tiempo INT REFERENCES dim_tiempo(id_tiempo),
    id_demografia_jefe INT REFERENCES dim_demografia_jefe(id_demografia_jefe),
    id_infraestructura INT REFERENCES dim_infraestructura(id_infraestructura),
    cantidad_hogares NUMERIC,
    habitantes_totales_expandidos NUMERIC,
    cuartos_totales_expandidos NUMERIC,
    dormitorios_totales_expandidos NUMERIC
);

-- =========================================
-- INSERTAR DIMENSION TIEMPO
-- (usa ambas tablas silver para cubrir todos los periodos)
-- =========================================
INSERT INTO dim_tiempo (periodo, anio, semestre, trimestre, mes)
SELECT DISTINCT periodo, anio,
    CASE WHEN CAST(RIGHT(periodo, 2) AS INT) <= 6 THEN 'Semestre 1' ELSE 'Semestre 2' END,
    CASE WHEN CAST(RIGHT(periodo, 2) AS INT) <= 3 THEN 'Trimestre 1'
         WHEN CAST(RIGHT(periodo, 2) AS INT) <= 6 THEN 'Trimestre 2'
         WHEN CAST(RIGHT(periodo, 2) AS INT) <= 9 THEN 'Trimestre 3'
         ELSE 'Trimestre 4' END,
    CASE RIGHT(periodo, 2)
        WHEN '01' THEN 'Enero' WHEN '02' THEN 'Febrero' WHEN '03' THEN 'Marzo'
        WHEN '04' THEN 'Abril' WHEN '05' THEN 'Mayo' WHEN '06' THEN 'Junio'
        WHEN '07' THEN 'Julio' WHEN '08' THEN 'Agosto' WHEN '09' THEN 'Septiembre'
        WHEN '10' THEN 'Octubre' WHEN '11' THEN 'Noviembre' WHEN '12' THEN 'Diciembre'
        ELSE 'Desconocido' END
FROM (
    SELECT periodo, anio FROM enemdu_silver_personas WHERE periodo IS NOT NULL
    UNION
    SELECT periodo, anio FROM enemdu_silver_consolidado WHERE periodo IS NOT NULL
) t;

-- =========================================
-- INSERTAR DIMENSION GEOGRAFIA
-- (usa todas las personas para mayor cobertura geografica)
-- =========================================
INSERT INTO dim_geografia (area, ciudad, estrato, provincia)
SELECT DISTINCT geo_area, ciudad, estrato, provincia
FROM enemdu_silver_personas
WHERE ciudad IS NOT NULL AND ciudad != '';

-- =========================================
-- INSERTAR DIMENSION DEMOGRAFIA TRABAJADOR
-- (TODAS las personas, no solo jefes)
-- =========================================
INSERT INTO dim_demografia_trabajador (sexo, edad, rango_edad, nivel_instruccion, estado_civil, autoidentificacion_etnica)
SELECT DISTINCT dem_sexo, edad, rango_edad, dem_nivel_instruccion, dem_estado_civil, dem_etnia
FROM enemdu_silver_personas
WHERE dem_sexo NOT IN ('Desconocido', '') AND edad > 0;

-- =========================================
-- INSERTAR DIMENSION LABORAL
-- =========================================
INSERT INTO dim_laboral (condicion_actividad, situacion_empleo, situacion_desempleo, rama_actividad, grupo_ocupacional, sector_empleo, categoria_ocupacional)
SELECT DISTINCT condact_label, sit_empleo, sit_desempleo,
    COALESCE(NULLIF(rama1,''), 'No aplica'),
    COALESCE(NULLIF(grupo1,''), 'No aplica'),
    sector_empleo, cat_ocupacional
FROM enemdu_silver_personas;

-- =========================================
-- INSERTAR DIMENSION DEMOGRAFIA JEFE
-- (solo jefes, desde enemdu_silver_consolidado)
-- =========================================
INSERT INTO dim_demografia_jefe (sexo_jefe, edad_jefe, rango_edad_jefe, nivel_instruccion_jefe, estado_civil_jefe, autoidentificacion_etnica_jefe)
SELECT DISTINCT dem_sexo, edad, rango_edad, dem_nivel_instruccion, dem_estado_civil, dem_etnia
FROM enemdu_silver_consolidado
WHERE dem_sexo NOT IN ('Desconocido', '') AND edad > 0;

-- =========================================
-- INSERTAR DIMENSION INFRAESTRUCTURA
-- =========================================
INSERT INTO dim_infraestructura (tipo_vivienda, via_acceso, material_techo, material_piso, num_cuartos, num_dormitorios, espacio_cocina, material_cocinar, servicio_higienico, fuente_agua, medidor_agua, servicio_ducha, sistema_basura, tenencia_vivienda, tipo_alumbrado)
SELECT DISTINCT tipo_vivienda, via_acceso, mat_techo, mat_piso, vi06, vi07, esp_cocina, mat_cocinar, srv_higienico, fuente_agua, medidor_agua, srv_ducha, sistema_basura, tenencia_vivienda, tipo_alumbrado
FROM enemdu_silver_consolidado
WHERE tipo_vivienda IS NOT NULL;

-- =========================================
-- OPTIMIZACIÓN DE RENDIMIENTO: ÍNDICES Y ESTADÍSTICAS
-- =========================================
CREATE INDEX IF NOT EXISTS idx_dim_geo ON dim_geografia (area, ciudad, estrato, provincia);
CREATE INDEX IF NOT EXISTS idx_dim_tiempo ON dim_tiempo (periodo);
CREATE INDEX IF NOT EXISTS idx_dim_demo_trab ON dim_demografia_trabajador (sexo, edad, estado_civil, autoidentificacion_etnica);
CREATE INDEX IF NOT EXISTS idx_dim_laboral ON dim_laboral (condicion_actividad, situacion_empleo, situacion_desempleo, sector_empleo, categoria_ocupacional);
CREATE INDEX IF NOT EXISTS idx_dim_demo_jefe ON dim_demografia_jefe (sexo_jefe, edad_jefe, estado_civil_jefe, autoidentificacion_etnica_jefe);
CREATE INDEX IF NOT EXISTS idx_silver_personas_hogar ON enemdu_silver_personas (id_hogar, periodo);
CREATE INDEX IF NOT EXISTS idx_silver_consolidado_hogar ON enemdu_silver_consolidado (id_hogar, periodo);

ANALYZE enemdu_silver_personas;
ANALYZE enemdu_silver_consolidado;
ANALYZE dim_geografia;
ANALYZE dim_tiempo;
ANALYZE dim_demografia_trabajador;
ANALYZE dim_laboral;
ANALYZE dim_demografia_jefe;
ANALYZE dim_infraestructura;

-- =========================================
-- FACT ESTADISTICAS LABORALES
-- Lee de enemdu_silver_personas (TODAS las personas)
-- =========================================
INSERT INTO fact_estadisticas_laborales (id_geografia, id_tiempo, id_demografia_trabajador, id_laboral, cantidad_poblacion, ingreso_total_expandido, horas_totales_expandidas, tiempo_busqueda_total_expandido)
SELECT
    g.id_geografia,
    t.id_tiempo,
    d.id_demografia_trabajador,
    l.id_laboral,
    SUM(s.fexp),
    SUM(s.ingrl * s.fexp),
    SUM(s.p24 * s.fexp),
    SUM(s.p33 * s.fexp)
FROM enemdu_silver_personas s
JOIN dim_geografia g ON s.geo_area = g.area AND s.ciudad = g.ciudad AND s.estrato = g.estrato AND s.provincia = g.provincia
JOIN dim_tiempo t ON s.periodo = t.periodo
JOIN dim_demografia_trabajador d ON s.dem_sexo = d.sexo AND s.edad = d.edad AND s.dem_nivel_instruccion = d.nivel_instruccion AND s.dem_estado_civil = d.estado_civil AND s.dem_etnia = d.autoidentificacion_etnica
JOIN dim_laboral l ON s.condact_label = l.condicion_actividad AND s.sit_empleo = l.situacion_empleo AND s.sit_desempleo = l.situacion_desempleo AND COALESCE(NULLIF(s.rama1, ''), 'No aplica') = l.rama_actividad AND COALESCE(NULLIF(s.grupo1, ''), 'No aplica') = l.grupo_ocupacional AND s.sector_empleo = l.sector_empleo AND s.cat_ocupacional = l.categoria_ocupacional
WHERE s.periodo IS NOT NULL AND s.ciudad IS NOT NULL AND s.dem_sexo NOT IN ('Desconocido','')
GROUP BY g.id_geografia, t.id_tiempo, d.id_demografia_trabajador, l.id_laboral;

-- =========================================
-- FACT CONDICIONES VIVIENDA
-- Lee de enemdu_silver_consolidado (jefes + viviendas)
-- =========================================
INSERT INTO fact_condiciones_vivienda (id_geografia, id_tiempo, id_demografia_jefe, id_infraestructura, cantidad_hogares, habitantes_totales_expandidos, cuartos_totales_expandidos, dormitorios_totales_expandidos)
WITH hh_sizes AS (
    SELECT id_hogar, periodo, COUNT(*) as cant_miembros
    FROM enemdu_silver_personas
    GROUP BY id_hogar, periodo
)
SELECT
    g.id_geografia,
    t.id_tiempo,
    dj.id_demografia_jefe,
    i.id_infraestructura,
    SUM(s.fexp),
    SUM(COALESCE(h.cant_miembros, 1) * s.fexp),
    SUM(s.vi06 * s.fexp),
    SUM(s.vi07 * s.fexp)
FROM enemdu_silver_consolidado s
LEFT JOIN hh_sizes h ON s.id_hogar = h.id_hogar AND s.periodo = h.periodo
JOIN dim_geografia g ON s.geo_area = g.area AND s.ciudad = g.ciudad AND s.estrato = g.estrato AND s.provincia = g.provincia
JOIN dim_tiempo t ON s.periodo = t.periodo
JOIN dim_demografia_jefe dj ON s.dem_sexo = dj.sexo_jefe AND s.edad = dj.edad_jefe AND s.dem_nivel_instruccion = dj.nivel_instruccion_jefe AND s.dem_estado_civil = dj.estado_civil_jefe AND s.dem_etnia = dj.autoidentificacion_etnica_jefe
JOIN dim_infraestructura i ON s.tipo_vivienda = i.tipo_vivienda AND s.via_acceso = i.via_acceso AND s.mat_techo = i.material_techo AND s.mat_piso = i.material_piso AND s.vi06 = i.num_cuartos AND s.vi07 = i.num_dormitorios AND s.esp_cocina = i.espacio_cocina AND s.mat_cocinar = i.material_cocinar AND s.srv_higienico = i.servicio_higienico AND s.fuente_agua = i.fuente_agua AND s.medidor_agua = i.medidor_agua AND s.srv_ducha = i.servicio_ducha AND s.sistema_basura = i.sistema_basura AND s.tenencia_vivienda = i.tenencia_vivienda AND s.tipo_alumbrado = i.tipo_alumbrado
WHERE s.periodo IS NOT NULL AND s.ciudad IS NOT NULL AND s.tipo_vivienda IS NOT NULL AND s.dem_sexo NOT IN ('Desconocido','')
GROUP BY g.id_geografia, t.id_tiempo, dj.id_demografia_jefe, i.id_infraestructura;
"""

tree_gold = ET.parse('ETL_Gold_Maestro.ktr')
root_gold = tree_gold.getroot()
for step in root_gold.findall('step'):
    if step.find('name').text == 'Generar DW (Constelacion)':
        step.find('sql').text = gold_sql
        break

tree_gold.write('ETL_Gold_Maestro.ktr', encoding='utf-8', xml_declaration=True)
print("Gold KTR actualizado con AMBAS tablas de hechos y TODAS las dimensiones!")
print("\nRESUMEN:")
print("  Silver guarda:", len(campos), "columnas limpias")
print("  Gold crea: 6 dimensiones + 2 tablas de hechos")
print("  - dim_geografia, dim_tiempo")
print("  - dim_demografia_trabajador, dim_laboral (para laboral)")
print("  - dim_demografia_jefe, dim_infraestructura (para vivienda)")
print("  - fact_estadisticas_laborales")
print("  - fact_condiciones_vivienda")
