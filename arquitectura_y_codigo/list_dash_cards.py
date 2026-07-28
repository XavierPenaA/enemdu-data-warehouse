import requests

BASE = 'http://localhost:3000'
token = requests.post(f'{BASE}/api/session', json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}).json()['id']
h = {'X-Metabase-Session': token}

for d_id in [2, 3]:
    dash = requests.get(f'{BASE}/api/dashboard/{d_id}', headers=h).json()
    print(f"=== Dashboard {d_id}: {dash.get('name')} ===")
    for dc in dash.get('dashcards', []):
        card = dc.get('card', {})
        print(f"  Card {card.get('id')}: {card.get('name')} | display: {card.get('display')}")
