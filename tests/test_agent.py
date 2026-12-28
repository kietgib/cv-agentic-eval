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
