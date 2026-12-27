from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.core.config import settings
from app.harness.core.runtime.agent import AgentRuntime
from app.harness.core.runtime.config import AgentConfig
from app.harness.core.runtime.state import AgentResult

router = APIRouter(prefix="/agents", tags=["Agents"])


class AgentRunRequest(BaseModel):
    """Request payload for running an agent task."""

    agent_name: str = Field(default="demo-agent", min_length=1)
    task: str = Field(..., min_length=1)


@router.post("/run", response_model=AgentResult)
async def run_agent(payload: AgentRunRequest, request: Request) -> AgentResult:
    """Execute an agent task synchronously and return the final AgentResult."""
    runtime: AgentRuntime = request.app.state.agent_runtime
    config = AgentConfig(
        name=payload.agent_name,
        model=settings.default_model,
        system_prompt=(
            "You are an HR assistant. Use only allowed tools when needed and "
            "answer concisely based on verified tool results."
        ),
        max_iterations=5,
        allowed_tools=[
            "get_candidate_profile",
            "search_candidates",
            "get_job_description",
            "compare_candidates",
        ],
    )
    return await runtime.run(task=payload.task, config=config)
