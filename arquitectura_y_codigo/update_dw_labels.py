import json
import os
import urllib.request
from sqlalchemy import create_engine, text

# 1. Fetch canton mapping from Gist
print("Downloading canton mapping GeoJSON...")
url = 'https://gist.githubusercontent.com/emamut/25912e117ab46fa00a63c6e890575201/raw'
req = urllib.request.urlopen(url)
geojson = json.loads(req.read().decode('utf-8'))

canton_map = {}
for feature in geojson.get('features', []):
    props = feature.get('properties', {})
    code = props.get('DPA_CANTON')
    name = props.get('DPA_DESCAN')
    if code and name:
        # Save in title case (e.g. CUENCA -> Cuenca)
        canton_map[str(code)] = str(name).strip().title()

print(f"Loaded {len(canton_map)} canton mappings (e.g. 0101 -> {canton_map.get('0101')})")

# 2. Load SPSS value labels using relative path
labels_path = os.path.join(os.path.dirname(__file__), "spss_value_labels.json")
print("Loading SPSS value labels...")
with open(labels_path, 'r', encoding='utf-8') as f:
    spss_labels = json.load(f)

# 3. Connect to Database
engine = create_engine('postgresql://postgres:admin@localhost:5432/enemdu_dw')
conn = engine.connect()

# 4. Update dim_geografia (ciudad)
print("Updating dim_geografia.ciudad...")
res_geo = conn.execute(text("SELECT id_geografia, ciudad FROM dim_geografia"))
geo_rows = res_geo.fetchall()
updated_geo = 0

for row in geo_rows:
    id_geo = row[0]
    ciudad_code = row[1]
    if ciudad_code and ciudad_code.isdigit():
        padded_code = ciudad_code.zfill(6)
        canton_code = padded_code[:4]
        canton_name = canton_map.get(canton_code)
        if canton_name:
            conn.execute(
                text("UPDATE dim_geografia SET ciudad = :name WHERE id_geografia = :id"),
                {"name": canton_name, "id": id_geo}
            )
            updated_geo += 1

print(f"Updated {updated_geo} rows in dim_geografia.")

# 5. Helper function for bulk updates
def update_dimension_column(table_name, col_name, spss_var_name, pk_col):
    labels = spss_labels.get(spss_var_name, {})
    if not labels:
        print(f"  No labels found for {spss_var_name}")
        return
    
    print(f"Updating {table_name}.{col_name} using '{spss_var_name}' labels...")
    res = conn.execute(text(f"SELECT {pk_col}, {col_name} FROM {table_name}"))
    rows = res.fetchall()
    updated = 0
    
    for row in rows:
        pk_val = row[0]
        curr_val = str(row[1]).strip()
        
        # Check if current value matches a key in labels (like float representation or exact match)
        label_val = None
        if curr_val in labels:
            label_val = labels[curr_val]
        else:
            try:
                # Try converting integer strings to float strings (e.g. "1" -> "1.0")
                float_key = f"{float(curr_val)}"
                if float_key in labels:
                    label_val = labels[float_key]
                else:
                    # Try converting float strings to integer strings (e.g. "1.0" -> "1")
                    int_key = f"{int(float(curr_val))}"
                    if int_key in labels:
                        label_val = labels[int_key]
            except ValueError:
                pass
                
        if label_val:
            conn.execute(
                text(f"UPDATE {table_name} SET {col_name} = :label WHERE {pk_col} = :pk"),
                {"label": label_val.strip(), "pk": pk_val}
            )
            updated += 1
            
    print(f"  Updated {updated} rows in {table_name}.{col_name}")

# 6. Update dim_laboral columns
print("Updating dim_laboral...")
update_dimension_column('dim_laboral', 'rama_actividad', 'rama1', 'id_laboral')
update_dimension_column('dim_laboral', 'grupo_ocupacional', 'grupo1', 'id_laboral')

conn.execute(text("COMMIT;"))
conn.close()
print("All updates applied and committed successfully!")
