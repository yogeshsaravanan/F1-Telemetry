from pydantic import BaseModel, Field


class TelemetrySample(BaseModel):
    """A single high-frequency sensor frame from one car."""

    ts: float = Field(..., description="Session time in seconds")
    driver: str
    lap: int = 1
    speed: float = 0.0          # km/h
    throttle: float = 0.0       # 0-100 %
    brake: float = 0.0          # 0-100 %
    gear: int = 0
    rpm: float = 0.0
    drs: int = 0                # 0 closed, 1 open
    x: float = 0.0              # track position
    y: float = 0.0
    distance: float = 0.0       # metres into the lap


class StreamRequest(BaseModel):
    year: int = 2023
    gp: str = "Bahrain"
    session: str = "Q"
    driver: str = "VER"
    speed: float = 1.0


class StreamStatus(BaseModel):
    running: bool
    driver: str | None = None
    speed: float = 1.0
    sample_index: int = 0
    total_samples: int = 0
    source: str = "synthetic"


class LapSummary(BaseModel):
    driver: str
    samples: int
    max_speed: float
    avg_speed: float
    avg_throttle: float
    top_gear: int
    max_rpm: float
