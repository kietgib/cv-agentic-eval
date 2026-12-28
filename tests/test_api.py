import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _auth_header() -> dict:
    res = client.post("/auth/token", json={"username": "hr", "password": "pw"})
    return {"Authorization": f"Bearer {res.json()["data"]['access_token']}"}


def test_health():
    body = client.get("/health").json()["data"]
    assert (body["status"], body["env"]) == ("ok", "dev")


def test_wrong_password_is_rejected():
    res = client.post("/auth/token", json={"username": "hr", "password": "sai"})
    assert res.status_code == 401


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer sai"}])
def test_cv_routes_require_token(headers):
    assert client.get("/cvs", headers=headers).status_code == 401


def test_upload_rejects_non_pdf():
    res = client.post("/cvs/upload", headers=_auth_header(), files={"file": ("a.pdf", b"hello")})
    assert res.status_code == 400
