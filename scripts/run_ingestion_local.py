"""Chạy thử pipeline trên một thư mục PDF (gọi LLM thật).

Dùng: uv run python -m scripts.run_ingestion_local <thư mục> [tên]
Golden PDF được sinh ở repo Evaluation Harness (cases/golden_pdfs).
"""

import sys
import time
from pathlib import Path

from app.processing.cv_analyzer import analyze_cv
from app.processing.pdf_extractor import extract_pdf_text
from app.processing.pii_masker import mask_pii

SLEEP_BETWEEN_FILES = 10.0
if len(sys.argv) < 2:
    raise SystemExit(__doc__)
filters = [arg.lower() for arg in sys.argv[2:]]
pdfs = sorted(Path(sys.argv[1]).glob("*.pdf"))
if filters:
    pdfs = [p for p in pdfs if any(f in p.name.lower() for f in filters)]

if not pdfs:
    print("Không tìm thấy file PDF khớp bộ lọc.")
    raise SystemExit(1)

for idx, pdf_path in enumerate(pdfs):
    ext = extract_pdf_text(pdf_path.read_bytes())
    if ext.is_likely_scanned:
        print(f"{pdf_path.name} -> SKIP (scanned)")
        continue

    try:
        result = analyze_cv(mask_pii(ext.text))
        print(
            f"{pdf_path.name} | loc={result.location} | exp={result.years_experience} "
            f"| skills={len(result.payload['skills'])} | pii_clean={result.pii_clean} "
            f"| leaks=({result.text_leaks}, {result.json_leaks})"
        )
    except Exception as exc:
        print(f"{pdf_path.name} | ERROR={exc}")

    if idx < len(pdfs) - 1:
        time.sleep(SLEEP_BETWEEN_FILES)
