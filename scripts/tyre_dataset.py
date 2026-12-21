"""Day 8 - Step 1: Build a clean dataset for the tyre degradation model."""
import pandas as pd
from f1_pitwall_ai.db import query

SQL = """
SELECT l.session_key, s.location, l.driver_number, l.lap_number, l.lap_duration,
       st.compound, st.lap_start,
       st.tyre_age_at_start + (l.lap_number - st.lap_start) AS tyre_age
FROM laps l
JOIN stints st
  ON st.session_key = l.session_key
 AND st.driver_number = l.driver_number
 AND l.lap_number BETWEEN st.lap_start AND st.lap_end
JOIN sessions s ON s.session_key = l.session_key
WHERE l.lap_duration IS NOT NULL
  AND st.compound IN ('SOFT', 'MEDIUM', 'HARD')
"""

df = pd.DataFrame(query(SQL))
print("Raw laps with tyre info:", len(df))

# 1) Lap 1 aur out-laps hatao
df = df[(df.lap_number > 1) & (df.lap_number != df.lap_start)]

# 2) Har race ka median lap -> pace normalize karo
df["race_median"] = df.groupby("session_key").lap_duration.transform("median")
df["pace"] = df.lap_duration / df.race_median

# 3) 107% rule: safety car, in-laps, slow laps hatao
df = df[df.pace < 1.07]

# 4) Fuel proxy: race kitni aage badh chuki hai (0 -> 1)
df["race_progress"] = df.lap_number / df.groupby("session_key").lap_number.transform("max")

print("Clean laps:", len(df))
print("\nTyre age ke saath pace (avg):")
df["age_bucket"] = pd.cut(df.tyre_age, bins=[0, 5, 10, 15, 20, 30, 60])
print(df.pivot_table(index="age_bucket", columns="compound", values="pace",
                     aggfunc="mean", observed=True).round(4))

df.to_csv("data/tyre_laps.csv", index=False)
print("\nSaved -> data/tyre_laps.csv")
