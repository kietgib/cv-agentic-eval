from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.harness.core.runtime.agent import AgentRuntime
from app.harness.core.tools.mock_tools import (
    CompareCandidatesTool,
    GetCandidateProfileTool,
    GetJobDescriptionTool,
    SearchCandidatesTool,
)
from app.harness.core.tools.registry import ToolRegistry
from app.infrastructure.llm.container import create_llm_gateway


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown lifecycle."""
    setup_logging(debug=settings.debug)
    async with httpx.AsyncClient() as http_client:
        llm_gateway = create_llm_gateway(http_client)
        tool_registry = ToolRegistry()
        tool_registry.register(GetCandidateProfileTool())
        tool_registry.register(SearchCandidatesTool())
        tool_registry.register(GetJobDescriptionTool())
        tool_registry.register(CompareCandidatesTool())

        app.state.http_client = http_client
        app.state.llm_gateway = llm_gateway
        app.state.tool_registry = tool_registry
        app.state.agent_runtime = AgentRuntime(
            gateway=llm_gateway,
            tool_registry=tool_registry,
        )
        yield


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
)

app.include_router(api_router)
