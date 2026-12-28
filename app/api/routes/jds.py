"""Endpoint quản lý JD."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dependencies import require_hr_user
from app.repositories import jd_repository, score_repository
from app.schemas.jobs import JobDescriptionRequest, PostingUpdate

router = APIRouter(prefix="/jds", dependencies=[Depends(require_hr_user)])


@router.post("")
def upsert_jd(jd: JobDescriptionRequest) -> dict:
    if abs(sum(c.weight for c in jd.rubric) - 100) > 0.01:
        raise HTTPException(status_code=422, detail="Tổng weight của rubric phải bằng 100")
    jd_repository.upsert(jd)
    return {"jd_id": jd.jd_id}


@router.get("")
def list_jds() -> list[dict]:
    return jd_repository.list_all()


@router.get("/{jd_id}")
def get_jd(jd_id: str) -> dict:
    row = jd_repository.get_posting(jd_id)
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy JD")
    return {**row["rubric_json"], **{key: row[key] for key in ("description", "benefits", "status")}}


@router.put("/{jd_id}/posting")
def update_posting(jd_id: str, posting: PostingUpdate) -> dict:
    if not jd_repository.set_posting(jd_id, posting.description, posting.benefits, posting.status):
        raise HTTPException(status_code=404, detail="Không tìm thấy JD")
    return {"jd_id": jd_id, "status": posting.status}


@router.get("/{jd_id}/ranking")
def get_ranking(jd_id: str, limit: int = Query(default=20, ge=1, le=100)) -> list[dict]:
    found = jd_repository.get(jd_id)
    if not found:
        raise HTTPException(status_code=404, detail="Không tìm thấy JD")
    return score_repository.ranking(found[0], limit)
