import httpx
import pytest

from app.infrastructure import llm_client

OK = {"choices": [{"message": {"content": "{}"}}]}


def _serve(monkeypatch, *replies):
    calls, sleeps = [], []
    queue = list(replies)

    def post(self, url, **_):
        calls.append(url)
        status, headers, body = queue.pop(0)
        return httpx.Response(status, headers=headers, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.Client, "post", post)
    monkeypatch.setattr(llm_client.time, "sleep", sleeps.append)
    return calls, sleeps


def test_waits_for_retry_after_then_succeeds(monkeypatch):
    calls, sleeps = _serve(monkeypatch, (429, {"retry-after": "7"}, {}), (200, {}, OK))
    assert llm_client.call_chat_completions([]) == "{}"
    assert len(calls) == 2
    assert 7 <= sleeps[0] <= 7.5


def test_gives_up_after_four_attempts(monkeypatch):
    calls, _ = _serve(monkeypatch, *[(503, {}, {})] * 4)
    with pytest.raises(RuntimeError, match="503"):
        llm_client.call_chat_completions([])
    assert len(calls) == 4


@pytest.mark.parametrize("status, headers", [(401, {}), (429, {"retry-after": "600"})])
def test_fails_fast_when_retrying_is_pointless(monkeypatch, status, headers):
    calls, _ = _serve(monkeypatch, (status, headers, {}))
    with pytest.raises(RuntimeError, match=str(status)):
        llm_client.call_chat_completions([])
    assert len(calls) == 1
