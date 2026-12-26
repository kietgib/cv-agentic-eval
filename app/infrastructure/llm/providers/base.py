from abc import ABC, abstractmethod

from app.infrastructure.llm.schemas import LLMRequest, LLMResponse


class LLMProvider(ABC):
    """Abstract interface for LLM providers."""

    @abstractmethod
    async def generate(
        self,
        request: LLMRequest,
        provider_model: str,
    ) -> LLMResponse:
        """Generate a completion from the underlying provider."""
        raise NotImplementedError
