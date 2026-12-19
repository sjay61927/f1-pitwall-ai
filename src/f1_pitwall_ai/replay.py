import asyncio
from itertools import groupby

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from f1_pitwall_ai.db import query

router = APIRouter()

# Missing (NULL) lap times ko us lap ke field-average se bharo,
# warna SUM unhe chhod deta hai aur galat driver leader ban jaata hai.
REPLAY_SQL = """
WITH filled AS (
    SELECT l.session_key, l.driver_number, l.lap_number, l.lap_duration,
           COALESCE(
               l.lap_duration,
               AVG(l.lap_duration) OVER (PARTITION BY l.lap_number)
           ) AS lap_time
    FROM laps l
    WHERE l.session_key = %s
)
SELECT f.lap_number, d.full_name, d.team_name, f.lap_duration,
       SUM(f.lap_time) OVER (
           PARTITION BY f.driver_number ORDER BY f.lap_number
       ) AS total_time
FROM filled f
JOIN drivers d ON d.session_key = f.session_key
              AND d.driver_number = f.driver_number
ORDER BY f.lap_number, total_time
"""


def build_frames(rows: list[dict]) -> list[dict]:
    """Rows ko har lap ke leaderboard ('frames') mein badlo."""
    frames = []
    for lap_number, group in groupby(rows, key=lambda r: r["lap_number"]):
        cars = list(group)
        leader_time = cars[0]["total_time"]
        leaderboard = []
        for position, car in enumerate(cars, start=1):
            gap = None
            if position > 1 and car["total_time"] and leader_time:
                gap = round(car["total_time"] - leader_time, 3)
            leaderboard.append({
                "position": position,
                "driver": car["full_name"],
                "team": car["team_name"],
                "last_lap": car["lap_duration"],
                "gap": gap,
            })
        frames.append({"lap": lap_number, "leaderboard": leaderboard})
    return frames


@router.websocket("/ws/replay/{session_key}")
async def replay(websocket: WebSocket, session_key: int, speed: float = 1.0):
    await websocket.accept()
    rows = await asyncio.to_thread(query, REPLAY_SQL, (session_key,))
    if not rows:
        await websocket.send_json({"error": "Race not found"})
        await websocket.close()
        return

    frames = build_frames(rows)
    try:
        for frame in frames:
            frame["total_laps"] = len(frames)
            await websocket.send_json(frame)
            await asyncio.sleep(speed)
        await websocket.send_json({"done": True})
        await websocket.close()
    except WebSocketDisconnect:
        pass
