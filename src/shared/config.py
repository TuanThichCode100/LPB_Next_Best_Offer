from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    google_sheet_url: str = (
        "https://docs.google.com/spreadsheets/d/"
        "1IBYCdqaKZAwtAtqb4w7MwXWxLCSTfxsn/edit?gid=859669484#gid=859669484"
    )
    db_path: Path = Path("data/lpb_nbo.db")
    api_base_url: str = "http://127.0.0.1:8000"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
