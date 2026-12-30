import { Link, useNavigate } from "react-router-dom";

import { api } from "../api";
import { date, JOB_STATUS, Loading, useLoad } from "../ui";

export default function Dashboard() {
  const stats = useLoad(() => api("/stats"));
  const navigate = useNavigate();
  const ask = (event) => {
    event.preventDefault();
    navigate("/hr/assistant", { state: { question: new FormData(event.target).get("question") } });
  };
  return (
    <>
      <section className="hr-banner">
        <div>
          <h1>Tổng quan tuyển dụng</h1>
          <p className="subtitle">Theo dõi tiến độ tiếp nhận CV, kết quả sàng lọc theo rubric và hỏi nhanh trợ lý AI.</p>
        </div>
        <img className="hr-img" src="/images/hr-analytics.jpg" alt="Minh hoạ phân tích và sàng lọc CV" />
      </section>
      <form className="card row" onSubmit={ask}>
        <input name="question" required maxLength={1000} placeholder="Hỏi trợ lý: vị trí nào đang nhiều hồ sơ nhất?" />
        <button>Hỏi trợ lý</button>
      </form>
      <Loading state={stats}>
        {({ jobs, by_day, agent }) => {
          const sum = (key) => jobs.reduce((total, job) => total + job[key], 0);
          const peak = Math.max(1, ...by_day.map((d) => d.applications));
          return (
            <>
              <div className="grid four">
                {[["Vị trí đang mở", jobs.filter((j) => j.status === "open").length], ["Đơn ứng tuyển", sum("applications")],
                  ["Đã chấm điểm", sum("scored")], ["Ứng viên nổi bật (75+)", sum("shortlist")]].map(([label, value]) => (
                  <div className="card tile" key={label}><b>{value}</b><span>{label}</span></div>
                ))}
              </div>
              <section className="card">
                <h2>Lượng hồ sơ nộp trong 14 ngày gần đây</h2>
                <div className="bars">
                  {by_day.map((d) => (
                    <div key={d.day} title={`${date(d.day)}: ${d.applications} đơn`}>
                      <span>{d.applications || ""}</span>
                      <i style={{ height: `${(d.applications / peak) * 100}%` }} />
                      <small>{new Date(d.day).getDate()}</small>
                    </div>
                  ))}
                </div>
              </section>
              <section className="card scroll">
                <div className="heading">
                  <h2>Thống kê theo từng vị trí</h2>
                  <div className="row">
                    <span className="badge shortlist">75+ Nổi bật</span>
                    <span className="badge borderline">50–74 Cân nhắc</span>
                    <span className="badge below_threshold">&lt;50 Chưa đạt</span>
                  </div>
                </div>
                <table>
                  <thead><tr><th>Vị trí</th><th>Trạng thái</th><th>Đơn</th><th>Đã chấm</th><th>Điểm TB</th><th>Nổi bật / Cân nhắc / Chưa đạt</th><th></th></tr></thead>
                  <tbody>
                    {jobs.map((j) => (
                      <tr key={j.jd_id}>
                        <td><Link to={`/hr/jobs/${j.jd_id}`}>{j.title}</Link></td>
                        <td><span className={"badge " + j.status}>{JOB_STATUS[j.status]}</span></td>
                        <td>{j.applications}</td><td>{j.scored}</td>
                        <td>{j.avg_score ?? "—"}</td><td>{j.shortlist} / {j.borderline} / {j.below_threshold}</td>
                        <td><Link to={`/hr/jobs/${j.jd_id}`} className="button ghost">Chấm điểm &amp; So sánh</Link></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {!jobs.length && <p className="muted">Chưa có vị trí. <Link to="/hr/jobs/new">Tạo vị trí đầu tiên</Link></p>}
              </section>
              <p className="muted">Hoạt động trợ lý AI: đã xử lý {agent.runs} lượt hỏi đáp ({agent.tokens.toLocaleString("vi-VN")} token).</p>
            </>
          );
        }}
      </Loading>
    </>
  );
}
