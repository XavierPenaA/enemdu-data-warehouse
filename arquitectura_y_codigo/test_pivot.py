import requests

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

# Let's find Card 39
cards = requests.get(f'{BASE}/api/card', headers=h).json()
card_39 = None
for c in cards:
    if c['id'] == 39:
        card_39 = c
        break

if card_39:
    print(f"Found Card 39: {card_39['name']}")
    
    # Let's create a test pivot card referencing card__39
    pivot_card_data = {
        "name": "TEST-OLAP-1: PEA Pivot Table",
        "display": "pivot",
        "dataset_query": {
            "database": db_id,
            "type": "query",
            "query": {
                "source-table": "card__39"
            }
        },
        "visualization_settings": {
            "pivot_table.column_split": {
                "rows": ["Año", "Trimestre", "Provincia"],
                "columns": ["Área"],
                "values": ["PEA Total", "Desempleados"]
            }
        }
    }
    
    r = requests.post(f'{BASE}/api/card', headers=h, json=pivot_card_data)
    print(f"Response status: {r.status_code}")
    print(f"Response content: {r.text[:500]}")
else:
    print("Card 39 not found.")
