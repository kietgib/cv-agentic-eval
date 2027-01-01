"""Đổi mọi lỗi thành response chung. Chi tiết kỹ thuật chỉ nằm trong log của server."""

import logging

import psycopg
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

from app.api.responses import error_response
from app.core.errors import InvalidDocumentError, NotFoundError, UpstreamError

logger = logging.getLogger(__name__)

INTERNAL_MESSAGE = "Đã có lỗi xảy ra, vui lòng thử lại sau"
UPSTREAM_MESSAGE = "Dịch vụ xử lý tạm thời không khả dụng, vui lòng thử lại sau"
UNAVAILABLE_MESSAGE = "Hệ thống tạm thời không khả dụng, vui lòng thử lại sau"
# Thông điệp mặc định (tiếng Anh) của router khi sai đường dẫn hoặc sai method
ROUTER_MESSAGES = {"Not Found": "Không tìm thấy đường dẫn", "Method Not Allowed": "Phương thức không được hỗ trợ"}


async def _http_error(request: Request, exc: HTTPException):
    if exc.status_code >= 500:
        logger.error("http error status=%s detail=%s", exc.status_code, exc.detail)
        message = INTERNAL_MESSAGE
    else:
        message = ROUTER_MESSAGES.get(exc.detail, str(exc.detail))
    return error_response(exc.status_code, message, headers=exc.headers)


async def _validation_error(request: Request, exc: RequestValidationError):
    # Không trả (và không log) giá trị người dùng đã gửi: có thể là mật khẩu hoặc thông tin cá nhân
    errors = [
        {"field": ".".join(str(part) for part in item["loc"][1:]) or str(item["loc"][0]), "message": item["msg"]}
        for item in exc.errors()
    ]
    logger.info("validation failed path=%s fields=%s", request.url.path, [e["field"] for e in errors])
    return error_response(422, "Dữ liệu gửi lên không hợp lệ", errors=errors)


async def _not_found(request: Request, exc: NotFoundError):
    return error_response(404, str(exc))


async def _invalid_document(request: Request, exc: InvalidDocumentError):
    return error_response(400, str(exc))


async def _upstream_error(request: Request, exc: Exception):
    logger.error("upstream error path=%s", request.url.path, exc_info=exc)
    return error_response(502, UPSTREAM_MESSAGE)


async def _database_error(request: Request, exc: psycopg.OperationalError):
    logger.error("database unavailable path=%s", request.url.path, exc_info=exc)
    return error_response(503, UNAVAILABLE_MESSAGE)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(HTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(NotFoundError, _not_found)
    app.add_exception_handler(InvalidDocumentError, _invalid_document)
    # LLM và object storage (R2) đều là dịch vụ ngoài: trả 502
    for upstream in (UpstreamError, ClientError, BotoCoreError):
        app.add_exception_handler(upstream, _upstream_error)
    app.add_exception_handler(psycopg.OperationalError, _database_error)
    # Lỗi không lường trước được bắt ở RequestContextMiddleware
