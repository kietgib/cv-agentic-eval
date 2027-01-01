"""Luồng /agent/ask: chạy agent loop, đo token và chi phí, lưu vết."""

import logging
import time

from app.agent.loop import run_agent
from app.core.config import settings
from app.infrastructure.llm_client import track_usage
from app.processing.pii_masker import EMAIL_PATTERN, PHONE_PATTERN
from app.repositories import agent_run_repository
from app.schemas.agent import AskRequest

logger = logging.getLogger(__name__)


def _scrub(text: str) -> str:
    """Che email/SĐT trước khi lưu vết."""
    return PHONE_PATTERN.sub("[PHONE]", EMAIL_PATTERN.sub("[EMAIL]", text))


def ask(request: AskRequest, username: str) -> dict:
    started = time.monotonic()
    with track_usage() as usage:
        result = run_agent(
            request.question.strip(),
            [message.model_dump() for message in request.history],
            settings.agent_max_steps,
            settings.agent_timeout_seconds,
        )
    cost = (
        usage["prompt_tokens"] * settings.input_price_per_million
        + usage["completion_tokens"] * settings.output_price_per_million
    ) / 1_000_000

    run_id = None
    try:
        run_id = agent_run_repository.add(
            {
                "username": username,
                "question": _scrub(request.question),
                "answer": _scrub(result.answer),
                "status": result.status,
                "model_id": settings.llm_model,
                "steps": [{**s, "arguments": _scrub(s["arguments"])} for s in result.steps],
                "warnings": result.warnings,
                "duration_ms": int((time.monotonic() - started) * 1000),
                **usage,
            }
        )
    except Exception:  # lưu vết hỏng không được làm mất câu trả lời
        logger.exception("cannot save agent run")

    return {
        "run_id": str(run_id) if run_id else None,
        "answer": result.answer,
        "status": result.status,
        "warnings": result.warnings,
        "steps": result.steps,
        "usage": {**usage, "cost_usd": round(cost, 6)},
    }
