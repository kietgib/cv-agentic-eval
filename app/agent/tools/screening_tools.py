"""Công cụ chấm điểm, xem bảng xếp hạng, chi tiết tiêu chí và so sánh ứng viên."""

from typing import Annotated
from uuid import UUID

from pydantic import Field

from app.core.errors import NotFoundError
from app.repositories import cv_repository, jd_repository, score_repository
from app.schemas.screening import ScreenRequest


def screen_candidates(
    jd_id: str,
    cv_ids: Annotated[list[UUID] | None, Field(max_length=5, description="Bỏ trống: chấm các CV mới nhất")] = None,
    limit: Annotated[int, Field(ge=1, le=5)] = 5,
) -> dict:
    """Chấm điểm ứng viên theo rubric của JD (tốn chi phí LLM nếu chưa có cache). Tối đa 5 CV mỗi lần."""
    import app.agent.tools as tools_pkg

    outcome = tools_pkg.screen(ScreenRequest(jd_id=jd_id, cv_ids=cv_ids, limit=limit))
    results = [
        {
            "cv_id": r["cv_id"],
            "total_score": r["total_score"],
            "band": r["band"],
            "hard_filter_passed": r["hard_filter_passed"],
            "criteria": {c["criterion_id"]: c["raw_score"] for c in r["criterion_scores"]},
            "gaps": [gap[:160] for gap in r["gaps"][:4]],
        }
        for r in outcome["results"]
    ]
    return {"results": results, "errors": outcome["errors"]}


def get_ranking(jd_id: str, limit: Annotated[int, Field(ge=1, le=20)] = 10) -> list[dict]:
    """Xem bảng xếp hạng đã chấm của một JD (không tốn chi phí LLM)."""
    found = jd_repository.get(jd_id)
    if not found:
        raise NotFoundError("Không tìm thấy JD")
    drop = ("prompt_version", "model_id")
    return [{k: v for k, v in row.items() if k not in drop} for row in score_repository.ranking(found[0], limit)]


def get_score_detail(jd_id: str, cv_id: UUID) -> dict:
    """Xem chi tiết điểm từng tiêu chí, bằng chứng trích dẫn và điểm thiếu sót của một CV với JD."""
    found = jd_repository.get(jd_id)
    if not found:
        raise NotFoundError("Không tìm thấy JD")
    score = score_repository.find_latest(found[0], cv_id)
    if not score:
        raise NotFoundError("CV này chưa được chấm cho JD đã chọn")
    return {
        "jd_id": jd_id,
        "cv_id": str(cv_id),
        "total_score": score["total_score"],
        "band": score["band"],
        "hard_filter_passed": score["hard_filter_passed"],
        "criterion_scores": score["criterion_scores_json"],
        "gaps": score["gaps_json"],
        "scored_at": score["created_at"],
    }


def compare_candidates(
    jd_id: str,
    cv_ids: Annotated[list[UUID], Field(min_length=2, max_length=5, description="Danh sách 2 đến 5 cv_id cần so sánh")],
) -> dict:
    """So sánh trực tiếp 2 đến 5 ứng viên theo hồ sơ ẩn danh và điểm chấm của một JD."""
    found = jd_repository.get(jd_id)
    if not found:
        raise NotFoundError("Không tìm thấy JD")
    jd_uuid, jd = found

    comparisons: list[dict] = []
    missing_cv_ids: list[str] = []
    for cid in cv_ids:
        profile = cv_repository.get_profile(cid)
        if not profile or profile["parse_status"] != "parsed":
            missing_cv_ids.append(str(cid))
            continue
        score = score_repository.find_latest(jd_uuid, cid)
        entry = {
            "cv_id": str(cid),
            "years_experience": profile["years_experience"],
            "location": profile["location"],
            "skills": profile["skills"],
            "scored": score is not None,
        }
        if score:
            entry.update(
                {
                    "total_score": score["total_score"],
                    "band": score["band"],
                    "hard_filter_passed": score["hard_filter_passed"],
                    "criteria": {
                        c["criterion_id"]: c["raw_score"] for c in (score["criterion_scores_json"] or [])
                    },
                    "gaps": [g[:140] for g in (score["gaps_json"] or [])[:3]],
                }
            )
        comparisons.append(entry)

    comparisons.sort(key=lambda item: item.get("total_score", -1), reverse=True)
    return {
        "jd_id": jd.jd_id,
        "jd_title": jd.title,
        "min_years_exp": jd.min_years_exp,
        "must_have_skills": jd.must_have_skills,
        "comparisons": comparisons,
        "missing_cv_ids": missing_cv_ids,
    }
