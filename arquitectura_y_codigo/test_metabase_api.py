import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import requests, json

BASE = "http://localhost:3000"

# Login
token = requests.post(f'{BASE}/api/session',
    json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}).json()['id']
h = {'X-Metabase-Session': token, 'Content-Type': 'application/json'}

# Ver cards existentes
cards = requests.get(f'{BASE}/api/card', headers=h).json()
print(f'Cards existentes: {len(cards)}')
for c in cards[:6]:
    cid = c['id']
    cname = c['name']
    print(f'  id={cid} - {cname}')

# Ver dashboards
dashes = requests.get(f'{BASE}/api/dashboard', headers=h).json()
print(f'\nDashboards: {len(dashes)}')
for d in dashes:
    did = d['id']
    dname = d['name']
    print(f'  id={did} - {dname}')

# Ver estado actual del dashboard 2
dash2 = requests.get(f'{BASE}/api/dashboard/2', headers=h).json()
existing_dashcards = dash2.get('dashcards', [])
print(f'\nDashboard 2 tiene {len(existing_dashcards)} dashcards actuales')

# Probar agregar con PUT /api/dashboard/:id (API v0.50)
if cards:
    card_id = cards[0]['id']
    new_dc = {'id': -1, 'card_id': card_id, 'row': 0, 'col': 0, 'size_x': 6, 'size_y': 4}
    r = requests.put(f'{BASE}/api/dashboard/2', headers=h,
        json={'dashcards': existing_dashcards + [new_dc]})
    print(f'\nPUT dashcards status: {r.status_code}')
    if r.status_code != 200:
        print('Error:', r.text[:400])
    else:
        result = r.json()
        print(f'OK - dashcards en dashboard ahora: {len(result.get("dashcards", []))}')
