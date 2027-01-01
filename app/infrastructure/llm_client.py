"""Gọi API chat completions (tương thích OpenAI), có retry."""

import random
import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

import httpx

from app.core.config import settings
from app.core.errors import UpstreamError

MAX_ATTEMPTS = 4
MAX_RETRY_WAIT_SECONDS = 30.0


def _parse_retry_after(header_value: str | None) -> float | None:
    if not header_value:
        return None
    try:
        return max(0.0, float(header_value.strip()))
    except ValueError:
        return None


def _extract_error_meta(resp: httpx.Response) -> str:
    parts: list[str] = []
    retry_after = resp.headers.get("retry-after")
    if retry_after:
        parts.append(f"retry_after={retry_after}s")
    try:
        err = resp.json().get("error", {})
        if isinstance(err, dict):
            if err.get("type"):
                parts.append(f"type={err['type']}")
            if err.get("code"):
                parts.append(f"code={err['code']}")
    except ValueError:
        pass
    return f" ({', '.join(parts)})" if parts else ""


_usage: ContextVar[dict | None] = ContextVar("llm_usage", default=None)


@contextmanager
def track_usage() -> Iterator[dict]:
    """Cộng dồn số lần gọi và token của mọi lời gọi LLM bên trong khối `with`."""
    totals = {"llm_calls": 0, "prompt_tokens": 0, "completion_tokens": 0}
    token = _usage.set(totals)
    try:
        yield totals
    finally:
        _usage.reset(token)


def _record_usage(data: dict) -> None:
    totals = _usage.get()
    if totals is None:
        return
    usage = data.get("usage") or {}
    totals["llm_calls"] += 1
    totals["prompt_tokens"] += usage.get("prompt_tokens") or 0
    totals["completion_tokens"] += usage.get("completion_tokens") or 0


def call_chat_completions(messages: list[dict[str, str]]) -> str:
    """Trả về nội dung JSON (dùng cho parse và chấm điểm)."""
    message = _post_chat({"messages": messages, "response_format": {"type": "json_object"}})
    content = message.get("content")
    if content is None:
        raise UpstreamError("LLM trả về phản hồi không có nội dung")
    return content


def call_chat_with_tools(messages: list[dict], tools: list[dict] | None) -> dict:
    """Trả về message của assistant (có thể kèm tool_calls), dùng cho agent loop."""
    body: dict = {"messages": messages}
    if tools:
        body["tools"] = tools
    return _post_chat(body)


def _post_chat(body: dict) -> dict:
    url = f"{settings.llm_base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }
    payload = {"model": settings.llm_model, "temperature": 0.0, **body}

    last_error: Exception | None = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            with httpx.Client(timeout=settings.llm_timeout_seconds) as client:
                resp = client.post(url, headers=headers, json=payload)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < MAX_ATTEMPTS - 1:
                retry_after = _parse_retry_after(resp.headers.get("retry-after"))
                if retry_after is not None and retry_after > MAX_RETRY_WAIT_SECONDS:
                    resp.raise_for_status()
                wait_seconds = retry_after if retry_after is not None else 2.0 * (2 ** attempt)
                wait_seconds = min(wait_seconds, MAX_RETRY_WAIT_SECONDS) + random.uniform(0.0, 0.5)
                time.sleep(wait_seconds)
                continue
            resp.raise_for_status()
            try:
                data = resp.json()
                message = data["choices"][0]["message"]
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise UpstreamError("LLM trả về phản hồi sai cấu trúc") from exc
            _record_usage(data)
            return message
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_error = exc
            if attempt < MAX_ATTEMPTS - 1:
                time.sleep(min(2.0 * (2 ** attempt), MAX_RETRY_WAIT_SECONDS) + random.uniform(0.0, 0.5))
                continue
            raise UpstreamError(f"LLM request failed after retries: {type(exc).__name__}") from exc
        except httpx.HTTPStatusError as exc:
            meta = _extract_error_meta(exc.response)
            raise UpstreamError(f"LLM HTTP error {exc.response.status_code}{meta}") from exc

    raise UpstreamError(f"LLM request failed: {type(last_error).__name__}")
