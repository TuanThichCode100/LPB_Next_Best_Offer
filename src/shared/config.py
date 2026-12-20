from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_provider: str = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    google_sheet_url: str = (
        "https://docs.google.com/spreadsheets/d/"
        "1IBYCdqaKZAwtAtqb4w7MwXWxLCSTfxsn/edit?gid=859669484#gid=859669484"
    )
    db_path: Path = Path("data/lpb_nbo.db")
    api_base_url: str = "http://127.0.0.1:8000"

    @property
    def normalized_provider(self) -> str:
        return (self.llm_provider or "openai").strip().lower()

    @property
    def active_model(self) -> str:
        return self.gemini_model if self.normalized_provider == "gemini" else self.openai_model

    @property
    def has_active_api_key(self) -> bool:
        if self.normalized_provider == "gemini":
            return bool(self.gemini_api_key.strip())
        if self.normalized_provider == "openai":
            return bool(self.openai_api_key.strip())
        return False


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
