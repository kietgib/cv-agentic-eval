from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.core.config import settings


class HealthResponse(BaseModel):
    """Health check response matching contracts/openapi.yaml."""

    status: str
    version: str
    git_sha: str
    db_connected: bool


app = FastAPI(
    title="HireGuard AI - Agent Harness",
    version=settings.APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    """Return service health metadata and database connectivity status."""
    return HealthResponse(
        status="ok",
        version=settings.APP_VERSION,
        git_sha=settings.GIT_SHA,
        db_connected=False,
    )
