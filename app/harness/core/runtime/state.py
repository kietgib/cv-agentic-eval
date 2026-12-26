from typing import Any

from pydantic import BaseModel, Field

from app.harness.core.tools.schemas import ToolResult
from app.infrastructure.llm.schemas import LLMMessage


class AgentState(BaseModel):
    """Mutable state tracked across iterations of a single agent run."""

    run_id: str
    task: str
    messages: list[LLMMessage] = Field(default_factory=list)
    iteration: int = 0
    status: str = "running"
    tool_results: list[ToolResult] = Field(default_factory=list)
    tool_call_trace: list[dict[str, Any]] = Field(default_factory=list)
    final_output: str | None = None
    error: str | None = None


class AgentResult(BaseModel):
    """Final result returned by AgentRuntime.run()."""

    run_id: str
    status: str
    output: str | None = None
    iterations: int
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    error: str | None = None
