from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    jwt_secret: str = "development-only-change-me"
    jwt_algorithm: str = "HS256"
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "medibot_chunks"
    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    data_dir: Path = Path("../data/source")
    db_path: Path = Path("../data/mediassist.db")


settings = Settings()
