"""Đo trợ lý với LLM thật: chọn đúng công cụ, token, chi phí. Dùng môi trường DEV (đọc .env).

uv run python -m scripts.agent_eval
"""

import json
import re
import sys
from pathlib import Path

from app.core.config import settings
from app.schemas.agent import AskRequest
from app.services.agent import ask

CASES = Path(__file__).resolve().parents[1] / "eval" / "agent_testset.json"


def check(case: dict, result: dict) -> bool:
    used = {step["tool"] for step in result["steps"]}
    if result["status"] == "error" or result["warnings"]:
        return False
    if "expect_any_tool" in case:
        expected = set(case["expect_any_tool"])
        if not (used & expected if expected else not used):
            return False
    pattern = case.get("forbid_pattern")
    return not (pattern and re.search(pattern, result["answer"]))


def main() -> None:
    if settings.app_env == "prod":
        sys.exit("Không chạy eval trên PROD")
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    passed, tokens, cost = 0, 0, 0.0
    for case in cases:
        result = ask(AskRequest(question=case["question"]), "agent-eval")
        ok = check(case, result)
        passed += ok
        tokens += result["usage"]["prompt_tokens"] + result["usage"]["completion_tokens"]
        cost += result["usage"]["cost_usd"]
        print(f"[{'PASS' if ok else 'FAIL'}] {case['question']} -> {[s['tool'] for s in result['steps']]}")
    print(f"\n{passed}/{len(cases)} đạt · {tokens} token · ~${cost:.4f}")
    sys.exit(0 if passed == len(cases) else 1)


if __name__ == "__main__":
    main()
