from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
(DATA_DIR / "ebooks").mkdir(parents=True, exist_ok=True)
(DATA_DIR / "uploads").mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "校园个人图书阅览室管理系统"
    api_prefix: str = "/api"

    database_url: str = f"sqlite+aiosqlite:///{(DATA_DIR / 'library.db').as_posix()}"
    secret_key: str = "library-reading-room-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 720

    borrow_days: int = 30
    max_borrow: int = 5
    auto_approve_borrow: bool = True
    fine_per_day: float = 0.2

    llm_api_key: str = ""
    llm_base_url: str = "https://ark.cn-beijing.volces.com/api/v3"
    llm_model: str = "doubao-seed-1-6-250615"
    llm_timeout: float = 25.0
    llm_enabled: bool = True

    admin_dist: Path = BASE_DIR.parent / "admin" / "dist"
    reader_dist: Path = BASE_DIR.parent / "mobile" / "dist"

    @property
    def llm_ready(self) -> bool:
        return self.llm_enabled and bool(self.llm_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
