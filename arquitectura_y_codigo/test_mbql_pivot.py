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

# Let's create a test card using the MBQL format with aggregation and breakout
pivot_card_data = {
    "name": "TEST-MBQL-PIVOT-1",
    "display": "pivot",
    "dataset_query": {
        "database": db_id,
        "type": "query",
        "query": {
            "source-table": "card__48",
            "aggregation": [
                ["sum", ["field", "PEA", {"base-type": "type/Number"}]],
                ["sum", ["field", "Desempleados", {"base-type": "type/Number"}]]
            ],
            "breakout": [
                ["field", "Año", {"base-type": "type/Text"}],
                ["field", "Provincia", {"base-type": "type/Text"}],
                ["field", "Área", {"base-type": "type/Text"}]
            ]
        }
    },
    "visualization_settings": {
        "pivot_table.column_split": {
            "rows": ["Año", "Provincia"],
            "columns": ["Área"],
            "values": ["PEA", "Desempleados"]
        }
    }
}

r = requests.post(f'{BASE}/api/card', headers=h, json=pivot_card_data)
print(f"Status: {r.status_code}")
print(f"Content: {r.text[:800]}")
