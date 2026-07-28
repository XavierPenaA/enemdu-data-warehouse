"""
Script para tomar capturas de pantalla usando la API nativa de Metabase (export a PNG).
Metabase permite exportar cards individuales como imagen usando /api/card/:id/query/json
y el endpoint de public sharing.
"""
import requests
import os
import time

BASE = 'http://localhost:3000'
OUT_DIR = r'C:\Users\xavit\.gemini\antigravity-ide\brain\42e384f9-c4cd-4903-8622-9e2e55e7ed18'

# Login
token = requests.post(f'{BASE}/api/session', 
    json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}, 
    timeout=10).json()['id']
h = {'X-Metabase-Session': token}

print(f'Login OK. Token: {token[:8]}...')

# Obtener info de los dashboards
dashboards = {
    2: 'Estadísticas Laborales',
    3: 'Condiciones de Vivienda', 
    4: 'OLAP Cubos'
}

# Exportar datos de cards pivot para documentación
print('\n--- Exportando datos de cards pivot ---')
pivot_cards = {
    74: 'P1_PEA_Desempleo',
    76: 'P2_Ingreso_Instruccion',
    78: 'P3_Horas_Semanales',
    80: 'P4_Tipo_Empleo',
    84: 'P6_Informalidad',
    86: 'P7_Cobertura_Agua_Luz',
    90: 'P9_Hacinamiento',
}

for card_id, name in pivot_cards.items():
    try:
        r = requests.post(f'{BASE}/api/card/{card_id}/query/json', 
            headers=h, json={}, timeout=30)
        data = r.json()
        if isinstance(data, list) and len(data) > 0:
            print(f'  Card {card_id} ({name}): {len(data)} filas OK')
            # Guardar primeras 5 filas para muestra
            print(f'    Columnas: {list(data[0].keys())[:5]}')
            print(f'    Muestra: {data[0]}')
        else:
            print(f'  Card {card_id} ({name}): {data}')
    except Exception as e:
        print(f'  Card {card_id} ERROR: {e}')

# Verificar que todos los dashboards tienen cards
print('\n--- Verificando dashboards ---')
for dash_id, dash_name in dashboards.items():
    r = requests.get(f'{BASE}/api/dashboard/{dash_id}', headers=h, timeout=10)
    d = r.json()
    cards = d.get('dashcards', d.get('ordered_cards', []))
    print(f'  Dashboard {dash_id} ({dash_name}): {len(cards)} cards')
    for card in cards[:3]:
        card_info = card.get('card', {})
        print(f'    - Card {card_info.get("id", "?")}: {card_info.get("name", "?")} [{card_info.get("display", "?")}]')

print('\nDone!')
