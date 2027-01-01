"""Khuôn response chung của API.

Thành công: {"success": true,  "code": "OK", "message": ..., "data": ..., "request_id": ...}
Thất bại:   {"success": false, "code": "NOT_FOUND", "message": ..., "data": null, "request_id": ...}
Lỗi dữ liệu gửi lên (422) có thêm "errors": [{"field", "message"}].
"""

from typing import Any

from fastapi.responses import JSONResponse

from app.core.logging import request_id_var

ERROR_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    413: "PAYLOAD_TOO_LARGE",
    422: "VALIDATION_ERROR",
    429: "TOO_MANY_REQUESTS",
    500: "INTERNAL_ERROR",
    502: "UPSTREAM_ERROR",
    503: "SERVICE_UNAVAILABLE",
}


class EnvelopeResponse(JSONResponse):
    """Response mặc định của app: router chỉ trả dữ liệu, lớp này gói lại."""

    def render(self, content: Any) -> bytes:
        return super().render(
            {
                "success": True,
                "code": "OK",
                "message": "Thành công",
                "data": content,
                "request_id": request_id_var.get(),
            }
        )


def error_response(
    status_code: int, message: str, errors: list[dict] | None = None, headers: dict | None = None
) -> JSONResponse:
    body = {
        "success": False,
        "code": ERROR_CODES.get(status_code, "ERROR"),
        "message": message,
        "data": None,
        "request_id": request_id_var.get(),
    }
    if errors:
        body["errors"] = errors
    return JSONResponse(body, status_code=status_code, headers=headers)
