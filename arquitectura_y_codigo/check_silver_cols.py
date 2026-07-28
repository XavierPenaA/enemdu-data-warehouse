import psycopg2

conn = psycopg2.connect(host='localhost', port=5432, user='postgres', password='admin', dbname='enemdu_dw')
cur = conn.cursor()

for table in ['enemdu_silver_personas', 'enemdu_silver_consolidado']:
    cur.execute(f"SELECT column_name, data_type FROM information_schema.columns WHERE table_name = '{table}'")
    cols = cur.fetchall()
    print(f"=== {table} ===")
    for c in cols:
        print(f"  {c[0]}: {c[1]}")
