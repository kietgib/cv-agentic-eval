"""Dùng trong GitHub Actions (chỉ stdlib).

  python scripts/ci_eval.py gate     chờ DEV lên đúng commit, chạy eval, fail nếu không đạt
  python scripts/ci_eval.py promote  đặt commit vừa phát hành làm baseline
"""

import json
import os
import sys
import time
import urllib.request

DEPLOY_TIMEOUT = 20 * 60
EVAL_TIMEOUT = 45 * 60


def call(url: str, body: dict | None = None) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"x-eval-token": os.environ["EVAL_TOKEN"], "content-type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=90) as resp:
        return json.loads(resp.read())["data"]


def wait_for(description: str, timeout: int, probe):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            result = probe()
            if result:
                return result
        except OSError as exc:
            print(f"{description}: {exc}")
        time.sleep(20)
    sys.exit(f"Quá thời gian chờ: {description}")


def main() -> None:
    api = os.environ["EVAL_API_URL"].rstrip("/")
    sha = os.environ["GIT_SHA"]

    if sys.argv[1] == "promote":
        print(call(f"{api}/baseline", {"version": sha}))
        return

    dev = os.environ["DEV_URL"].rstrip("/")
    wait_for("DEV deploy", DEPLOY_TIMEOUT, lambda: call(f"{dev}/health").get("commit") == sha)
    run_id = call(f"{api}/runs", {"version": sha})["run_id"]

    def finished():
        report = call(f"{api}/runs/{run_id}")
        print(report.get("status"), report.get("done", ""))
        return report if report["status"] == "complete" else None

    report = wait_for("eval", EVAL_TIMEOUT, finished)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["gate_passed"]:
        sys.exit("Quality gate KHÔNG đạt")


if __name__ == "__main__":
    main()
