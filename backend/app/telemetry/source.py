"""Telemetry sources.

`SyntheticSource` generates a believable lap with no network dependency, so the
whole stack runs out of the box. `FastF1Source` loads real Formula 1 telemetry
from the open-source FastF1 package when `USE_FASTF1=true` and network access to
the F1 timing API is available.
"""
from __future__ import annotations

import math

from ..models import TelemetrySample


def _normalise(samples: list[dict], driver: str) -> list[TelemetrySample]:
    out: list[TelemetrySample] = []
    for s in samples:
        out.append(TelemetrySample(driver=driver, **s))
    return out


class SyntheticSource:
    """Procedurally builds one lap of plausible telemetry."""

    name = "synthetic"

    def load(self, driver: str = "VER", points: int = 1200, lap_time: float = 90.0) -> list[TelemetrySample]:
        samples: list[dict] = []
        corners = [0.12, 0.28, 0.45, 0.6, 0.78, 0.92]   # fraction of lap with braking zones
        track_len = 5400.0                              # metres

        for i in range(points):
            f = i / points                              # 0..1 lap fraction
            t = f * lap_time

            # Speed: base curve dipping near each corner.
            corner_drag = 0.0
            for c in corners:
                d = min(abs(f - c), 1 - abs(f - c))
                corner_drag += math.exp(-(d * 18) ** 2)
            corner_drag = min(corner_drag, 1.0)
            speed = 95 + (1 - corner_drag) * 230 + 8 * math.sin(f * 40)
            speed = max(70.0, min(speed, 340.0))

            braking = corner_drag > 0.45 and (f % 1.0) < 0.5
            brake = round(corner_drag * 100) if braking else 0
            throttle = 0 if braking else round((1 - corner_drag) * 100)

            gear = max(1, min(8, int(speed / 42) + 1))
            rpm = 6000 + (speed / 340.0) * 6000 + (throttle / 100.0) * 1500
            drs = 1 if (0.0 < (f % 0.33) < 0.12 and not braking) else 0

            angle = f * 2 * math.pi
            x = math.sin(angle) * 1000 + math.sin(angle * 3) * 300
            y = math.cos(angle) * 700 + math.cos(angle * 2) * 200

            samples.append(dict(
                ts=round(t, 3), lap=1, speed=round(speed, 1),
                throttle=float(throttle), brake=float(brake), gear=gear,
                rpm=round(rpm, 0), drs=drs,
                x=round(x, 1), y=round(y, 1),
                distance=round(f * track_len, 1),
            ))
        return _normalise(samples, driver)


class FastF1Source:
    """Loads real telemetry from a FastF1 session (lazy import)."""

    name = "fastf1"

    def __init__(self, cache_dir: str):
        self.cache_dir = cache_dir

    def load(self, year: int, gp: str, session: str, driver: str) -> list[TelemetrySample]:
        import fastf1  # imported lazily so the package is optional

        fastf1.Cache.enable_cache(self.cache_dir)
        ses = fastf1.get_session(year, gp, session)
        ses.load(telemetry=True, laps=True, weather=False)

        lap = ses.laps.pick_drivers(driver).pick_fastest()
        tel = lap.get_telemetry().reset_index(drop=True)
        t0 = tel["SessionTime"].iloc[0]

        samples: list[dict] = []
        for _, row in tel.iterrows():
            samples.append(dict(
                ts=round((row["SessionTime"] - t0).total_seconds(), 3),
                lap=int(lap["LapNumber"]) if lap["LapNumber"] == lap["LapNumber"] else 1,
                speed=float(row.get("Speed", 0) or 0),
                throttle=float(row.get("Throttle", 0) or 0),
                brake=100.0 if bool(row.get("Brake", False)) else 0.0,
                gear=int(row.get("nGear", 0) or 0),
                rpm=float(row.get("RPM", 0) or 0),
                drs=1 if int(row.get("DRS", 0) or 0) in (10, 12, 14) else 0,
                x=float(row.get("X", 0) or 0),
                y=float(row.get("Y", 0) or 0),
                distance=float(row.get("Distance", 0) or 0),
            ))
        return _normalise(samples, driver)
