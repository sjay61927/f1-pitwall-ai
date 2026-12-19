import asyncio
from itertools import groupby

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

from f1_pitwall_ai.db import query

router = APIRouter()

# Har lap pe har driver ka running total time (window function)
REPLAY_SQL = """
SELECT l.lap_number, d.full_name, d.team_name, l.lap_duration,
       SUM(l.lap_duration) OVER (
           PARTITION BY l.driver_number ORDER BY l.lap_number
       ) AS total_time
FROM laps l
JOIN drivers d ON d.session_key = l.session_key
              AND d.driver_number = l.driver_number
WHERE l.session_key = %s
ORDER BY l.lap_number, total_time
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
    await websocket.accept()                                   # 📞 phone uthaya
    rows = await asyncio.to_thread(query, REPLAY_SQL, (session_key,))
    if not rows:
        await websocket.send_json({"error": "Race not found"})
        await websocket.close()
        return

    frames = build_frames(rows)
    try:
        for frame in frames:
            frame["total_laps"] = len(frames)
            await websocket.send_json(frame)                   # 📤 ek lap bhejo
            await asyncio.sleep(speed)                         # ⏳ ruko (doosron ko kaam karne do)
        await websocket.send_json({"done": True})              # 🏁 race khatam
        await websocket.close()
    except WebSocketDisconnect:
        pass  # user ne page band kar diya, koi baat nahi


@router.get("/replay-demo", response_class=HTMLResponse)
def replay_demo():
    """Chhota sa web page jo WebSocket se juda hai (Day 6 mein React isse behtar banayega)."""
    return """
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>F1 Pitwall Replay</title>
  <style>
    body { font-family: system-ui; background: #111; color: #eee; padding: 24px; }
    table { border-collapse: collapse; min-width: 640px; }
    th, td { padding: 6px 14px; text-align: left; }
    th { border-bottom: 2px solid #e10600; }
    tr:nth-child(even) { background: #1c1c1c; }
  </style>
</head>
<body>
  <h2>🏎️ Race Replay: <span id="lap">connecting...</span></h2>
  <table>
    <thead><tr><th>Pos</th><th>Driver</th><th>Team</th><th>Last lap</th><th>Gap</th></tr></thead>
    <tbody id="board"></tbody>
  </table>
  <script>
    const key = new URLSearchParams(location.search).get("session_key") || "9472";
    const ws = new WebSocket(`ws://${location.host}/ws/replay/${key}?speed=0.5`);
    const lapEl = document.getElementById("lap");
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.error) { lapEl.textContent = data.error; return; }
      if (data.done) { lapEl.textContent += " 🏁 Finished"; return; }
      lapEl.textContent = `Lap ${data.lap} / ${data.total_laps}`;
      document.getElementById("board").innerHTML = data.leaderboard.map(c => `
        <tr>
          <td>${c.position}</td><td>${c.driver}</td><td>${c.team ?? ""}</td>
          <td>${c.last_lap ?? "-"}</td>
          <td>${c.gap === null ? "Leader" : "+" + c.gap.toFixed(3)}</td>
        </tr>`).join("");
    };
  </script>
</body>
</html>
"""
