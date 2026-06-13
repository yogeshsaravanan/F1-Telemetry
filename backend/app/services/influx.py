"""InfluxDB time-series storage for telemetry samples.

Writes are batched by the client; reads use Flux to pull windowed history and
to compute per-driver lap aggregates. Degrades gracefully when disabled.
"""
from __future__ import annotations

from influxdb_client.client.influxdb_client_async import InfluxDBClientAsync

from ..models import LapSummary, TelemetrySample

MEASUREMENT = "car"


class InfluxStore:
    def __init__(self, url: str, token: str, org: str, bucket: str, enabled: bool = True):
        self._url, self._token = url, token
        self._org, self._bucket = org, bucket
        self._enabled = enabled
        self._client: InfluxDBClientAsync | None = None

    async def connect(self) -> None:
        if not self._enabled:
            return
        self._client = InfluxDBClientAsync(url=self._url, token=self._token, org=self._org)
        await self._client.ping()

    async def close(self) -> None:
        if self._client:
            await self._client.close()
            self._client = None

    async def write(self, sample: TelemetrySample) -> None:
        if not self._client:
            return
        point = (
            f"{MEASUREMENT},driver={sample.driver},lap={sample.lap} "
            f"speed={sample.speed},throttle={sample.throttle},brake={sample.brake},"
            f"gear={sample.gear}i,rpm={sample.rpm},drs={sample.drs}i,"
            f"x={sample.x},y={sample.y},distance={sample.distance}"
        )
        await self._client.write_api().write(bucket=self._bucket, record=point)

    async def history(self, driver: str, seconds: int = 120, fields: tuple[str, ...] = ("speed", "throttle", "brake")) -> list[dict]:
        if not self._client:
            return []
        field_filter = " or ".join(f'r._field == "{f}"' for f in fields)
        flux = f'''
            from(bucket: "{self._bucket}")
              |> range(start: -{seconds}s)
              |> filter(fn: (r) => r._measurement == "{MEASUREMENT}" and r.driver == "{driver}")
              |> filter(fn: (r) => {field_filter})
              |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
              |> sort(columns: ["_time"])
        '''
        tables = await self._client.query_api().query(flux)
        rows: list[dict] = []
        for table in tables:
            for rec in table.records:
                row = {"time": rec.get_time().isoformat()}
                for f in fields:
                    row[f] = rec.values.get(f)
                rows.append(row)
        return rows

    async def summary(self, driver: str, seconds: int = 600) -> LapSummary | None:
        """Per-driver aggregates over the recent window.

        Runs one targeted reducer query per metric. This is more robust across
        influxdb-client versions than a single unioned Flux pipeline.
        """
        if not self._client:
            return None

        async def one(field: str, fn: str) -> float:
            flux = f'''
                from(bucket: "{self._bucket}")
                  |> range(start: -{seconds}s)
                  |> filter(fn: (r) => r._measurement == "{MEASUREMENT}" and r.driver == "{driver}" and r._field == "{field}")
                  |> {fn}()
            '''
            tables = await self._client.query_api().query(flux)
            for table in tables:
                for rec in table.records:
                    return float(rec.get_value() or 0)
            return 0.0

        count = int(await one("speed", "count"))
        if count == 0:
            return None
        return LapSummary(
            driver=driver,
            samples=count,
            max_speed=round(await one("speed", "max"), 1),
            avg_speed=round(await one("speed", "mean"), 1),
            avg_throttle=round(await one("throttle", "mean"), 1),
            top_gear=int(await one("gear", "max")),
            max_rpm=round(await one("rpm", "max"), 0),
        )
