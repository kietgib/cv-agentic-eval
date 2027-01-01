"""Luồng /screen: lọc cứng -> chấm rubric bằng LLM -> lưu điểm (cache theo prompt + model)."""

import logging
from datetime import datetime, timezone
from uuid import UUID

from app.core.config import settings
from app.core.errors import NotFoundError
from app.processing.hard_filter import evaluate_hard_filter
from app.processing.prompts import SCORING_PROMPT_VERSION
from app.processing.scorer import band_for, score_cv
from app.repositories import cv_repository, jd_repository, score_repository
from app.schemas.screening import ScreenRequest
from contracts.schemas import JobDescription, ScoringResult

logger = logging.getLogger(__name__)


def _cached_result(jd: JobDescription, cv_id: UUID, row: dict) -> ScoringResult:
    return ScoringResult(
        jd_id=jd.jd_id,
        cv_id=str(cv_id),
        prompt_version=SCORING_PROMPT_VERSION,
        model_id=settings.llm_model,
        hard_filter_passed=row["hard_filter_passed"],
        criterion_scores=row["criterion_scores_json"],
        gaps=row["gaps_json"],
        total_score=float(row["total_score"]),
        band=row["band"],
        scored_at=row["created_at"],
    )


def score_one(jd: JobDescription, cv: dict, hr_note: str | None = None) -> ScoringResult:
    """Lọc cứng rồi chấm rubric cho một CV đã parse (không lưu)."""
    skills = cv["skills"] or (cv["parsed_json"] or {}).get("skills", [])
    reasons = evaluate_hard_filter(jd, float(cv["years_experience"]), cv["location"], skills)
    if reasons:
        scores, gaps, total = [], reasons, 0.0
    else:
        scores, gaps, total = score_cv(jd, cv["masked_text"], hr_note=hr_note)
    return ScoringResult(
        jd_id=jd.jd_id,
        cv_id=str(cv["id"]),
        prompt_version=SCORING_PROMPT_VERSION,
        model_id=settings.llm_model,
        hard_filter_passed=not reasons,
        criterion_scores=scores,
        gaps=gaps,
        total_score=total,
        band=band_for(total),
        scored_at=datetime.now(timezone.utc),
    )


def screen(request: ScreenRequest) -> dict:
    found = jd_repository.get(request.jd_id)
    if not found:
        raise NotFoundError("Không tìm thấy JD")
    jd_uuid, jd = found

    rows = cv_repository.get_for_screening(request.cv_ids, request.limit)
    results: list[dict] = []
    errors = [
        {"cv_id": str(missing), "error": "Không tìm thấy CV"}
        for missing in set(request.cv_ids or []) - {row["id"] for row in rows}
    ]

    for cv in rows:
        cv_id = cv["id"]
        if cv["parse_status"] != "parsed":
            errors.append({"cv_id": str(cv_id), "error": f"CV chưa sẵn sàng: {cv['parse_status']}"})
            continue
        cached = None
        if not request.force:
            cached = score_repository.find(jd_uuid, cv_id, SCORING_PROMPT_VERSION, settings.llm_model)
        try:
            result = _cached_result(jd, cv_id, cached) if cached else score_one(jd, cv)
        except RuntimeError as exc:
            logger.error("scoring failed cv_id=%s", cv_id, exc_info=exc)
            errors.append({"cv_id": str(cv_id), "error": "Chấm điểm thất bại, vui lòng thử lại"})
            continue
        if not cached:
            score_repository.save(jd_uuid, result)
        results.append({**result.model_dump(mode="json"), "cached": bool(cached)})

    results.sort(key=lambda item: item["total_score"], reverse=True)
    return {"jd_id": jd.jd_id, "results": results, "errors": errors}
