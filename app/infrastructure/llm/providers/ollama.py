from typing import Any

import httpx

from app.infrastructure.llm.exceptions import LLMProviderError, LLMTimeoutError
from app.infrastructure.llm.providers.base import LLMProvider
from app.infrastructure.llm.schemas import (
    LLMMessage,
    LLMRequest,
    LLMResponse,
    TokenUsage,
    ToolCall,
)


def _serialize_message(message: LLMMessage) -> dict[str, Any]:
    """Convert an internal LLMMessage into Ollama chat message format."""
    payload: dict[str, Any] = {
        "role": message.role,
        "content": message.content,
    }
    if message.tool_calls:
        payload["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.name,
                    "arguments": call.arguments,
                },
            }
            for call in message.tool_calls
        ]
    if message.tool_call_id is not None:
        payload["tool_call_id"] = message.tool_call_id
    return payload


def _parse_tool_calls(raw_calls: list[dict[str, Any]] | None) -> list[ToolCall]:
    """Parse Ollama tool_calls payload into normalized ToolCall objects."""
    if not raw_calls:
        return []

    parsed: list[ToolCall] = []
    for idx, item in enumerate(raw_calls):
        func = item.get("function", {})
        parsed.append(
            ToolCall(
                id=item.get("id") or f"call_{idx}",
                name=func.get("name", ""),
                arguments=func.get("arguments") or {},
            )
        )
    return parsed


class OllamaProvider(LLMProvider):
    """LLMProvider implementation backed by Ollama's /api/chat endpoint."""

    def __init__(self, client: httpx.AsyncClient, base_url: str) -> None:
        self.client = client
        self.base_url = base_url.rstrip("/")

    async def generate(
        self,
        request: LLMRequest,
        provider_model: str,
    ) -> LLMResponse:
        options: dict[str, Any] = {}
        if request.temperature is not None:
            options["temperature"] = request.temperature
        if request.max_tokens is not None:
            options["num_predict"] = request.max_tokens

        payload: dict[str, Any] = {
            "model": provider_model,
            "messages": [_serialize_message(m) for m in request.messages],
            "stream": False,
        }
        if options:
            payload["options"] = options
        if request.tools:
            payload["tools"] = request.tools

        try:
            response = await self.client.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=request.timeout,
            )
            response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(f"Ollama request timed out: {exc}") from exc
        except httpx.HTTPStatusError as exc:
            raise LLMProviderError(
                f"Ollama HTTP {exc.response.status_code}: {exc.response.text}"
            ) from exc
        except httpx.RequestError as exc:
            raise LLMProviderError(f"Ollama transport error: {exc}") from exc

        data = response.json()
        message = data.get("message", {})
        tool_calls = _parse_tool_calls(message.get("tool_calls"))

        return LLMResponse(
            model=data.get("model", provider_model),
            content=message.get("content"),
            tool_calls=tool_calls,
            finish_reason="tool_calls" if tool_calls else ("stop" if data.get("done") else None),
            usage=TokenUsage(
                prompt_tokens=data.get("prompt_eval_count", 0),
                completion_tokens=data.get("eval_count", 0),
            ),
        )
