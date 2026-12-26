from pydantic import BaseModel, Field


class AgentConfig(BaseModel):
    """Configuration for an AgentRuntime execution."""

    name: str
    model: str
    system_prompt: str | None = None
    max_iterations: int = Field(default=5, ge=1, le=30)
    allowed_tools: list[str] = Field(default_factory=list)
    timeout_seconds: float = Field(default=120.0, gt=0)
    tool_timeout_seconds: float = Field(default=30.0, gt=0)
