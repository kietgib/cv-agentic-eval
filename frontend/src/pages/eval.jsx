import { useEffect, useState } from "react";

import { api } from "../api";
import { date, Loading, Notice, Score, useAction, useLoad } from "../ui";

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
            Theo dõi chất lượng xử lý CV, độ chính xác &amp; bằng chứng của LLM, hiệu năng Trợ lý AI và phản hồi thực tế từ HR.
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
        {({ ingestion, llm_scoring, agent, hr_feedback }) => (
          <>
            <div className="grid four">
              <div className="card tile">
                <b>{ingestion.parse_success_rate}%</b>
                <span>Tỷ lệ parse CV ({ingestion.parsed}/{ingestion.total_cvs})</span>
              </div>
              <div className="card tile">
                <b>{llm_scoring.grounding_rate}%</b>
                <span>Bằng chứng LLM xác minh ({llm_scoring.total_criteria_evaluated} tiêu chí)</span>
              </div>
              <div className="card tile">
                <b>{agent.completion_rate}%</b>
                <span>Trợ lý hoàn thành ({agent.hallucination_free_rate}% không bịa ID)</span>
              </div>
              <div className="card tile">
                <b>{hr_feedback.total ? `${hr_feedback.agreement_rate}%` : "—"}</b>
                <span>Độ đồng thuận HR ({hr_feedback.total} phản hồi)</span>
              </div>
            </div>

            <section className="card stack">
              <div className="heading">
                <h2>Đánh giá LLM chấm điểm CV</h2>
                <div className="row">
                  <span className="badge shortlist">Nổi bật: {llm_scoring.bands.shortlist}</span>
                  <span className="badge borderline">Cân nhắc: {llm_scoring.bands.borderline}</span>
                  <span className="badge below_threshold">Chưa đạt: {llm_scoring.bands.below_threshold}</span>
                </div>
              </div>
              <div className="grid three">
                <div>
                  <span className="muted">Tổng lượt chấm</span>
                  <h3>{llm_scoring.total_scored} hồ sơ</h3>
                </div>
                <div>
                  <span className="muted">Điểm trung bình</span>
                  <h3>{llm_scoring.avg_score} / 100</h3>
                </div>
                <div>
                  <span className="muted">Tỷ lệ qua vòng lọc cứng</span>
                  <h3>{llm_scoring.hard_filter_pass_rate}%</h3>
                </div>
              </div>
              {llm_scoring.by_model_prompt.length > 0 ? (
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Model LLM</th>
                        <th>Prompt Version</th>
                        <th>Số CV đã chấm</th>
                        <th>Điểm TB</th>
                        <th>Qua lọc cứng</th>
                        <th>Grounding Rate</th>
                      </tr>
                    </thead>
                    <tbody>
                      {llm_scoring.by_model_prompt.map((row) => (
                        <tr key={`${row.model_id}-${row.prompt_version}`}>
                          <td><b>{row.model_id}</b></td>
                          <td><code>{row.prompt_version}</code></td>
                          <td>{row.count}</td>
                          <td>{row.avg_score}</td>
                          <td>{row.hard_filter_pass_rate}%</td>
                          <td>{row.grounding_rate}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="muted">Chưa có dữ liệu chấm điểm LLM.</p>
              )}
            </section>

            <section className="card stack">
              <h2>Đánh giá Trợ lý tuyển dụng &amp; Gọi công cụ (Agent)</h2>
              <div className="grid four">
                <div>
                  <span className="muted">Tổng lượt chạy</span>
                  <h3>{agent.total_runs} ({agent.completed} xong / {agent.error} lỗi)</h3>
                </div>
                <div>
                  <span className="muted">Độ trễ trung bình</span>
                  <h3>{agent.avg_duration_ms} ms</h3>
                </div>
                <div>
                  <span className="muted">Token TB / Tổng token</span>
                  <h3>{agent.avg_tokens_per_run.toLocaleString("vi-VN")} / {agent.total_tokens.toLocaleString("vi-VN")}</h3>
                </div>
                <div>
                  <span className="muted">Tool thành công</span>
                  <h3>{agent.tool_success_rate}% ({agent.tool_calls_total} lượt)</h3>
                </div>
              </div>
              {agent.top_tools.length > 0 ? (
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Tên công cụ (Tool)</th>
                        <th>Số lần gọi</th>
                        <th>Thành công</th>
                        <th>Tỷ lệ thành công</th>
                      </tr>
                    </thead>
                    <tbody>
                      {agent.top_tools.map((t) => (
                        <tr key={t.tool}>
                          <td><code>{t.tool}</code></td>
                          <td>{t.calls}</td>
                          <td>{t.ok}</td>
                          <td>{t.success_rate}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="muted">Chưa có dữ liệu gọi công cụ từ trợ lý.</p>
              )}
            </section>

            <div className="grid">
              <section className="card stack">
                <h2>Pipeline xử lý &amp; Vector Embedding</h2>
                <table>
                  <tbody>
                    <tr><td>Đã phân tích (parsed)</td><td><b>{ingestion.parsed}</b></td></tr>
                    <tr><td>Độ phủ Vector Embedding</td><td><b>{ingestion.embedding_coverage_rate}%</b> ({ingestion.embedded}/{ingestion.parsed})</td></tr>
                    <tr><td>Cần OCR (PDF scan)</td><td><b>{ingestion.needs_ocr}</b></td></tr>
                    <tr><td>Lỗi phân tích (failed)</td><td><b>{ingestion.failed}</b></td></tr>
                    <tr><td>Cần duyệt PII (needs_review)</td><td><b>{ingestion.needs_review}</b></td></tr>
                  </tbody>
                </table>
              </section>

              <section className="card stack">
                <h2>Phản hồi thực tế từ HR (Human Alignment)</h2>
                <p className="muted">
                  Đánh giá đúng: <b>{hr_feedback.good_match}</b> · Báo chưa chuẩn: <b>{hr_feedback.bad_match}</b>
                </p>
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
        )}
      </Loading>
    </>
  );
}
