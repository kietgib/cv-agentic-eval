"""Cấp link tải CV gốc có thời hạn."""

from uuid import UUID

from app.core.errors import NotFoundError
from app.infrastructure import storage
from app.repositories import cv_repository

PRESIGNED_TTL_SECONDS = 300


def get_download_link(cv_id: UUID) -> dict:
    row = cv_repository.get_object_key(cv_id)
    if not row:
        raise NotFoundError("Không tìm thấy CV")
    return {
        "cv_id": str(row["id"]),
        "expires_in_seconds": PRESIGNED_TTL_SECONDS,
        "url": storage.presigned_get_url(row["r2_object_key"], PRESIGNED_TTL_SECONDS),
    }
