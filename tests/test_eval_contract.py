"""Các API mà repo Evaluation Harness (riêng) đang dùng. Test này đỏ nghĩa là phải sửa cả bên đó."""

import json
from pathlib import Path

from app.agent import loop, tools
from tests.test_integration import CV_TEXT, client, upload  # noqa: F401
from tests.test_integration import pytestmark as needs_db

JD = json.loads(Path("tests/fixtures/golden_jd.json").read_text(encoding="utf-8"))
TOOL_NAMES = {
    "list_jds", "get_jd", "list_applicants", "list_cvs", "search_cvs", "filter_cvs", "get_candidate",
    "screen_candidates", "get_ranking", "get_stats", "get_score_detail", "compare_candidates",
    "get_candidate_applications", "search_cv_evidence",
}


def test_tool_names_are_stable():
    assert set(tools.TOOLS) == TOOL_NAMES


@needs_db
def test_response_fields_used_by_eval(client, monkeypatch):  # noqa: F811
    def data(res):
        assert res.status_code < 300, res.text
        return res.json()["data"]

    assert {"status", "env", "commit"} <= data(client.get("/health")).keys()
    cv_id = upload(client, CV_TEXT)["cv_id"]
    parsed = data(client.post(f"/cvs/{cv_id}/parse?force=true"))
    assert {"parse_status", "pii_clean"} <= parsed.keys()
    data(client.post("/jds", json=JD))
    jd_id = JD["jd_id"]
    screened = data(client.post("/screen", json={"jd_id": jd_id, "cv_ids": [cv_id], "force": True}))
    assert screened["errors"] == []
    assert {"cv_id", "total_score", "band", "hard_filter_passed", "criterion_scores"} <= screened["results"][0].keys()
    assert {"cv_id", "total_score"} <= data(client.get(f"/jds/{jd_id}/ranking?limit=100"))[0].keys()
    assert {"min_years_exp", "must_have_skills"} <= data(client.get(f"/jds/{jd_id}")).keys()
    assert {"jd_id", "applications"} <= data(client.get("/stats"))["jobs"][0].keys()
    assert "skills" in data(client.get(f"/cvs/{cv_id}"))

    call = {"id": "c1", "type": "function", "function": {"name": "list_jds", "arguments": "{}"}}
    replies = [{"content": "", "tool_calls": [call]}, {"content": "xong"}]
    monkeypatch.setattr(loop, "call_chat_with_tools", lambda *_: replies.pop(0))
    answer = data(client.post("/agent/ask", json={"question": "hỏi", "history": []}))
    assert {"status", "answer", "warnings", "steps", "usage"} <= answer.keys()
    assert {"tool", "arguments", "ok"} <= answer["steps"][0].keys()
    assert {"prompt_tokens", "completion_tokens"} <= answer["usage"].keys()
