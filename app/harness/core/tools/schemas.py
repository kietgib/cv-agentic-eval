from typing import Any

from pydantic import BaseModel


class ToolResult(BaseModel):
    """Structured result returned by ToolRegistry execution."""

    tool_call_id: str = ""
    tool_name: str
    success: bool
    output: Any = None
    error: str | None = None
