import requests
import json

BASE = 'http://localhost:3000'
token = requests.post(f'{BASE}/api/session', json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}).json()['id']
h = {'X-Metabase-Session': token, 'Content-Type': 'application/json'}

# Let's inspect field 293 (id_geografia in fact_estadisticas_laborales)
r = requests.get(f"{BASE}/api/field/293", headers=h)
print("Field 293:")
print(json.dumps(r.json(), indent=2))
