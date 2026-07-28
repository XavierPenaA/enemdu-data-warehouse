import requests, json

BASE = 'http://localhost:3000'
try:
    r = requests.post(f'{BASE}/api/session', json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}, timeout=10)
    token = r.json().get('id', '')
    print(f'Login OK - token: {token[:8]}...')
    h = {'X-Metabase-Session': token}
    
    # List dashboards
    dashes = requests.get(f'{BASE}/api/dashboard', headers=h, timeout=10).json()
    print('\n--- DASHBOARDS ---')
    for d in dashes:
        print(f"  Dashboard {d['id']}: {d['name']}")
    
    # List questions/cards
    cards = requests.get(f'{BASE}/api/card?f=all', headers=h, timeout=10).json()
    print(f'\n--- CARDS (total {len(cards)}) ---')
    for c in cards[:30]:
        card_id = c["id"]
        card_name = c["name"]
        card_display = c["display"]
        print(f'  Card {card_id}: {card_name} [{card_display}]')

except Exception as e:
    print(f'Error: {e}')
