import requests

BASE = 'http://localhost:3000'
token = requests.post(f'{BASE}/api/session', json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}).json()['id']
h = {'X-Metabase-Session': token}

print("--- DASHBOARDS ---")
dashes = requests.get(f'{BASE}/api/dashboard', headers=h).json()
for d in dashes:
    print(f"Dashboard {d['id']}: {d['name']}")

print("\n--- OLAP CARDS ---")
cards = requests.get(f'{BASE}/api/card', headers=h).json()
for c in cards:
    if 'OLAP' in c['name']:
        print(f"Card {c['id']}: {c['name']} | display: {c.get('display')}")
