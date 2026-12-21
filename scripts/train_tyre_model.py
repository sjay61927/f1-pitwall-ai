"""Day 8 - Step 2: Train the tyre degradation model."""
import joblib
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GroupShuffleSplit

df = pd.read_csv("data/tyre_laps.csv")
LAP_SEC = df.race_median.median()  # typical lap (~90s), pace -> seconds

# Features: har compound ka apna "age" column, taaki har tyre ki degradation alag seekhe
X = pd.DataFrame({
    "race_progress": df.race_progress,
    "is_soft": (df.compound == "SOFT").astype(int),
    "is_medium": (df.compound == "MEDIUM").astype(int),
    "age_soft": df.tyre_age * (df.compound == "SOFT"),
    "age_medium": df.tyre_age * (df.compound == "MEDIUM"),
    "age_hard": df.tyre_age * (df.compound == "HARD"),
})
y = df.pace

# Poori races alag karo (no leakage)
split = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
train, test = next(split.split(X, y, groups=df.session_key))
X_tr, X_te, y_tr, y_te = X.iloc[train], X.iloc[test], y.iloc[train], y.iloc[test]
print(f"Train races: {df.session_key.iloc[train].nunique()} | Test races: {df.session_key.iloc[test].nunique()}")

def report(name, pred):
    mae = mean_absolute_error(y_te, pred)
    print(f"{name:<18} MAE = {mae:.4f}  (~{mae * LAP_SEC:.2f}s per lap)")

report("Baseline (mean)", [y_tr.mean()] * len(y_te))

lin = LinearRegression().fit(X_tr, y_tr)
report("Linear Regression", lin.predict(X_te))

gbm = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=42).fit(X_tr, y_tr)
report("Gradient Boosting", gbm.predict(X_te))

print("\nWhat the linear model learned (seconds per lap, ~90s lap):")
for name, coef in zip(X.columns, lin.coef_):
    print(f"  {name:<14} {coef * LAP_SEC:+.3f}s")

joblib.dump({"model": lin, "features": list(X.columns), "lap_sec": LAP_SEC}, "models/tyre_model.joblib")
print("\nSaved -> models/tyre_model.joblib")
