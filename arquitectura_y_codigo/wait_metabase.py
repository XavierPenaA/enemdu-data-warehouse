import time
import requests

print("Esperando que Metabase inicie...")
for i in range(24):
    try:
        r = requests.get("http://localhost:3000/api/health", timeout=5)
        if r.status_code == 200:
            print(f"✅ METABASE LISTO en ~{i*5}s: {r.json()}")
            break
    except Exception as e:
        print(f"  [{i*5}s] No listo: {type(e).__name__}")
    time.sleep(5)
else:
    print("❌ TIMEOUT - Metabase no respondió en 2 min")
