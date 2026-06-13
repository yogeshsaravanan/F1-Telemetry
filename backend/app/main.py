"""FastAPI application entrypoint.

The lifespan wires the services together: it builds the Redis cache, the Influx
store and the WebSocket manager, then constructs the ReplayEngine with a single
fan-out callback that writes each sample to all three on every frame.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import rest, ws
from .config import get_settings
from .models import TelemetrySample
from .services.influx import InfluxStore
from .services.redis_cache import RedisCache
from .services.ws_manager import ConnectionManager
from .telemetry.streamer import ReplayEngine

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("telemetry")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()

    redis = RedisCache(settings.redis_url, settings.redis_window, settings.redis_ttl)
    influx = InfluxStore(
        settings.influx_url, settings.influx_token,
        settings.influx_org, settings.influx_bucket, settings.influx_enabled,
    )
    manager = ConnectionManager()

    try:
        await redis.connect()
        log.info("Redis connected")
    except Exception as e:  # noqa: BLE001
        log.warning("Redis unavailable (%s); cache disabled", e)
    try:
        await influx.connect()
        log.info("InfluxDB connected")
    except Exception as e:  # noqa: BLE001
        log.warning("InfluxDB unavailable (%s); persistence disabled", e)

    async def fan_out(sample: TelemetrySample) -> None:
        """Single sample -> three sinks. Sinks fail independently."""
        payload = sample.model_dump()
        await manager.broadcast({"type": "sample", **payload})
        try:
            await redis.cache(sample)
        except Exception:  # noqa: BLE001
            pass
        try:
            await influx.write(sample)
        except Exception:  # noqa: BLE001
            pass

    engine = ReplayEngine(fan_out, settings.fastf1_cache, settings.default_speed)

    app.state.redis = redis
    app.state.influx = influx
    app.state.ws = manager
    app.state.engine = engine

    yield

    await engine.stop()
    await redis.close()
    await influx.close()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="F1 Telemetry Stream", version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(rest.router)
    app.include_router(ws.router)
    return app


app = create_app()
