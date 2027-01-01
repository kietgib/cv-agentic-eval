"""Đẩy golden set lên S3 cho eval harness.

Dùng: uv run python -m scripts.generate_golden_pdfs
      uv run python -m scripts.upload_golden   (cần EVAL_S3_BUCKET và AWS credentials)
"""

import json
import os
import sys
from pathlib import Path

import boto3
from dotenv import load_dotenv

PREFIX = "golden/v1"


def main() -> None:
    load_dotenv()
    bucket = os.environ.get("EVAL_S3_BUCKET")
    if not bucket:
        sys.exit("Thiếu EVAL_S3_BUCKET (output EvalBucketName của sam deploy)")
    manifest = json.loads(Path("cases/golden_manifest.json").read_text(encoding="utf-8"))
    pdfs = {case["s3_key"]: Path("cases/golden_pdfs") / Path(case["s3_key"]).name for case in manifest["cases"]}
    missing = [str(p) for p in pdfs.values() if not p.exists()]
    if missing:
        sys.exit(f"Chưa có PDF, hãy chạy scripts.generate_golden_pdfs trước: {missing}")

    s3 = boto3.client("s3", region_name=os.environ.get("AWS_REGION"))
    uploads = {
        **pdfs,
        f"{PREFIX}/manifest.json": Path("cases/golden_manifest.json"),
        f"{PREFIX}/jd.json": Path("cases/golden_jd.json"),
        f"{PREFIX}/agent_cases.json": Path("cases/agent_testset.json"),
    }
    for key, path in uploads.items():
        s3.upload_file(str(path), bucket, key)
        print("->", key)


if __name__ == "__main__":
    main()
