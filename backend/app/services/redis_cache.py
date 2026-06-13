"""Redis hot cache: stores the latest sample and a capped rolling window."""
from __future__ import annotations

import json

import redis.asyncio as aioredis

from ..models import TelemetrySample

LATEST_KEY = "telemetry:latest"
WINDOW_KEY = "telemetry:window"


class RedisCache:
    def __init__(self, url: str, window: int = 600, ttl: int = 3600):
        self._url = url
        self._window = window
        self._ttl = ttl
        self._r: aioredis.Redis | None = None

    async def connect(self) -> None:
        self._r = aioredis.from_url(self._url, decode_responses=True)
        await self._r.ping()

    async def close(self) -> None:
        if self._r:
            await self._r.aclose()
            self._r = None

    async def cache(self, sample: TelemetrySample) -> None:
        if not self._r:
            return
        payload = json.dumps(sample.model_dump())
        pipe = self._r.pipeline()
        pipe.set(LATEST_KEY, payload, ex=self._ttl)
        pipe.lpush(WINDOW_KEY, payload)
        pipe.ltrim(WINDOW_KEY, 0, self._window - 1)
        pipe.expire(WINDOW_KEY, self._ttl)
        await pipe.execute()

    async def latest(self) -> dict | None:
        if not self._r:
            return None
        raw = await self._r.get(LATEST_KEY)
        return json.loads(raw) if raw else None

    async def window(self, limit: int = 300) -> list[dict]:
        if not self._r:
            return []
        rows = await self._r.lrange(WINDOW_KEY, 0, limit - 1)
        return [json.loads(r) for r in rows][::-1]  # oldest -> newest
