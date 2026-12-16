import time
import httpx
import psycopg

BASE = "https://api.openf1.org/v1"
DB_URL = "postgresql://f1:f1pass@localhost:5432/pitwall"


def fetch(endpoint: str, **params) -> list[dict]:
    """OpenF1 se data laao (rate limit ka dhyan rakhte hue)."""
    r = httpx.get(f"{BASE}/{endpoint}", params=params, timeout=30)
    r.raise_for_status()
    time.sleep(2.1)  # 30 requests/minute = 1 request har 2 second
    return r.json()


def load_sessions(cur, year: int) -> list[int]:
    # E: Extract
    data = fetch("sessions", year=year, session_name="Race")

    # T: Transform (sirf kaam ke 5 columns)
    rows = [
        (s["session_key"], s["year"], s["location"], s.get("country_name"), s["date_start"])
        for s in data
    ]

    # L: Load
    cur.executemany(
        """
        INSERT INTO sessions (session_key, year, location, country_name, date_start)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (session_key) DO NOTHING
        """,
        rows,
    )
    print(f"✅ sessions: {len(rows)} races loaded")
    return [row[0] for row in rows]


if __name__ == "__main__":
    with psycopg.connect(DB_URL) as conn:
        with conn.cursor() as cur:
            session_keys = load_sessions(cur, 2024)
    print("Done! Data saved to database 🎉")
