"""Endpoint đánh giá hiệu quả hệ thống CV, LLM và Agent."""

from fastapi import APIRouter, Depends

from app.api.dependencies import require_hr_user
from app.api.rate_limit import limit_user
from app.schemas.screening import FeedbackRequest
from app.services.evaluation import get_evaluation_summary, rescreen_with_hr_feedback
from app.services.self_checks import run_self_checks

router = APIRouter(prefix="/eval", dependencies=[Depends(require_hr_user)])


@router.get("/summary")
def evaluation_summary() -> dict:
    return get_evaluation_summary()


@router.post("/self-check")
def evaluation_self_check() -> dict:
    return run_self_checks()


@router.post("/rescreen-with-feedback", dependencies=[Depends(limit_user("rescreen", 30, 600))])
def evaluation_rescreen(request: FeedbackRequest) -> dict:
    return rescreen_with_hr_feedback(
        jd_id=request.jd_id,
        cv_id=request.cv_id,
        verdict=request.verdict,
        note=request.note,
    )
