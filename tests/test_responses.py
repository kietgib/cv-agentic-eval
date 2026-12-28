"""Khuôn response chung và việc không để lộ lỗi nội bộ."""

import logging

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.api import rate_limit
from app.core.errors import NotFoundError, UpstreamError
from app.main import app
from app.repositories import jd_repository

client = TestClient(app)
SECRET = "password=hunter2 host=db.internal"


def test_success_is_wrapped():
    res = client.get("/health")
    body = res.json()
    assert (body["success"], body["code"], body["data"]["status"]) == (True, "OK", "ok")
    assert body["request_id"] == res.headers["x-request-id"]


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (RuntimeError(SECRET), 500, "INTERNAL_ERROR"),
        (KeyError(SECRET), 500, "INTERNAL_ERROR"),
        (UpstreamError(SECRET), 502, "UPSTREAM_ERROR"),
        (psycopg.OperationalError(SECRET), 503, "SERVICE_UNAVAILABLE"),
        (NotFoundError("Không tìm thấy vị trí"), 404, "NOT_FOUND"),
    ],
)
def test_errors_never_leak_but_are_logged(monkeypatch, caplog, error, status, code):
    def boom():
        raise error

    monkeypatch.setattr(jd_repository, "list_open", boom)
    with caplog.at_level(logging.INFO, logger="app"):
        res = client.get("/public/jobs")
    body = res.json()
    assert (res.status_code, body["success"], body["code"], body["data"]) == (status, False, code, None)
    assert "hunter2" not in res.text and "db.internal" not in res.text
    if status >= 500:
        assert "hunter2" in caplog.text


def test_validation_error_does_not_echo_input():
    rate_limit.reset()
    res = client.post("/auth/token", json={"username": "a", "password": ["bi-mat"], "la": "truong-la"})
    body = res.json()
    assert (res.status_code, body["code"]) == (422, "VALIDATION_ERROR")
    assert {e["field"] for e in body["errors"]} == {"password", "la"}
    assert "bi-mat" not in res.text and "truong-la" not in res.text


def test_unknown_route_and_method():
    assert client.get("/khong-co").json()["code"] == "NOT_FOUND"
    assert client.delete("/health").json()["code"] == "METHOD_NOT_ALLOWED"
