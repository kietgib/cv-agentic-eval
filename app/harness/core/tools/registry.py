import asyncio
from typing import Any

from pydantic import ValidationError

from app.harness.core.tools.base import BaseTool
from app.harness.core.tools.exceptions import (
    ToolAlreadyRegisteredError,
    ToolNotFoundError,
)
from app.harness.core.tools.schemas import ToolResult


class ToolRegistry:
    """Registry that manages tools, allowlists, schema validation, and safe execution."""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        if tool.name in self._tools:
            raise ToolAlreadyRegisteredError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool:
        if name not in self._tools:
            raise ToolNotFoundError(f"Tool not found: {name}")
        return self._tools[name]

    def get_allowed_tools(self, allowed_tools: list[str]) -> list[BaseTool]:
        allowed_set = set(allowed_tools)
        return [tool for name, tool in self._tools.items() if name in allowed_set]

    def get_tool_schemas(self, allowed_tools: list[str]) -> list[dict[str, Any]]:
        return [tool.get_schema() for tool in self.get_allowed_tools(allowed_tools)]

    async def execute(
        self,
        name: str,
        arguments: dict[str, Any],
        allowed_tools: list[str],
        tool_call_id: str = "",
        timeout_seconds: float = 30.0,
    ) -> ToolResult:
        if name not in allowed_tools:
            return ToolResult(
                tool_call_id=tool_call_id,
                tool_name=name,
                success=False,
                error=f"Tool '{name}' is not in the allowed_tools allowlist.",
            )

        tool = self._tools.get(name)
        if tool is None:
            return ToolResult(
                tool_call_id=tool_call_id,
                tool_name=name,
                success=False,
                error=f"Tool '{name}' is not registered.",
            )

        try:
            validated_args = tool.args_schema.model_validate(arguments)
        except ValidationError as exc:
            return ToolResult(
                tool_call_id=tool_call_id,
                tool_name=name,
                success=False,
                error=f"Invalid arguments for tool '{name}': {exc}",
            )

        try:
            output = await asyncio.wait_for(
                tool.execute(validated_args),
                timeout=timeout_seconds,
            )
            return ToolResult(
                tool_call_id=tool_call_id,
                tool_name=name,
                success=True,
                output=output,
            )
        except TimeoutError:
            return ToolResult(
                tool_call_id=tool_call_id,
                tool_name=name,
                success=False,
                error=f"Tool '{name}' timed out after {timeout_seconds}s.",
            )
        except Exception as exc:
            return ToolResult(
                tool_call_id=tool_call_id,
                tool_name=name,
                success=False,
                error=f"Tool '{name}' execution failed: {exc}",
            )
