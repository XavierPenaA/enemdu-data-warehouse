import requests

BASE = 'http://localhost:3000'
token = requests.post(f'{BASE}/api/session', json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}).json()['id']
h = {'X-Metabase-Session': token, 'Content-Type': 'application/json'}

dash_details = requests.get(f'{BASE}/api/dashboard/4', headers=h).json()
dashcards = dash_details.get('dashcards', [])

# Find P1 card and replace its card_id with 72
updated = False
for dc in dashcards:
    card = dc.get('card', {})
    if card.get('id') == 49: # the old pivot card 1
        dc['card_id'] = 72
        updated = True
        break

if updated:
    # Remove card details from the payload as PUT expects only references
    for dc in dashcards:
        if 'card' in dc:
            del dc['card']
        if 'series' in dc:
            del dc['series']
            
    r = requests.put(f'{BASE}/api/dashboard/4', headers=h, json={'dashcards': dashcards})
    print(f"Update status: {r.status_code}")
else:
    print("Old card 49 not found in dashboard.")
