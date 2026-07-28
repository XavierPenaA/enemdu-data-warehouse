"""
Script para poblar los dashboards ENEMDU en Metabase v0.50+
Usa el API correcto: PUT /api/dashboard/:id con dashcards
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import requests

BASE = "http://localhost:3000"

# Login
token = requests.post(f'{BASE}/api/session',
    json={'username': 'xavitan10@gmail.com', 'password': 'admin3000'}).json()['id']
h = {'X-Metabase-Session': token, 'Content-Type': 'application/json'}
print('[OK] Login exitoso')

# Obtener todas las cards
all_cards = requests.get(f'{BASE}/api/card', headers=h).json()
print(f'Total cards en Metabase: {len(all_cards)}')

# Filtrar solo las cards ENEMDU (P1-P12)
labor_cards = []
housing_cards = []
for c in all_cards:
    name = c['name']
    cid = c['id']
    if name.startswith('P') and ('PEA' in name or 'Ingreso' in name or 'Horas' in name or
        'Empleo' in name or 'Busqueda' in name or 'Informales' in name or
        'Busq' in name or 'Tiempo' in name or 'Trabajadores' in name):
        labor_cards.append({'id': cid, 'name': name})
    elif name.startswith('P') and ('Agua' in name or 'Piso' in name or 'Hacinamiento' in name or
        'Tenencia' in name or 'Alumbrado' in name):
        housing_cards.append({'id': cid, 'name': name})

# Si no encontro por nombre, buscar por P1-P6 y P7-P12
if not labor_cards and not housing_cards:
    enemdu_cards = [c for c in all_cards if c['name'].startswith('P') and
                    any(c['name'].startswith(f'P{i}.') for i in range(1, 13))]
    labor_cards = [{'id': c['id'], 'name': c['name']} for c in enemdu_cards
                   if any(c['name'].startswith(f'P{i}.') for i in range(1, 7))]
    housing_cards = [{'id': c['id'], 'name': c['name']} for c in enemdu_cards
                     if any(c['name'].startswith(f'P{i}.') for i in range(7, 13))]

print(f'\nCards Laborales: {len(labor_cards)}')
for c in labor_cards:
    print(f'  {c["id"]}: {c["name"]}')

print(f'\nCards Vivienda: {len(housing_cards)}')
for c in housing_cards:
    print(f'  {c["id"]}: {c["name"]}')

def populate_dashboard(dash_id, cards_list, dash_name):
    """Limpia el dashboard y agrega todas las cards en grid 2 columnas."""
    print(f'\n--- Poblando "{dash_name}" (id={dash_id}) ---')

    # Limpiar dashcards existentes primero
    r = requests.put(f'{BASE}/api/dashboard/{dash_id}', headers=h,
        json={'dashcards': []})
    if r.status_code != 200:
        print(f'  [WARN] No se pudo limpiar: {r.status_code}')

    # Construir layout en grid de 2 columnas (cada card 6x4)
    dashcards = []
    for i, card in enumerate(cards_list):
        row = (i // 2) * 4
        col = (i % 2) * 6
        dashcards.append({
            'id': -(i + 1),  # id temporal negativo
            'card_id': card['id'],
            'row': row,
            'col': col,
            'size_x': 6,
            'size_y': 4,
            'parameter_mappings': [],
            'visualization_settings': {}
        })

    r = requests.put(f'{BASE}/api/dashboard/{dash_id}', headers=h,
        json={'dashcards': dashcards})
    if r.status_code == 200:
        result = r.json()
        added = len(result.get('dashcards', []))
        print(f'  [OK] {added} cards agregadas al dashboard')
        return True
    else:
        print(f'  [ERROR] {r.status_code}: {r.text[:300]}')
        return False

# Buscar IDs de los dashboards ENEMDU
dashboards = requests.get(f'{BASE}/api/dashboard', headers=h).json()
dash_labor_id = None
dash_housing_id = None
for d in dashboards:
    if 'Laboral' in d['name'] or 'Estadisticas' in d['name'] or 'Estadísticas' in d['name']:
        dash_labor_id = d['id']
    elif 'Vivienda' in d['name'] or 'Condiciones' in d['name']:
        dash_housing_id = d['id']

print(f'\nDashboard Laboral: id={dash_labor_id}')
print(f'Dashboard Vivienda: id={dash_housing_id}')

# Si hay cards laborales, poblar dashboard laboral
if dash_labor_id and labor_cards:
    populate_dashboard(dash_labor_id, labor_cards, 'Estadisticas Laborales')
elif dash_labor_id:
    print('\n[WARN] No se encontraron cards laborales. Verificar nombres en Metabase.')

# Si hay cards de vivienda, poblar dashboard vivienda
if dash_housing_id and housing_cards:
    populate_dashboard(dash_housing_id, housing_cards, 'Condiciones de Vivienda')
elif dash_housing_id:
    print('\n[WARN] No se encontraron cards de vivienda. Verificar nombres en Metabase.')

print(f'\n============================================================')
print(f'LISTO - Abre Metabase en:')
print(f'  Dashboard Laboral  : {BASE}/dashboard/{dash_labor_id}')
print(f'  Dashboard Vivienda : {BASE}/dashboard/{dash_housing_id}')
print(f'  Todas las preguntas: {BASE}/question')
print(f'============================================================')
