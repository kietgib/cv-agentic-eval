import pytest

from app.infrastructure.llm.exceptions import (
    ModelAlreadyRegisteredError,
    ModelNotFoundError,
)
from app.infrastructure.llm.registry import ModelConfig, ModelRegistry


def test_registry_register_and_get() -> None:
    registry = ModelRegistry()
    config = ModelConfig(
        name="hr-local",
        provider="ollama",
        provider_model="llama3.2",
    )
    registry.register(config)

    assert registry.get("hr-local") == config
    assert registry.list_models() == [config]


def test_registry_duplicate_model_raises() -> None:
    registry = ModelRegistry()
    config = ModelConfig(
        name="hr-local",
        provider="ollama",
        provider_model="llama3.2",
    )
    registry.register(config)

    with pytest.raises(ModelAlreadyRegisteredError):
        registry.register(config)


def test_registry_missing_model_raises() -> None:
    registry = ModelRegistry()

    with pytest.raises(ModelNotFoundError):
        registry.get("nonexistent")
