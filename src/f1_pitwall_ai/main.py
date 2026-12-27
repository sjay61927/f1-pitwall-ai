from pathlib import Path

from fastapi import FastAPI, HTTPException

from f1_pitwall_ai.db import query
from f1_pitwall_ai.models import Driver, FastestLap, Race

app = FastAPI(
    title="F1 Pitwall AI",
    version="0.1.0",
    description="F1 2024 season data API: races, drivers and fastest laps.",
)

ROOT = Path(__file__).resolve().parents[2]


@app.get("/")
def root():
    return {"message": "Welcome to F1 Pitwall AI"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/races", response_model=list[Race])
def list_races():
    """2024 season ki saari races, date ke order mein."""
    return query(
        """
        SELECT session_key, location, country_name, date_start
        FROM sessions
        ORDER BY date_start
        """
    )


@app.get("/races/{session_key}/drivers", response_model=list[Driver])
def race_drivers(session_key: int):
    """Ek race ke saare drivers."""
    rows = query(
        """
        SELECT driver_number, full_name, team_name
        FROM drivers
        WHERE session_key = %s
        ORDER BY driver_number
        """,
        (session_key,),
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Race not found")
    return rows


@app.get("/fastest-laps", response_model=list[FastestLap])
def fastest_laps():
    """Har race ka fastest lap."""
    sql = (ROOT / "sql" / "queries" / "fastest_lap_per_race.sql").read_text()
    return query(sql)


# Day 5: live race replay (WebSocket)
from f1_pitwall_ai.replay import router as replay_router  # noqa: E402

app.include_router(replay_router)


# Day 6: React dev server (port 5173) ko API use karne do (CORS)
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/stats")
def stats():
    """Dashboard ke liye season ke numbers."""
    return query(
        """
        SELECT
            (SELECT COUNT(*) FROM sessions)                  AS races,
            (SELECT COUNT(*) FROM laps)                      AS laps,
            (SELECT COUNT(DISTINCT full_name) FROM drivers)  AS drivers
        """
    )[0]

from f1_pitwall_ai.tyre_model import router as tyre_router
app.include_router(tyre_router)

from f1_pitwall_ai.ask import router as ask_router
app.include_router(ask_router)
