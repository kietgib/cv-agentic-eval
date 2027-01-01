"""Agent loop: LLM chọn công cụ -> chạy -> đưa kết quả lại, đến khi có câu trả lời.

Chốt chặn: số bước tối đa, ngân sách thời gian, chặn lặp cùng một lời gọi,
lỗi công cụ trả về cho LLM, và kiểm chứng cv_id trong câu trả lời.
"""

import logging
import re
import time
from dataclasses import dataclass, field

from app.agent import tools
from app.agent.memory import build_messages
from app.agent.prompts import AGENT_PROMPT
from app.infrastructure.llm_client import call_chat_with_tools

logger = logging.getLogger(__name__)

UUID_PATTERN = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)
MAX_CALLS_PER_STEP = 4
FINAL_HINT = (
    "Đã hết lượt dùng công cụ. Trả lời ngay bằng dữ liệu đã có, không gọi thêm công cụ, "
    "và nói rõ phần nào chưa kiểm tra được."
)


@dataclass
class AgentResult:
    answer: str
    status: str  # completed | step_limit | error
    steps: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


_TABLE_SEP_RE = re.compile(r"^\s*\|?(?:\s*:?-{2,}:?\s*\|)+\s*:?-{2,}:?\s*\|?\s*$")


def _clean_plain_text(text: str) -> str:
    """Loại bỏ ký tự Markdown thô và chuyển bảng |...| thành đoạn liệt kê dễ đọc."""
    cleaned = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    cleaned = cleaned.replace("**", "").replace("__", "").replace("`", "")

    out_lines: list[str] = []
    headers: list[str] | None = None
    lines = cleaned.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if "|" in line:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            # Nếu dòng kế tiếp là đường kẻ ---|---|--- thì dòng hiện tại là header bảng
            if i + 1 < len(lines) and _TABLE_SEP_RE.match(lines[i + 1]):
                headers = cells
                i += 2
                continue
            if _TABLE_SEP_RE.match(line):
                i += 1
                continue
            if len(cells) >= 2:
                if headers and len(headers) == len(cells):
                    first = cells[0]
                    details = ", ".join(
                        f"{h}: {v}" for h, v in zip(headers[1:], cells[1:], strict=True) if v and v != "-"
                    )
                    out_lines.append(f"- {first}: {details}" if details else f"- {first}")
                else:
                    out_lines.append("- " + ", ".join(c for c in cells if c and c != "-"))
                i += 1
                continue
        headers = None
        out_lines.append(line)
        i += 1

    return "\n".join(out_lines).strip()


def _assistant_message(message: dict) -> dict:
    """Chỉ gửi lại các trường chuẩn (một số nhà cung cấp trả thêm trường rồi lại từ chối nó)."""
    clean = {"role": "assistant", "content": message.get("content") or ""}
    if message.get("tool_calls"):
        clean["tool_calls"] = message["tool_calls"]
    return clean


def _ask(messages: list[dict], schemas: list[dict] | None, deadline: float) -> dict | None:
    """Gọi LLM, thử lại một lần (vd: model sinh tool call hỏng bị API trả 400)."""
    for attempt in range(2):
        try:
            return call_chat_with_tools(messages, schemas)
        except RuntimeError as exc:
            logger.warning("agent llm call failed attempt=%s error=%s", attempt + 1, exc)
            if time.monotonic() >= deadline:  # hết ngân sách thời gian thì không thử lại
                break
    return None


def run_agent(question: str, history: list[dict], max_steps: int, timeout_seconds: float) -> AgentResult:
    messages = build_messages(AGENT_PROMPT, history, question)
    schemas = tools.tool_schemas()
    deadline = time.monotonic() + timeout_seconds
    seen_calls: set[tuple[str, str]] = set()
    # cv_id được phép nhắc tới: người dùng nêu ra hoặc công cụ trả về
    known_ids = {m.lower() for item in messages[1:] for m in UUID_PATTERN.findall(item["content"])}
    steps: list[dict] = []

    for step in range(1, max_steps + 1):
        final_turn = step == max_steps or time.monotonic() >= deadline
        if final_turn:
            messages.append({"role": "system", "content": FINAL_HINT})
        message = _ask(messages, None if final_turn else schemas, deadline)
        if message is None:
            return AgentResult("Không gọi được LLM. Vui lòng thử lại sau.", "error", steps)

        calls = [] if final_turn else (message.get("tool_calls") or [])
        if not calls:
            raw_answer = (message.get("content") or "").strip() or "Chưa tạo được câu trả lời."
            answer = _clean_plain_text(raw_answer)
            unknown = sorted({m.lower() for m in UUID_PATTERN.findall(answer)} - known_ids)
            warnings = [f"cv_id không có trong dữ liệu đã tra cứu: {value}" for value in unknown]
            return AgentResult(answer, "step_limit" if final_turn else "completed", steps, warnings)

        messages.append(_assistant_message(message))
        for index, call in enumerate(calls):
            function = call.get("function") or {}  # model có thể sinh tool call thiếu trường
            name = function.get("name") or ""
            arguments = function.get("arguments") or "{}"
            started = time.monotonic()
            if index >= MAX_CALLS_PER_STEP:
                output, ok = "Error: quá nhiều lời gọi trong một bước, hãy gọi lại sau.", False
            elif (name, arguments) in seen_calls:
                output, ok = "Error: lời gọi này đã thực hiện rồi, hãy dùng kết quả trước đó.", False
            else:
                seen_calls.add((name, arguments))
                output, ok = tools.execute(name, arguments)
            known_ids.update(m.lower() for m in UUID_PATTERN.findall(output))
            steps.append(
                {
                    "step": step,
                    "tool": name,
                    "arguments": arguments[:500],
                    "ok": ok,
                    "duration_ms": int((time.monotonic() - started) * 1000),
                    "error": None if ok else output[:300],
                }
            )
            # Mỗi tool_call phải có đúng một tool message trả lời
            call_id = call.get("id") or f"call_{step}_{index}"
            messages.append({"role": "tool", "tool_call_id": call_id, "content": output})

    return AgentResult("Chưa hoàn thành trong số bước cho phép.", "step_limit", steps)
