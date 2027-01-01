"""Phần dùng chung của các Lambda. Chỉ dùng stdlib + boto3 (có sẵn trên Lambda)."""

import hmac
import json
import os
import urllib.error
import urllib.request
import uuid

import boto3


def table():
    return boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def s3():
    return boto3.client("s3")


def read_json(key: str) -> dict:
    body = s3().get_object(Bucket=os.environ["BUCKET_NAME"], Key=key)["Body"].read()
    return json.loads(body)


def response(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(_envelope(status, body), ensure_ascii=False),
    }


def _envelope(status: int, body: dict) -> dict:
    """Cùng khuôn response với API chính (app/api/responses.py)."""
    if status < 400:
        return {"success": True, "code": "OK", "message": "Thành công", "data": body}
    codes = {400: "BAD_REQUEST", 401: "UNAUTHORIZED", 404: "NOT_FOUND", 409: "CONFLICT"}
    return {"success": False, "code": codes.get(status, "ERROR"), "message": body["error"], "data": None}


def json_body(event: dict) -> dict:
    """Body không phải JSON object thì coi như rỗng, để handler trả 400/409 thay vì sập."""
    try:
        body = json.loads(event.get("body") or "{}")
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def authorized(event: dict) -> bool:
    given = (event.get("headers") or {}).get("x-eval-token", "")
    return hmac.compare_digest(given.encode(), os.environ["EVAL_TOKEN"].encode())


def http(method: str, url: str, *, headers: dict | None = None, body: bytes | None = None, timeout: int = 120):
    request = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            return json.loads(resp.read())["data"]
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"{method} {url.split('?')[0]} -> HTTP {exc.code}") from exc


def multipart_pdf(filename: str, content: bytes) -> tuple[str, bytes]:
    boundary = uuid.uuid4().hex
    head = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        "Content-Type: application/pdf\r\n\r\n"
    ).encode()
    return f"multipart/form-data; boundary={boundary}", head + content + f"\r\n--{boundary}--\r\n".encode()
