import psycopg2
import xml.etree.ElementTree as ET

# ============================================================
# 1. CREAR TABLA enemdu_silver_personas EN POSTGRESQL
# ============================================================
conn = psycopg2.connect(host='localhost', port=5432, dbname='enemdu_dw', user='postgres', password='admin')
cur = conn.cursor()
cur.execute("""
DROP TABLE IF EXISTS enemdu_silver_personas CASCADE;
CREATE TABLE enemdu_silver_personas (
    id_persona      TEXT,
    id_hogar        TEXT,
    ciudad          TEXT,
    estrato         TEXT,
    prov            TEXT,
    rama1           TEXT,
    grupo1          TEXT,
    periodo         TEXT,
    anio            INTEGER,
    area            INTEGER,
    p02             INTEGER,
    edad            INTEGER,
    p06             INTEGER,
    p10a            INTEGER,
    p15             INTEGER,
    p24             NUMERIC,
    p33             NUMERIC,
    p42             INTEGER,
    condact         INTEGER,
    empleo          INTEGER,
    desempleo       INTEGER,
    secemp          INTEGER,
    fexp            NUMERIC,
    ingrl           NUMERIC,
    dem_sexo        TEXT,
    dem_estado_civil TEXT,
    dem_nivel_instruccion TEXT,
    dem_etnia       TEXT,
    rango_edad      TEXT,
    geo_area        TEXT,
    condact_label   TEXT,
    sit_empleo      TEXT,
    sit_desempleo   TEXT,
    sector_empleo   TEXT,
    cat_ocupacional TEXT,
    provincia       TEXT
);
""")
conn.commit()
cur.close()
conn.close()
print("Tabla enemdu_silver_personas creada en PostgreSQL!")

# ============================================================
# 2. CORREGIR JS: envolver campos opcionales en try-catch
# ============================================================
tree = ET.parse('etl_silver_maestro.ktr')
root = tree.getroot()

js_laboral_fixed = """
// === LIMPIEZA CON TRY-CATCH PARA CAMPOS OPCIONALES ===
var p02_val = 0;
try { p02_val = (p02==null||String(p02).trim()=='')?0:parseInt(String(p02).trim()); } catch(e) {}

var p03_val = 0;
try { p03_val = (p03==null||String(p03).trim()=='')?0:parseInt(String(p03).trim()); } catch(e) {}

var p06_val = 0;
try { p06_val = (p06==null||String(p06).trim()=='')?0:parseInt(String(p06).trim()); } catch(e) {}

var p10a_val = 0;
try { p10a_val = (p10a==null||String(p10a).trim()=='')?0:parseInt(String(p10a).trim()); } catch(e) {}

var p15_val = 0;
try { p15_val = (p15==null||String(p15).trim()=='')?0:parseInt(String(p15).trim()); } catch(e) {}

var p24_val = 0;
try { p24_val = (p24==null||String(p24).trim()=='')?0:parseFloat(String(p24).trim().replace(',','.')); if(isNaN(p24_val)) p24_val=0; } catch(e) {}

var p33_val = 0;
try { p33_val = (p33==null||String(p33).trim()=='')?0:parseFloat(String(p33).trim().replace(',','.')); if(isNaN(p33_val)) p33_val=0; } catch(e) {}

var p42_val = 0;
try { p42_val = (p42==null||String(p42).trim()=='')?0:parseInt(String(p42).trim()); } catch(e) {}

var area_val = 0;
try { area_val = (area==null||String(area).trim()=='')?0:parseInt(String(area).trim()); } catch(e) {}

var condact_val = 0;
try { condact_val = (condact==null||String(condact).trim()=='')?0:parseInt(String(condact).trim()); } catch(e) {}

var empleo_val = 0;
try { empleo_val = (empleo==null||String(empleo).trim()=='')?0:parseInt(String(empleo).trim()); } catch(e) {}

var desempleo_val = 0;
try { desempleo_val = (desempleo==null||String(desempleo).trim()=='')?0:parseInt(String(desempleo).trim()); } catch(e) {}

var secemp_val = 0;
try { secemp_val = (secemp==null||String(secemp).trim()=='')?0:parseInt(String(secemp).trim()); } catch(e) {}

var fexp_val = 0;
try { fexp_val = parseFloat(String(fexp).trim().replace(',','.')); if(isNaN(fexp_val)) fexp_val=0; } catch(e) {}

var ingrl_val = 0;
try { ingrl_val = parseFloat(String(ingrl).trim().replace(',','.')); if(isNaN(ingrl_val)) ingrl_val=0; } catch(e) {}

// Periodo
var periodo_str = '';
try { periodo_str = (periodo==null)?'':String(periodo).trim(); } catch(e) {}
var periodo_ok = (periodo_str.length==6 && !isNaN(parseInt(periodo_str))) ? periodo_str : null;
var anio_ok = (periodo_ok!=null) ? parseInt(periodo_ok.substring(0,4)) : null;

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
if (p03_val>0) {
  if (p03_val<15) rango_edad='Menores de 15';
  else if (p03_val<25) rango_edad='15-24 anos';
  else if (p03_val<40) rango_edad='25-39 anos';
  else if (p03_val<65) rango_edad='40-64 anos';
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

var prov_str = '';
try { prov_str = (prov==null||String(prov).trim()=='')?'00':String(prov).trim().padStart(2,'0'); } catch(e) { prov_str='00'; }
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

for step in root.findall('step'):
    if step.find('name').text == 'JS Limpieza Laboral':
        for script in step.findall('.//jsScript_script'):
            script.text = js_laboral_fixed
        print("JS Limpieza Laboral actualizado con try-catch en todos los campos!")
        break

tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
print("KTR guardado!")
