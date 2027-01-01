"""Cửa sổ trượt cho hội thoại.

API không giữ trạng thái: client gửi kèm lịch sử, server chỉ lấy các lượt gần nhất.
Chỉ giữ câu hỏi và câu trả lời (không giữ tool message) nên không bao giờ cắt đứt cặp tool_call/tool.
"""

MAX_HISTORY_MESSAGES = 6


def build_messages(system_prompt: str, history: list[dict], question: str) -> list[dict]:
    recent = [
        {"role": item["role"], "content": item["content"]}
        for item in history[-MAX_HISTORY_MESSAGES:]
        if item["role"] in ("user", "assistant")
    ]
    return [{"role": "system", "content": system_prompt}, *recent, {"role": "user", "content": question}]
