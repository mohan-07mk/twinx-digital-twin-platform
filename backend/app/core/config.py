from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "TWINX Digital Twin & Predictive Diagnostics Platform"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_PREFIX: str = "/api"

    SECRET_KEY: str = "twinx-dev-secret-key-change-in-production-9f8e7d6c5b4a"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720

    CORS_ORIGINS: str = (
        "https://twinx-digital-twin-platform.vercel.app,"
        "http://localhost:5173,"
        "http://127.0.0.1:5173,"
        "http://localhost:3000"
    )

    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'twinx.db').as_posix()}"

    SIMULATION_DEFAULT_INTERVAL_SEC: float = 1.0
    TELEMETRY_RETENTION_ROWS_PER_EQUIPMENT: int = 5000
    CAN_HISTORY_MAX_ROWS: int = 2000

    CAN_INTERFACE: str = "virtual"
    CAN_CHANNEL: str = "twinx_vcan0"

    MQTT_ENABLED: bool = False
    MQTT_BROKER_HOST: str = "localhost"
    MQTT_BROKER_PORT: int = 1883
    MQTT_TOPIC_PREFIX: str = "twinx/telemetry"

    # Production admin bootstrap (independent of SEED_DEMO_DATA; never overwrites existing passwords)
    ADMIN_EMAIL: str = ""
    ADMIN_PASSWORD: str = ""
    ADMIN_FULL_NAME: str = "TWINX System Admin"

    SEED_DEMO_DATA: bool = True
    DEFAULT_ADMIN_EMAIL: str = "admin@twinx.io"
    DEFAULT_ADMIN_PASSWORD: str = ""
    DEFAULT_ENGINEER_EMAIL: str = "engineer@twinx.io"
    DEFAULT_ENGINEER_PASSWORD: str = ""

    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 300

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.strip().lower() in ("production", "prod")

    def validate_runtime_security(self) -> None:
        if self.is_production:
            if (
                not self.SECRET_KEY
                or "change-in-production" in self.SECRET_KEY
                or len(self.SECRET_KEY) < 32
            ):
                raise RuntimeError(
                    "In production mode, SECRET_KEY must be set via environment variable (>= 32 random characters)."
                )
            if bool(self.ADMIN_EMAIL.strip()) != bool(self.ADMIN_PASSWORD):
                raise RuntimeError(
                    "In production mode, both ADMIN_EMAIL and ADMIN_PASSWORD must be set together (or both omitted)."
                )
            if self.ADMIN_PASSWORD and (
                len(self.ADMIN_PASSWORD) < 8
                or self.ADMIN_PASSWORD.upper().startswith(("CHANGE_ME", "REPLACE_WITH"))
            ):
                raise RuntimeError(
                    "In production mode, ADMIN_PASSWORD must be at least 8 characters and not a placeholder value."
                )
            if self.SEED_DEMO_DATA and (not self.DEFAULT_ADMIN_PASSWORD or not self.DEFAULT_ENGINEER_PASSWORD):
                raise RuntimeError(
                    "In production mode with SEED_DEMO_DATA=true, explicit DEFAULT_ADMIN_PASSWORD and DEFAULT_ENGINEER_PASSWORD are required."
                )
            if "*" in self.cors_origins_list:
                raise RuntimeError("Wildcard CORS_ORIGINS ('*') is not permitted in production.")

    @property
    def cors_origins_list(self) -> List[str]:
        origins: List[str] = []
        seen = set()
        for raw in self.CORS_ORIGINS.split(","):
            origin = raw.strip().rstrip("/")
            if origin and origin not in seen:
                origins.append(origin)
                seen.add(origin)

        # Ensure the production Vercel frontend and local dev origins are preserved
        # (never combine wildcard '*' with allow_credentials=True).
        if "*" not in seen:
            required_origins = (
                "https://twinx-digital-twin-platform.vercel.app",
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "http://localhost:3000",
            )
            for origin in required_origins:
                if origin not in seen:
                    origins.append(origin)
                    seen.add(origin)
        return origins

    @property
    def dbc_path(self) -> Path:
        return ROOT_DIR / "simulation" / "dbc" / "twinx_vehicle.dbc"

    @property
    def profiles_path(self) -> Path:
        return ROOT_DIR / "simulation" / "profiles" / "equipment_profiles.json"

    @property
    def scenarios_path(self) -> Path:
        return ROOT_DIR / "simulation" / "scenarios" / "scenarios.json"

    @property
    def ml_models_dir(self) -> Path:
        return ROOT_DIR / "ml" / "models"

    @property
    def ml_eval_dir(self) -> Path:
        return ROOT_DIR / "ml" / "evaluation"


@lru_cache
def get_settings() -> Settings:
    return Settings()
