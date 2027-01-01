"""Agent loop, công cụ, MCP và /agent/ask (LLM giả lập)."""

import asyncio
import json
from uuid import uuid4

from app.agent import loop, tools
from app.agent.memory import build_messages
from app.infrastructure import llm_client
from tests.test_integration import CV_TEXT, client, upload  # noqa: F401
from tests.test_integration import pytestmark as needs_db


def call(name: str, arguments: str, call_id: str = "c1") -> dict:
    return {"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}


def scripted(monkeypatch, *messages):
    """LLM trả lần lượt các message cho trước; ghi lại những gì loop đã gửi."""
    queue, sent = list(messages), []

    def fake(history, schemas):
        sent.append((json.loads(json.dumps(history)), schemas))
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(loop, "call_chat_with_tools", fake)
    return sent


def test_tool_errors_are_returned_to_llm_and_duplicates_blocked(monkeypatch):
    monkeypatch.setitem(tools.TOOLS, "list_jds", lambda: [{"jd_id": "x"}])
    calls = [call("nope", "{}", "a"), call("get_candidate", '{"cv_id": "abc"}', "b"),
             call("list_jds", "{}", "c"), call("list_jds", "{}", "d")]
    sent = scripted(monkeypatch, {"content": None, "tool_calls": calls}, {"content": "xong"})
    result = loop.run_agent("hỏi", [], max_steps=4, timeout_seconds=30)
    assert (result.answer, result.status) == ("xong", "completed")
    assert [s["ok"] for s in result.steps] == [False, False, True, False]
    replies = [m["tool_call_id"] for m in sent[1][0] if m["role"] == "tool"]
    assert replies == ["a", "b", "c", "d"]


def test_step_limit_forces_answer_without_tools(monkeypatch):
    monkeypatch.setitem(tools.TOOLS, "list_jds", lambda: [])
    sent = scripted(monkeypatch, {"tool_calls": [call("list_jds", "{}")]}, {"content": "tạm trả lời"})
    result = loop.run_agent("hỏi", [], max_steps=2, timeout_seconds=30)
    assert (result.status, result.answer) == ("step_limit", "tạm trả lời")
    assert sent[-1][1] is None


def test_invented_cv_id_is_flagged_and_llm_failure_is_handled(monkeypatch):
    fake_id = str(uuid4())
    scripted(monkeypatch, {"content": f"Chọn {fake_id}"})
    assert fake_id in loop.run_agent("hỏi", [], 3, 30).warnings[0]

    scripted(monkeypatch, RuntimeError("down"), RuntimeError("down"))
    assert loop.run_agent("hỏi", [], 3, 30).status == "error"


def test_memory_window_and_schemas():
    history = [{"role": "user", "content": str(i)} for i in range(20)]
    assert [m["content"] for m in build_messages("s", history, "q")] == ["s", *"14 15 16 17 18 19".split(), "q"]
    schemas = {s["function"]["name"]: s["function"]["parameters"] for s in tools.tool_schemas()}
    assert schemas["get_candidate"]["required"] == ["cv_id"]
    assert set(schemas) == set(tools.TOOLS)


def test_usage_is_summed_across_calls():
    with llm_client.track_usage() as usage:
        for _ in range(2):
            llm_client._record_usage({"usage": {"prompt_tokens": 10, "completion_tokens": 3}})
    assert usage == {"llm_calls": 2, "prompt_tokens": 20, "completion_tokens": 6}


def test_mcp_server_exposes_the_same_tools():
    from mcp import Client

    from app.mcp_server import server

    async def names():
        async with Client(server) as mcp_client:
            return {t.name for t in (await mcp_client.list_tools()).tools}

    assert asyncio.run(names()) == set(tools.TOOLS)


@needs_db
def test_ask_runs_real_tools_and_saves_trace(client, monkeypatch):  # noqa: F811
    cv_id = upload(client, CV_TEXT)["cv_id"]
    sent = scripted(
        monkeypatch,
        {"tool_calls": [call("search_cvs", '{"query": "python"}', "a"),
                        call("get_candidate", json.dumps({"cv_id": cv_id}), "b")]},
        {"content": f"Ứng viên {cv_id}"},
    )
    body = client.post("/agent/ask", json={"question": "Ai biết Python? liên hệ a@b.test"}).json()["data"]
    assert body["status"] == "completed" and body["warnings"] == []
    assert [s["ok"] for s in body["steps"]] == [True, True], body["steps"]
    tool_output = " ".join(m["content"] for m in sent[1][0] if m["role"] == "tool")
    assert "Tran Minh Khoa" not in tool_output and "khoa@example.test" not in tool_output
    run = client.get("/agent/runs").json()["data"][0]
    assert run["id"] == body["run_id"] and "a@b.test" not in run["question"]


def test_screen_tool_output_is_compact_enough_for_five_cvs(monkeypatch):
    ids = [str(uuid4()) for _ in range(5)]
    criterion = {"criterion_id": "backend_python", "raw_score": 8, "evidence_snippet": "x" * 300}
    rows = [
        {"cv_id": i, "total_score": 80, "band": "shortlist", "hard_filter_passed": True,
         "criterion_scores": [criterion] * 4, "gaps": ["thiếu " * 60] * 6}
        for i in ids
    ]
    monkeypatch.setattr(tools, "screen", lambda _r: {"results": rows, "errors": []})
    output, ok = tools.execute("screen_candidates", '{"jd_id": "jd"}')
    assert ok and len(output) <= tools.MAX_RESULT_CHARS and all(i in output for i in ids)
    assert "evidence_snippet" not in output


def test_query_embedding_is_cached_only_on_success(monkeypatch):
    from app.services import search

    answers, calls = [None, [0.5], [0.9]], []
    monkeypatch.setattr(search, "_query_cache", {})
    monkeypatch.setattr(search, "embed_text", lambda q, **_: calls.append(q) or answers[len(calls) - 1])
    assert search._embed_query("Python") is None
    assert search._embed_query("Python") == [0.5] == search._embed_query("  python ")
    assert len(calls) == 2


def test_jina_request_sends_task_only_to_jina(monkeypatch):
    from dataclasses import replace

    import httpx

    from app.infrastructure import embedding_client

    bodies = []

    def fake_post(url, *, json, **_):
        bodies.append(json)
        return httpx.Response(200, json={"data": [{"embedding": [0.0] * 768}]}, request=httpx.Request("POST", url))

    monkeypatch.setattr(embedding_client.httpx, "post", fake_post)
    for base in ("https://api.jina.ai/v1", "https://other.invalid/v1"):
        monkeypatch.setattr(embedding_client, "settings", replace(embedding_client.settings, embedding_base_url=base))
        assert len(embedding_client.embed_text("python", task="retrieval.query")) == 768
    assert bodies[0]["task"] == "retrieval.query" and bodies[0]["input"] == ["python"]
    assert "task" not in bodies[1]


def test_new_hr_tools_and_pii_filtering(monkeypatch):
    from types import SimpleNamespace

    cv1, cv2 = uuid4(), uuid4()
    fake_jd = SimpleNamespace(
        jd_id="jd-py", title="Backend Python", min_years_exp=2, must_have_skills=["Python", "FastAPI"]
    )
    monkeypatch.setattr(tools.jd_repository, "get", lambda jd_id: ("jd-uuid", fake_jd) if jd_id == "jd-py" else None)
    monkeypatch.setattr(
        tools.score_repository,
        "find_latest",
        lambda _jd, cid: {
            "total_score": 88.0 if cid == cv1 else 65.0,
            "band": "shortlist" if cid == cv1 else "borderline",
            "hard_filter_passed": True,
            "criterion_scores_json": [{"criterion_id": "python", "raw_score": 9, "evidence_snippet": "4y FastAPI"}],
            "gaps_json": ["Missing Docker"] if cid == cv2 else [],
            "created_at": "2026-12-29T00:00:00Z",
        },
    )
    monkeypatch.setattr(
        tools.cv_repository,
        "get_profile",
        lambda cid: {
            "id": cid,
            "parse_status": "parsed",
            "years_experience": 4.0 if cid == cv1 else 2.5,
            "location": "HCMC",
            "skills": ["Python", "FastAPI"],
        },
    )
    monkeypatch.setattr(
        tools.application_repository,
        "list_for_cv",
        lambda _cid: [
            {
                "jd_id": "jd-py",
                "title": "Backend Python",
                "full_name": "Secret Name",
                "email": "secret@example.com",
                "phone": "0900000000",
                "status": "shortlisted",
                "total_score": 88.0,
                "band": "shortlist",
            }
        ],
    )
    monkeypatch.setattr(
        tools.cv_repository,
        "get_for_screening",
        lambda _ids, _limit: [
            {
                "id": cv1,
                "parse_status": "parsed",
                "masked_text": "Experience\nBuilt FastAPI services for 4 years.\nUsed PostgreSQL and Redis.",
            }
        ],
    )

    detail_raw, ok = tools.execute("get_score_detail", json.dumps({"jd_id": "jd-py", "cv_id": str(cv1)}))
    assert ok and "4y FastAPI" in detail_raw

    cmp_raw, ok = tools.execute(
        "compare_candidates", json.dumps({"jd_id": "jd-py", "cv_ids": [str(cv2), str(cv1)]})
    )
    cmp_data = json.loads(cmp_raw)
    assert ok and [row["cv_id"] for row in cmp_data["comparisons"]] == [str(cv1), str(cv2)]

    apps_raw, ok = tools.execute("get_candidate_applications", json.dumps({"cv_id": str(cv1)}))
    assert ok and "Secret Name" not in apps_raw and "secret@example.com" not in apps_raw

    ev_raw, ok = tools.execute(
        "search_cv_evidence", json.dumps({"cv_id": str(cv1), "keyword": "FastAPI"})
    )
    ev_data = json.loads(ev_raw)
    assert ok and ev_data["total_matches"] == 1 and "FastAPI" in ev_data["snippets"][0]

    monkeypatch.setattr(
        tools.cv_repository,
        "list_recent",
        lambda _limit: [
            {"id": cv1, "parse_status": "parsed", "years_experience": 4.0, "location": "HCMC", "created_at": "2026"},
            {"id": cv2, "parse_status": "needs_ocr", "years_experience": None, "location": None, "created_at": "2026"},
        ],
    )
    all_raw, ok = tools.execute("list_cvs", "{}")
    assert ok and len(json.loads(all_raw)) == 2
    ocr_raw, ok = tools.execute("list_cvs", json.dumps({"parse_status": "needs_ocr"}))
    assert ok and len(json.loads(ocr_raw)) == 1

    monkeypatch.setattr(
        tools.cv_repository,
        "get_profile",
        lambda cid: {"id": cid, "parse_status": "failed", "years_experience": None, "location": None, "skills": []},
    )
    failed_raw, ok = tools.execute("get_candidate", json.dumps({"cv_id": str(cv2)}))
    assert ok and json.loads(failed_raw)["parse_status"] == "failed"


def test_clean_plain_text_converts_markdown_tables_to_readable_lines():
    raw = (
        "### Kết quả\n"
        "CV ID | Điểm | Nhóm\n"
        "---|---|---\n"
        "**2d5fb005** | 82.0 | shortlist\n"
    )
    cleaned = loop._clean_plain_text(raw)
    assert "|" not in cleaned and "---" not in cleaned and "**" not in cleaned
    assert "- 2d5fb005: Điểm: 82.0, Nhóm: shortlist" in cleaned


def test_compare_top_candidates_service(monkeypatch):
    from types import SimpleNamespace

    from app.services import comparison

    cv1, cv2, cv3 = uuid4(), uuid4(), uuid4()
    fake_jd = SimpleNamespace(
        jd_id="backend_01",
        title="Backend Engineer",
        rubric=[
            SimpleNamespace(criterion_id="py", name="Python", weight=70),
            SimpleNamespace(criterion_id="db", name="SQL", weight=30),
        ],
    )
    monkeypatch.setattr(comparison.jd_repository, "get", lambda _id: ("jd-uuid", fake_jd))
    monkeypatch.setattr(
        comparison.application_repository,
        "list_for_job",
        lambda _jd: [
            {
                "id": uuid4(), "cv_id": cv2, "full_name": "Ung vien B", "status": "new",
                "total_score": 76.0, "band": "shortlist", "hard_filter_passed": True,
                "criterion_scores": [
                    {"criterion_id": "py", "raw_score": 7, "weighted_score": 49, "evidence_snippet": "2y Python"},
                    {"criterion_id": "db", "raw_score": 9, "weighted_score": 27, "evidence_snippet": "4y SQL"},
                ],
                "gaps": [],
            },
            {
                "id": uuid4(), "cv_id": cv1, "full_name": "Ung vien A", "status": "shortlisted",
                "total_score": 88.0, "band": "shortlist", "hard_filter_passed": True,
                "criterion_scores": [
                    {"criterion_id": "py", "raw_score": 10, "weighted_score": 70, "evidence_snippet": "5y Python"},
                    {"criterion_id": "db", "raw_score": 6, "weighted_score": 18, "evidence_snippet": "1y SQL"},
                ],
                "gaps": ["Can them SQL"],
            },
            {
                "id": uuid4(), "cv_id": cv3, "full_name": "Ung vien C", "status": "new",
                "total_score": 40.0, "band": "below_threshold", "hard_filter_passed": True,
                "criterion_scores": [], "gaps": ["Yeu"],
            },
        ],
    )
    monkeypatch.setattr(
        comparison.cv_repository,
        "get_profile",
        lambda cid: {"years_experience": 5.0 if cid == cv1 else 3.0, "location": "HCMC", "skills": ["Python"]},
    )

    res = comparison.compare_top_candidates("backend_01", top_n=5, min_score=50.0)
    assert res["total_scored"] == 2
    assert [c["cv_id"] for c in res["candidates"]] == [cv1, cv2]
    assert res["candidates"][0]["rank"] == 1
    assert res["candidates"][0]["best_in_criteria"] == ["Python"]
    assert res["candidates"][1]["delta_from_top"] == -12.0
    assert res["candidates"][1]["best_in_criteria"] == ["SQL"]


def test_evaluation_self_checks_pass():
    from app.services.self_checks import run_self_checks

    res = run_self_checks()
    assert res["total"] == 5
    assert res["passed"] == 5
    assert res["pass_rate"] == 100.0


def test_rescreen_with_hr_feedback(monkeypatch):
    from types import SimpleNamespace

    from app.services import evaluation, screening
    from contracts.schemas import CriterionScore

    cv_id = uuid4()
    fake_jd = SimpleNamespace(
        jd_id="backend_01",
        title="Backend",
        location="Remote",
        work_mode="remote",
        min_years_exp=1.0,
        must_have_skills=["Python"],
        rubric=[SimpleNamespace(criterion_id="py", name="Python", weight=100)],
    )
    saved = {}
    monkeypatch.setattr(evaluation.jd_repository, "get", lambda _id: ("jd-uuid", fake_jd))
    monkeypatch.setattr(
        evaluation.cv_repository,
        "get_for_screening",
        lambda _ids, _lim: [
            {
                "id": cv_id,
                "parse_status": "parsed",
                "years_experience": 3.0,
                "location": "Remote",
                "skills": ["Python", "FastAPI"],
                "masked_text": "Built FastAPI services with Python for 3 years.",
                "parsed_json": {},
            }
        ],
    )
    monkeypatch.setattr(evaluation.feedback_repository, "add", lambda *_args: uuid4())
    monkeypatch.setattr(evaluation.score_repository, "find_latest", lambda *_args: {"total_score": 60.0})
    monkeypatch.setattr(
        screening,
        "score_cv",
        lambda _jd, _text, hr_note=None: (
            [
                CriterionScore(
                    criterion_id="py",
                    raw_score=8.5,
                    weighted_score=85.0,
                    evidence_snippet="Built FastAPI services with Python for 3 years.",
                    grounding_verified=True,
                )
            ],
            [],
            85.0 if hr_note else 60.0,
        ),
    )
    monkeypatch.setattr(
        evaluation.score_repository,
        "save",
        lambda _jd, result: saved.update({"score": result.total_score}),
    )

    out = evaluation.rescreen_with_hr_feedback(
        "backend_01", cv_id, "bad_match", "Kiem tra ky kinh nghiem FastAPI trong du an."
    )
    assert out["previous_score"] == 60.0
    assert out["new_score"] == 85.0
    assert out["band"] == "shortlist"
    assert saved["score"] == 85.0
