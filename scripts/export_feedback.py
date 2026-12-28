"""Xuất các ca HR báo ghép sai (PROD) thành CV giả lập để người duyệt trước khi thêm vào golden set.

Chạy với .env trỏ vào DB PROD: uv run python -m scripts.export_feedback
"""

import json
from pathlib import Path

from app.infrastructure.llm_client import call_chat_completions
from app.processing.pii_masker import find_pii_leaks, mask_pii
from app.processing.prompts import SYNTHETIC_REWRITE_PROMPT
from app.repositories import feedback_repository

OUT_DIR = Path("eval/feedback_inbox")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for case in feedback_repository.pending_bad_matches():
        masked = mask_pii(case["masked_text"]).masked_text
        raw = call_chat_completions(
            [
                {"role": "system", "content": SYNTHETIC_REWRITE_PROMPT},
                {"role": "user", "content": masked},
            ]
        )
        cv_text = json.loads(raw)["cv_text"]
        if find_pii_leaks(cv_text):
            print(f"Bỏ qua {case['id']}: bản viết lại còn dấu hiệu PII")
            continue
        # Không xuất ghi chú của HR: là văn bản tự do, có thể chứa thông tin cá nhân
        draft = {"jd_id": case["jd_code"], "cv_text": cv_text, "needs_human_review": True}
        path = OUT_DIR / f"feedback_{case['id']}.json"
        path.write_text(json.dumps(draft, ensure_ascii=False, indent=2), encoding="utf-8")
        feedback_repository.mark_exported(case["id"])
        print("Đã tạo", path)


if __name__ == "__main__":
    main()
