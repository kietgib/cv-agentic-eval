from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    app_name: str = "HR Agent Harness Platform"
    app_env: str = "development"
    debug: bool = True

    ollama_base_url: str = "http://localhost:11434"
    default_model: str = "hr-local"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
