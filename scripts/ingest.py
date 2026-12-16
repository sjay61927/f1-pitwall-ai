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
    data = fetch("sessions", year=year, session_name="Race")
    rows = [
        (s["session_key"], s["year"], s["location"], s.get("country_name"), s["date_start"])
        for s in data
    ]
    cur.executemany(
        """
        INSERT INTO sessions (session_key, year, location, country_name, date_start)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (session_key) DO NOTHING
        """,
        rows,
    )
    print(f"✅ sessions: {len(rows)} races")
    return [row[0] for row in rows]


def already_loaded(cur, session_key: int) -> bool:
    """Kya is race ke laps pehle se database mein hain?"""
    cur.execute("SELECT 1 FROM laps WHERE session_key = %s LIMIT 1", (session_key,))
    return cur.fetchone() is not None


def load_drivers(cur, session_key: int) -> set[int]:
    data = fetch("drivers", session_key=session_key)
    rows = [
        (session_key, d["driver_number"],
         d.get("full_name") or f"Driver {d['driver_number']}", d.get("team_name"))
        for d in data
    ]
    cur.executemany(
        """
        INSERT INTO drivers (session_key, driver_number, full_name, team_name)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (session_key, driver_number) DO NOTHING
        """,
        rows,
    )
    return {row[1] for row in rows}  # known driver numbers


def load_laps(cur, session_key: int, known_drivers: set[int]) -> int:
    data = fetch("laps", session_key=session_key)
    rows = [
        (session_key, l["driver_number"], l["lap_number"], l.get("lap_duration"))
        for l in data
        if l["driver_number"] in known_drivers  # data quality filter
    ]
    cur.executemany(
        """
        INSERT INTO laps (session_key, driver_number, lap_number, lap_duration)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (session_key, driver_number, lap_number) DO NOTHING
        """,
        rows,
    )
    return len(rows)


def load_stints(cur, session_key: int, known_drivers: set[int]) -> int:
    data = fetch("stints", session_key=session_key)
    rows = [
        (session_key, s["driver_number"], s["stint_number"], s.get("compound"),
         s.get("lap_start"), s.get("lap_end"), s.get("tyre_age_at_start"))
        for s in data
        if s["driver_number"] in known_drivers
    ]
    cur.executemany(
        """
        INSERT INTO stints (session_key, driver_number, stint_number, compound,
                            lap_start, lap_end, tyre_age_at_start)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (session_key, driver_number, stint_number) DO NOTHING
        """,
        rows,
    )
    return len(rows)


if __name__ == "__main__":
    with psycopg.connect(DB_URL, autocommit=True) as conn:
        with conn.cursor() as cur:
            session_keys = load_sessions(cur, 2024)

        for i, key in enumerate(session_keys, start=1):
            with conn.transaction():          # har race = ek transaction
                with conn.cursor() as cur:
                    if already_loaded(cur, key):
                        print(f"[{i}/{len(session_keys)}] {key}: already loaded, skip ⏭️")
                        continue
                    drivers = load_drivers(cur, key)
                    n_laps = load_laps(cur, key, drivers)
                    n_stints = load_stints(cur, key, drivers)
                    print(f"[{i}/{len(session_keys)}] {key}: "
                          f"{len(drivers)} drivers, {n_laps} laps, {n_stints} stints")

    print("Done! Poora 2024 season database mein 🎉")
