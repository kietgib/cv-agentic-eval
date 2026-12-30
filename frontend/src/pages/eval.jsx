import { useState } from "react";

import { api } from "../api";
import { BandDonut, RingKpi } from "../components/EvalCharts";
import HrFeedbackLoop from "../components/HrFeedbackLoop";
import { date, Loading, Notice, useAction, useLoad } from "../ui";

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
