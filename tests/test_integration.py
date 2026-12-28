"""Chạy đầu-cuối trên PostgreSQL + pgvector thật; R2, LLM, embedding được giả lập.

Đặt TEST_DATABASE_URL (chỉ localhost) để chạy. Schema public bị XOÁ rồi tạo lại.
"""

import io
import json
import os
from pathlib import Path
from urllib.parse import urlparse

import psycopg
import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.api import rate_limit
from app.infrastructure import storage
from app.main import app
from app.processing import cv_parser, scorer
from app.services import indexing, search
from scripts.migrate import migrate

URL = os.environ.get("TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(
    urlparse(URL).hostname not in ("localhost", "127.0.0.1", None) or not URL,
    reason="cần TEST_DATABASE_URL trỏ tới localhost",
)

CV_TEXT = """Full name: Tran Minh Khoa
Email: khoa@example.test
Location: Ho Chi Minh City
Backend developer with three years of Python experience.
Built REST API with FastAPI and tuned PostgreSQL queries.
Used AWS SQS and wrote pytest tests with GitHub Actions."""

PARSED = {"years_experience": 3, "location": "Ho Chi Minh City", "skills": ["Python", "PostgreSQL", "REST API"],
          "summary": "Backend developer"}
EVIDENCE = {"backend_python": "Built REST API with FastAPI", "database_sql": "tuned PostgreSQL queries",
            "cloud_async": "Used AWS SQS", "testing_clean_code": "bằng chứng bịa ra"}


class FakeS3:
    def __init__(self):
        self.objects = {}

    def put_object(self, Key, Body, **_):
        self.objects[Key] = Body

    def get_object(self, Key, **_):
        return {"Body": io.BytesIO(self.objects[Key])}

    def generate_presigned_url(self, _op, Params, **_):
        return "https://signed/" + Params["Key"]


def fake_scoring(_messages):
    criteria = [{"criterion_id": k, "raw_score": 9, "evidence_snippet": v} for k, v in EVIDENCE.items()]
    return json.dumps({"criteria": criteria, "gaps": []})


def make_pdf(text: str) -> bytes:
    doc = pymupdf.open()
    doc.new_page().insert_text((40, 40), text)
    return doc.tobytes()


@pytest.fixture()
def client(monkeypatch):
    with psycopg.connect(URL, autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
    assert migrate(URL)[0] == "schema.sql"
    assert migrate(URL) == []
    rate_limit.reset()
    monkeypatch.setattr(storage, "r2_client", FakeS3())
    monkeypatch.setattr(cv_parser, "call_chat_completions", lambda _m: json.dumps(PARSED))
    monkeypatch.setattr(scorer, "call_chat_completions", fake_scoring)
    monkeypatch.setattr(indexing, "embed_text", lambda _t: [0.1] * 768)
    monkeypatch.setattr(search, "embed_text", lambda _t, **_: [0.1] * 768)
    api = TestClient(app)
    token = api.post("/auth/token", json={"username": "hr", "password": "pw"}).json()["data"]["access_token"]
    api.headers["Authorization"] = f"Bearer {token}"
    return api


def upload(api, text: str, pdf: bytes | None = None) -> dict:
    res = api.post("/cvs/upload?auto_parse=true", files={"file": ("cv.pdf", pdf or make_pdf(text))})
    assert res.status_code in (200, 201), res.text
    return res.json()["data"]


def test_full_flow(client):
    pdf = make_pdf(CV_TEXT)
    cv = upload(client, CV_TEXT, pdf)
    assert cv["parse_status"] == "parsed"
    assert upload(client, CV_TEXT, pdf)["duplicate"]

    jd = json.loads(Path("eval/golden_jd.json").read_text(encoding="utf-8"))
    assert client.post("/jds", json=jd).status_code == 200

    body = {"jd_id": jd["jd_id"], "cv_ids": [cv["cv_id"]]}
    first = client.post("/screen", json=body).json()["data"]
    assert first["errors"] == []
    result = first["results"][0]
    # 9/10 ở 3 tiêu chí có bằng chứng thật (40+25+20), tiêu chí bịa bị tính 0
    assert (result["total_score"], result["band"], result["cached"]) == (76.5, "shortlist", False)
    assert client.post("/screen", json=body).json()["data"]["results"][0]["cached"]

    assert client.get(f"/jds/{jd['jd_id']}/ranking").json()["data"][0]["total_score"] == 76.5
    found = client.post("/search", json={"query": "python postgresql", "location": "hcm"}).json()["data"]
    assert [c["id"] for c in found] == [cv["cv_id"]]
    assert client.post("/cvs/filter", json={"required_skills": ["Python"]}).json()["data"][0]["id"] == cv["cv_id"]
    feedback = {"jd_id": jd["jd_id"], "cv_id": cv["cv_id"], "note": "sai"}
    assert client.post("/feedback", json=feedback).status_code == 201

    # JD đổi thì điểm cũ bị xoá
    jd["min_years_exp"] = 10
    client.post("/jds", json=jd)
    rejected = client.post("/screen", json=body).json()["data"]["results"][0]
    assert (rejected["hard_filter_passed"], rejected["total_score"], rejected["cached"]) == (False, 0, False)


def test_scanned_and_leaking_cvs_are_held_back(client, monkeypatch):
    assert upload(client, "x")["parse_status"] == "needs_ocr"

    leaking = {**PARSED, "summary": "mail a@b.test"}
    monkeypatch.setattr(cv_parser, "call_chat_completions", lambda _m: json.dumps(leaking))
    assert upload(client, CV_TEXT)["parse_status"] == "needs_review"
    assert client.post("/search", json={"query": "python"}).json()["data"] == []


def test_eval_worker_runs_black_box_against_the_api(client, monkeypatch):
    import worker

    pdf = make_pdf(CV_TEXT)
    jd = json.loads(Path("eval/golden_jd.json").read_text(encoding="utf-8"))

    def fake_http(method, url, *, headers=None, body=None, **_):
        res = client.request(method, url.replace("http://agent", ""), headers=headers, content=body)
        assert res.status_code < 400, res.text
        return res.json()["data"]

    class GoldenS3:
        def get_object(self, **_):
            return {"Body": io.BytesIO(pdf)}

    monkeypatch.setattr(worker, "http", fake_http)
    monkeypatch.setattr(worker, "s3", GoldenS3)
    monkeypatch.setattr(worker, "read_json", lambda _key: jd)
    for name, value in {"AGENT_URL": "http://agent", "AGENT_USERNAME": "hr", "AGENT_PASSWORD": "pw",
                        "BUCKET_NAME": "b"}.items():
        monkeypatch.setenv(name, value)

    case = {"cv_id": "golden_t", "s3_key": "golden/v1/golden_t.pdf", "expected_hard_filter_pass": True,
            "expected_score_min": 70, "expected_score_max": 80, "expected_band": "shortlist"}
    outcome = worker.run_case(case)
    assert outcome["passed"], outcome
