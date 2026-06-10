from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Application settings read from environment variables and .env file."""

    MIN_SCORE: float = 0.4
    MAX_TEXT_LENGTH: int = 50000
    MAX_BATCH_SIZE: int = 50
    SHOW_MATCHED_TEXT: bool = False
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
