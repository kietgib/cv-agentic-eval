"""Lỗi nghiệp vụ. Tầng API đổi chúng thành HTTP status; thông điệp của NotFoundError được phép trả cho client."""


class NotFoundError(LookupError):
    """Không tìm thấy dữ liệu. Chỉ đặt thông điệp viết sẵn cho người dùng."""


class UpstreamError(RuntimeError):
    """Dịch vụ ngoài (LLM...) lỗi. Thông điệp chỉ để ghi log, không trả cho client."""


class InvalidDocumentError(ValueError):
    """File người dùng gửi không đọc được. Thông điệp được phép trả cho client."""
