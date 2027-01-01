"""Luồng upload CV: chống trùng theo SHA-256, lưu R2, ghi DB, tuỳ chọn parse ngay."""

import hashlib
import logging
from uuid import UUID

from app.infrastructure import storage
from app.repositories import cv_repository
from app.services.ingestion import ingest_cv_by_id

logger = logging.getLogger(__name__)


def _run_auto_parse(cv_id: UUID, current_status: str) -> str:
    if current_status == "parsed":
        return current_status
    try:
        result = ingest_cv_by_id(cv_id)
        return result["parse_status"]
    except Exception as exc:
        logger.error("auto_parse failed for cv_id=%s error=%s", cv_id, type(exc).__name__)
        return "failed"


def _to_result(row: dict, duplicate: bool, auto_parse: bool) -> dict:
    parse_status = row["parse_status"]
    if auto_parse and parse_status != "parsed":
        parse_status = _run_auto_parse(row["id"], parse_status)
    return {
        "duplicate": duplicate,
        "cv_id": row["id"],
        "sha256_hash": row["sha256_hash"],
        "r2_object_key": row["r2_object_key"],
        "parse_status": parse_status,
        "created_at": row["created_at"],
    }


def store_cv(content: bytes, auto_parse: bool) -> dict:
    """content đã được kiểm tra là PDF hợp lệ. duplicate=False nghĩa là vừa tạo mới."""
    sha256_hash = hashlib.sha256(content).hexdigest()

    existing = cv_repository.find_by_hash(sha256_hash)
    if existing:
        return _to_result(existing, True, auto_parse)

    r2_key = f"cvs/{sha256_hash}.pdf"
    storage.put_pdf(r2_key, content)
    row, created = cv_repository.insert_pending(sha256_hash, r2_key)
    return _to_result(row, not created, auto_parse)
