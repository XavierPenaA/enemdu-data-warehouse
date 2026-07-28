import requests
import json

BASE = 'http://localhost:3000'
token = requests.post(f'{BASE}/api/session', json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}).json()['id']
h = {'X-Metabase-Session': token, 'Content-Type': 'application/json'}

# Map the 12 questions to their Pivot Card IDs (created in previous step) and Chart Card IDs
PIVOT_CARDS = {
    1: 74,
    2: 76,
    3: 78,
    4: 80,
    5: 82,
    6: 84,
    7: 86,
    8: 88,
    9: 90,
    10: 92,
    11: 94,
    12: 96
}

CHART_CARDS = {
    1: 27,
    2: 28,
    3: 29,
    4: 30,
    5: 31,
    6: 32,
    7: 33,
    8: 34,
    9: 35,
    10: 36,
    11: 37,
    12: 38
}

print("Configuring side-by-side layout for Dashboard 4...")
new_dashcards = []

# Heights are increased to 9 to solve the "chiquito" problem
card_height = 9

for i in range(1, 13):
    pivot_id = PIVOT_CARDS[i]
    chart_id = CHART_CARDS[i]
    row = (i - 1) * card_height
    
    # 1. Left side: Pivot Table
    new_dashcards.append({
        "id": -(2 * i - 1),
        "card_id": pivot_id,
        "row": row,
        "col": 0,
        "size_x": 12,
        "size_y": card_height,
        "parameter_mappings": [],
        "visualization_settings": {}
    })
    
    # 2. Right side: Chart
    new_dashcards.append({
        "id": -(2 * i),
        "card_id": chart_id,
        "row": row,
        "col": 12,
        "size_x": 12,
        "size_y": card_height,
        "parameter_mappings": [],
        "visualization_settings": {}
    })

print(f"Sending request to update Dashboard 4 with {len(new_dashcards)} cards...")
r = requests.put(f'{BASE}/api/dashboard/4', headers=h, json={
    "dashcards": new_dashcards
})

if r.status_code == 200:
    print("Dashboard 4 successfully updated with side-by-side Layout!")
else:
    print(f"Error: {r.status_code} - {r.text}")
