"""Đăng ký HR, cổng ứng viên, đơn ứng tuyển, thống kê."""

import json
from pathlib import Path

from app.agent import tools
from app.core.security import hash_password, verify_password
from tests.test_integration import CV_TEXT, client, make_pdf  # noqa: F401
from tests.test_integration import pytestmark as needs_db


def test_password_hash():
    stored = hash_password("mat-khau-dai")
    assert verify_password("mat-khau-dai", stored) and not verify_password("sai", stored)
    assert stored != hash_password("mat-khau-dai")


def publish_job(api) -> str:
    jd = json.loads(Path("tests/fixtures/golden_jd.json").read_text(encoding="utf-8"))
    assert api.post("/jds", json=jd).status_code == 200
    posting = {"description": "Mô tả", "benefits": "Bảo hiểm", "status": "open"}
    assert api.put(f"/jds/{jd['jd_id']}/posting", json=posting).status_code == 200
    return jd["jd_id"]


@needs_db
def test_invite_register_and_roles(client):  # noqa: F811
    code = client.post("/auth/invites").json()["data"]["code"]
    admin = client.headers.pop("Authorization")

    account = {"username": "Lan", "password": "matkhau123", "invite_code": "sai-ma-moi-123"}
    assert client.post("/auth/register", json=account).status_code == 400
    account["invite_code"] = code
    assert client.post("/auth/register", json=account).status_code == 201
    assert client.post("/auth/register", json={**account, "username": "khac"}).status_code == 400

    login = client.post("/auth/token", json={"username": "lan", "password": "matkhau123"}).json()["data"]
    assert login["role"] == "hr"
    client.headers["Authorization"] = f"Bearer {login['access_token']}"
    assert client.get("/auth/me").json()["data"] == {"username": "lan", "role": "hr"}
    assert client.post("/auth/invites").status_code == 403
    client.headers["Authorization"] = admin
    assert [u["username"] for u in client.get("/auth/users").json()["data"]] == ["lan"]


@needs_db
def test_candidate_applies_and_hr_sees_it(client):  # noqa: F811
    jd_id = publish_job(client)
    admin = client.headers.pop("Authorization")

    assert client.get("/jds").status_code == 401
    public = client.get(f"/public/jobs/{jd_id}").json()["data"]
    assert public["benefits"] == "Bảo hiểm" and "rubric" not in public and "uuid" not in public

    form = {"full_name": "Tran Minh Khoa", "email": "Khoa@Example.test", "phone": "0901234567", "consent": "true"}
    files = {"file": ("cv.pdf", make_pdf(CV_TEXT))}
    url = f"/public/jobs/{jd_id}/apply"
    assert client.post(url, data={**form, "consent": "false"}, files=files).status_code == 422
    sent = client.post(url, data=form, files=files)
    assert (sent.status_code, sent.json()["data"]) == (201, {"status": "received"})

    client.headers["Authorization"] = admin
    [application] = client.get(f"/jds/{jd_id}/applications").json()["data"]
    assert application["parse_status"] == "parsed" and application["email"] == "khoa@example.test"
    cv_id = application["cv_id"]
    assert client.post("/screen", json={"jd_id": jd_id, "cv_ids": [cv_id]}).status_code == 200
    assert client.get(f"/jds/{jd_id}/applications").json()["data"][0]["total_score"] == 76.5
    assert client.patch(f"/applications/{application['id']}", json={"status": "interview"}).status_code == 200
    assert client.get(f"/cvs/{cv_id}").json()["data"]["applications"][0]["status"] == "interview"
    job = client.get("/stats").json()["data"]["jobs"][0]
    assert (job["applications"], job["scored"], job["shortlist"]) == (1, 1, 1)

    for name, args in (("list_applicants", json.dumps({"jd_id": jd_id})), ("get_stats", "{}")):
        output, ok = tools.execute(name, args)
        assert ok, output
        assert "khoa@" not in output and "Khoa" not in output and "0901234567" not in output


@needs_db
def test_closed_job_and_rate_limit(client):  # noqa: F811
    jd_id = publish_job(client)
    client.put(f"/jds/{jd_id}/posting", json={"status": "closed"})
    assert client.get("/public/jobs").json()["data"] == []
    assert client.get(f"/public/jobs/{jd_id}").status_code == 404
    codes = [
        client.post("/auth/token", json={"username": "x", "password": "y"}).status_code for _ in range(12)
    ]
    assert codes[0] == 401 and codes[-1] == 429
