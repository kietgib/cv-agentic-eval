from app.infrastructure.llm.exceptions import ProviderNotFoundError
from app.infrastructure.llm.providers.base import LLMProvider
from app.infrastructure.llm.registry import ModelRegistry
from app.infrastructure.llm.schemas import LLMRequest, LLMResponse


class LLMGateway:
    """Provider-agnostic gateway that resolves aliases and dispatches LLM requests."""

    def __init__(
        self,
        registry: ModelRegistry,
        providers: dict[str, LLMProvider],
    ) -> None:
        self.registry = registry
        self.providers = providers

    async def generate(self, request: LLMRequest) -> LLMResponse:
        config = self.registry.get(request.model)

        provider = self.providers.get(config.provider)
        if provider is None:
            raise ProviderNotFoundError(f"Provider not found: {config.provider}")

        resolved_request = request.model_copy(
            update={
                "temperature": (
                    request.temperature
                    if request.temperature is not None
                    else config.default_temperature
                ),
                "max_tokens": (
                    request.max_tokens
                    if request.max_tokens is not None
                    else config.default_max_tokens
                ),
                "timeout": (
                    request.timeout
                    if request.timeout is not None
                    else config.timeout
                ),
            }
        )

        return await provider.generate(
            resolved_request,
            config.provider_model,
        )
