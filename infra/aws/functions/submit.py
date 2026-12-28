"""POST /runs: tạo một lượt eval, đẩy mỗi golden case thành một message SQS."""

import json
import os
import time
import uuid

import boto3
from common import authorized, read_json, response, table

GOLDEN_PREFIX = os.environ.get("GOLDEN_PREFIX", "golden/v1")


def handler(event, _context):
    if not authorized(event):
        return response(401, {"error": "unauthorized"})
    version = str(json.loads(event.get("body") or "{}").get("version", "")).strip()
    if not version:
        return response(400, {"error": "thiếu version"})

    cases = read_json(f"{GOLDEN_PREFIX}/manifest.json")["cases"]
    run_id = uuid.uuid4().hex
    db = table()
    db.put_item(Item={"pk": f"RUN#{run_id}", "sk": "META", "version": version,
                      "total": len(cases), "created_at": int(time.time())})
    db.put_item(Item={"pk": f"VERSION#{version}", "sk": "LATEST", "run_id": run_id})

    sqs = boto3.client("sqs")
    for case in cases:
        sqs.send_message(
            QueueUrl=os.environ["QUEUE_URL"],
            MessageBody=json.dumps({"run_id": run_id, "case": case}, ensure_ascii=False),
        )
    return response(202, {"run_id": run_id, "total": len(cases)})
