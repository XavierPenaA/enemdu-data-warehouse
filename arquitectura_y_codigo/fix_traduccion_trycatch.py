import xml.etree.ElementTree as ET

tree = ET.parse('etl_silver_maestro.ktr')
root = tree.getroot()

# Campos que SI existen en el SV Viviendas (los 18 detectados)
# + campos del Merge Join que vienen de personas (p02, p03, etc.)
# Todos los demas vi_* necesitan try-catch

js_vivienda_fixed = """
// === PERSONAS (vienen del merge join) - con try-catch ===
var p02_val = 0; try { p02_val = (p02==null||String(p02).trim()=='')?0:parseInt(String(p02).trim()); } catch(e) {}
var p03_val = 0; try { p03_val = (p03==null||String(p03).trim()=='')?0:parseInt(String(p03).trim()); } catch(e) {}
var p06_val = 0; try { p06_val = (p06==null||String(p06).trim()=='')?0:parseInt(String(p06).trim()); } catch(e) {}
var p10a_val = 0; try { p10a_val = (p10a==null||String(p10a).trim()=='')?0:parseInt(String(p10a).trim()); } catch(e) {}
var p15_val = 0; try { p15_val = (p15==null||String(p15).trim()=='')?0:parseInt(String(p15).trim()); } catch(e) {}
var p24_val = 0; try { p24_val = (p24==null||String(p24).trim()=='')?0:parseFloat(String(p24).trim().replace(',','.')); if(isNaN(p24_val))p24_val=0; } catch(e) {}
var p33_val = 0; try { p33_val = (p33==null||String(p33).trim()=='')?0:parseFloat(String(p33).trim().replace(',','.')); if(isNaN(p33_val))p33_val=0; } catch(e) {}
var p42_val = 0; try { p42_val = (p42==null||String(p42).trim()=='')?0:parseInt(String(p42).trim()); } catch(e) {}
var condact_val = 0; try { condact_val = (condact==null||String(condact).trim()=='')?0:parseInt(String(condact).trim()); } catch(e) {}
var empleo_val = 0; try { empleo_val = (empleo==null||String(empleo).trim()=='')?0:parseInt(String(empleo).trim()); } catch(e) {}
var desempleo_val = 0; try { desempleo_val = (desempleo==null||String(desempleo).trim()=='')?0:parseInt(String(desempleo).trim()); } catch(e) {}
var secemp_val = 0; try { secemp_val = (secemp==null||String(secemp).trim()=='')?0:parseInt(String(secemp).trim()); } catch(e) {}
var area_val = 0; try { area_val = (area==null||String(area).trim()=='')?0:parseInt(String(area).trim()); } catch(e) {}
var fexp_val = 0; try { fexp_val = parseFloat(String(fexp).trim().replace(',','.')); if(isNaN(fexp_val))fexp_val=0; } catch(e) {}
var ingrl_val = 0; try { ingrl_val = parseFloat(String(ingrl).trim().replace(',','.')); if(isNaN(ingrl_val))ingrl_val=0; } catch(e) {}

// === VIVIENDA - campos que SI existen en SV ===
var vi06_val = 0; try { vi06_val = (vi06==null||String(vi06).trim()=='')?0:parseInt(String(vi06).trim()); } catch(e) {}
var vi07_val = 0; try { vi07_val = (vi07==null||String(vi07).trim()=='')?0:parseInt(String(vi07).trim()); } catch(e) {}
var vi01_val = 0; try { vi01_val = (vi01==null||String(vi01).trim()=='')?0:parseInt(String(vi01).trim()); } catch(e) {}
var vi02_val = 0; try { vi02_val = (vi02==null||String(vi02).trim()=='')?0:parseInt(String(vi02).trim()); } catch(e) {}
var vi03a_val = 0; try { vi03a_val = (vi03a==null||String(vi03a).trim()=='')?0:parseInt(String(vi03a).trim()); } catch(e) {}
var vi04a_val = 0; try { vi04a_val = (vi04a==null||String(vi04a).trim()=='')?0:parseInt(String(vi04a).trim()); } catch(e) {}
var vi09_val = 0; try { vi09_val = (vi09==null||String(vi09).trim()=='')?0:parseInt(String(vi09).trim()); } catch(e) {}
var vi10_val = 0; try { vi10_val = (vi10==null||String(vi10).trim()=='')?0:parseInt(String(vi10).trim()); } catch(e) {}
var vi11_val = 0; try { vi11_val = (vi11==null||String(vi11).trim()=='')?0:parseInt(String(vi11).trim()); } catch(e) {}
var vi12_val = 0; try { vi12_val = (vi12==null||String(vi12).trim()=='')?0:parseInt(String(vi12).trim()); } catch(e) {}
var vi14_val = 0; try { vi14_val = (vi14==null||String(vi14).trim()=='')?0:parseInt(String(vi14).trim()); } catch(e) {}

// === CAMPOS OPCIONALES (pueden no estar en el SV) ===
var vi07b_val = 0; try { vi07b_val = (vi07b==null||String(vi07b).trim()=='')?0:parseInt(String(vi07b).trim()); } catch(e) {}
var vi08_val = 0; try { vi08_val = (vi08==null||String(vi08).trim()=='')?0:parseInt(String(vi08).trim()); } catch(e) {}
var vi10_101 = 0; try { vi10_101 = (vi101==null||String(vi101).trim()=='')?0:parseInt(String(vi101).trim()); } catch(e) {}
var vi13_val = 0; try { vi13_val = (vi13==null||String(vi13).trim()=='')?0:parseInt(String(vi13).trim()); } catch(e) {}
var vi03b_val = 0; try { vi03b_val = (vi03b==null||String(vi03b).trim()=='')?0:parseInt(String(vi03b).trim()); } catch(e) {}
var vi04b_val = 0; try { vi04b_val = (vi04b==null||String(vi04b).trim()=='')?0:parseInt(String(vi04b).trim()); } catch(e) {}
var vi05a_val = 0; try { vi05a_val = (vi05a==null||String(vi05a).trim()=='')?0:parseInt(String(vi05a).trim()); } catch(e) {}
var vi05b_val = 0; try { vi05b_val = (vi05b==null||String(vi05b).trim()=='')?0:parseInt(String(vi05b).trim()); } catch(e) {}

// Periodo
var periodo_str = ''; try { periodo_str = (periodo==null)?'':String(periodo).trim(); } catch(e) {}
var periodo_ok = (periodo_str.length==6 && !isNaN(parseInt(periodo_str))) ? periodo_str : null;
var anio_ok = (periodo_ok!=null) ? parseInt(periodo_ok.substring(0,4)) : null;

// === DICCIONARIOS DEMOGRAFIA ===
var dem_sexo = (p02_val==1)?'Hombre':(p02_val==2)?'Mujer':'Desconocido';
var dem_estado_civil = 'Desconocido';
if (p06_val==1) dem_estado_civil='Unido'; else if (p06_val==2) dem_estado_civil='Casado';
else if (p06_val==3) dem_estado_civil='Divorciado'; else if (p06_val==4) dem_estado_civil='Viudo';
else if (p06_val==5) dem_estado_civil='Separado'; else if (p06_val==6) dem_estado_civil='Soltero';

var dem_nivel = 'Desconocido';
if (p10a_val==1) dem_nivel='Ninguno'; else if (p10a_val==2) dem_nivel='Alfabetizacion';
else if (p10a_val==3) dem_nivel='Primaria'; else if (p10a_val==4) dem_nivel='Secundaria';
else if (p10a_val==5) dem_nivel='Educacion basica'; else if (p10a_val==6) dem_nivel='Bachillerato';
else if (p10a_val==7) dem_nivel='Postbachillerato'; else if (p10a_val==8) dem_nivel='Superior no universitaria';
else if (p10a_val==9) dem_nivel='Superior universitaria'; else if (p10a_val==10) dem_nivel='Postgrado';

var dem_etnia = 'Otro';
if (p15_val==1) dem_etnia='Indigena'; else if (p15_val==2) dem_etnia='Afroecuatoriano';
else if (p15_val==3) dem_etnia='Negro'; else if (p15_val==4) dem_etnia='Mulato';
else if (p15_val==5) dem_etnia='Montubio'; else if (p15_val==6) dem_etnia='Mestizo';
else if (p15_val==7) dem_etnia='Blanco';

var rango_edad = 'Desconocido';
if (p03_val>0) {
  if (p03_val<15) rango_edad='Menores de 15'; else if (p03_val<25) rango_edad='15-24 anos';
  else if (p03_val<40) rango_edad='25-39 anos'; else if (p03_val<65) rango_edad='40-64 anos';
  else rango_edad='65 anos y mas';
}
var geo_area = (area_val==1)?'Urbana':(area_val==2)?'Rural':'Desconocido';

var condact_label = 'Inactivo';
if (condact_val==1) condact_label='Empleo Adecuado'; else if (condact_val==2) condact_label='Subempleo por horas';
else if (condact_val==3) condact_label='Subempleo por ingresos'; else if (condact_val==4) condact_label='Otro empleo inadecuado';
else if (condact_val==5) condact_label='Empleo no remunerado'; else if (condact_val==7) condact_label='Desempleo abierto';
else if (condact_val==8) condact_label='Desempleo oculto'; else if (condact_val==9) condact_label='Inactivo';

var sit_empleo = 'No en PEA';
if (empleo_val==1) sit_empleo='Empleado adecuado'; else if (empleo_val==2) sit_empleo='Subempleado';
var sit_desempleo = 'No desempleado';
if (desempleo_val==1) sit_desempleo='Desempleado abierto'; else if (desempleo_val==2) sit_desempleo='Desempleado oculto';
var sector_empleo = (secemp_val==1)?'Formal':(secemp_val==2)?'Informal':'No aplica';
var cat_ocupacional = 'No aplica';
if (p42_val==1) cat_ocupacional='Empleado gobierno'; else if (p42_val==2) cat_ocupacional='Empleado privado';
else if (p42_val==3) cat_ocupacional='Jornalero/peon'; else if (p42_val==4) cat_ocupacional='Patrono';
else if (p42_val==5) cat_ocupacional='Socio activo'; else if (p42_val==6) cat_ocupacional='Cuenta propia';
else if (p42_val==7) cat_ocupacional='Trabajador no remunerado'; else if (p42_val==8) cat_ocupacional='Empleado domestico';

var prov_str = '00'; try { prov_str = (prov==null||String(prov).trim()=='')?'00':String(prov).trim().padStart(2,'0'); } catch(e) {}
var provincia_label = 'Desconocido';
if (prov_str=='01') provincia_label='Azuay'; else if (prov_str=='02') provincia_label='Bolivar';
else if (prov_str=='03') provincia_label='Canar'; else if (prov_str=='04') provincia_label='Carchi';
else if (prov_str=='05') provincia_label='Cotopaxi'; else if (prov_str=='06') provincia_label='Chimborazo';
else if (prov_str=='07') provincia_label='El Oro'; else if (prov_str=='08') provincia_label='Esmeraldas';
else if (prov_str=='09') provincia_label='Guayas'; else if (prov_str=='10') provincia_label='Imbabura';
else if (prov_str=='11') provincia_label='Loja'; else if (prov_str=='12') provincia_label='Los Rios';
else if (prov_str=='13') provincia_label='Manabi'; else if (prov_str=='14') provincia_label='Morona Santiago';
else if (prov_str=='15') provincia_label='Napo'; else if (prov_str=='16') provincia_label='Pastaza';
else if (prov_str=='17') provincia_label='Pichincha'; else if (prov_str=='18') provincia_label='Tungurahua';
else if (prov_str=='19') provincia_label='Zamora Chinchipe'; else if (prov_str=='20') provincia_label='Galapagos';
else if (prov_str=='21') provincia_label='Sucumbios'; else if (prov_str=='22') provincia_label='Orellana';
else if (prov_str=='23') provincia_label='Santo Domingo'; else if (prov_str=='24') provincia_label='Santa Elena';

// === DICCIONARIOS INFRAESTRUCTURA ===
var tipo_vivienda = 'Otro';
if (vi02_val==1) tipo_vivienda='Casa'; else if (vi02_val==2) tipo_vivienda='Departamento';
else if (vi02_val==3) tipo_vivienda='Cuarto inquilinato'; else if (vi02_val==4) tipo_vivienda='Choza';

var via_acceso = 'Desconocido';
if (vi01_val==1) via_acceso='Calle'; else if (vi01_val==2) via_acceso='Camino';
else if (vi01_val==3) via_acceso='Camino de herradura'; else if (vi01_val==4) via_acceso='Sendero';
else if (vi01_val==5) via_acceso='Rio/Mar';

var mat_techo = 'Otro';
if (vi03a_val==1) mat_techo='Hormigon/losa'; else if (vi03a_val==2) mat_techo='Asbesto';
else if (vi03a_val==3) mat_techo='Zinc'; else if (vi03a_val==4) mat_techo='Teja';
else if (vi03a_val==5) mat_techo='Paja/hoja palma';

var mat_piso = 'Otro';
if (vi04a_val==1) mat_piso='Duela/parquet'; else if (vi04a_val==2) mat_piso='Tabla/tablon';
else if (vi04a_val==3) mat_piso='Ceramica/baldosa'; else if (vi04a_val==4) mat_piso='Ladrillo';
else if (vi04a_val==5) mat_piso='Cemento'; else if (vi04a_val==6) mat_piso='Tierra';
else if (vi04a_val==7) mat_piso='Cana';

var esp_cocina = 'Desconocido';
if (vi07b_val==1) esp_cocina='Cuarto exclusivo'; else if (vi07b_val==2) esp_cocina='Espacio dormitorio/comedor';
else if (vi07b_val==3) esp_cocina='Sin cocina';

var mat_cocinar = 'Desconocido';
if (vi08_val==1) mat_cocinar='Gas'; else if (vi08_val==2) mat_cocinar='Lena/carbon';
else if (vi08_val==3) mat_cocinar='Electricidad'; else if (vi08_val==4) mat_cocinar='Residuos vegetales';
else if (vi08_val==5) mat_cocinar='No cocina';

var srv_higienico = 'Desconocido';
if (vi09_val==1) srv_higienico='Inodoro y alcantarillado'; else if (vi09_val==2) srv_higienico='Inodoro y pozo septico';
else if (vi09_val==3) srv_higienico='Inodoro y pozo ciego'; else if (vi09_val==4) srv_higienico='Letrina';
else if (vi09_val==5) srv_higienico='No tiene';

var fuente_agua = 'Desconocido';
if (vi10_val==1) fuente_agua='Red publica'; else if (vi10_val==2) fuente_agua='Pila/pileta publica';
else if (vi10_val==3) fuente_agua='Ojo de agua/vertiente'; else if (vi10_val==4) fuente_agua='Rio/quebrada';
else if (vi10_val==5) fuente_agua='Agua lluvia'; else if (vi10_val==6) fuente_agua='Carro repartidor';

var medidor_agua = (vi10_101==1)?'Si':'No';

var srv_ducha = 'No tiene';
if (vi11_val==1) srv_ducha='Dentro de la vivienda'; else if (vi11_val==2) srv_ducha='Fuera de la vivienda';

var tipo_alumbrado = 'No tiene';
if (vi12_val==1) tipo_alumbrado='Red empresa electrica'; else if (vi12_val==2) tipo_alumbrado='Panel solar';
else if (vi12_val==3) tipo_alumbrado='Planta/generador'; else if (vi12_val==4) tipo_alumbrado='No tiene alumbrado';

var sistema_basura = 'Desconocido';
if (vi13_val==1) sistema_basura='Carro recolector'; else if (vi13_val==2) sistema_basura='Terreno baldio';
else if (vi13_val==3) sistema_basura='Quema'; else if (vi13_val==4) sistema_basura='Entierra';
else if (vi13_val==5) sistema_basura='Arroja al rio';

var tenencia_vivienda = 'Otro';
if (vi14_val==1) tenencia_vivienda='Propia totalmente pagada'; else if (vi14_val==2) tenencia_vivienda='Propia pagandose';
else if (vi14_val==3) tenencia_vivienda='Arrendada'; else if (vi14_val==4) tenencia_vivienda='Prestada/cedida';
else if (vi14_val==5) tenencia_vivienda='Por servicios';
"""

for step in root.findall('step'):
    if step.find('name').text == 'Traduccion Diccionarios':
        for script in step.findall('.//jsScript_script'):
            script.text = js_vivienda_fixed
        print("Traduccion Diccionarios actualizado con try-catch en TODOS los campos!")
        break

tree.write('etl_silver_maestro.ktr', encoding='utf-8', xml_declaration=True)
print("KTR guardado. Listo para ejecutar!")
