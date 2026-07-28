import requests
import json

BASE = 'http://localhost:3000'
token = requests.post(f'{BASE}/api/session', json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}).json()['id']
h = {'X-Metabase-Session': token, 'Content-Type': 'application/json'}

# Fetch database ID
dbs = requests.get(f'{BASE}/api/database', headers=h).json()
db_id = None
for db in (dbs.get('data', dbs) if isinstance(dbs, dict) else dbs):
    if db.get('name') != 'Sample Database':
        db_id = db['id']
        break
print(f"Database ID: {db_id}")

# Find/clean up existing test cards or old pivot cards to prevent duplicates
all_cards = requests.get(f'{BASE}/api/card', headers=h).json()
for c in all_cards:
    if c['name'].startswith('[Pivot]') or c['name'].startswith('TEST-OLAP-'):
        print(f"Archiving old pivot card: {c['name']} (id={c['id']})")
        # Archive it
        requests.put(f'{BASE}/api/card/{c["id"]}', headers=h, json={"archived": True})

# Find the 4 base SQL cards
sql_cards = {}
all_cards = requests.get(f'{BASE}/api/card', headers=h).json()
for c in all_cards:
    if c['name'].startswith('OLAP-') and not c.get('archived'):
        # Keep track of SQL cards
        # Card name is like "OLAP-1: PEA Total por Provincia (Cubo Laboral)"
        if 'OLAP-1:' in c['name']:
            sql_cards[1] = c
        elif 'OLAP-2:' in c['name']:
            sql_cards[2] = c
        elif 'OLAP-3:' in c['name']:
            sql_cards[3] = c
        elif 'OLAP-4:' in c['name']:
            sql_cards[4] = c

for num, card in sql_cards.items():
    print(f"Base SQL Card {num}: {card['name']} (id={card['id']})")

# Define pivot configurations
pivot_configs = {
    1: {
        "name": "[Pivot] OLAP-1: PEA Total por Provincia (Cubo Laboral)",
        "rows": ["Año", "Trimestre", "Provincia"],
        "columns": ["Área"],
        "values": ["PEA Total", "Desempleados"]
    },
    2: {
        "name": "[Pivot] OLAP-2: Ingreso Promedio por Año e Instruccion (Drill-Down)",
        "rows": ["Año", "Nivel de Instrucción"],
        "columns": ["Sexo"],
        "values": ["Ingreso Promedio USD", "Personas Ocupadas"]
    },
    3: {
        "name": "[Pivot] OLAP-3: Hogares por Provincia y Tenencia (Cubo Vivienda)",
        "rows": ["Año", "Provincia", "Área"],
        "columns": ["Tenencia de Vivienda"],
        "values": ["Total Hogares"]
    },
    4: {
        "name": "[Pivot] OLAP-4: Informalidad por Sector y Categoria (Multi-Cubo)",
        "rows": ["Año", "Sector", "Categoría Ocupacional"],
        "columns": ["Rango de Edad"],
        "values": ["Trabajadores", "Ingreso Promedio"]
    }
}

# Create the new Pivot cards
pivot_cards = []
for num, config in pivot_configs.items():
    if num not in sql_cards:
        print(f"Warning: Base SQL Card {num} not found! Skipping pivot creation.")
        continue
    
    base_card = sql_cards[num]
    
    pivot_card_data = {
        "name": config["name"],
        "description": f"Tabla dinámica interactiva (Estilo Saiku) basada en {base_card['name']}. Permite contraer/expandir dimensiones.",
        "display": "pivot",
        "dataset_query": {
            "database": db_id,
            "type": "query",
            "query": {
                "source-table": f"card__{base_card['id']}"
            }
        },
        "visualization_settings": {
            "pivot_table.column_split": {
                "rows": config["rows"],
                "columns": config["columns"],
                "values": config["values"]
            }
        }
    }
    
    r = requests.post(f'{BASE}/api/card', headers=h, json=pivot_card_data)
    if r.status_code in (200, 201):
        new_card = r.json()
        print(f"Created Pivot Card {num}: {new_card['name']} (id={new_card['id']})")
        pivot_cards.append(new_card)
    else:
        print(f"Error creating Pivot Card {num}: {r.status_code} - {r.text}")

# Find Dashboard 4
dashes = requests.get(f'{BASE}/api/dashboard', headers=h).json()
dash_4 = None
for d in dashes:
    if "OLAP: Cubos ENEMDU" in d['name']:
        dash_4 = d
        break

if dash_4:
    print(f"Found Dashboard 4: {dash_4['name']} (id={dash_4['id']})")
    
    # Get current details of dashboard 4 to read existing cards
    dash_details = requests.get(f'{BASE}/api/dashboard/{dash_4["id"]}', headers=h).json()
    
    # Let's remove all existing cards from this dashboard
    # We do this by PUT to /api/dashboard/{id} with empty or updated cards list
    # Actually, we can just PUT to /api/dashboard/{id} with the new dashcards list.
    # Layout positions
    positions = [
        {"row": 0, "col": 0, "size_x": 12, "size_y": 6},
        {"row": 6, "col": 0, "size_x": 12, "size_y": 6},
        {"row": 12, "col": 0, "size_x": 12, "size_y": 6},
        {"row": 18, "col": 0, "size_x": 12, "size_y": 6}
    ]
    
    new_dashcards = []
    for i, pc in enumerate(pivot_cards):
        pos = positions[i]
        new_dashcards.append({
            "id": -(i+1), # Temporary ID for new items
            "card_id": pc["id"],
            "row": pos["row"],
            "col": pos["col"],
            "size_x": pos["size_x"],
            "size_y": pos["size_y"],
            "parameter_mappings": [],
            "visualization_settings": {}
        })
        
    r_update = requests.put(f'{BASE}/api/dashboard/{dash_4["id"]}', headers=h, json={
        "dashcards": new_dashcards
    })
    
    if r_update.status_code == 200:
        print(f"Successfully updated Dashboard 4 with {len(pivot_cards)} pivot tables.")
    else:
        print(f"Error updating Dashboard 4: {r_update.status_code} - {r_update.text}")
else:
    print("Dashboard 4 not found.")
