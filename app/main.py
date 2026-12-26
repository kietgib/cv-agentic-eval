from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.infrastructure.llm.container import create_llm_gateway


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown lifecycle."""
    setup_logging(debug=settings.debug)
    async with httpx.AsyncClient() as http_client:
        app.state.http_client = http_client
        app.state.llm_gateway = create_llm_gateway(http_client)
        yield


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
)

app.include_router(api_router)
