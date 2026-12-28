import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { api } from "../api";
import { Notice, useAction } from "../ui";

const UUID = /([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})/i;
const EXAMPLES = ["Có những vị trí nào đang mở?", "Ai đã nộp đơn và ai phù hợp nhất?", "Thống kê hồ sơ theo vị trí"];

// Đổi cv_id trong câu trả lời thành liên kết tới hồ sơ
const Answer = ({ text }) =>
  text.split(UUID).map((part, i) =>
    i % 2 ? <Link key={i} to={`/hr/candidates/${part}`}>hồ sơ {part.slice(0, 8)}</Link> : part);

export default function Assistant() {
  const [turns, setTurns] = useState([]);
  const [question, setQuestion] = useState("");
  const { busy, message, run } = useAction();
  const location = useLocation();
  const navigate = useNavigate();
  const started = useRef(false);

  const ask = (text) => run(async () => {
    const history = turns.slice(-3).flatMap((t) => [
      { role: "user", content: t.question },
      { role: "assistant", content: t.answer.slice(0, 4000) },
    ]);
    const data = await api("/agent/ask", { method: "POST", json: { question: text, history } });
    setTurns((old) => [...old, { question: text, ...data }]);
    setQuestion("");
  });

  useEffect(() => {
    const initial = location.state?.question;
    if (initial && !started.current) {
      started.current = true;
      navigate(".", { replace: true, state: null });
      setQuestion(initial);
      ask(initial);
    }
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <>
      <div className="heading">
        <h1>Trợ lý tuyển dụng</h1>
        <button className="ghost" disabled={busy || !turns.length} onClick={() => setTurns([])}>Cuộc trò chuyện mới</button>
      </div>
      {!turns.length && (
        <div className="row">{EXAMPLES.map((e) => <button key={e} className="ghost" disabled={busy} onClick={() => ask(e)}>{e}</button>)}</div>
      )}
      {turns.map((t, i) => (
        <div key={i}>
          <p className="bubble me">{t.question}</p>
          <div className="bubble">
            <p className="pre"><Answer text={t.answer} /></p>
            {t.warnings.map((w) => <p className="notice error" key={w}>{w}</p>)}
            <details>
              <summary>{t.steps.length} công cụ · {t.usage.prompt_tokens + t.usage.completion_tokens} token</summary>
              <ol>{t.steps.map((s, x) => <li key={x}><code>{s.tool}({s.arguments})</code> {s.ok ? "✓" : `✗ ${s.error}`}</li>)}</ol>
            </details>
          </div>
        </div>
      ))}
      {busy && <p className="muted">Trợ lý đang tra cứu…</p>}
      <Notice message={message} />
      <form className="card row ask" onSubmit={(e) => { e.preventDefault(); ask(question.trim()); }}>
        <input value={question} onChange={(e) => setQuestion(e.target.value)} required maxLength={1000} placeholder="Hỏi về vị trí, ứng viên, điểm số…" />
        <button disabled={busy || !question.trim()}>Gửi</button>
      </form>
    </>
  );
}
