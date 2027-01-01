"""/agent: hỏi trợ lý và xem lại vết chạy."""

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import require_hr_user
from app.api.rate_limit import limit_user
from app.repositories import agent_run_repository
from app.schemas.agent import AskRequest
from app.services.agent import ask

router = APIRouter(prefix="/agent")


@router.post("/ask", dependencies=[Depends(limit_user("agent", 120, 600))])
def ask_agent(request: AskRequest, user: dict = Depends(require_hr_user)) -> dict:
    return ask(request, str(user.get("sub", "unknown")))


@router.get("/runs")
def list_runs(limit: int = Query(default=20, ge=1, le=100), _user: dict = Depends(require_hr_user)) -> list[dict]:
    return agent_run_repository.list_recent(limit)
