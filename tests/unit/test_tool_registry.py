import asyncio

import pytest
from pydantic import BaseModel

from app.harness.core.tools.base import BaseTool
from app.harness.core.tools.exceptions import (
    ToolAlreadyRegisteredError,
    ToolNotFoundError,
)
from app.harness.core.tools.mock_tools import GetCandidateProfileTool
from app.harness.core.tools.registry import ToolRegistry


class FailingArgs(BaseModel):
    value: int


class FailingTool(BaseTool):
    name = "failing_tool"
    description = "Always raises an error."
    args_schema = FailingArgs

    async def execute(self, arguments: FailingArgs) -> None:
        raise RuntimeError(f"boom: {arguments.value}")


class SlowTool(BaseTool):
    name = "slow_tool"
    description = "Sleeps past timeout."
    args_schema = FailingArgs

    async def execute(self, arguments: FailingArgs) -> str:
        await asyncio.sleep(1.0)
        return "done"


@pytest.mark.asyncio
async def test_tool_registry_executes_allowed_tool() -> None:
    registry = ToolRegistry()
    registry.register(GetCandidateProfileTool())

    result = await registry.execute(
        name="get_candidate_profile",
        arguments={"candidate_id": "C001"},
        allowed_tools=["get_candidate_profile"],
        tool_call_id="call_1",
    )

    assert result.success is True
    assert result.tool_call_id == "call_1"
    assert result.output["found"] is True
    assert result.output["candidate_id"] == "C001"


@pytest.mark.asyncio
async def test_tool_registry_blocks_disallowed_tool() -> None:
    registry = ToolRegistry()
    registry.register(GetCandidateProfileTool())

    result = await registry.execute(
        name="get_candidate_profile",
        arguments={"candidate_id": "C001"},
        allowed_tools=[],
        tool_call_id="call_2",
    )

    assert result.success is False
    assert result.error is not None
    assert "allowlist" in result.error


@pytest.mark.asyncio
async def test_tool_registry_rejects_invalid_arguments() -> None:
    registry = ToolRegistry()
    registry.register(GetCandidateProfileTool())

    result = await registry.execute(
        name="get_candidate_profile",
        arguments={"candidate_id": ""},
        allowed_tools=["get_candidate_profile"],
        tool_call_id="call_3",
    )

    assert result.success is False
    assert result.error is not None
    assert "Invalid arguments" in result.error


@pytest.mark.asyncio
async def test_tool_registry_catches_tool_exception() -> None:
    registry = ToolRegistry()
    registry.register(FailingTool())

    result = await registry.execute(
        name="failing_tool",
        arguments={"value": 42},
        allowed_tools=["failing_tool"],
    )

    assert result.success is False
    assert result.error is not None
    assert "boom: 42" in result.error


@pytest.mark.asyncio
async def test_tool_registry_enforces_timeout() -> None:
    registry = ToolRegistry()
    registry.register(SlowTool())

    result = await registry.execute(
        name="slow_tool",
        arguments={"value": 1},
        allowed_tools=["slow_tool"],
        timeout_seconds=0.05,
    )

    assert result.success is False
    assert result.error is not None
    assert "timed out" in result.error


def test_tool_registry_duplicate_and_missing_errors() -> None:
    registry = ToolRegistry()
    registry.register(GetCandidateProfileTool())

    with pytest.raises(ToolAlreadyRegisteredError):
        registry.register(GetCandidateProfileTool())

    with pytest.raises(ToolNotFoundError):
        registry.get("missing_tool")
