"""Giới hạn tần suất trong bộ nhớ (đủ cho một instance; chạy nhiều instance thì cần kho chung)."""

import math
import os
import threading
import time
from collections import deque

from fastapi import Depends, HTTPException, Request

from app.api.dependencies import require_hr_user

MAX_KEYS = 10_000
MESSAGE = "Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút"

_hits: dict[str, tuple[int, deque[float]]] = {}  # khoá -> (cửa sổ tính bằng giây, các lần gọi)
_lock = threading.Lock()


def client_ip(request: Request) -> str:
    """X-Forwarded-For do client tự đặt được nên không tin. Trên Render, Cloudflare ghi đè CF-Connecting-IP."""
    if os.environ.get("RENDER"):
        forwarded = request.headers.get("cf-connecting-ip", "").strip()
        if forwarded:
            return forwarded
    return request.client.host if request.client else ""


def _prune(now: float) -> None:
    """Bỏ khoá đã hết hạn; vẫn quá nhiều thì bỏ khoá cũ nhất (không xoá sạch bộ đếm của mọi người)."""
    for key in [k for k, (window, hits) in _hits.items() if not hits or now - hits[-1] > window]:
        del _hits[key]
    while len(_hits) >= MAX_KEYS:
        del _hits[next(iter(_hits))]


def check(key: str, max_hits: int, window_seconds: int) -> None:
    """Ghi một lần gọi cho khoá; quá giới hạn thì raise 429 kèm Retry-After."""
    with _lock:
        now = time.monotonic()
        if key not in _hits and len(_hits) >= MAX_KEYS:
            _prune(now)
        hits = _hits.setdefault(key, (window_seconds, deque()))[1]
        while hits and now - hits[0] >= window_seconds:
            hits.popleft()
        if len(hits) >= max_hits:
            retry_after = max(1, math.ceil(window_seconds - (now - hits[0])))
            raise HTTPException(status_code=429, detail=MESSAGE, headers={"Retry-After": str(retry_after)})
        hits.append(now)


def limit(name: str, max_hits: int, window_seconds: int, *, per_client: bool = True):
    """Theo địa chỉ IP (dùng cho endpoint công khai)."""

    def dependency(request: Request) -> None:
        check(f"{name}:{client_ip(request) if per_client else ''}", max_hits, window_seconds)

    return dependency


def limit_user(name: str, max_hits: int, window_seconds: int):
    """Theo tài khoản đã đăng nhập (dùng cho endpoint tốn chi phí LLM/embedding)."""

    def dependency(user: dict = Depends(require_hr_user)) -> None:
        check(f"{name}:user:{user.get('sub', '')}", max_hits, window_seconds)

    return dependency


def reset() -> None:
    with _lock:
        _hits.clear()
