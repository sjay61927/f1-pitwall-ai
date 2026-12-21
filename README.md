# 🏎️ F1 Pitwall AI

**Real-time Formula 1 race analytics platform**: an ETL pipeline, a PostgreSQL warehouse, a FastAPI backend with live WebSocket race replays, and a React dashboard. Built on the full 2024 season (24 races, 26,000+ laps).

![F1 Pitwall AI dashboard](docs/dashboard.png)

## ✨ Features

- **Live race replay**: re-watch any 2024 race lap by lap over WebSockets, with a live leaderboard, gaps to the leader, F1-style start lights and overtake indicators
- **Fastest laps**: the fastest lap of every race, computed in SQL
- **Season stats**: races, laps and drivers served by a REST API
- **Interactive API docs**: auto-generated OpenAPI (Swagger) docs at `/docs`
- **Coming next**: ML tyre-strategy model, RAG over the FIA rulebook, and an AI race-engineer agent

## 🧱 Tech stack

| Layer | Tools |
|---|---|
| Data ingestion | Python, httpx, OpenF1 REST API |
| Database | PostgreSQL 17 + pgvector, Docker Compose |
| Backend | FastAPI, Pydantic, psycopg 3, WebSockets, asyncio |
| Frontend | React, Vite |
| Testing | pytest, FastAPI TestClient |
| Tooling | uv, Git, GitHub CLI |

## 🗺️ Architecture

```mermaid
flowchart LR
    A[OpenF1 REST API] -->|httpx| B[ETL pipeline<br/>scripts/ingest.py]
    B -->|psycopg| C[(PostgreSQL 17<br/>+ pgvector)]
    C -->|SQL| D[FastAPI backend]
    D -->|REST / JSON| E[React dashboard]
    D -->|WebSocket stream| E
```

## 🗄️ Data model

```mermaid
erDiagram
    SESSIONS ||--o{ DRIVERS : has
    DRIVERS ||--o{ LAPS : drives
    DRIVERS ||--o{ STINTS : runs
    SESSIONS {
        int session_key PK
        int year
        text location
        text country_name
        timestamptz date_start
    }
    DRIVERS {
        int session_key PK,FK
        int driver_number PK
        text full_name
        text team_name
    }
    LAPS {
        int session_key PK,FK
        int driver_number PK,FK
        int lap_number PK
        real lap_duration
    }
    STINTS {
        int session_key PK,FK
        int driver_number PK,FK
        int stint_number PK
        text compound
        int lap_start
        int lap_end
    }
```

Drivers are modelled per session because team and number assignments can change during a season.

## 🛠️ Engineering highlights

- **Idempotent ETL**: `ON CONFLICT DO NOTHING` plus a skip check for already-loaded races, so a rerun finishes in seconds and never duplicates data
- **Rate-limit aware**: fetches all drivers per race in one call (72 requests instead of ~1,440) and respects OpenF1's 30 requests/minute limit
- **One transaction per race**: a failure mid-run never leaves partial data behind
- **SQL injection safe**: parameterized queries everywhere
- **Data-quality fix**: replays showed an impossible leader at Barcelona. The cause was NULL lap times being skipped by `SUM`. Fixed by imputing the field-average lap time with `COALESCE` and `AVG() OVER (PARTITION BY lap_number)`
- **Non-blocking streaming**: async WebSocket endpoint, with the database query run off the event loop

## 🚀 Run it locally

**Prerequisites:** Docker, [uv](https://docs.astral.sh/uv/), Node.js 20+

```bash
git clone https://github.com/sjay61927/f1-pitwall-ai.git
cd f1-pitwall-ai

# 1. Start PostgreSQL + pgvector
docker compose up -d
docker exec -i f1-db psql -U f1 -d pitwall < sql/schema.sql

# 2. Load the 2024 season (about 3 minutes, rate-limited)
uv sync
uv run scripts/ingest.py

# 3. Start the API → http://127.0.0.1:8000/docs
uv run fastapi dev src/f1_pitwall_ai/main.py

# 4. Start the dashboard (new terminal) → http://localhost:5173
cd frontend
npm install
npm run dev
```

## 🔌 API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/races` | All 2024 races |
| GET | `/races/{session_key}/drivers` | Drivers in a race (404 if not found) |
| GET | `/fastest-laps` | Fastest lap of every race |
| GET | `/stats` | Season totals |
| WS | `/ws/replay/{session_key}?speed=1.0` | Live lap-by-lap leaderboard stream |

## 🧪 Tests

```bash
uv run pytest -v
```

Integration tests cover success paths, 404s and input validation (422). The database must be running.

## 🛣️ Roadmap

- [x] ETL pipeline and PostgreSQL schema
- [x] REST API with tests
- [x] Live WebSocket race replay
- [x] React dashboard
- [x] ML model for tyre degradation and pit windows
- [ ] RAG over the FIA Sporting Regulations (pgvector)
- [ ] LangGraph "race engineer" agent (SQL + RAG + ML tools)
- [ ] CI/CD with GitHub Actions and cloud deployment

## 🙏 Credits

- Timing data: [OpenF1](https://openf1.org)
- Hero image: Freepik

*Unofficial fan project. Not affiliated with Formula 1 or any F1 team.*
