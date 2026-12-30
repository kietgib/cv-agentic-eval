import { useState } from "react";

import { api } from "../api";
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
          </>
        )}
      </Loading>
    </>
  );
}
