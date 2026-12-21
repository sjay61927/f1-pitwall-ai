"""Serve the tyre degradation model over the API."""
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = ROOT / "models" / "tyre_model.joblib"

router = APIRouter(tags=["ml"])
_bundle = None  # model memory mein cache hoga


def get_bundle():
    global _bundle
    if _bundle is None:
        if not MODEL_PATH.exists():
            raise HTTPException(503, "Model not trained yet. Run: uv run python scripts/train_tyre_model.py")
        _bundle = joblib.load(MODEL_PATH)
    return _bundle


def make_features(compound: str, tyre_age: int, race_progress: float) -> pd.DataFrame:
    return pd.DataFrame([{
        "race_progress": race_progress,
        "is_soft": int(compound == "SOFT"),
        "is_medium": int(compound == "MEDIUM"),
        "age_soft": tyre_age if compound == "SOFT" else 0,
        "age_medium": tyre_age if compound == "MEDIUM" else 0,
        "age_hard": tyre_age if compound == "HARD" else 0,
    }])


class TyrePrediction(BaseModel):
    compound: str
    tyre_age: int
    race_progress: float
    degradation_seconds: float
    advice: str


@router.get("/predict/tyre", response_model=TyrePrediction)
def predict_tyre(
    compound: Literal["SOFT", "MEDIUM", "HARD"],
    tyre_age: int = Query(ge=0, le=60),
    race_progress: float = Query(0.5, ge=0, le=1),
):
    bundle = get_bundle()
    model, cols, lap_sec = bundle["model"], bundle["features"], bundle["lap_sec"]

    # What-if: worn tyre vs fresh tyre, baaki sab same
    worn = model.predict(make_features(compound, tyre_age, race_progress)[cols])[0]
    fresh = model.predict(make_features(compound, 0, race_progress)[cols])[0]
    loss = round(float((worn - fresh) * lap_sec), 3)

    if loss >= 1.0:
        advice = "Box now: tyre is losing over 1s per lap"
    elif loss >= 0.6:
        advice = "Pit window open"
    else:
        advice = "Stay out"

    return TyrePrediction(compound=compound, tyre_age=tyre_age, race_progress=race_progress,
                          degradation_seconds=loss, advice=advice)
