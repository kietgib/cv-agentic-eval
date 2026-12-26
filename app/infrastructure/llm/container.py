import httpx

from app.core.config import settings
from app.infrastructure.llm.gateway import LLMGateway
from app.infrastructure.llm.providers.ollama import OllamaProvider
from app.infrastructure.llm.registry import ModelConfig, ModelRegistry


def create_llm_gateway(client: httpx.AsyncClient) -> LLMGateway:
    """Build and configure the default LLMGateway with registered models and providers."""
    registry = ModelRegistry()
    registry.register(
        ModelConfig(
            name=settings.default_model,
            provider="ollama",
            provider_model="llama3.2",
            default_temperature=0.2,
            default_max_tokens=1024,
        )
    )

    providers = {
        "ollama": OllamaProvider(
            client=client,
            base_url=settings.ollama_base_url,
        )
    }
    return LLMGateway(registry=registry, providers=providers)
