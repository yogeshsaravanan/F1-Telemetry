"""Replay / streaming engine.

Loads a lap's telemetry, then emits samples on an async loop paced to their
original timestamps (scaled by a speed multiplier). Each sample is handed to an
async callback that fans it out to InfluxDB, Redis, and the WebSocket layer.
"""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from ..models import StreamStatus, TelemetrySample
from .source import FastF1Source, SyntheticSource

OnSample = Callable[[TelemetrySample], Awaitable[None]]


class ReplayEngine:
    def __init__(self, on_sample: OnSample, cache_dir: str, default_speed: float = 1.0):
        self._on_sample = on_sample
        self._cache_dir = cache_dir
        self._speed = default_speed
        self._task: asyncio.Task | None = None
        self._samples: list[TelemetrySample] = []
        self._index = 0
        self._driver: str | None = None
        self._source_name = "synthetic"

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    def status(self) -> StreamStatus:
        return StreamStatus(
            running=self.running,
            driver=self._driver,
            speed=self._speed,
            sample_index=self._index,
            total_samples=len(self._samples),
            source=self._source_name,
        )

    async def start(
        self,
        *,
        driver: str,
        speed: float = 1.0,
        use_fastf1: bool = False,
        year: int = 2023,
        gp: str = "Bahrain",
        session: str = "Q",
    ) -> StreamStatus:
        await self.stop()
        self._speed = max(0.1, speed)
        self._driver = driver

        # Loading is blocking (file IO / network), so run it off the event loop.
        loop = asyncio.get_running_loop()
        if use_fastf1:
            src = FastF1Source(self._cache_dir)
            self._samples = await loop.run_in_executor(
                None, lambda: src.load(year, gp, session, driver)
            )
        else:
            src = SyntheticSource()
            self._samples = await loop.run_in_executor(None, lambda: src.load(driver))
        self._source_name = src.name

        self._index = 0
        self._task = asyncio.create_task(self._run(), name="telemetry-replay")
        return self.status()

    async def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None

    async def _run(self) -> None:
        prev_ts = self._samples[0].ts if self._samples else 0.0
        try:
            for i, sample in enumerate(self._samples):
                dt = max(0.0, sample.ts - prev_ts) / self._speed
                if dt:
                    await asyncio.sleep(dt)
                prev_ts = sample.ts
                self._index = i + 1
                await self._on_sample(sample)
            # Loop the lap so the live view keeps streaming.
            if self._samples:
                self._task = asyncio.create_task(self._run(), name="telemetry-replay")
        except asyncio.CancelledError:
            raise
