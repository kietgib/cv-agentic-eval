class ToolError(Exception):
    """Base exception for tool registry and execution errors."""


class ToolAlreadyRegisteredError(ToolError, ValueError):
    """Raised when registering a tool with a duplicate name."""


class ToolNotFoundError(ToolError, ValueError):
    """Raised when looking up an unregistered tool."""
