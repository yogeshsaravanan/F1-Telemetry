from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration, loaded from environment / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- API ---
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # --- Redis ---
    redis_url: str = "redis://localhost:6379/0"
    redis_window: int = 600          # samples kept in the hot rolling window
    redis_ttl: int = 3600            # seconds before cached keys expire

    # --- InfluxDB ---
    influx_url: str = "http://localhost:8086"
    influx_token: str = "dev-telemetry-token"
    influx_org: str = "f1"
    influx_bucket: str = "telemetry"
    influx_enabled: bool = True

    # --- Telemetry / FastF1 ---
    fastf1_cache: str = "/tmp/fastf1-cache"
    use_fastf1: bool = False         # False => synthetic generator (no network needed)
    default_speed: float = 1.0       # replay speed multiplier

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
