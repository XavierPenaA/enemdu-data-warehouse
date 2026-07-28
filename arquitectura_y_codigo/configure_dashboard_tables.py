import requests
import json

BASE = 'http://localhost:3000'
token = requests.post(f'{BASE}/api/session', json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}).json()['id']
h = {'X-Metabase-Session': token, 'Content-Type': 'application/json'}

# Fetch cards
all_cards = requests.get(f'{BASE}/api/card', headers=h).json()

# Filter Base SQL cards (P1-P6 and P7-P12)
base_cards = {}
for c in all_cards:
    if '[Base SQL]' in c['name'] and not c.get('archived'):
        base_cards[c['name']] = c

# Sort cards into lists
labor_cards = []
housing_cards = []

for i in range(1, 7):
    name = f"[Base SQL] P{i}:"
    matched = [c for name_key, c in base_cards.items() if name_key.startswith(name)]
    if matched:
        labor_cards.append(matched[0])

for i in range(7, 13):
    name = f"[Base SQL] P{i}:"
    matched = [c for name_key, c in base_cards.items() if name_key.startswith(name)]
    if matched:
        housing_cards.append(matched[0])

print(f"Found {len(labor_cards)} labor base cards and {len(housing_cards)} housing base cards.")

# Define parameters (filters)
parameters = [
    {
        "name": "Año",
        "slug": "anio",
        "id": "year_param",
        "type": "category"
    },
    {
        "name": "Provincia",
        "slug": "provincia",
        "id": "prov_param",
        "type": "category"
    },
    {
        "name": "Área",
        "slug": "area",
        "id": "area_param",
        "type": "category"
    }
]

def update_dashboard(dash_id, cards_list, dash_name):
    print(f"\nUpdating {dash_name} (id={dash_id}) with Base SQL tables...")
    
    dashcards = []
    for i, card in enumerate(cards_list):
        row = i * 6
        col = 0
        
        # Build parameter mappings based on card's columns
        mappings = []
        
        # Let's check columns in result_metadata or default
        columns = [col['name'] for col in card.get('result_metadata', [])] if card.get('result_metadata') else []
        if not columns:
            columns = ["Año", "Provincia", "Área"] # fallback
            
        print(f"  Card '{card['name']}' has columns: {columns}")
        
        if "Año" in columns:
            mappings.append({
                "parameter_id": "year_param",
                "target": ["dimension", ["field", "Año", {"base-type": "type/Text"}]]
            })
        if "Provincia" in columns:
            mappings.append({
                "parameter_id": "prov_param",
                "target": ["dimension", ["field", "Provincia", {"base-type": "type/Text"}]]
            })
        if "Área" in columns:
            mappings.append({
                "parameter_id": "area_param",
                "target": ["dimension", ["field", "Área", {"base-type": "type/Text"}]]
            })
            
        dashcards.append({
            "id": -(i + 1),
            "card_id": card["id"],
            "row": row,
            "col": col,
            "size_x": 12,
            "size_y": 6,
            "parameter_mappings": mappings,
            "visualization_settings": {}
        })
        
    payload = {
        "parameters": parameters,
        "dashcards": dashcards
    }
    
    r = requests.put(f'{BASE}/api/dashboard/{dash_id}', headers=h, json=payload)
    if r.status_code == 200:
        print(f"  [OK] Successfully updated dashboard {dash_name}")
    else:
        print(f"  [ERROR] Failed to update: {r.status_code} - {r.text}")

# Get dashboard IDs
dashboards = requests.get(f'{BASE}/api/dashboard', headers=h).json()
dash_labor_id = None
dash_housing_id = None
for d in dashboards:
    if 'Laboral' in d['name'] or 'Estadisticas' in d['name'] or 'Estadísticas' in d['name']:
        dash_labor_id = d['id']
    elif 'Vivienda' in d['name'] or 'Condiciones' in d['name']:
        dash_housing_id = d['id']

if dash_labor_id:
    update_dashboard(dash_labor_id, labor_cards, "Estadísticas Laborales")
if dash_housing_id:
    update_dashboard(dash_housing_id, housing_cards, "Condiciones de Vivienda")
