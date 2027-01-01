import re
import unicodedata
from dataclasses import dataclass

import pymupdf

from app.core.errors import InvalidDocumentError

MIN_TEXT_CHARS = 80


@dataclass(frozen=True)
class PDFExtractionResult:
    text: str
    page_count: int
    has_embedded_images: bool
    is_likely_scanned: bool


def extract_pdf_text(pdf_bytes: bytes) -> PDFExtractionResult:
    """File hỏng hoặc đặt mật khẩu thì raise InvalidDocumentError."""
    try:
        return _extract(pdf_bytes)
    except (RuntimeError, ValueError) as exc:  # FileDataError của pymupdf là RuntimeError
        raise InvalidDocumentError("File PDF bị hỏng hoặc có mật khẩu, không đọc được") from exc


def _extract(pdf_bytes: bytes) -> PDFExtractionResult:
    """Trích xuất văn bản giữ cấu trúc khối/dòng, tự bỏ ảnh nhúng (ảnh đại diện)."""
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        page_texts: list[str] = []
        has_images = False

        for page_idx, page in enumerate(doc, start=1):
            if page.get_images():
                has_images = True

            # Chỉ lấy block văn bản (type == 0), giữ nguyên thứ tự khối và xuống dòng
            blocks = [b for b in page.get_text("blocks") if b[6] == 0 and b[4].strip()]
            cleaned_blocks = []
            for block in blocks:
                raw_block = unicodedata.normalize("NFC", block[4])
                lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw_block.splitlines()]
                lines = [line for line in lines if line]
                if lines:
                    cleaned_blocks.append("\n".join(lines))

            page_body = "\n\n".join(cleaned_blocks)
            if page_body:
                prefix = f"=== PAGE {page_idx} ===\n" if len(doc) > 1 else ""
                page_texts.append(f"{prefix}{page_body}")

        full_text = "\n\n".join(page_texts).strip()
        return PDFExtractionResult(
            text=full_text,
            page_count=len(doc),
            has_embedded_images=has_images,
            is_likely_scanned=len(full_text) < MIN_TEXT_CHARS,
        )
