"""Lỗi đã sửa: rate limit, file hỏng, dịch vụ ngoài lỗi, parse lại, xếp hạng và lọc kỹ năng."""

import json
from types import SimpleNamespace

import pytest
from botocore.exceptions import ClientError
from fastapi import HTTPException

from app.agent import loop
from app.api import rate_limit
from app.infrastructure import storage
from app.processing import cv_parser
from app.repositories import score_repository
from app.schemas.cv import HardFilterRequest
from app.services import ingestion
from app.services.search import filter_candidates_hard
from tests.test_integration import CV_TEXT, client, make_pdf, upload  # noqa: F401
from tests.test_integration import pytestmark as needs_db


def request(headers: dict, host: str = "10.0.0.1"):
    return SimpleNamespace(headers=headers, client=SimpleNamespace(host=host))


def test_client_ip_cannot_be_spoofed(monkeypatch):
    spoofed = {"x-forwarded-for": "1.2.3.4", "cf-connecting-ip": "5.6.7.8"}
    monkeypatch.delenv("RENDER", raising=False)
    assert rate_limit.client_ip(request(spoofed)) == "10.0.0.1"
    monkeypatch.setenv("RENDER", "true")
    assert rate_limit.client_ip(request(spoofed)) == "5.6.7.8"


def test_limit_gives_retry_after_and_survives_many_keys(monkeypatch):
    rate_limit.reset()
    monkeypatch.setattr(rate_limit, "MAX_KEYS", 5)
    rate_limit.check("victim", 1, 600)
    with pytest.raises(HTTPException) as blocked:
        rate_limit.check("victim", 1, 600)
    assert 0 < int(blocked.value.headers["Retry-After"]) <= 600
    for i in range(3):
        rate_limit.check(f"short{i}", 1, 0)
    for i in range(3):
        rate_limit.check(f"new{i}", 1, 600)
    with pytest.raises(HTTPException):  # khoá hết hạn bị dọn, khoá đang bị chặn vẫn còn
        rate_limit.check("victim", 1, 600)
    rate_limit.reset()


def test_agent_survives_malformed_tool_call(monkeypatch):
    replies = [{"content": "", "tool_calls": [{"type": "function"}]}, {"content": "xong"}]
    monkeypatch.setattr(loop, "call_chat_with_tools", lambda *_: replies.pop(0))
    result = loop.run_agent("hỏi", [], 4, 30)
    assert result.answer == "xong" and result.steps[0]["ok"] is False


@needs_db
def test_broken_pdf_and_storage_outage(client, monkeypatch):  # noqa: F811
    broken = client.post("/cvs/upload?auto_parse=false", files={"file": ("x.pdf", b"%PDF-1.7 broken")})
    cv_id = broken.json()["data"]["cv_id"]
    parsed = client.post(f"/cvs/{cv_id}/parse")
    assert parsed.status_code == 400 and "PDF" in parsed.json()["message"]

    def down(*_args, **_kwargs):
        raise ClientError({"Error": {"Code": "AccessDenied", "Message": "secret bucket"}}, "PutObject")

    monkeypatch.setattr(storage.r2_client, "put_object", down, raising=False)
    failed = client.post("/cvs/upload", files={"file": ("cv.pdf", make_pdf(CV_TEXT))})
    assert failed.status_code == 502 and "secret" not in failed.text


@needs_db
def test_failed_reparse_keeps_old_result_and_skill_alias(client, monkeypatch):  # noqa: F811
    cv = upload(client, CV_TEXT)

    def llm_down(_messages):
        raise RuntimeError("down")

    monkeypatch.setattr(cv_parser, "call_chat_completions", llm_down)
    with pytest.raises(RuntimeError):
        ingestion.ingest_cv_by_id(cv["cv_id"], force=True)
    found = filter_candidates_hard(HardFilterRequest(required_skills=["Postgres", "python3"]))
    assert [str(row["id"]) for row in found] == [cv["cv_id"]]
    assert filter_candidates_hard(HardFilterRequest(required_skills=["Postgres", "cobol"])) == []
    either = HardFilterRequest(required_skills=["Postgres", "cobol"], skill_match_mode="any")
    assert len(filter_candidates_hard(either)) == 1


@needs_db
def test_ranking_has_one_row_per_cv(client):  # noqa: F811
    cv = upload(client, CV_TEXT)
    jd = json.loads(open("tests/fixtures/golden_jd.json", encoding="utf-8").read())
    client.post("/jds", json=jd)
    client.post("/screen", json={"jd_id": jd["jd_id"], "cv_ids": [cv["cv_id"]]})
    from app.infrastructure.database import get_db_conn

    with get_db_conn() as conn:  # giả lập điểm của model cũ
        conn.execute(
            "INSERT INTO cv_scores (jd_id, cv_id, prompt_version, model_id, hard_filter_passed, total_score, "
            "band, criterion_scores_json, created_at) SELECT jd_id, cv_id, prompt_version, 'old', true, 10, "
            "'below_threshold', '[]', now() - interval '1 day' FROM cv_scores"
        )
        jd_uuid = conn.execute("SELECT id FROM job_descriptions").fetchone()["id"]
    assert [row["total_score"] for row in score_repository.ranking(jd_uuid, 10)] == [76.5]
