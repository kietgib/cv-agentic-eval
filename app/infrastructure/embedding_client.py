"""Gọi API embeddings (tương thích OpenAI). Lỗi hoặc chưa cấu hình thì trả None."""

import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

MAX_INPUT_CHARS = 6000


def embed_text(text: str, task: str = "retrieval.passage") -> list[float] | None:
    """task: "retrieval.passage" cho hồ sơ CV, "retrieval.query" cho câu tìm kiếm (chỉ Jina dùng)."""
    if not settings.embeddings_enabled or not text.strip():
        return None
    body = {
        "model": settings.embedding_model,
        "input": [text[:MAX_INPUT_CHARS]],
        "dimensions": settings.embedding_dim,
    }
    if "jina.ai" in settings.embedding_base_url:
        body["task"] = task
    try:
        resp = httpx.post(
            f"{settings.embedding_base_url}/embeddings",
            headers={"Authorization": f"Bearer {settings.embedding_api_key}"},
            json=body,
            timeout=settings.llm_timeout_seconds,
        )
        resp.raise_for_status()
        vector = resp.json()["data"][0]["embedding"]
    except Exception as exc:  # noqa: BLE001 - embedding chỉ là tín hiệu bổ sung
        logger.warning("embedding failed: %s", type(exc).__name__)
        return None
    if len(vector) != settings.embedding_dim:
        logger.warning("embedding dim=%s khác EMBEDDING_DIM=%s", len(vector), settings.embedding_dim)
        return None
    return vector
