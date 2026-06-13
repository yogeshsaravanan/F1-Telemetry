"""REST endpoints: stream control plus historical / cached queries."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from ..config import get_settings
from ..models import StreamRequest, StreamStatus

router = APIRouter(prefix="/api", tags=["telemetry"])

# A few demo sessions surfaced to the UI dropdown.
DEMO_SESSIONS = [
    {"year": 2023, "gp": "Bahrain", "session": "Q", "drivers": ["VER", "PER", "LEC", "SAI", "HAM"]},
    {"year": 2023, "gp": "Monaco", "session": "Q", "drivers": ["VER", "ALO", "LEC", "OCO"]},
    {"year": 2024, "gp": "Silverstone", "session": "R", "drivers": ["HAM", "VER", "NOR", "PIA"]},
]


@router.get("/health")
async def health(request: Request) -> dict:
    return {"status": "ok", "clients": request.app.state.ws.count}


@router.get("/sessions")
async def sessions() -> dict:
    return {"sessions": DEMO_SESSIONS, "synthetic": not get_settings().use_fastf1}


@router.get("/status", response_model=StreamStatus)
async def status(request: Request) -> StreamStatus:
    return request.app.state.engine.status()


@router.post("/stream/start", response_model=StreamStatus)
async def start_stream(req: StreamRequest, request: Request) -> StreamStatus:
    settings = get_settings()
    return await request.app.state.engine.start(
        driver=req.driver,
        speed=req.speed or settings.default_speed,
        use_fastf1=settings.use_fastf1,
        year=req.year,
        gp=req.gp,
        session=req.session,
    )


@router.post("/stream/stop", response_model=StreamStatus)
async def stop_stream(request: Request) -> StreamStatus:
    await request.app.state.engine.stop()
    return request.app.state.engine.status()


@router.get("/latest")
async def latest(request: Request) -> dict:
    sample = await request.app.state.redis.latest()
    if sample is None:
        raise HTTPException(404, "No telemetry cached yet")
    return sample


@router.get("/window")
async def window(request: Request, limit: int = 300) -> dict:
    return {"samples": await request.app.state.redis.window(limit)}


@router.get("/laps/{driver}")
async def lap_history(driver: str, request: Request, seconds: int = 120) -> dict:
    rows = await request.app.state.influx.history(driver, seconds)
    return {"driver": driver, "points": rows}


@router.get("/laps/{driver}/summary")
async def lap_summary(driver: str, request: Request, seconds: int = 600) -> dict:
    summary = await request.app.state.influx.summary(driver, seconds)
    if summary is None:
        raise HTTPException(404, f"No data for {driver}")
    return summary.model_dump()
