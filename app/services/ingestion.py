"""Luồng parse một CV: R2 -> trích PDF -> che PII -> LLM -> NeonDB."""

import logging
from typing import Any
from uuid import UUID

from app.core.errors import InvalidDocumentError, NotFoundError
from app.infrastructure import storage
from app.processing.cv_analyzer import analyze_cv
from app.processing.pdf_extractor import extract_pdf_text
from app.processing.pii_masker import mask_pii
from app.repositories import cv_repository
from app.services.indexing import build_index

logger = logging.getLogger(__name__)


SCANNED_STATUS = "needs_ocr"


def ingest_cv_by_id(cv_id: UUID, force: bool = False) -> dict[str, Any]:
    row = cv_repository.get_for_ingestion(cv_id)

    if not row:
        raise NotFoundError("Không tìm thấy CV")

    # Idempotency: CV đã parse xong thì không gọi lại LLM trừ khi force=True
    if row["parse_status"] == "parsed" and not force:
        return {
            "cv_id": str(row["id"]),
            "cached": True,
            "parse_status": row["parse_status"],
            "years_experience": row["years_experience"],
            "location": row["location"],
            "skills_count": len((row["parsed_json"] or {}).get("skills", [])),
        }

    pdf_bytes = storage.get_object_bytes(row["r2_object_key"])

    try:
        extracted = extract_pdf_text(pdf_bytes)
    except InvalidDocumentError:
        cv_repository.set_parse_status(cv_id, "failed")
        raise
    if extracted.is_likely_scanned:
        cv_repository.set_parse_status(cv_id, SCANNED_STATUS)
        logger.warning("cv_id=%s status=%s page_count=%s", cv_id, SCANNED_STATUS, extracted.page_count)
        return {
            "cv_id": str(cv_id),
            "cached": False,
            "parse_status": SCANNED_STATUS,
            "reason": "PDF có quá ít văn bản (nghi là file scan/ảnh)",
        }

    mask_result = mask_pii(extracted.text)

    try:
        analysis = analyze_cv(mask_result)
    except Exception as exc:
        # Không lưu masked_text chưa qua hậu kiểm nếu LLM fail; giữ pending/failed để retry an toàn.
        # CV đã parse (chạy lại với force) thì giữ kết quả cũ, không làm nó biến mất khỏi tìm kiếm.
        if row["parse_status"] != "parsed":
            cv_repository.set_parse_status(cv_id, "failed")
        logger.error("cv_id=%s parse failed error=%s", cv_id, type(exc).__name__)
        raise

    if analysis.pii_clean:
        index = build_index(analysis.payload, analysis.masked_text)
        cv_repository.save_parsed(
            cv_id,
            analysis.masked_text,
            analysis.payload,
            analysis.years_experience,
            analysis.location,
            skills=index.skills,
            education_level=index.education_level,
            search_text=index.search_text,
            embedding=index.embedding,
            embedding_model=index.embedding_model,
        )
    else:
        cv_repository.mark_needs_review(cv_id)
    parse_status = "parsed" if analysis.pii_clean else "needs_review"

    logger.info(
        "cv_id=%s status=%s pages=%s years=%s loc=%s skills=%s pii_clean=%s text_leaks=%s json_leaks=%s",
        cv_id,
        parse_status,
        extracted.page_count,
        analysis.years_experience,
        analysis.location,
        len(analysis.payload.get("skills", [])),
        analysis.pii_clean,
        analysis.text_leaks,
        analysis.json_leaks,
    )

    return {
        "cv_id": str(cv_id),
        "cached": False,
        "parse_status": parse_status,
        "years_experience": analysis.years_experience,
        "location": analysis.location,
        "skills_count": len(analysis.payload.get("skills", [])),
        "pii_clean": analysis.pii_clean,
        "leak_summary": {"masked_text": analysis.text_leaks, "parsed_json": analysis.json_leaks},
    }
