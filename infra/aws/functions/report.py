"""GET /runs/{run_id}: tổng hợp và chấm gate. POST /baseline: đặt bản đã phát hành làm mốc."""

import json
import os

from boto3.dynamodb.conditions import Key
from common import authorized, response, s3, table
from scoring import summarize


def build_report(run_id: str) -> dict | None:
    db = table()
    items = db.query(KeyConditionExpression=Key("pk").eq(f"RUN#{run_id}"))["Items"]
    meta = next((i for i in items if i["sk"] == "META"), None)
    if not meta:
        return None
    outcomes = [json.loads(i["outcome"]) for i in items if i["sk"].startswith("CASE#")]
    if len(outcomes) < int(meta["total"]):
        return {"status": "running", "done": len(outcomes), "total": int(meta["total"])}

    baseline = db.get_item(Key={"pk": "BASELINE", "sk": "CURRENT"}).get("Item")
    summary = summarize(
        outcomes,
        float(baseline["pass_rate"]) if baseline else None,
        float(os.environ.get("MIN_PASS_RATE", "0.7")),
    )
    return {"status": "complete", "run_id": run_id, "version": meta["version"],
            **summary, "cases": outcomes}


def _promote(event: dict) -> dict:
    version = str(json.loads(event.get("body") or "{}").get("version", ""))
    latest = table().get_item(Key={"pk": f"VERSION#{version}", "sk": "LATEST"}).get("Item")
    report = build_report(latest["run_id"]) if latest else None
    if not report or report["status"] != "complete" or not report["gate_passed"]:
        return response(409, {"error": "version này chưa có lượt eval đạt"})
    table().put_item(Item={"pk": "BASELINE", "sk": "CURRENT", "version": version,
                           "pass_rate": str(report["pass_rate"]), "run_id": report["run_id"]})
    return response(200, {"baseline": version, "pass_rate": report["pass_rate"]})


def handler(event, _context):
    if not authorized(event):
        return response(401, {"error": "unauthorized"})
    if event["routeKey"] == "POST /baseline":
        return _promote(event)

    report = build_report(event["pathParameters"]["run_id"])
    if report is None:
        return response(404, {"error": "không có run này"})
    if report["status"] == "complete":
        s3().put_object(
            Bucket=os.environ["BUCKET_NAME"],
            Key=f"reports/{report['run_id']}.json",
            Body=json.dumps(report, ensure_ascii=False, indent=2).encode(),
            ContentType="application/json",
        )
    return response(200, report)
