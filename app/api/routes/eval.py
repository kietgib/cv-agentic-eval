"""Endpoint đánh giá hiệu quả hệ thống CV, LLM và Agent."""

from fastapi import APIRouter, Depends

from app.api.dependencies import require_hr_user
from app.services.evaluation import get_evaluation_summary, run_self_checks

router = APIRouter(prefix="/eval", dependencies=[Depends(require_hr_user)])


@router.get("/summary")
def evaluation_summary() -> dict:
    return get_evaluation_summary()


@router.post("/self-check")
def evaluation_self_check() -> dict:
    return run_self_checks()
