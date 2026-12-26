import asyncio
import json
import uuid

from app.harness.core.runtime.config import AgentConfig
from app.harness.core.runtime.state import AgentResult, AgentState
from app.harness.core.tools.registry import ToolRegistry
from app.infrastructure.llm.gateway import LLMGateway
from app.infrastructure.llm.schemas import LLMMessage, LLMRequest


class AgentRuntime:
    """General-purpose agent execution loop backed by LLMGateway and ToolRegistry."""

    def __init__(self, gateway: LLMGateway, tool_registry: ToolRegistry) -> None:
        self.gateway = gateway
        self.tool_registry = tool_registry

    async def run(self, task: str, config: AgentConfig) -> AgentResult:
        """Execute an agent task within configured iteration and timeout limits."""
        state = self._initialize_state(task=task, config=config)
        tool_schemas = self.tool_registry.get_tool_schemas(config.allowed_tools)

        try:
            await asyncio.wait_for(
                self._execute_loop(state=state, config=config, tool_schemas=tool_schemas),
                timeout=config.timeout_seconds,
            )
        except TimeoutError:
            state.status = "timeout"
            state.error = f"Agent run timed out after {config.timeout_seconds}s."
        except Exception as exc:
            state.status = "failed"
            state.error = str(exc)

        return self._build_result(state)

    def _initialize_state(self, task: str, config: AgentConfig) -> AgentState:
        messages: list[LLMMessage] = []
        if config.system_prompt:
            messages.append(LLMMessage(role="system", content=config.system_prompt))
        messages.append(LLMMessage(role="user", content=task))

        return AgentState(
            run_id=str(uuid.uuid4()),
            task=task,
            messages=messages,
        )

    async def _execute_loop(
        self,
        state: AgentState,
        config: AgentConfig,
        tool_schemas: list[dict],
    ) -> None:
        while state.iteration < config.max_iterations:
            request = LLMRequest(
                model=config.model,
                messages=state.messages,
                tools=tool_schemas or None,
            )
            response = await self.gateway.generate(request)

            if response.tool_calls:
                state.messages.append(
                    LLMMessage(
                        role="assistant",
                        content=response.content or "",
                        tool_calls=response.tool_calls,
                    )
                )

                for call in response.tool_calls:
                    result = await self.tool_registry.execute(
                        name=call.name,
                        arguments=call.arguments,
                        allowed_tools=config.allowed_tools,
                        tool_call_id=call.id,
                        timeout_seconds=config.tool_timeout_seconds,
                    )
                    state.tool_results.append(result)
                    state.tool_call_trace.append(
                        {
                            "id": call.id,
                            "name": call.name,
                            "arguments": call.arguments,
                            "success": result.success,
                            "output": result.output,
                            "error": result.error,
                        }
                    )
                    state.messages.append(
                        LLMMessage(
                            role="tool",
                            tool_call_id=call.id,
                            content=json.dumps(result.model_dump(), ensure_ascii=False),
                        )
                    )

                state.iteration += 1
                continue

            if response.content is None or not response.content.strip():
                state.status = "failed"
                state.error = "LLM returned an empty response."
                return

            state.final_output = response.content
            state.status = "completed"
            return

        state.status = "max_iterations"
        state.error = f"Reached max_iterations ({config.max_iterations}) without final answer."

    @staticmethod
    def _build_result(state: AgentState) -> AgentResult:
        return AgentResult(
            run_id=state.run_id,
            status=state.status,
            output=state.final_output,
            iterations=state.iteration,
            tool_calls=state.tool_call_trace,
            error=state.error,
        )
