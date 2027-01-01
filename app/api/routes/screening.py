"""/screen, /search, /feedback."""

from fastapi import APIRouter, Depends

from app.api.dependencies import require_hr_user
from app.api.rate_limit import limit_user
from app.schemas.cv import SearchRequest
from app.schemas.screening import FeedbackRequest, ScreenRequest
from app.services.feedback import record_feedback
from app.services.screening import screen
from app.services.search import search_candidates

router = APIRouter(dependencies=[Depends(require_hr_user)])


@router.post("/screen", dependencies=[Depends(limit_user("screen", 100, 600))])
def screen_cvs(request: ScreenRequest) -> dict:
    return screen(request)


@router.post("/search", dependencies=[Depends(limit_user("search", 120, 600))])
def search_cvs(request: SearchRequest) -> list[dict]:
    return search_candidates(request)


@router.post("/feedback", status_code=201)
def add_feedback(request: FeedbackRequest) -> dict:
    return record_feedback(request)
