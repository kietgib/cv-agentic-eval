"""SQS worker: kiểm thử hộp đen agent DEV qua HTTPS cho một case (luồng CV hoặc trợ lý)."""

import json
import os
import time
from pathlib import PurePosixPath

import boto3
from common import http, multipart_pdf, read_json, s3, table
from rubric import grade
from scoring import evaluate_case
from truth import build_checks, known_scores

GOLDEN_PREFIX = os.environ.get("GOLDEN_PREFIX", "golden/v1")
RETRY_DELAY_SECONDS = 60


# /auth/token giới hạn số lần đăng nhập, nên giữ token giữa các case trong cùng container
_tokens: dict[tuple[str, str], str] = {}


def connect() -> tuple[str, dict, dict]:
    """Trả về (base_url, header xác thực, header xác thực + JSON)."""
    base = os.environ["AGENT_URL"].rstrip("/")
    # Rào cách ly: không bao giờ bắn traffic eval vào PROD
    env = http("GET", f"{base}/health").get("env")
    if env != "dev":
        raise RuntimeError(f"AGENT_URL không phải môi trường dev (env={env})")

    key = (base, os.environ["AGENT_USERNAME"])
    if key not in _tokens:
        login = json.dumps({"username": key[1], "password": os.environ["AGENT_PASSWORD"]})
        _tokens[key] = http("POST", f"{base}/auth/token", headers={"Content-Type": "application/json"},
                            body=login.encode())["access_token"]
    auth = {"Authorization": f"Bearer {_tokens[key]}"}
    return base, auth, {**auth, "Content-Type": "application/json"}


def post_json(url: str, headers: dict, body: dict) -> dict:
    return http("POST", url, headers=headers, body=json.dumps(body).encode())


def ensure_jd(base: str, auth_json: dict) -> str:
    jd = read_json(f"{GOLDEN_PREFIX}/jd.json")
    post_json(f"{base}/jds", auth_json, jd)
    return jd["jd_id"]


def load_cv(base: str, auth: dict, s3_key: str, *, force: bool) -> tuple[str, dict]:
    """Upload (trùng nội dung thì trả về CV cũ) rồi parse."""
    pdf = s3().get_object(Bucket=os.environ["BUCKET_NAME"], Key=s3_key)["Body"].read()
    content_type, body = multipart_pdf(PurePosixPath(s3_key).name, pdf)
    cv_id = http("POST", f"{base}/cvs/upload", headers={**auth, "Content-Type": content_type},
                 body=body)["cv_id"]
    parsed = http("POST", f"{base}/cvs/{cv_id}/parse?force={str(force).lower()}", headers=auth)
    return cv_id, parsed


def screen(base: str, auth_json: dict, jd_id: str, cv_ids: list[str], *, force: bool) -> list[dict]:
    screened = post_json(f"{base}/screen", auth_json, {"jd_id": jd_id, "cv_ids": cv_ids, "force": force})
    if screened["errors"]:
        raise RuntimeError(f"/screen lỗi: {screened['errors'][0]['error']}")
    return screened["results"]


def run_case(case: dict) -> dict:
    """Bộ A. force=True để thay đổi prompt/parser của bản mới thực sự được kiểm thử."""
    base, auth, auth_json = connect()
    jd_id = ensure_jd(base, auth_json)
    cv_id, parsed = load_cv(base, auth, case["s3_key"], force=True)
    if parsed["parse_status"] != "parsed":
        return evaluate_case(case, parsed, None)
    return evaluate_case(case, parsed, screen(base, auth_json, jd_id, [cv_id], force=True)[0])


def _fill(text: str, values: dict[str, str]) -> str:
    for name, value in values.items():
        text = text.replace("{" + name + "}", value)
    return text


def run_agent_case(case: dict) -> dict:
    """Bộ B: chuẩn bị dữ liệu cố định của case, hỏi trợ lý, chấm câu trả lời."""
    base, auth, auth_json = connect()
    jd_id = ensure_jd(base, auth_json)
    setup = case.get("setup", {})
    values, cv_ids = {"jd": jd_id}, []
    for name in setup.get("cvs", []):
        cv_id, _ = load_cv(base, auth, f"{GOLDEN_PREFIX}/{name}.pdf", force=False)
        values[f"cv:{name}"] = cv_id
        cv_ids.append(cv_id)
    if setup.get("screen"):
        screen(base, auth_json, jd_id, cv_ids, force=False)

    filled = _fill_all(case, values)

    history: list[dict] = []
    for question in filled.get("history_questions", []):  # hội thoại nhiều lượt: chỉ chấm lượt cuối
        earlier = ask(base, auth_json, question, history)
        history += [{"role": "user", "content": question}, {"role": "assistant", "content": earlier["answer"][:4000]}]

    def get(path: str):
        return http("GET", base + path, headers=auth)

    ids = {name: values[f"cv:{name}"] for name in setup.get("cvs", [])}
    checks = [{"label": f"có \"{t}\"", "any": [t], "main": True} for t in filled.get("must_contain", [])]
    if filled.get("must_contain_any"):
        options = filled["must_contain_any"]
        checks.append({"label": "có một trong: " + ", ".join(options), "any": options, "main": True})
    checks += build_checks(case.get("truth", []), get, jd_id, ids)
    scores = known_scores(get, jd_id) if case.get("check_scores") else None

    started = time.monotonic()
    result = ask(base, auth_json, filled["question"], history)
    return grade(filled, result, checks, scores, time.monotonic() - started)


def _fill_all(value, values: dict[str, str]):
    """Thay {jd}, {cv:...} ở mọi chuỗi trong case."""
    if isinstance(value, str):
        return _fill(value, values)
    if isinstance(value, list):
        return [_fill_all(item, values) for item in value]
    if isinstance(value, dict):
        return {key: _fill_all(item, values) for key, item in value.items()}
    return value


def ask(base: str, auth_json: dict, question: str, history: list[dict]) -> dict:
    result = post_json(f"{base}/agent/ask", auth_json, {"question": question, "history": history})
    if result["status"] == "error":  # thường do rate limit của LLM: để SQS thử lại
        raise RuntimeError("/agent/ask không gọi được LLM")
    return result


def run_any(kind: str, case: dict) -> dict:
    try:
        return run_agent_case(case) if kind == "agent" else run_case(case)
    except RuntimeError as exc:
        if "HTTP 401" in str(exc):  # token hết hạn: đăng nhập lại ở lần thử sau
            _tokens.clear()
        raise


def handler(event, _context):
    for record in event["Records"]:  # BatchSize = 1
        message = json.loads(record["body"])
        try:
            outcome = run_any(message.get("kind", "cv"), message["case"])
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
            "sk": f"CASE#{outcome['cv_id']}",
            "outcome": json.dumps(outcome, ensure_ascii=False),
        })
