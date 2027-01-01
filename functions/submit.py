"""POST /runs: tạo một lượt eval, đẩy mỗi case (bộ A: golden CV, bộ B: câu hỏi trợ lý) thành một message SQS."""

import json
import os
import time
import uuid

import boto3
from common import authorized, json_body, read_json, response, table

GOLDEN_PREFIX = os.environ.get("GOLDEN_PREFIX", "golden/v1")


def handler(event, _context):
    if not authorized(event):
        return response(401, {"error": "unauthorized"})
    version = str(json_body(event).get("version", "")).strip()
    if not version:
        return response(400, {"error": "thiếu version"})

    cases = [("cv", c) for c in read_json(f"{GOLDEN_PREFIX}/manifest.json")["cases"]]
    cases += [("agent", c) for c in read_json(f"{GOLDEN_PREFIX}/agent_cases.json")]
    run_id = uuid.uuid4().hex
    db = table()
    db.put_item(Item={"pk": f"RUN#{run_id}", "sk": "META", "version": version,
                      "total": len(cases), "created_at": int(time.time())})
    db.put_item(Item={"pk": f"VERSION#{version}", "sk": "LATEST", "run_id": run_id})

    sqs = boto3.client("sqs")
    for kind, case in cases:
        sqs.send_message(
            QueueUrl=os.environ["QUEUE_URL"],
            MessageBody=json.dumps({"run_id": run_id, "kind": kind, "case": case}, ensure_ascii=False),
        )
    return response(202, {"run_id": run_id, "total": len(cases)})
