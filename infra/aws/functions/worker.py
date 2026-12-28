"""SQS worker: kiểm thử hộp đen agent DEV qua HTTPS cho một golden case."""

import json
import os
from pathlib import PurePosixPath

import boto3
from common import http, multipart_pdf, read_json, s3, table
from scoring import evaluate_case

GOLDEN_PREFIX = os.environ.get("GOLDEN_PREFIX", "golden/v1")
RETRY_DELAY_SECONDS = 60


def run_case(case: dict) -> dict:
    base = os.environ["AGENT_URL"].rstrip("/")
    # Rào cách ly: không bao giờ bắn traffic eval vào PROD
    env = http("GET", f"{base}/health").get("env")
    if env != "dev":
        raise RuntimeError(f"AGENT_URL không phải môi trường dev (env={env})")

    login = json.dumps({"username": os.environ["AGENT_USERNAME"], "password": os.environ["AGENT_PASSWORD"]})
    token = http("POST", f"{base}/auth/token", headers={"Content-Type": "application/json"},
                 body=login.encode())["access_token"]
    auth = {"Authorization": f"Bearer {token}"}
    auth_json = {**auth, "Content-Type": "application/json"}

    jd = read_json(f"{GOLDEN_PREFIX}/jd.json")
    http("POST", f"{base}/jds", headers=auth_json, body=json.dumps(jd).encode())

    pdf = s3().get_object(Bucket=os.environ["BUCKET_NAME"], Key=case["s3_key"])["Body"].read()
    content_type, body = multipart_pdf(PurePosixPath(case["s3_key"]).name, pdf)
    cv_id = http("POST", f"{base}/cvs/upload", headers={**auth, "Content-Type": content_type},
                 body=body)["cv_id"]
    # force=true để thay đổi prompt/parser của bản mới thực sự được kiểm thử
    parsed = http("POST", f"{base}/cvs/{cv_id}/parse?force=true", headers=auth)
    if parsed["parse_status"] != "parsed":
        return evaluate_case(case, parsed, None)

    request = {"jd_id": jd["jd_id"], "cv_ids": [cv_id], "force": True}
    screened = http("POST", f"{base}/screen", headers=auth_json, body=json.dumps(request).encode())
    if screened["errors"]:
        raise RuntimeError(f"/screen lỗi: {screened['errors'][0]['error']}")
    return evaluate_case(case, parsed, screened["results"][0])


def handler(event, _context):
    for record in event["Records"]:  # BatchSize = 1
        message = json.loads(record["body"])
        try:
            outcome = run_case(message["case"])
        except Exception:
            # Thử lại sớm (thường do rate limit hoặc cold start) thay vì chờ hết visibility timeout
            boto3.client("sqs").change_message_visibility(
                QueueUrl=os.environ["QUEUE_URL"],
                ReceiptHandle=record["receiptHandle"],
                VisibilityTimeout=RETRY_DELAY_SECONDS,
            )
            raise
        table().put_item(Item={
            "pk": f"RUN#{message['run_id']}",
            "sk": f"CASE#{message['case']['cv_id']}",
            "outcome": json.dumps(outcome, ensure_ascii=False),
        })
