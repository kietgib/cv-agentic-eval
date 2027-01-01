"""Endpoint CV: chỉ nhận request, gọi service, map lỗi sang HTTP."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status

from app.api.dependencies import require_hr_user
from app.api.rate_limit import limit_user
from app.api.uploads import read_pdf
from app.repositories import cv_repository
from app.schemas.cv import CVUploadResponse, HardFilterRequest
from app.services.download import get_download_link
from app.services.ingestion import ingest_cv_by_id
from app.services.search import filter_candidates_hard
from app.services.upload import store_cv

router = APIRouter()
# Upload và parse dùng chung một hạn mức vì đều có thể gọi LLM
parse_limit = Depends(limit_user("parse", 200, 600))


@router.post("/cvs/upload", response_model=CVUploadResponse, dependencies=[parse_limit])
def upload_cv(
    response: Response,
    file: UploadFile = File(...),
    auto_parse: bool = Query(default=False),
    _user: dict = Depends(require_hr_user),
) -> CVUploadResponse:
    result = store_cv(read_pdf(file), auto_parse)
    response.status_code = status.HTTP_200_OK if result["duplicate"] else status.HTTP_201_CREATED
    return CVUploadResponse(**result)


@router.post("/cvs/filter")
def filter_cvs(
    criteria: HardFilterRequest,
    _user: dict = Depends(require_hr_user),
) -> list[dict]:
    return filter_candidates_hard(criteria)


@router.get("/cvs")
def list_cvs(
    limit: int = Query(default=100, ge=1, le=500),
    _user: dict = Depends(require_hr_user),
) -> list[dict]:
    return cv_repository.list_recent(limit)


@router.post("/cvs/{cv_id}/parse", dependencies=[parse_limit])
def parse_cv(
    cv_id: UUID,
    force: bool = Query(default=False),
    _user: dict = Depends(require_hr_user),
) -> dict:
    return ingest_cv_by_id(cv_id, force=force)


@router.get("/cvs/{cv_id}/url")
def get_cv_download_url(
    cv_id: UUID,
    _user: dict = Depends(require_hr_user),
) -> dict:
    return get_download_link(cv_id)
