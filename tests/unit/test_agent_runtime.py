import json

import pytest
from fastapi.testclient import TestClient

from app.harness.core.runtime.agent import AgentRuntime
from app.harness.core.runtime.config import AgentConfig
from app.harness.core.tools.mock_tools import GetCandidateProfileTool
from app.harness.core.tools.registry import ToolRegistry
from app.infrastructure.llm.gateway import LLMGateway
from app.infrastructure.llm.providers.base import LLMProvider
from app.infrastructure.llm.registry import ModelConfig, ModelRegistry
from app.infrastructure.llm.schemas import LLMRequest, LLMResponse, ToolCall
from app.main import app


class MockSequenceProvider(LLMProvider):
    """Mock provider returning a scripted sequence of LLMResponse objects."""

    def __init__(self, responses: list[LLMResponse]) -> None:
        self._responses = list(responses)
        self.requests: list[LLMRequest] = []

    async def generate(self, request: LLMRequest, provider_model: str) -> LLMResponse:
        self.requests.append(request)
        if not self._responses:
            return LLMResponse(model=provider_model, content="Fallback answer")
        return self._responses.pop(0)


def _build_runtime(responses: list[LLMResponse]) -> tuple[AgentRuntime, MockSequenceProvider]:
    model_registry = ModelRegistry()
    model_registry.register(
        ModelConfig(
            name="hr-local",
            provider="mock",
            provider_model="mock-model",
        )
    )
    provider = MockSequenceProvider(responses)
    gateway = LLMGateway(registry=model_registry, providers={"mock": provider})

    tool_registry = ToolRegistry()
    tool_registry.register(GetCandidateProfileTool())

    return AgentRuntime(gateway=gateway, tool_registry=tool_registry), provider


@pytest.mark.asyncio
async def test_agent_runtime_direct_answer_without_tools() -> None:
    runtime, _ = _build_runtime(
        [LLMResponse(model="mock-model", content="Direct answer without tools.")]
    )
    config = AgentConfig(name="demo", model="hr-local", allowed_tools=["get_candidate_profile"])

    result = await runtime.run(task="Say hello", config=config)

    assert result.status == "completed"
    assert result.output == "Direct answer without tools."
    assert result.iterations == 0
    assert result.tool_calls == []


@pytest.mark.asyncio
async def test_agent_runtime_executes_tool_and_returns_final_answer() -> None:
    runtime, provider = _build_runtime(
        [
            LLMResponse(
                model="mock-model",
                content="",
                tool_calls=[
                    ToolCall(
                        id="call_c001",
                        name="get_candidate_profile",
                        arguments={"candidate_id": "C001"},
                    )
                ],
            ),
            LLMResponse(
                model="mock-model",
                content="Candidate C001 is Nguyen Van A (Backend Python Engineer, 4 years).",
            ),
        ]
    )
    config = AgentConfig(name="demo", model="hr-local", allowed_tools=["get_candidate_profile"])

    result = await runtime.run(task="Summarize C001", config=config)

    assert result.status == "completed"
    assert result.iterations == 1
    assert len(result.tool_calls) == 1
    assert result.tool_calls[0]["success"] is True
    assert "Nguyen Van A" in (result.output or "")

    # Verify tool result message was appended with matching tool_call_id
    second_call_messages = provider.requests[1].messages
    tool_messages = [m for m in second_call_messages if m.role == "tool"]
    assert len(tool_messages) == 1
    assert tool_messages[0].tool_call_id == "call_c001"
    tool_payload = json.loads(tool_messages[0].content)
    assert tool_payload["output"]["candidate_id"] == "C001"


@pytest.mark.asyncio
async def test_agent_runtime_blocks_disallowed_tool_and_recovers() -> None:
    runtime, _ = _build_runtime(
        [
            LLMResponse(
                model="mock-model",
                tool_calls=[
                    ToolCall(
                        id="call_bad",
                        name="get_candidate_profile",
                        arguments={"candidate_id": "C001"},
                    )
                ],
            ),
            LLMResponse(
                model="mock-model",
                content="I cannot access candidate profiles without permission.",
            ),
        ]
    )
    config = AgentConfig(name="demo", model="hr-local", allowed_tools=[])

    result = await runtime.run(task="Get C001", config=config)

    assert result.status == "completed"
    assert len(result.tool_calls) == 1
    assert result.tool_calls[0]["success"] is False
    assert "allowlist" in (result.tool_calls[0]["error"] or "")


@pytest.mark.asyncio
async def test_agent_runtime_stops_at_max_iterations() -> None:
    infinite_tool_response = LLMResponse(
        model="mock-model",
        tool_calls=[
            ToolCall(
                id="call_loop",
                name="get_candidate_profile",
                arguments={"candidate_id": "C001"},
            )
        ],
    )
    runtime, _ = _build_runtime([infinite_tool_response, infinite_tool_response])
    config = AgentConfig(
        name="demo",
        model="hr-local",
        max_iterations=2,
        allowed_tools=["get_candidate_profile"],
    )

    result = await runtime.run(task="Loop forever", config=config)

    assert result.status == "max_iterations"
    assert result.iterations == 2
    assert len(result.tool_calls) == 2


def test_agents_run_endpoint() -> None:
    with TestClient(app) as client:
        # Override app.state.agent_runtime with scripted mock runtime
        mock_runtime, _ = _build_runtime(
            [
                LLMResponse(
                    model="mock-model",
                    tool_calls=[
                        ToolCall(
                            id="call_api",
                            name="get_candidate_profile",
                            arguments={"candidate_id": "C001"},
                        )
                    ],
                ),
                LLMResponse(
                    model="mock-model",
                    content="C001 has 4 years experience in Python and FastAPI.",
                ),
            ]
        )
        app.state.agent_runtime = mock_runtime

        response = client.post(
            "/api/v1/agents/run",
            json={"agent_name": "demo-agent", "task": "Summarize candidate C001"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["iterations"] == 1
    assert len(data["tool_calls"]) == 1
    assert "C001" in data["output"]
