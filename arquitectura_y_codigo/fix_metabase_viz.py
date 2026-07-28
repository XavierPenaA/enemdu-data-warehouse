"""
Corrige las visualization_settings de las cards que tienen error de ejes en Metabase v0.50
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import requests

BASE = "http://localhost:3000"
token = requests.post(f'{BASE}/api/session',
    json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}).json()['id']
h = {'X-Metabase-Session': token, 'Content-Type': 'application/json'}
print('[OK] Login')

# Configuraciones de visualizacion para cada pregunta
VIZ_CONFIGS = {
    'P1. PEA y Desempleo por': {
        'display': 'bar',
        'visualization_settings': {
            'graph.dimensions': ['anio', 'area'],
            'graph.metrics': ['pea', 'desempleados'],
            'graph.x_axis.title_text': 'Ano',
            'graph.y_axis.title_text': 'Personas',
            'stackable.stack_type': 'stacked',
            'graph.label_value_frequency': 'fit'
        }
    },
    'P2. Ingreso Promedio': {
        'display': 'bar',
        'visualization_settings': {
            'graph.dimensions': ['nivel_instruccion'],
            'graph.metrics': ['ingreso_promedio'],
            'graph.x_axis.title_text': 'Nivel de Instruccion',
            'graph.y_axis.title_text': 'Ingreso Promedio (USD)',
            'graph.series_order': [{'key': 'Hombre', 'enabled': True}, {'key': 'Mujer', 'enabled': True}]
        }
    },
    'P3. Horas Semanales': {
        'display': 'bar',
        'visualization_settings': {
            'graph.dimensions': ['categoria_ocupacional'],
            'graph.metrics': ['promedio_horas'],
            'graph.x_axis.title_text': 'Categoria Ocupacional',
            'graph.y_axis.title_text': 'Horas Promedio/Semana'
        }
    },
    'P4. Empleo Adecuado': {
        'display': 'bar',
        'visualization_settings': {
            'graph.dimensions': ['condicion_actividad'],
            'graph.metrics': ['poblacion'],
            'graph.x_axis.title_text': 'Condicion de Actividad',
            'graph.y_axis.title_text': 'Poblacion'
        }
    },
    'P5. Tiempo de Busqueda': {
        'display': 'bar',
        'visualization_settings': {
            'graph.dimensions': ['nivel_instruccion'],
            'graph.metrics': ['promedio_semanas'],
            'graph.x_axis.title_text': 'Nivel de Instruccion',
            'graph.y_axis.title_text': 'Semanas Promedio'
        }
    },
    'P6. Trabajadores Informales': {
        'display': 'bar',
        'visualization_settings': {
            'graph.dimensions': ['rango_edad'],
            'graph.metrics': ['trabajadores_informales', 'ingreso_promedio'],
            'graph.x_axis.title_text': 'Rango de Edad',
            'graph.y_axis.title_text': 'Trabajadores Informales'
        }
    },
    'P7. Acceso a Agua': {
        'display': 'bar',
        'visualization_settings': {
            'graph.dimensions': ['provincia'],
            'graph.metrics': ['pct_agua_publica', 'pct_luz_electrica'],
            'graph.x_axis.title_text': 'Provincia',
            'graph.y_axis.title_text': 'Porcentaje (%)'
        }
    },
    'P8. Hogares con Piso': {
        'display': 'bar',
        'visualization_settings': {
            'graph.dimensions': ['rango_edad_jefe'],
            'graph.metrics': ['hogares_piso_tierra'],
            'graph.x_axis.title_text': 'Rango de Edad del Jefe',
            'graph.y_axis.title_text': 'Hogares con Piso de Tierra'
        }
    },
    'P9. Hacinamiento': {
        'display': 'line',
        'visualization_settings': {
            'graph.dimensions': ['anio', 'area'],
            'graph.metrics': ['cuartos_por_hogar', 'dormitorios_por_hogar'],
            'graph.x_axis.title_text': 'Ano',
            'graph.y_axis.title_text': 'Promedio por Hogar'
        }
    },
    'P10. Tenencia de Vivienda': {
        'display': 'bar',
        'visualization_settings': {
            'graph.dimensions': ['tenencia_vivienda'],
            'graph.metrics': ['hogares'],
            'graph.x_axis.title_text': 'Tipo de Tenencia',
            'graph.y_axis.title_text': 'Numero de Hogares'
        }
    },
    'P11. Tipo de Alumbrado': {
        'display': 'pie',
        'visualization_settings': {
            'pie.dimension': 'tipo_alumbrado',
            'pie.metric': 'hogares'
        }
    },
    'P12. Hacinamiento Critico': {
        'display': 'bar',
        'visualization_settings': {
            'graph.dimensions': ['provincia'],
            'graph.metrics': ['hogares_criticos'],
            'graph.x_axis.title_text': 'Provincia',
            'graph.y_axis.title_text': 'Hogares Criticos'
        }
    },
}

# Obtener todas las cards y actualizar sus visualization_settings
all_cards = requests.get(f'{BASE}/api/card', headers=h).json()
print(f'Total cards: {len(all_cards)}')

updated = 0
for card in all_cards:
    card_name = card['name']
    card_id = card['id']

    # Buscar config que aplica
    for key, config in VIZ_CONFIGS.items():
        if key in card_name or key.replace('Busqueda', 'Búsqueda').replace('Critico', 'Crítico') in card_name:
            # Actualizar la card
            update_payload = {
                'display': config['display'],
                'visualization_settings': config['visualization_settings']
            }
            r = requests.put(f'{BASE}/api/card/{card_id}', headers=h, json=update_payload)
            if r.status_code == 200:
                print(f'  [OK] Actualizado: {card_name} -> {config["display"]}')
                updated += 1
            else:
                print(f'  [WARN] {card_name}: {r.status_code} - {r.text[:100]}')
            break

print(f'\nTotal actualizadas: {updated}/12')
print(f'Abre los dashboards:')
print(f'  http://localhost:3000/dashboard/2')
print(f'  http://localhost:3000/dashboard/3')
