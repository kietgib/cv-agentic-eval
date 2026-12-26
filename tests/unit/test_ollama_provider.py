import json

import httpx
import pytest
import respx

from app.infrastructure.llm.exceptions import LLMProviderError, LLMTimeoutError
from app.infrastructure.llm.providers.ollama import OllamaProvider
from app.infrastructure.llm.schemas import LLMMessage, LLMRequest


@pytest.mark.asyncio
@respx.mock
async def test_ollama_provider_parses_text_response_and_zero_temp() -> None:
    route = respx.post("http://localhost:11434/api/chat").mock(
        return_value=httpx.Response(
            200,
            json={
                "model": "llama3.2",
                "message": {"role": "assistant", "content": "Hello HR"},
                "done": True,
                "prompt_eval_count": 12,
                "eval_count": 5,
            },
        )
    )

    async with httpx.AsyncClient() as client:
        provider = OllamaProvider(client=client, base_url="http://localhost:11434")
        response = await provider.generate(
            LLMRequest(
                model="hr-local",
                messages=[LLMMessage(role="user", content="Hi")],
                temperature=0.0,
                max_tokens=256,
                timeout=10.0,
            ),
            provider_model="llama3.2",
        )

    assert route.called
    sent_payload = json.loads(route.calls.last.request.content)
    assert sent_payload["options"]["temperature"] == 0.0
    assert sent_payload["options"]["num_predict"] == 256
    assert response.content == "Hello HR"
    assert response.finish_reason == "stop"
    assert response.usage.total_tokens == 17


@pytest.mark.asyncio
@respx.mock
async def test_ollama_provider_parses_tool_calls() -> None:
    respx.post("http://localhost:11434/api/chat").mock(
        return_value=httpx.Response(
            200,
            json={
                "model": "llama3.2",
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "get_candidate_profile",
                                "arguments": {"candidate_id": "C001"},
                            }
                        }
                    ],
                },
                "done": True,
            },
        )
    )

    async with httpx.AsyncClient() as client:
        provider = OllamaProvider(client=client, base_url="http://localhost:11434")
        response = await provider.generate(
            LLMRequest(
                model="hr-local",
                messages=[LLMMessage(role="user", content="Get C001")],
            ),
            provider_model="llama3.2",
        )

    assert response.finish_reason == "tool_calls"
    assert len(response.tool_calls) == 1
    assert response.tool_calls[0].id == "call_0"
    assert response.tool_calls[0].name == "get_candidate_profile"
    assert response.tool_calls[0].arguments == {"candidate_id": "C001"}


@pytest.mark.asyncio
@respx.mock
async def test_ollama_provider_timeout_raises_llm_timeout_error() -> None:
    respx.post("http://localhost:11434/api/chat").mock(
        side_effect=httpx.ReadTimeout("Timed out")
    )

    async with httpx.AsyncClient() as client:
        provider = OllamaProvider(client=client, base_url="http://localhost:11434")
        with pytest.raises(LLMTimeoutError):
            await provider.generate(
                LLMRequest(
                    model="hr-local",
                    messages=[LLMMessage(role="user", content="Hi")],
                    timeout=0.1,
                ),
                provider_model="llama3.2",
            )


@pytest.mark.asyncio
@respx.mock
async def test_ollama_provider_http_error_raises_llm_provider_error() -> None:
    respx.post("http://localhost:11434/api/chat").mock(
        return_value=httpx.Response(500, text="Internal Server Error")
    )

    async with httpx.AsyncClient() as client:
        provider = OllamaProvider(client=client, base_url="http://localhost:11434")
        with pytest.raises(LLMProviderError):
            await provider.generate(
                LLMRequest(
                    model="hr-local",
                    messages=[LLMMessage(role="user", content="Hi")],
                ),
                provider_model="llama3.2",
            )
