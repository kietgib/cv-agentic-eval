"""/screen, /search, /feedback."""

from fastapi import APIRouter, Depends

from app.api.dependencies import require_hr_user
from app.schemas.cv import SearchRequest
from app.schemas.screening import FeedbackRequest, ScreenRequest
from app.services.feedback import record_feedback
from app.services.screening import screen
from app.services.search import search_candidates

router = APIRouter(dependencies=[Depends(require_hr_user)])


@router.post("/screen")
def screen_cvs(request: ScreenRequest) -> dict:
    return screen(request)


@router.post("/search")
def search_cvs(request: SearchRequest) -> list[dict]:
    return search_candidates(request)


@router.post("/feedback", status_code=201)
def add_feedback(request: FeedbackRequest) -> dict:
    return record_feedback(request)
