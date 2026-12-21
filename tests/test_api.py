import pytest
from fastapi.testclient import TestClient

from f1_pitwall_ai.main import app

client = TestClient(app)  # nakli browser


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_races_returns_full_2024_season():
    r = client.get("/races")
    assert r.status_code == 200
    assert len(r.json()) == 24


def test_bahrain_drivers_include_verstappen():
    r = client.get("/races/9472/drivers")
    assert r.status_code == 200
    names = [d["full_name"] for d in r.json()]
    assert "Max VERSTAPPEN" in names


def test_unknown_race_returns_404():
    r = client.get("/races/99999/drivers")
    assert r.status_code == 404


def test_non_numeric_race_key_returns_422():
    r = client.get("/races/abc/drivers")
    assert r.status_code == 422


def test_bahrain_fastest_lap_is_verstappen():
    r = client.get("/fastest-laps")
    assert r.status_code == 200
    first = r.json()[0]
    assert first["location"] == "Sakhir"
    assert first["full_name"] == "Max VERSTAPPEN"
    assert first["lap_duration"] == pytest.approx(92.608, abs=0.001)


def test_predict_tyre_soft_worn_says_box():
    r = client.get("/predict/tyre", params={"compound": "SOFT", "tyre_age": 20})
    assert r.status_code == 200
    assert r.json()["degradation_seconds"] > 0.9
    assert r.json()["advice"].startswith("Box now")


def test_predict_tyre_invalid_compound():
    r = client.get("/predict/tyre", params={"compound": "WET", "tyre_age": 5})
    assert r.status_code == 422
