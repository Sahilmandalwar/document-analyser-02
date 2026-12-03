from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    MONGODB_URI: str = "mongodb://localhost:27017/"
    MONGODB_DATABASE: str = "knowbase"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-4-hydrogen"

    JWT_SECRET: str = "change-this-in-production-to-a-long-random-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    FRONTEND_ORIGIN: str = "http://localhost:5173"

    CHROMA_PATH: str = "./storage/chroma"
    UPLOAD_DIR: str = "./storage/uploads"

    MAX_FILE_SIZE_MB: int = 10
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 120
    TOP_K: int = 4
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    RELEVANCE_DISTANCE_THRESHOLD: float = 0.78

    COOKIE_NAME: str = "knowbase_access_token"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

    @property
    def upload_path(self) -> Path:
        return Path(self.UPLOAD_DIR)

    @property
    def chroma_storage_path(self) -> Path:
        return Path(self.CHROMA_PATH)


@lru_cache
def get_settings() -> Settings:
    return Settings()
