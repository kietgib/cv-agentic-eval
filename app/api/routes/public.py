"""Cổng công khai cho ứng viên: xem vị trí đang mở và nộp CV. Không trả điểm, rubric hay kết quả phân tích."""

import logging
from typing import Annotated
from uuid import UUID

from botocore.exceptions import ClientError
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import StringConstraints

from app.api.rate_limit import limit
from app.api.routes.cvs import MAX_PDF_BYTES
from app.infrastructure import storage
from app.repositories import application_repository, jd_repository
from app.services.ingestion import ingest_cv_by_id
from app.services.upload import store_cv

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/public")


def _public(job: dict) -> dict:
    return {key: value for key, value in job.items() if key != "uuid"}


def _open_job(jd_id: str) -> dict:
    job = jd_repository.get_open(jd_id)
    if not job:
        raise HTTPException(status_code=404, detail="Vị trí không tồn tại hoặc đã đóng")
    return job


def _parse_in_background(cv_id: UUID) -> None:
    try:
        ingest_cv_by_id(cv_id)
    except Exception as exc:  # HR thấy trạng thái 'failed' và bấm phân tích lại
        logger.error("background parse failed cv_id=%s error=%s", cv_id, type(exc).__name__)


@router.get("/jobs")
def list_jobs() -> list[dict]:
    return jd_repository.list_open()


@router.get("/jobs/{jd_id}")
def get_job(jd_id: str) -> dict:
    return _public(_open_job(jd_id))


@router.get("/jobs/{jd_id}/pdf")
def get_job_pdf(jd_id: str) -> Response:
    _open_job(jd_id)
    try:
        pdf_bytes = storage.get_object_bytes(f"jds/{jd_id}.pdf")
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code in ("NoSuchKey", "404", "NotFound"):
            raise HTTPException(status_code=404, detail="Vị trí này chưa có file JD PDF") from exc
        raise
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{jd_id}.pdf"'},
    )


@router.post(
    "/jobs/{jd_id}/apply",
    status_code=201,
    dependencies=[
        Depends(limit("apply", 50, 600)),
        Depends(limit("apply-all", 300, 3600, per_client=False)),
    ],
)
def apply(
    jd_id: str,
    background: BackgroundTasks,
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100), Form()],
    email: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, to_lower=True, max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
        ),
        Form(),
    ],
    consent: Annotated[bool, Form()],
    file: Annotated[UploadFile, File()],
    phone: Annotated[
        str, StringConstraints(strip_whitespace=True, max_length=20, pattern=r"^[0-9+ .()-]*$"), Form()
    ] = "",
) -> dict:
    if not consent:
        raise HTTPException(status_code=422, detail="Bạn cần đồng ý cho công ty xử lý dữ liệu cá nhân")
    job = _open_job(jd_id)
    content = file.file.read(MAX_PDF_BYTES + 1)
    if len(content) > MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="File vượt quá giới hạn 10 MB")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Chỉ chấp nhận file PDF")

    stored = store_cv(content, auto_parse=False)
    application_repository.add(job["uuid"], stored["cv_id"], full_name, email, phone)
    if stored["parse_status"] != "parsed":
        background.add_task(_parse_in_background, stored["cv_id"])
    return {"status": "received"}
