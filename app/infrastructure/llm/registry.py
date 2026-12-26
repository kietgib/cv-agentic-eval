from pydantic import BaseModel

from app.infrastructure.llm.exceptions import (
    ModelAlreadyRegisteredError,
    ModelNotFoundError,
)


class ModelConfig(BaseModel):
    """Configuration mapping a model alias to a concrete provider model."""

    name: str
    provider: str
    provider_model: str
    default_temperature: float = 0.2
    default_max_tokens: int = 1024
    timeout: float = 60.0


class ModelRegistry:
    """In-memory registry of model aliases and their provider configurations."""

    def __init__(self) -> None:
        self._models: dict[str, ModelConfig] = {}

    def register(self, config: ModelConfig) -> None:
        if config.name in self._models:
            raise ModelAlreadyRegisteredError(f"Model already registered: {config.name}")
        self._models[config.name] = config

    def get(self, name: str) -> ModelConfig:
        if name not in self._models:
            raise ModelNotFoundError(f"Model not found: {name}")
        return self._models[name]

    def list_models(self) -> list[ModelConfig]:
        return list(self._models.values())
