import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Thiếu biến môi trường bắt buộc: {name}")
    return value


def _optional_env(name: str, default: str = "") -> str:
    return os.environ.get(name, "").strip() or default


@dataclass(frozen=True)
class Settings:
    database_url: str
    r2_account_id: str
    r2_access_key_id: str
    r2_secret_access_key: str
    r2_bucket_name: str
    jwt_secret: str
    hr_demo_username: str
    hr_demo_password: str
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    llm_timeout_seconds: float
    app_env: str
    embedding_base_url: str
    embedding_api_key: str
    embedding_model: str
    embedding_dim: int
    agent_max_steps: int
    agent_timeout_seconds: float
    input_price_per_million: float
    output_price_per_million: float

    @property
    def embeddings_enabled(self) -> bool:
        return bool(self.embedding_base_url and self.embedding_api_key and self.embedding_model)


settings = Settings(
    database_url=_require_env("DATABASE_URL"),
    r2_account_id=_require_env("R2_ACCOUNT_ID"),
    r2_access_key_id=_require_env("R2_ACCESS_KEY_ID"),
    r2_secret_access_key=_require_env("R2_SECRET_ACCESS_KEY"),
    r2_bucket_name=_require_env("R2_BUCKET_NAME"),
    jwt_secret=_require_env("JWT_SECRET"),
    hr_demo_username=_require_env("HR_DEMO_USERNAME"),
    hr_demo_password=_require_env("HR_DEMO_PASSWORD"),
    llm_base_url=_require_env("LLM_BASE_URL").rstrip("/"),
    llm_api_key=_require_env("LLM_API_KEY"),
    llm_model=_require_env("LLM_MODEL"),
    llm_timeout_seconds=float(os.environ.get("LLM_TIMEOUT_SECONDS", "45")),
    app_env=_optional_env("APP_ENV", "dev").lower(),
    # Embedding là tuỳ chọn: bỏ trống thì /search chỉ dùng full-text
    embedding_base_url=_optional_env("EMBEDDING_BASE_URL").rstrip("/"),
    embedding_api_key=_optional_env("EMBEDDING_API_KEY"),
    embedding_model=_optional_env("EMBEDDING_MODEL"),
    embedding_dim=int(_optional_env("EMBEDDING_DIM", "768")),
    agent_max_steps=int(_optional_env("AGENT_MAX_STEPS", "6")),
    agent_timeout_seconds=float(_optional_env("AGENT_TIMEOUT_SECONDS", "90")),
    input_price_per_million=float(_optional_env("INPUT_PRICE_PER_MILLION", "0")),
    output_price_per_million=float(_optional_env("OUTPUT_PRICE_PER_MILLION", "0")),
)
