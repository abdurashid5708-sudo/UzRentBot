from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import List


class Settings(BaseSettings):
    bot_token: str = "test:token"
    bot_webhook_url: str | None = None
    bot_webhook_secret: str | None = None
    admin_ids: List[int] = []

    @field_validator("admin_ids", mode="before")
    @classmethod
    def parse_admin_ids(cls, v: str | List[int] | int | None) -> List[int]:
        if v is None:
            return []
        if isinstance(v, int):
            return [v]
        if isinstance(v, list):
            return [int(x) for x in v]
        if isinstance(v, str):
            return [int(x.strip()) for x in v.split(",") if x.strip()]
        return []

    database_url: str = "sqlite+aiosqlite:///data/database.sqlite3"
    database_url_sync: str = "sqlite:///data/database.sqlite3"
    db_pool_size: int = 20
    db_max_overflow: int = 10

    storage_endpoint: str = "localhost:9000"
    storage_access_key: str = "minioadmin"
    storage_secret_key: str = "minioadmin"
    storage_bucket: str = "rental-photos"
    storage_use_ssl: bool = False
    storage_region: str = "us-east-1"

    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/1"

    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"

    sentry_dsn: str | None = None

    @property
    def admin_ids_list(self) -> List[int]:
        return self.admin_ids

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
        "coerce_numbers_to_str": True,
    }


settings = Settings()

ADMIN_IDS: List[int] = settings.admin_ids_list
