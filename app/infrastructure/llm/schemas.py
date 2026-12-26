from typing import Any, Literal

from pydantic import BaseModel, Field


class ToolCall(BaseModel):
    """Structured tool call requested by an LLM."""

    id: str
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class LLMMessage(BaseModel):
    """Message in an LLM conversation."""

    role: Literal["system", "user", "assistant", "tool"]
    content: str = ""
    tool_call_id: str | None = None
    tool_calls: list[ToolCall] | None = None


class LLMRequest(BaseModel):
    """Normalized request passed through LLMGateway."""

    model: str
    messages: list[LLMMessage]
    tools: list[dict[str, Any]] | None = None

    temperature: float | None = Field(default=None, ge=0, le=2)
    max_tokens: int | None = Field(default=None, gt=0)
    timeout: float | None = Field(default=None, gt=0)


class TokenUsage(BaseModel):
    """Token consumption reported by a provider."""

    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


class LLMResponse(BaseModel):
    """Normalized response returned by LLMProvider and LLMGateway."""

    model: str
    content: str | None = None
    tool_calls: list[ToolCall] = Field(default_factory=list)
    finish_reason: str | None = None
    usage: TokenUsage = Field(default_factory=TokenUsage)
