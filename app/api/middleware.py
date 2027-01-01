"""Gắn request_id cho mỗi request, ghi log truy cập và chặn lỗi không lường trước."""

import logging
import time
import uuid

from starlette.datastructures import MutableHeaders

from app.api.error_handlers import INTERNAL_MESSAGE
from app.api.responses import error_response
from app.core.logging import request_id_var

logger = logging.getLogger(__name__)


class RequestContextMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        request_id = uuid.uuid4().hex[:12]  # server tự sinh, không tin giá trị client gửi
        token = request_id_var.set(request_id)
        started = time.monotonic()
        status = 500
        sent = False

        async def send_with_id(message):
            nonlocal status, sent
            if message["type"] == "http.response.start":
                status, sent = message["status"], True
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception:
            logger.exception("unhandled error method=%s path=%s", scope["method"], scope["path"])
            if sent:  # đã gửi một phần response thì không thể thay bằng response lỗi
                raise
            await error_response(500, INTERNAL_MESSAGE)(scope, receive, send_with_id)
        finally:
            # Không log query string và body: có thể chứa thông tin cá nhân
            logger.info(
                "%s %s -> %s %dms", scope["method"], scope["path"], status, (time.monotonic() - started) * 1000
            )
            request_id_var.reset(token)
