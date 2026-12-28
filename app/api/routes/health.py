"""Health check."""

import os

from fastapi import APIRouter

from app.core.config import settings

router = APIRouter()


@router.get("/health")
def health() -> dict:
    # Không query DB để tránh đánh thức NeonDB mỗi lần Render ping kiểm tra
    # env: eval harness từ chối chạy nếu không phải dev. commit: CI biết bản mới đã lên.
    return {"status": "ok", "env": settings.app_env, "commit": os.environ.get("RENDER_GIT_COMMIT", "")}
