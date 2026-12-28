"""Giới hạn tần suất trong bộ nhớ (đủ cho một instance; chạy nhiều instance thì cần kho chung)."""

import time
from collections import deque

from fastapi import HTTPException, Request

_hits: dict[str, deque[float]] = {}


def limit(name: str, max_hits: int, window_seconds: int, *, per_client: bool = True):
    def dependency(request: Request) -> None:
        client = ""
        if per_client:
            forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
            client = forwarded or (request.client.host if request.client else "")
        now = time.monotonic()
        if len(_hits) > 10_000:
            _hits.clear()
        hits = _hits.setdefault(f"{name}:{client}", deque())
        while hits and now - hits[0] > window_seconds:
            hits.popleft()
        if len(hits) >= max_hits:
            raise HTTPException(status_code=429, detail="Bạn thao tác quá nhanh, vui lòng thử lại sau ít phút")
        hits.append(now)

    return dependency


def reset() -> None:
    _hits.clear()
