class LLMError(Exception):
    """Base exception for LLM infrastructure errors."""


class ModelAlreadyRegisteredError(LLMError, ValueError):
    """Raised when registering a model alias that already exists."""


class ModelNotFoundError(LLMError, ValueError):
    """Raised when a requested model alias is not registered."""


class ProviderNotFoundError(LLMError, ValueError):
    """Raised when a configured provider is not available."""


class LLMTimeoutError(LLMError):
    """Raised when an LLM provider request times out."""


class LLMProviderError(LLMError):
    """Raised when an LLM provider returns an HTTP or transport error."""
