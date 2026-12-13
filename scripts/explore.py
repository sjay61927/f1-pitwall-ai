import time
import httpx
import pandas as pd

BASE = "https://api.openf1.org/v1"

def get(endpoint: str, **params) -> pd.DataFrame:
    """OpenF1 se data laao aur DataFrame mein badlo."""
    r = httpx.get(f"{BASE}/{endpoint}", params=params, timeout=30)
    r.raise_for_status()
    time.sleep(0.5)   # rate limit: free tier pe 30 requests/minute
    return pd.DataFrame(r.json())

# 1. 2024 ki saari races
races = get("sessions", year=2024, session_name="Race")
print(races[["session_key", "location", "date_start"]])

# 2. Pehli race chuno
key = int(races.iloc[0]["session_key"])

# 3. Us race ke drivers
drivers = get("drivers", session_key=key)
print(drivers[["driver_number", "full_name", "team_name"]])

# 4. Verstappen (#1) ke laps
laps = get("laps", session_key=key, driver_number=1)
print(laps[["lap_number", "lap_duration"]].head(10))
print("Fastest lap:", laps["lap_duration"].min())

laps.to_csv("data/laps_sample.csv", index=False)
print("Saved to data/laps_sample.csv ✅")
