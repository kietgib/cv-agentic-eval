import pytest

from app.infrastructure.llm.exceptions import ProviderNotFoundError
from app.infrastructure.llm.gateway import LLMGateway
from app.infrastructure.llm.providers.base import LLMProvider
from app.infrastructure.llm.registry import ModelConfig, ModelRegistry
from app.infrastructure.llm.schemas import LLMMessage, LLMRequest, LLMResponse


class StubProvider(LLMProvider):
    """In-memory provider stub that records the resolved request and model."""

    def __init__(self) -> None:
        self.last_request: LLMRequest | None = None
        self.last_provider_model: str | None = None

    async def generate(self, request: LLMRequest, provider_model: str) -> LLMResponse:
        self.last_request = request
        self.last_provider_model = provider_model
        return LLMResponse(model=provider_model, content="ok", finish_reason="stop")


@pytest.mark.asyncio
async def test_gateway_applies_defaults_and_routes_to_provider() -> None:
    registry = ModelRegistry()
    registry.register(
        ModelConfig(
            name="hr-local",
            provider="stub",
            provider_model="llama3.2",
            default_temperature=0.3,
            default_max_tokens=512,
            timeout=45.0,
        )
    )
    stub = StubProvider()
    gateway = LLMGateway(registry=registry, providers={"stub": stub})

    response = await gateway.generate(
        LLMRequest(model="hr-local", messages=[LLMMessage(role="user", content="Hello")])
    )

    assert response.content == "ok"
    assert stub.last_provider_model == "llama3.2"
    assert stub.last_request is not None
    assert stub.last_request.temperature == 0.3
    assert stub.last_request.max_tokens == 512
    assert stub.last_request.timeout == 45.0


@pytest.mark.asyncio
async def test_gateway_preserves_zero_temperature() -> None:
    registry = ModelRegistry()
    registry.register(
        ModelConfig(
            name="hr-local",
            provider="stub",
            provider_model="llama3.2",
            default_temperature=0.7,
        )
    )
    stub = StubProvider()
    gateway = LLMGateway(registry=registry, providers={"stub": stub})

    await gateway.generate(
        LLMRequest(
            model="hr-local",
            messages=[LLMMessage(role="user", content="Deterministic")],
            temperature=0.0,
        )
    )

    assert stub.last_request is not None
    assert stub.last_request.temperature == 0.0


@pytest.mark.asyncio
async def test_gateway_missing_provider_raises() -> None:
    registry = ModelRegistry()
    registry.register(
        ModelConfig(
            name="hr-local",
            provider="missing",
            provider_model="llama3.2",
        )
    )
    gateway = LLMGateway(registry=registry, providers={})

    with pytest.raises(ProviderNotFoundError):
        await gateway.generate(
            LLMRequest(model="hr-local", messages=[LLMMessage(role="user", content="Hi")])
        )
