"""Báo cáo HTML một file, tự chứa. Mọi nội dung từ agent đều được escape."""

from html import escape

from rubric import CRITERIA

STYLE = """body{font:14px/1.5 system-ui,sans-serif;max-width:1000px;margin:24px auto;padding:0 16px;color:#1f2328}
table{border-collapse:collapse;width:100%;margin:8px 0}td,th{border:1px solid #d0d7de;padding:4px 8px;text-align:left;
vertical-align:top}th{background:#f6f8fa}.ok{color:#1a7f37}.bad{color:#cf222e}details{border:1px solid #d0d7de;
border-radius:8px;padding:8px 12px;margin:8px 0}summary{cursor:pointer}pre{white-space:pre-wrap;background:#f6f8fa;
padding:8px;border-radius:6px}"""


def _e(value) -> str:
    return escape(str(value))


def _table(head: list[str], rows: list[list]) -> str:
    cells = "".join(f"<th>{_e(h)}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{_e(c)}</td>" for c in row) + "</tr>" for row in rows)
    return f"<table><tr>{cells}</tr>{body}</table>"


def _verdict(ok: bool) -> str:
    return f'<b class="{"ok" if ok else "bad"}">{"ĐẠT" if ok else "KHÔNG ĐẠT"}</b>'


def _agent_case(o: dict) -> str:
    rows = [[CRITERIA[k][0], f"{c['points']:g}/{c['max']}", c["note"]] for k, c in o["criteria"].items()]
    steps = [[i, s["tool"], s["arguments"], "ok" if s["ok"] else "lỗi"] for i, s in enumerate(o["steps"], 1)]
    hard = f'<p class="bad">Loại thẳng: {_e("; ".join(o["hard_fail"]))}</p>' if o["hard_fail"] else ""
    return (
        f"<details{'' if o['passed'] else ' open'}><summary>{_verdict(o['passed'])} {o['score']:g} điểm · "
        f"{_e(o['cv_id'])} · {_e(o['question'])}</summary>{hard}<pre>{_e(o['answer'])}</pre>"
        f"{_table(['#', 'Công cụ', 'Tham số', 'Kết quả'], steps) if steps else '<p>Không gọi công cụ.</p>'}"
        f"{_table(['Tiêu chí', 'Điểm', 'Ghi chú'], rows)}</details>"
    )


def render(report: dict) -> str:
    cases = report.get("cases", [])
    cv = [o for o in cases if o.get("kind") != "agent"]
    agent = [o for o in cases if o.get("kind") == "agent"]
    parts = [f"<h1>Kết quả đánh giá: {_verdict(report['gate_passed'])}</h1>"]
    if report.get("errors"):
        parts.append(f'<p class="bad">Case không chạy được: {_e(", ".join(report["errors"]))}</p>')
    if agent:
        s = report["agent"]
        parts.append(
            f"<h2>Trợ lý: {s['average_score']:g}/100 (ngưỡng {s['threshold']:g})</h2>"
            f"<p>{s['pass_share']:.0%} câu đạt từ 80 điểm · {len(s['hard_failed'])} câu bị loại thẳng · "
            f"{s['avg_seconds']:g} giây và {s['avg_tokens']} token mỗi câu</p>"
            + _table(["Tiêu chí", "Đạt (%)"], list(s["by_criterion"].items()))
            + _table(["Nhóm", "Điểm trung bình"], list(s["by_group"].items()))
            + "".join(_agent_case(o) for o in sorted(agent, key=lambda o: o["score"]))
        )
    if cv:
        rows = [
            [o["cv_id"], "ĐẠT" if o["passed"] else "TRƯỢT", o.get("total_score"), o.get("band", "-"),
             "đúng" if o.get("hard_filter_ok") else "sai", "sạch" if o["pii_ok"] else "LỘ"]
            for o in cv
        ]
        parts.append(
            f"<h2>Luồng CV: {report['pass_rate']:.0%} case đạt</h2>"
            + _table(["CV", "Kết quả", "Điểm", "Nhóm", "Lọc cứng", "PII"], rows)
        )
    return (f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>Báo cáo eval</title>'
            f"<style>{STYLE}</style>{''.join(parts)}</html>")
