"""Điểm khởi chạy: tạo app và gắn router. Chạy: uvicorn app.main:app"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.error_handlers import register_error_handlers
from app.api.middleware import RequestContextMiddleware
from app.api.responses import EnvelopeResponse
from app.api.routes import agent, applications, auth, cvs, eval, health, jds, public, screening, web
from app.core.config import settings
from app.core.logging import setup_logging

setup_logging()
# PROD không công khai tài liệu API
docs = {"docs_url": None, "redoc_url": None, "openapi_url": None} if settings.app_env == "prod" else {}
app = FastAPI(title="CV Screening API", version="0.7.0", default_response_class=EnvelopeResponse, **docs)
register_error_handlers(app)
app.add_middleware(RequestContextMiddleware)
app.include_router(health.router)
app.include_router(agent.router)
app.include_router(auth.router)
app.include_router(cvs.router)
app.include_router(jds.router)
app.include_router(screening.router)
app.include_router(applications.router)
app.include_router(eval.router)
app.include_router(public.router)
app.include_router(web.router)
app.mount("/assets", StaticFiles(directory=web.DIST / "assets", check_dir=False), name="assets")
app.mount("/images", StaticFiles(directory=web.DIST / "images", check_dir=False), name="images")
