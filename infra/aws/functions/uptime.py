"""Kiểm tra PROD còn sống. Chỉ đọc /health; lỗi thì ném exception để CloudWatch báo động."""

import os

from common import http


def handler(_event, _context):
    body = http("GET", os.environ["PROD_URL"].rstrip("/") + "/health", timeout=90)
    if body.get("status") != "ok":
        raise RuntimeError("PROD /health không ok")
