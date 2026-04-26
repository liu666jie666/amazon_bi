from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    app_name: str = "Amazon BI API"
    app_version: str = "0.1.0"
    app_env: str = "dev"
    api_prefix: str = "/api/v1"

    mysql_dsn: str = "mysql+pymysql://root:password@127.0.0.1:3306/amazon_bi"
    redis_url: str = "redis://127.0.0.1:6379/0"

    jwt_secret_key: str = "change-me-in-prod"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 120
    max_import_file_size: int = 10 * 1024 * 1024
    store_cleanup_allow_delete_store: bool = False

    model_config = SettingsConfigDict(
        env_file=(
            str(PROJECT_ROOT_DIR / ".env"),
            str(BACKEND_DIR / ".env"),
            ".env",
        ),
        env_file_encoding="utf-8",
        env_prefix="APP_",
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
