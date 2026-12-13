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
laps = get("laps", session_key=key,driver_number=1)
print(laps[["lap_number", "lap_duration"]].head(20))
print("Fastest lap:", laps["lap_duration"].min())

laps.to_csv("data/laps_sample.csv", index=False) 
print("Saved to data/laps_sample.csv ✅")


print("\n===== HOMEWORK 1: Fastest lap =====")

# Step A: saare drivers ke laps laao (driver_number nahi diya)
all_laps = get("laps", session_key=key)
print("Total laps:", len(all_laps))

# Step B: sabse chhota lap_duration kaunsi row mein hai?
fastest = all_laps.loc[all_laps["lap_duration"].idxmin()]
print(fastest[["driver_number", "lap_number", "lap_duration"]])

# Step C: driver number se naam nikaalo
num = fastest["driver_number"]
name = drivers.loc[drivers["driver_number"] == num, "full_name"].iloc[0]
print(f"Fastest lap: {name}, lap {fastest['lap_number']}, {fastest['lap_duration']} sec")


print("\n===== HOMEWORK 2: Verstappen ke tyres =====")

stints = get("stints", session_key=key, driver_number=1)
print(stints[["stint_number", "compound", "lap_start", "lap_end"]])

