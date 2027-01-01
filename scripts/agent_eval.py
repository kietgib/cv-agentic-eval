"""Chạy toàn bộ evaluation harness từ máy này, không cần AWS. Dùng đúng code của Lambda worker.

Gọi agent qua HTTP (server DEV trên máy hoặc agent-dev), LLM thật.
Đăng nhập bằng AGENT_USERNAME/AGENT_PASSWORD trong .env.

  uv run python -m scripts.generate_golden_pdfs
  uv run python -m scripts.agent_eval                          # cả hai bộ, http://localhost:8000
  uv run python -m scripts.agent_eval --suite agent --limit 3  # thử nhanh
  uv run python -m scripts.agent_eval --url https://agent-dev-....onrender.com
"""

import argparse
import io
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, str(Path("functions")))

import worker  # noqa: E402
from report_html import render  # noqa: E402
from scoring import gate  # noqa: E402

PDF_DIR = Path("cases/golden_pdfs")
OUT_DIR = Path("out")
BASELINE = Path("baseline.json")
FILES = {"manifest.json": "cases/golden_manifest.json", "jd.json": "cases/golden_jd.json",
         "agent_cases.json": "cases/agent_testset.json"}


def read_json(key: str):
    return json.loads(Path(FILES[Path(key).name]).read_text(encoding="utf-8"))


class LocalS3:
    def get_object(self, Key: str, **_):
        return {"Body": io.BytesIO((PDF_DIR / Path(Key).name).read_bytes())}


def load_cases(suite: str, limit: int | None) -> list[tuple[str, dict]]:
    cases = []
    if suite in ("all", "cv"):
        cases += [("cv", c) for c in read_json("manifest.json")["cases"][:limit]]
    if suite in ("all", "agent"):
        cases += [("agent", c) for c in read_json("agent_cases.json")[:limit]]
    return cases


def run(cases: list[tuple[str, dict]], retry_delay: float = 30) -> tuple[list[dict], list[str]]:
    outcomes, errors = [], []
    for kind, case in cases:
        name = case.get("id") or case["cv_id"]
        for attempt in (1, 2):
            try:
                outcome = worker.run_any(kind, case)
            except Exception as exc:
                if attempt == 1:
                    time.sleep(retry_delay)
                    continue
                errors.append(name)
                print(f"LỖI    {name}: {exc}")
                break
            outcomes.append(outcome)
            if kind == "agent":
                tools = ", ".join(s["tool"] for s in outcome["steps"]) or "không"
                detail = f"{outcome['score']:g}/100, công cụ: {tools}"
            else:
                detail = f"điểm CV {outcome.get('total_score')}"
            print(f"{'ĐẠT  ' if outcome['passed'] else 'TRƯỢT'}  {name}: {detail}")
            break
    return outcomes, errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy evaluation harness không cần AWS")
    parser.add_argument("--url", help="mặc định: AGENT_URL trong .env hoặc http://localhost:8000")
    parser.add_argument("--suite", choices=("all", "cv", "agent"), default="all")
    parser.add_argument("--limit", type=int, help="chỉ chạy N case đầu của mỗi bộ")
    parser.add_argument("--save-baseline", action="store_true", help="lưu kết quả lần này làm mốc so sánh")
    args = parser.parse_args()

    load_dotenv()
    missing = [name for name in ("AGENT_USERNAME", "AGENT_PASSWORD") if not os.environ.get(name)]
    if missing:
        sys.exit(f"Thiếu {', '.join(missing)} trong .env (xem .env.example)")
    os.environ.update(
        AGENT_URL=args.url or os.environ.get("AGENT_URL") or "http://localhost:8000",
        BUCKET_NAME="local",
    )
    worker.read_json, worker.s3 = read_json, LocalS3
    if not any(PDF_DIR.glob("*.pdf")):
        sys.exit("Chưa có golden PDF: chạy uv run python -m scripts.generate_golden_pdfs")

    outcomes, errors = run(load_cases(args.suite, args.limit))
    baseline = json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else {}
    report = gate(outcomes, baseline.get("pass_rate"), 0.7, 1, baseline.get("agent_average"))
    report["gate_passed"] = report["gate_passed"] and not errors
    full = {**report, "errors": errors, "cases": outcomes}
    OUT_DIR.mkdir(exist_ok=True)
    OUT_DIR.joinpath("eval_report.json").write_text(json.dumps(full, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_DIR.joinpath("eval_report.html").write_text(render(full), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    ok = report["gate_passed"]
    print(f"KẾT QUẢ: {'ĐẠT' if ok else 'KHÔNG ĐẠT'}. Mở báo cáo: {OUT_DIR / 'eval_report.html'}")
    if args.save_baseline:
        if errors or args.limit or args.suite != "all":
            print("Không lưu baseline: cần chạy đủ cả hai bộ và không có case lỗi")
        else:
            saved = {"pass_rate": report["pass_rate"], "agent_average": report["agent"]["average_score"]}
            BASELINE.write_text(json.dumps(saved, indent=2), encoding="utf-8")
            print(f"Đã lưu baseline vào {BASELINE}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
