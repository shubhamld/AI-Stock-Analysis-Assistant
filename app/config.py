from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    gemini_api_key: str
    database_url: str
    jwt_secret: str
    jwt_expiry_days: int = 7
    gemini_model: str = "gemini-2.5-flash"
    messages_to_keep: int = 5
    summarize_every_n_calls: int = 10
    stream_timeout_seconds: int = 60
    rate_limit: str = "10/minute"
    cors_origins: list[str] = ["http://localhost:5173"]
    debug: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
