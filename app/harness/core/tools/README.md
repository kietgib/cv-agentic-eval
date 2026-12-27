# Agent Tools (`app/harness/core/tools`)

This package defines the tool abstraction, execution registry, validation layer, and synthetic HR mock tools used by `AgentRuntime`.

---

## Folder Structure

```text
app/harness/core/tools/
├── base.py          # BaseTool abstract class and JSON schema generator
├── schemas.py       # ToolResult output contract
├── exceptions.py    # ToolAlreadyRegisteredError, ToolNotFoundError
├── registry.py      # ToolRegistry (allowlist, Pydantic validation, timeout)
└── mock_tools.py    # Synthetic HR tools for development and testing
```

---

## Core Components

### 1. `BaseTool` (`base.py`)

Every tool must subclass `BaseTool` and define:

- `name: str` - Unique tool identifier exposed to the LLM.
- `description: str` - Clear summary of when and how to use the tool.
- `args_schema: type[BaseModel]` - Pydantic model validating tool input arguments.
- `async def execute(self, arguments: BaseModel) -> Any` - Tool implementation receiving the validated Pydantic model.

Calling `tool.get_schema()` automatically generates an OpenAI/Ollama-compatible function tool schema from `args_schema`.

### 2. `ToolRegistry` (`registry.py`)

`ToolRegistry` is the single controlled entry point for tool execution:

- **Allowlist enforcement:** Tools not listed in `AgentConfig.allowed_tools` are rejected before execution.
- **Argument validation:** Incoming `dict` arguments are validated against `tool.args_schema` via Pydantic.
- **Timeout & error isolation:** Each execution runs under `asyncio.wait_for(..., timeout=timeout_seconds)`. Exceptions and timeouts are caught and returned as structured `ToolResult(success=False, error=...)` objects rather than crashing the agent loop.

---

## Available Mock Tools (`mock_tools.py`)

All current tools operate on synthetic in-memory data (`SYNTHETIC_CANDIDATES`, `SYNTHETIC_JDS`) and are registered during FastAPI startup in `app/main.py`:

| Tool Name | Input Schema | Purpose |
| --- | --- | --- |
| `get_candidate_profile` | `candidate_id: str` | Fetch a synthetic candidate profile (`C001`-`C004`). |
| `search_candidates` | `skill`, `min_years`, `location` (optional) | Filter synthetic candidates by skill, minimum experience, and location. |
| `get_job_description` | `jd_id: str` | Fetch a synthetic job description (`JD001`, `JD002`). |
| `compare_candidates` | `candidate_ids: list[str]`, `jd_id` (optional) | Compare 2 to 5 candidates side by side against optional JD requirements. |

---

## Adding a New Tool

1. Define a Pydantic `BaseModel` for input arguments and subclass `BaseTool`:
   ```python
   from pydantic import BaseModel, Field
   from app.harness.core.tools.base import BaseTool

   class MyToolArgs(BaseModel):
       query: str = Field(..., min_length=1)

   class MyTool(BaseTool):
       name = "my_tool"
       description = "Describe what this tool does."
       args_schema = MyToolArgs

       async def execute(self, arguments: MyToolArgs) -> dict:
           return {"query": arguments.query}
   ```
2. Register the instance in `app/main.py` inside `lifespan`:
   ```python
   tool_registry.register(MyTool())
   ```
3. Explicitly grant access in `AgentConfig.allowed_tools` (for example in `app/api/v1/agents.py`).
4. Add unit tests in `tests/unit/test_tool_registry.py` covering valid execution and invalid arguments.

---

## Safety Rules

- Never place real candidate CVs or personally identifiable information (PII) in `mock_tools.py`.
- Never bypass `ToolRegistry.execute()` or `allowed_tools` checks when invoking tools from `AgentRuntime`.
- Tools must not make final hiring or rejection decisions; they only retrieve and structure evidence for human review.
