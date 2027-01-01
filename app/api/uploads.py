"""Đọc file PDF người dùng tải lên: giới hạn dung lượng và kiểm tra chữ ký file."""

from fastapi import HTTPException, UploadFile

MAX_PDF_BYTES = 10 * 1024 * 1024  # 10 MB


def read_pdf(file: UploadFile) -> bytes:
    content = file.file.read(MAX_PDF_BYTES + 1)
    if len(content) > MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="File vượt quá giới hạn 10 MB")
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Chỉ chấp nhận file PDF hợp lệ")
    return content
