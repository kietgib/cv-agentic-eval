import { useEffect, useState } from "react";

import { api } from "../api";
import { date, Loading, Notice, Score, useAction, useLoad } from "../ui";

function RingKpi({ value, display, label, sublabel, color = "#0f6b5c" }) {
  const pct = Math.max(0, Math.min(100, Number(value) || 0));
  const r = 23;
  const c = 2 * Math.PI * r;
  const offset = c - (pct / 100) * c;
  return (
    <div className="card kpi-card">
      <svg className="kpi-ring" viewBox="0 0 58 58" aria-hidden="true">
        <circle cx="29" cy="29" r={r} fill="none" stroke="#e8eeec" strokeWidth="6" />
        <circle
          cx="29"
          cy="29"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="6"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={offset}
          transform="rotate(-90 29 29)"
        />
      </svg>
      <div className="kpi-meta">
        <b>{display}</b>
        <span>{label}</span>
        {sublabel && <small className="muted">{sublabel}</small>}
      </div>
    </div>
  );
}

function BandDonut({ bands, total }) {
  const segments = [
    { key: "shortlist", label: "Nổi bật (75+)", value: bands.shortlist || 0, color: "#1c6a37" },
    { key: "borderline", label: "Cân nhắc (50–74)", value: bands.borderline || 0, color: "#d9822b" },
    { key: "below_threshold", label: "Chưa đạt (<50)", value: bands.below_threshold || 0, color: "#c0392b" },
  ];
  const r = 54;
  const c = 2 * Math.PI * r;
  let acc = 0;

  return (
    <div className="donut-row">
      <svg className="donut-svg" viewBox="0 0 140 140" role="img" aria-label="Phân bố nhóm điểm">
        <circle cx="70" cy="70" r={r} fill="none" stroke="#edf1f0" strokeWidth="18" />
        {total > 0 &&
          segments.map((seg) => {
            if (!seg.value) return null;
            const dash = (seg.value / total) * c;
            const offset = c - acc;
            acc += dash;
            return (
              <circle
                key={seg.key}
                cx="70"
                cy="70"
                r={r}
                fill="none"
                stroke={seg.color}
                strokeWidth="18"
                strokeDasharray={`${dash} ${c - dash}`}
                strokeDashoffset={offset}
                transform="rotate(-90 70 70)"
              />
            );
          })}
        <text x="70" y="67" textAnchor="middle" fontSize="22" fontWeight="700" fill="#17202a">
          {total}
        </text>
        <text x="70" y="85" textAnchor="middle" fontSize="11" fill="#5c6773">
          hồ sơ
        </text>
      </svg>
      <div className="legend">
        {segments.map((seg) => {
          const pct = total ? Math.round((seg.value / total) * 100) : 0;
          return (
            <div className="legend-item" key={seg.key}>
              <span>
                <i className="dot" style={{ background: seg.color }} />
                {seg.label}
              </span>
              <b>{seg.value} ({pct}%)</b>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function HrFeedbackLoop({ onDone }) {
  const jobs = useLoad(() => api("/jds"));
  const [jdId, setJdId] = useState("");
  const [cvId, setCvId] = useState("");
  const [verdict, setVerdict] = useState("bad_match");
  const [note, setNote] = useState("");
  const [rescreenResult, setRescreenResult] = useState(null);
  const { busy, message, run } = useAction();

  useEffect(() => {
    if (!jdId && jobs.data?.length) setJdId(jobs.data[0].jd_id);
  }, [jdId, jobs.data]);

  const apps = useLoad(
    () => (jdId ? api(`/jds/${jdId}/applications`) : Promise.resolve([])),
    [jdId],
  );

  useEffect(() => {
    const parsedApps = (apps.data || []).filter((a) => a.parse_status === "parsed");
    if (parsedApps.length && !parsedApps.some((a) => a.cv_id === cvId)) {
      setCvId(parsedApps[0].cv_id);
    } else if (!parsedApps.length) {
      setCvId("");
    }
  }, [apps.data, cvId]);

  const submitOnly = () =>
    run(async () => {
      await api("/feedback", { method: "POST", json: { jd_id: jdId, cv_id: cvId, verdict, note } });
      await onDone();
      return "Đã ghi nhận đánh giá của HR.";
    });

  const rescreenNow = (event) => {
    event.preventDefault();
    run(async () => {
      const res = await api("/eval/rescreen-with-feedback", {
        method: "POST",
        json: { jd_id: jdId, cv_id: cvId, verdict, note },
      });
      setRescreenResult(res);
      await apps.reload();
      await onDone();
      return `Đã tiếp nhận góp ý của HR và sàng lọc lại (${res.previous_score ?? "—"} → ${res.new_score} điểm).`;
    });
  };

  const parsedApps = (apps.data || []).filter((a) => a.parse_status === "parsed");

  return (
    <section className="card stack">
      <div>
        <h2>Đánh giá của HR &amp; Tiếp nhận sàng lọc lại</h2>
        <p className="muted">
          HR có thể nhận xét kết quả chấm điểm hoặc nhập chỉ dẫn cụ thể để hệ thống rà soát bằng chứng trong CV và sàng lọc lại.
        </p>
      </div>
      <form className="stack" onSubmit={rescreenNow}>
        <div className="grid three">
          <label>Vị trí tuyển dụng
            <select value={jdId} onChange={(e) => { setJdId(e.target.value); setRescreenResult(null); }}>
              {(jobs.data || []).map((j) => (
                <option key={j.jd_id} value={j.jd_id}>{j.title} ({j.jd_id})</option>
              ))}
            </select>
          </label>
          <label>Ứng viên đã phân tích
            <select value={cvId} onChange={(e) => setCvId(e.target.value)} disabled={!parsedApps.length}>
              {parsedApps.map((a) => (
                <option key={a.cv_id} value={a.cv_id}>
                  {a.full_name} ({a.total_score != null ? `${a.total_score} điểm` : "chưa chấm"})
                </option>
              ))}
            </select>
          </label>
          <label>Đánh giá của HR
            <select value={verdict} onChange={(e) => setVerdict(e.target.value)}>
              <option value="bad_match">Chưa chuẩn — cần sàng lọc lại</option>
              <option value="good_match">Chấm hợp lý (Good match)</option>
            </select>
          </label>
        </div>
        <label>Lời nhắn / Chỉ dẫn của HR cho hệ thống
          <textarea
            rows={3}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            required
            placeholder="Ví dụ: Ứng viên có kinh nghiệm thực tế về Kubernetes trong phần dự án nhưng bị chấm sót, hãy rà soát lại phần Projects."
          />
        </label>
        <div className="row">
          <button type="submit" disabled={busy || !cvId || !note.trim()}>
            {busy ? "Đang sàng lọc lại…" : "Tiếp nhận & Sàng lọc lại"}
          </button>
          <button type="button" className="ghost" disabled={busy || !cvId || !note.trim()} onClick={submitOnly}>
            Chỉ lưu đánh giá
          </button>
          <Notice message={message} />
        </div>
      </form>

      {rescreenResult && (
        <div className="card stack">
          <div className="heading">
            <h3>Kết quả sau khi tiếp nhận phản hồi HR</h3>
            <div className="row">
              <span className="muted">Trước: <b>{rescreenResult.previous_score ?? "—"}</b></span>
              <span>→</span>
              <Score value={rescreenResult.new_score} band={rescreenResult.band} />
            </div>
          </div>
          {rescreenResult.criterion_scores.map((c) => (
            <div key={c.criterion_id} className="evidence">
              <b>{c.criterion_id}: {c.raw_score}/10</b>
              <q>{c.evidence_snippet || "Không có bằng chứng"}</q>
            </div>
          ))}
          {rescreenResult.gaps.length > 0 && (
            <p className="muted"><b>Điểm thiếu sót:</b> {rescreenResult.gaps.join("; ")}</p>
          )}
        </div>
      )}
    </section>
  );
}

export default function EvalPage() {
  const summary = useLoad(() => api("/eval/summary"));
  const [selfCheck, setSelfCheck] = useState(null);
  const { busy, message, run } = useAction();

  const runChecks = () =>
    run(async () => {
      const res = await api("/eval/self-check", { method: "POST" });
      setSelfCheck(res);
      return `Kiểm thử hoàn tất: ${res.passed}/${res.total} đạt (${res.pass_rate}%).`;
    });

  return (
    <>
      <div className="heading">
        <div>
          <h1>Đánh giá hiệu quả hệ thống</h1>
          <p className="subtitle">
            Bảng điều khiển trực quan theo dõi pipeline xử lý CV, độ chính xác LLM, hiệu năng Trợ lý AI và phản hồi HR.
          </p>
        </div>
        <div className="row">
          <button type="button" onClick={runChecks} disabled={busy}>
            {busy ? "Đang kiểm thử…" : "Chạy kiểm thử tự động"}
          </button>
          <button type="button" className="ghost" onClick={summary.reload} disabled={busy}>
            Làm mới số liệu
          </button>
        </div>
      </div>

      <Notice message={message} />

      {selfCheck && (
        <section className="card stack">
          <div className="heading">
            <h2>Kết quả kiểm thử tự động (Guardrails &amp; Grounding)</h2>
            <span className={`badge ${selfCheck.passed === selfCheck.total ? "open" : "below_threshold"}`}>
              {selfCheck.passed}/{selfCheck.total} đạt ({selfCheck.pass_rate}%)
            </span>
          </div>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Nhóm</th>
                  <th>Bài kiểm thử</th>
                  <th>Kết quả</th>
                  <th>Chi tiết</th>
                </tr>
              </thead>
              <tbody>
                {selfCheck.checks.map((c) => (
                  <tr key={c.id}>
                    <td>{c.category}</td>
                    <td><b>{c.name}</b></td>
                    <td>
                      <span className={`badge ${c.passed ? "open" : "below_threshold"}`}>
                        {c.passed ? "Đạt" : "Lỗi"}
                      </span>
                    </td>
                    <td className="muted">{c.detail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <Loading state={summary}>
        {({ ingestion, llm_scoring, agent, hr_feedback }) => {
          const maxToolCalls = Math.max(1, ...agent.top_tools.map((t) => t.calls));
          const pipelineSegments = [
            { label: "Đã phân tích", count: ingestion.parsed, color: "#1c6a37" },
            { label: "Cần OCR (scan)", count: ingestion.needs_ocr, color: "#d9822b" },
            { label: "Lỗi phân tích", count: ingestion.failed, color: "#c0392b" },
            { label: "Cần duyệt PII", count: ingestion.needs_review, color: "#6c5ce7" },
            { label: "Đang chờ", count: ingestion.pending, color: "#95a5a6" },
          ];
          return (
            <>
              <div className="grid four">
                <RingKpi
                  value={ingestion.parse_success_rate}
                  display={`${ingestion.parse_success_rate}%`}
                  label="Tỷ lệ parse CV"
                  sublabel={`${ingestion.parsed}/${ingestion.total_cvs} hồ sơ`}
                />
                <RingKpi
                  value={llm_scoring.grounding_rate}
                  display={`${llm_scoring.grounding_rate}%`}
                  label="Bằng chứng LLM xác minh"
                  sublabel={`${llm_scoring.total_criteria_evaluated} tiêu chí`}
                  color="#1c6a37"
                />
                <RingKpi
                  value={agent.completion_rate}
                  display={`${agent.completion_rate}%`}
                  label="Trợ lý hoàn thành"
                  sublabel={`${agent.hallucination_free_rate}% không bịa ID`}
                />
                <RingKpi
                  value={hr_feedback.agreement_rate}
                  display={hr_feedback.total ? `${hr_feedback.agreement_rate}%` : "—"}
                  label="Độ đồng thuận HR"
                  sublabel={`${hr_feedback.total} phản hồi`}
                  color="#d9822b"
                />
              </div>

              <div className="grid">
                <section className="card stack">
                  <div className="heading">
                    <h2>Phân bố điểm LLM</h2>
                    <span className="muted">TB: <b>{llm_scoring.avg_score}/100</b> · Qua lọc cứng: <b>{llm_scoring.hard_filter_pass_rate}%</b></span>
                  </div>
                  <BandDonut bands={llm_scoring.bands} total={llm_scoring.total_scored} />
                  {llm_scoring.by_model_prompt.length > 0 && (
                    <div className="scroll">
                      <table>
                        <thead>
                          <tr>
                            <th>Model / Prompt</th>
                            <th>Lượt</th>
                            <th>Điểm TB</th>
                            <th>Grounding</th>
                          </tr>
                        </thead>
                        <tbody>
                          {llm_scoring.by_model_prompt.map((row) => (
                            <tr key={`${row.model_id}-${row.prompt_version}`}>
                              <td><b>{row.model_id}</b><br /><small className="muted">{row.prompt_version}</small></td>
                              <td>{row.count}</td>
                              <td>{row.avg_score}</td>
                              <td>{row.grounding_rate}%</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </section>

                <section className="card stack">
                  <div className="heading">
                    <h2>Tần suất &amp; Hiệu quả Tool của Trợ lý</h2>
                    <span className="muted">{agent.total_runs} lượt · {agent.avg_duration_ms} ms/lượt</span>
                  </div>
                  {agent.top_tools.length > 0 ? (
                    <div className="hbar-list">
                      {agent.top_tools.map((t) => (
                        <div className="hbar-item" key={t.tool}>
                          <div className="hbar-head">
                            <code>{t.tool}</code>
                            <span className="muted">{t.calls} lượt ({t.success_rate}% đạt)</span>
                          </div>
                          <div className="hbar-track">
                            <div className="hbar-fill" style={{ width: `${(t.calls / maxToolCalls) * 100}%` }} />
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="muted">Chưa có dữ liệu gọi công cụ từ trợ lý.</p>
                  )}
                  <p className="muted">
                    Tổng token: <b>{agent.total_tokens.toLocaleString("vi-VN")}</b> · TB {agent.avg_tokens_per_run.toLocaleString("vi-VN")} token/lượt · Tool thành công <b>{agent.tool_success_rate}%</b>
                  </p>
                </section>
              </div>

              <div className="grid">
                <section className="card stack">
                  <div className="heading">
                    <h2>Pipeline xử lý &amp; Embedding</h2>
                    <span className="muted">Vector coverage: <b>{ingestion.embedding_coverage_rate}%</b></span>
                  </div>
                  <div className="stacked-bar" aria-label="Tỷ lệ trạng thái CV">
                    {ingestion.total_cvs > 0 &&
                      pipelineSegments.map((seg) =>
                        seg.count ? (
                          <div
                            key={seg.label}
                            className="stacked-seg"
                            title={`${seg.label}: ${seg.count}`}
                            style={{ width: `${(seg.count / ingestion.total_cvs) * 100}%`, background: seg.color }}
                          />
                        ) : null,
                      )}
                  </div>
                  <div className="hbar-list">
                    {pipelineSegments.map((seg) => (
                      <div className="legend-item" key={seg.label}>
                        <span>
                          <i className="dot" style={{ background: seg.color }} />
                          {seg.label}
                        </span>
                        <b>{seg.count}</b>
                      </div>
                    ))}
                  </div>
                </section>

                <section className="card stack">
                  <div className="heading">
                    <h2>Phản hồi thực tế từ HR</h2>
                    <span className="muted">Đúng: <b>{hr_feedback.good_match}</b> · Báo sai: <b>{hr_feedback.bad_match}</b></span>
                  </div>
                  <div className="stacked-bar">
                    {hr_feedback.total > 0 && (
                      <>
                        {hr_feedback.good_match > 0 && (
                          <div
                            className="stacked-seg"
                            style={{ width: `${(hr_feedback.good_match / hr_feedback.total) * 100}%`, background: "#1c6a37" }}
                          />
                        )}
                        {hr_feedback.bad_match > 0 && (
                          <div
                            className="stacked-seg"
                            style={{ width: `${(hr_feedback.bad_match / hr_feedback.total) * 100}%`, background: "#c0392b" }}
                          />
                        )}
                      </>
                    )}
                  </div>
                  {hr_feedback.recent_bad_notes.length > 0 ? (
                    <ul>
                      {hr_feedback.recent_bad_notes.map((item, idx) => (
                        <li key={idx}>
                          <small className="muted">{date(item.created_at)}:</small> {item.note || "(Không có ghi chú)"}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="muted">Chưa có phản hồi báo sai nào từ HR.</p>
                  )}
                </section>
              </div>

              <HrFeedbackLoop onDone={summary.reload} />
            </>
          );
        }}
      </Loading>
    </>
  );
}
