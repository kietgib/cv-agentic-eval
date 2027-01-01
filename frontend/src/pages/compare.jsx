import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import { api } from "../api";
import { APP_STATUS, Loading, Score, useLoad } from "../ui";

export default function ComparePage() {
  const jobs = useLoad(() => api("/jds"));
  const [searchParams, setSearchParams] = useSearchParams();
  const [jdId, setJdId] = useState(searchParams.get("jd") || "");
  const [topN, setTopN] = useState(5);
  const [minScore, setMinScore] = useState(0);
  const navigate = useNavigate();

  useEffect(() => {
    if (!jdId && jobs.data?.length) {
      setJdId(jobs.data[0].jd_id);
    }
  }, [jdId, jobs.data]);

  const compare = useLoad(
    () => (jdId ? api(`/jds/${jdId}/compare?top_n=${topN}&min_score=${minScore}`) : Promise.resolve(null)),
    [jdId, topN, minScore],
  );

  const changeJd = (nextId) => {
    setJdId(nextId);
    setSearchParams(nextId ? { jd: nextId } : {});
  };

  const askAssistant = (candidates) => {
    const ids = candidates.map((c) => c.cv_id).join(", ");
    navigate("/hr/assistant", {
      state: { question: `Hãy so sánh chi tiết và nhận xét điểm mạnh, điểm yếu của các ứng viên ${ids} cho vị trí ${jdId}.` },
    });
  };

  return (
    <>
      <h1>So sánh ứng viên nổi bật</h1>
      <p className="subtitle">Đối chiếu điểm số tổng, từng tiêu chí rubric, bằng chứng trích dẫn và điểm thiếu sót giữa các ứng viên hàng đầu.</p>

      <Loading state={jobs}>
        {(jobList) => {
          if (!jobList.length) {
            return <p className="card muted">Chưa có vị trí nào. <Link to="/hr/jobs/new">Tạo vị trí đầu tiên</Link></p>;
          }
          return (
            <section className="card stack">
              <div className="row end">
                <label>Vị trí tuyển dụng
                  <select value={jdId} onChange={(e) => changeJd(e.target.value)}>
                    {jobList.map((j) => (
                      <option key={j.jd_id} value={j.jd_id}>{j.title} ({j.jd_id})</option>
                    ))}
                  </select>
                </label>
                <label>Số ứng viên nổi bật
                  <select value={topN} onChange={(e) => setTopN(Number(e.target.value))}>
                    <option value={3}>Top 3</option>
                    <option value={5}>Top 5</option>
                    <option value={10}>Top 10</option>
                  </select>
                </label>
                <label>Ngưỡng điểm tối thiểu
                  <select value={minScore} onChange={(e) => setMinScore(Number(e.target.value))}>
                    <option value={0}>Tất cả đã chấm</option>
                    <option value={50}>Từ 50+ (Cân nhắc trở lên)</option>
                    <option value={75}>Từ 75+ (Nổi bật)</option>
                  </select>
                </label>
                <button className="ghost" onClick={compare.reload}>Làm mới</button>
              </div>

              {jdId && (
                <Loading state={compare}>
                  {(res) => {
                    if (!res || !res.candidates.length) {
                      return (
                        <p className="muted">
                          Chưa có ứng viên nào đạt ngưỡng điểm cho vị trí này. Bạn có thể chấm điểm tại{" "}
                          <Link to={`/hr/jobs/${jdId}`}>trang chi tiết vị trí</Link>.
                        </p>
                      );
                    }
                    return (
                      <>
                        <div className="heading">
                          <p className="muted">Đang so sánh top {res.candidates.length} / {res.total_scored} ứng viên đã chấm điểm.</p>
                          <button type="button" onClick={() => askAssistant(res.candidates)}>Hỏi Trợ lý phân tích nhóm này</button>
                        </div>
                        <div className="scroll">
                          <table>
                            <thead>
                              <tr>
                                <th>Hạng</th>
                                <th>Ứng viên</th>
                                <th>Tổng điểm</th>
                                <th>Kinh nghiệm / Địa điểm</th>
                                {res.rubric.map((r) => (
                                  <th key={r.criterion_id}>{r.name} ({r.weight}%)</th>
                                ))}
                                <th>Điểm nổi bật &amp; Thiếu sót</th>
                              </tr>
                            </thead>
                            <tbody>
                              {res.candidates.map((c) => (
                                <tr key={c.cv_id}>
                                  <td><b>#{c.rank}</b>{c.rank > 1 && <><br /><small className="muted">{c.delta_from_top}</small></>}</td>
                                  <td>
                                    <Link to={`/hr/candidates/${c.cv_id}`}>{c.full_name}</Link><br />
                                    <small className="muted">{APP_STATUS[c.status] || c.status}</small>
                                  </td>
                                  <td><Score value={c.total_score} band={c.band} /></td>
                                  <td>
                                    {c.years_experience != null ? `${c.years_experience} năm` : "—"}<br />
                                    <small className="muted">{c.location || "—"}</small>
                                  </td>
                                  {c.criteria.map((cr) => (
                                    <td key={cr.criterion_id}>
                                      <b>{cr.raw_score}/10</b>{cr.is_best ? " (Cao nhất)" : ""}<br />
                                      {cr.evidence_snippet && (
                                        <small className="muted">
                                          {cr.evidence_snippet.slice(0, 90)}{cr.evidence_snippet.length > 90 ? "…" : ""}
                                        </small>
                                      )}
                                    </td>
                                  ))}
                                  <td>
                                    {c.best_in_criteria.length > 0 && (
                                      <p><small><b>Vượt trội:</b> {c.best_in_criteria.join(", ")}</small></p>
                                    )}
                                    {c.gaps.length > 0 && (
                                      <p><small className="muted"><b>Thiếu sót:</b> {c.gaps.slice(0, 2).join("; ")}</small></p>
                                    )}
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </>
                    );
                  }}
                </Loading>
              )}
            </section>
          );
        }}
      </Loading>
    </>
  );
}
