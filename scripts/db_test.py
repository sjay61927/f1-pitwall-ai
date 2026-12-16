import psycopg

DB_URL = "postgresql://f1:f1pass@localhost:5432/pitwall"

with psycopg.connect(DB_URL) as conn:          # 1. phone lagao
    with conn.cursor() as cur:                  # 2. pen uthao
        cur.execute("SELECT version();")        # 3. SQL bhejo
        print(cur.fetchone()[0])                # 4. jawab padho

        cur.execute("SELECT COUNT(*) FROM sessions;")
        print("Sessions table mein rows:", cur.fetchone()[0])
