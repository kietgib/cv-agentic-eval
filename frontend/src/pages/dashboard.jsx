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
      <h1>Tổng quan</h1>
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
                  ["Đã chấm", sum("scored")], ["Hồ sơ nổi bật", sum("shortlist")]].map(([label, value]) => (
                  <div className="card tile" key={label}><b>{value}</b><span>{label}</span></div>
                ))}
              </div>
              <section className="card">
                <h2>Đơn nộp trong 14 ngày</h2>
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
                <h2>Theo vị trí</h2>
                <table>
                  <thead><tr><th>Vị trí</th><th>Trạng thái</th><th>Đơn</th><th>Đã chấm</th><th>Điểm TB</th><th>Nổi bật / Cân nhắc / Chưa đạt</th></tr></thead>
                  <tbody>
                    {jobs.map((j) => (
                      <tr key={j.jd_id}>
                        <td><Link to={`/hr/jobs/${j.jd_id}`}>{j.title}</Link></td>
                        <td>{JOB_STATUS[j.status]}</td><td>{j.applications}</td><td>{j.scored}</td>
                        <td>{j.avg_score ?? "—"}</td><td>{j.shortlist} / {j.borderline} / {j.below_threshold}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {!jobs.length && <p className="muted">Chưa có vị trí. <Link to="/hr/jobs/new">Tạo vị trí đầu tiên</Link></p>}
              </section>
              <p className="muted">Trợ lý đã chạy {agent.runs} lần, dùng {agent.tokens.toLocaleString("vi-VN")} token.</p>
            </>
          );
        }}
      </Loading>
    </>
  );
}
