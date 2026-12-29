"""Endpoint CV: chỉ nhận request, gọi service, map lỗi sang HTTP."""

from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)

from app.api.dependencies import require_hr_user
from app.repositories import cv_repository
from app.schemas.cv import CVUploadResponse, HardFilterRequest
from app.services.download import get_download_link
from app.services.ingestion import ingest_cv_by_id
from app.services.search import filter_candidates_hard
from app.services.upload import store_cv

router = APIRouter()

MAX_PDF_BYTES = 10 * 1024 * 1024  # 10 MB


@router.post("/cvs/upload", response_model=CVUploadResponse)
def upload_cv(
    response: Response,
    file: UploadFile = File(...),
    auto_parse: bool = Query(default=False),
    _user: dict = Depends(require_hr_user),
) -> CVUploadResponse:
    content = file.file.read(MAX_PDF_BYTES + 1)
    if len(content) > MAX_PDF_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File vượt quá giới hạn 10 MB",
        )
    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Chỉ chấp nhận file PDF hợp lệ",
        )

    result = store_cv(content, auto_parse)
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


@router.post("/cvs/{cv_id}/parse")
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
