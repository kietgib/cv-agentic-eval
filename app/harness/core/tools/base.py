from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel


class BaseTool(ABC):
    """Abstract base class for tools callable by the AgentRuntime."""

    name: str
    description: str
    args_schema: type[BaseModel]

    @abstractmethod
    async def execute(self, arguments: BaseModel) -> Any:
        """Execute the tool with validated Pydantic arguments."""
        raise NotImplementedError

    def get_schema(self) -> dict[str, Any]:
        """Return OpenAI/Ollama-compatible function tool schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.args_schema.model_json_schema(),
            },
        }
