# F1 Telemetry Stream

A live telemetry platform that streams and analyses Formula 1 car data in real time — speed, throttle, braking, gear, RPM and tyre/position metrics rendered as the lap unfolds.

- **Live path (sub-second):** `FastF1 source → streaming engine → {InfluxDB, Redis, WebSocket} → React dashboard`
- **Historical path:** React lap-analysis → REST API → InfluxDB / Redis

## Stack

| Layer        | Tech                                   |
|--------------|----------------------------------------|
| Frontend     | React 18 + Vite + Recharts             |
| Backend      | FastAPI (REST + native async WebSocket)|
| Cache        | Redis (latest sample + rolling window) |
| Time-series  | InfluxDB 2.x                           |
| Data source  | FastF1 (open source) + synthetic fallback |

## How it solves the core challenge

Sustaining low-latency streaming of high-frequency sensor data without dropping frames or overwhelming the browser:

1. **Ingestion is decoupled from rendering.** The backend `ReplayEngine` paces samples on an async loop at their real cadence (scaled by a speed multiplier) and fans each one out to three sinks. The browser never touches raw sensor frames — it receives pre-shaped JSON.
2. **The render loop is rate-limited on the client.** `useTelemetrySocket` accumulates incoming WebSocket frames in a ref and flushes to React state once per `requestAnimationFrame`. No matter how fast frames arrive, React re-renders at most ~60×/sec. Charts further downsample to ~200 points.
3. **Independent sinks.** Redis, InfluxDB and the WebSocket broadcast fail independently — a slow database never stalls the live stream.

## Run it (Docker — recommended)

```bash
docker compose up --build
```

- Dashboard: http://localhost:3000
- API docs (Swagger): http://localhost:8000/docs

Open the dashboard, pick a session and driver, set a replay speed (e.g. `4×`) and hit **Start stream**. Synthetic mode runs with zero external dependencies.

## Run it (local dev)

Backend:
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # defaults work; Redis/Influx optional
uvicorn app.main:app --reload
```

Frontend (Vite proxies `/api` and `/ws` to `localhost:8000`):
```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

Redis and InfluxDB are optional in dev — the backend logs a warning and keeps streaming over WebSocket if either is down.

## Using real F1 data

Set `USE_FASTF1=true` (env or `.env`). FastF1 downloads session data from the
F1 timing API and caches it under `FASTF1_CACHE`. The first load of a session
takes a little while; subsequent loads are cached. Synthetic mode (`false`) is
the default so the stack runs offline.

## API reference

| Method | Path                          | Purpose                              |
|--------|-------------------------------|--------------------------------------|
| GET    | `/api/health`                 | Liveness + connected client count    |
| GET    | `/api/sessions`               | Demo sessions for the UI dropdown    |
| GET    | `/api/status`                 | Current stream status                |
| POST   | `/api/stream/start`           | Start a replay (driver, speed, …)    |
| POST   | `/api/stream/stop`            | Stop the replay                      |
| GET    | `/api/latest`                 | Latest cached sample (Redis)         |
| GET    | `/api/window?limit=N`         | Recent rolling window (Redis)        |
| GET    | `/api/laps/{driver}`          | Windowed history (InfluxDB)          |
| GET    | `/api/laps/{driver}/summary`  | Per-driver aggregates (InfluxDB)     |
| WS     | `/ws/telemetry`               | Live telemetry stream                |

### WebSocket frames

```jsonc
// on connect — back-fills charts from the Redis window
{ "type": "backfill", "samples": [ /* TelemetrySample[] */ ] }

// every live frame
{ "type": "sample", "ts": 12.34, "driver": "VER", "speed": 286.4,
  "throttle": 100, "brake": 0, "gear": 7, "rpm": 11420, "drs": 1,
  "x": 1180.2, "y": -540.7, "distance": 1502.0 }
```

## Project layout

```
backend/
  app/
    main.py              # app + lifespan wiring (fan-out callback)
    config.py            # settings
    models.py            # pydantic schemas
    telemetry/
      source.py          # FastF1 loader + synthetic generator
      streamer.py        # ReplayEngine (paces & fans out)
    services/
      redis_cache.py     # latest + rolling window
      influx.py          # time-series writes + Flux queries
      ws_manager.py      # WebSocket broadcast
    api/
      rest.py            # REST router
      ws.py              # WebSocket router
frontend/
  src/
    App.jsx
    hooks/useTelemetrySocket.js   # rAF-batched WS consumer
    api/client.js
    components/                   # gauges, charts, track map, analysis
docker-compose.yml
```

## License / data

FastF1 is open source (MIT). F1 timing data accessed through it is subject to
Formula 1's terms; this project is for educational / portfolio use.
