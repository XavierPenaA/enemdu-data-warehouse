import pandas as pd
import json

print("Loading 2024 raw records...")
with open('minio_data/bronze/2024/enemdu_personas_2024.json', 'r') as f:
    # Read first 1000 lines or characters to parse a few elements
    data_p = []
    # To parse JSON properly, we can use a custom parser or just read a chunk and construct valid JSON
    # Since it's a JSON array, let's read the whole file but using a fast reader if possible,
    # or just read first 100000 characters and find the last complete object
    chunk = f.read(50000)
    # find last }
    last_idx = chunk.rfind('}')
    valid_json = chunk[:last_idx+1] + ']'
    if not valid_json.startswith('['):
        valid_json = '[' + valid_json
    p_raw = pd.DataFrame(json.loads(valid_json))

with open('minio_data/bronze/2024/enemdu_vivienda_2024.json', 'r') as f:
    chunk = f.read(50000)
    last_idx = chunk.rfind('}')
    valid_json = chunk[:last_idx+1] + ']'
    if not valid_json.startswith('['):
        valid_json = '[' + valid_json
    v_raw = pd.DataFrame(json.loads(valid_json))

p_raw.columns = [c.lower() for c in p_raw.columns]
v_raw.columns = [c.lower() for c in v_raw.columns]

print("Personas columns:", p_raw.columns.tolist()[:15])
print("Viviendas columns:", v_raw.columns.tolist()[:15])
print("Personas id_hogar sample:", p_raw['id_hogar'].head().tolist())
print("Viviendas id_hogar sample:", v_raw['id_hogar'].head().tolist())
