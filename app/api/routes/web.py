"""Phục vụ giao diện React đã build (app/web/dist). Đường dẫn của SPA đều trả index.html."""

import mimetypes
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse, HTMLResponse

DIST = Path(__file__).resolve().parents[2] / "web" / "dist"
NOT_BUILT = "<p>Giao diện chưa được build. Chạy: cd frontend &amp;&amp; npm ci &amp;&amp; npm run build</p>"

# Một số máy Windows khai báo sai kiểu của .js trong registry, khiến trình duyệt không chạy được module
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")

router = APIRouter(include_in_schema=False)


def _index():
    index = DIST / "index.html"
    return FileResponse(index) if index.is_file() else HTMLResponse(NOT_BUILT, status_code=503)


@router.get("/favicon.svg")
def favicon():
    icon = DIST / "favicon.svg"
    return FileResponse(icon, media_type="image/svg+xml") if icon.is_file() else HTMLResponse("", status_code=404)


@router.get("/")
@router.get("/jobs")
@router.get("/jobs/{path:path}")
@router.get("/policy")
@router.get("/hr")
@router.get("/hr/{path:path}")
def spa(path: str = ""):
    return _index()
