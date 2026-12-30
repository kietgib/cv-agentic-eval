import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, openCv } from "../api";
import { APP_STATUS, date, Loading, Notice, PARSE, Score, useAction, useLoad } from "../ui";

export function Candidates() {
  const recent = useLoad(() => api("/cvs?limit=500"));
  const [found, setFound] = useState(null);
  const { busy, message, run } = useAction();

  const search = (event) => {
    event.preventDefault();
    const query = new FormData(event.target).get("query");
    run(async () => setFound(await api("/search", { method: "POST", json: { query, limit: 20 } })));
  };
  const upload = (event) => {
    const files = [...event.target.files];
    event.target.value = "";
    run(async () => {
      const results = [];
      for (const file of files) {
        const form = new FormData();
        form.append("file", file);
        const data = await api("/cvs/upload?auto_parse=true", { method: "POST", form });
        results.push(`${file.name}: ${PARSE[data.parse_status] || data.parse_status}${data.duplicate ? " (đã có)" : ""}`);
      }
      await recent.reload();
      return results.join(" · ");
    });
  };

  return (
    <>
      <div className="heading">
        <div>
          <h1>Kho ứng viên</h1>
          <p className="subtitle">Quản lý toàn bộ CV đã tải lên, tìm kiếm theo kỹ năng/vai trò và xem chi tiết bằng chứng đã ẩn danh PII.</p>
        </div>
        <label className="button">Tải CV lên<input type="file" accept="application/pdf" multiple hidden onChange={upload} disabled={busy} /></label>
      </div>
      <form className="card row" onSubmit={search}>
        <input name="query" required minLength={2} placeholder="Tìm theo kỹ năng, vai trò: backend python postgresql" />
        <button disabled={busy}>Tìm</button>
        {found && <button type="button" className="ghost" onClick={() => setFound(null)}>Bỏ tìm</button>}
      </form>
      <Notice message={message} />
      <Loading state={recent}>
        {(items) => {
          const rows = found ?? items;
          return (
            <section className="card scroll">
              <table>
                <thead><tr><th>Hồ sơ</th><th>Kinh nghiệm</th><th>Địa điểm</th><th>{found ? "Tóm tắt" : "Trạng thái"}</th></tr></thead>
                <tbody>
                  {rows.map((c) => (
                    <tr key={c.id}>
                      <td><Link to={`/hr/candidates/${c.id}`}>{c.id.slice(0, 8)}</Link></td>
                      <td>{Number(c.years_experience)} năm</td><td>{c.location || "—"}</td>
                      <td>{found ? c.summary : PARSE[c.parse_status]}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {!rows.length && <p className="muted">Không có hồ sơ.</p>}
            </section>
          );
        }}
      </Loading>
    </>
  );
}

export function CandidateDetail() {
  const { id } = useParams();
  const candidate = useLoad(() => api(`/cvs/${id}`), [id]);
  const { busy, message, run } = useAction();

  const reparse = () => {
    run(async () => {
      const res = await api(`/cvs/${id}/parse?force=true`, { method: "POST" });
      await candidate.reload();
      return `Trạng thái mới: ${PARSE[res.parse_status] || res.parse_status}`;
    });
  };

  const feedback = (application, verdict) => {
    const note = window.prompt("Ghi chú cho phản hồi (không ghi thông tin cá nhân):", "");
    if (note === null) return;
    run(async () => {
      await api("/feedback", { method: "POST", json: { jd_id: application.jd_id, cv_id: id, verdict, note } });
      return "Đã ghi nhận phản hồi.";
    });
  };

  return (
    <Loading state={candidate}>
      {(c) => {
        const parsed = c.parsed_json || {};
        return (
          <>
            <Link to="/hr/candidates">← Ứng viên</Link>
            <div className="heading">
              <h1>{c.applications[0]?.full_name || `Hồ sơ ${c.id.slice(0, 8)}`}</h1>
              <div className="row">
                {c.parse_status !== "parsed" && (
                  <button type="button" onClick={reparse} disabled={busy}>Phân tích lại</button>
                )}
                <button onClick={() => run(() => openCv(id))}>Xem PDF</button>
              </div>
            </div>
            <Notice message={message} />
            <section className="card">
              <p className="muted">{c.years_experience} năm · {c.location || "Chưa rõ địa điểm"} · {PARSE[c.parse_status]}</p>
              <p>{parsed.summary}</p>
              <div className="chips">{(c.skills || []).map((s) => <span key={s}>{s}</span>)}</div>
              {(parsed.experiences || []).map((e, i) => (
                <div key={i}>
                  <h3>{e.role || "Vai trò"} <small className="muted">{e.duration_months} tháng</small></h3>
                  <ul>{(e.highlights || []).map((h, x) => <li key={x}>{h}</li>)}</ul>
                </div>
              ))}
            </section>
            {c.applications.map((a) => (
              <section className="card" key={a.id}>
                <div className="heading">
                  <h2><Link to={`/hr/jobs/${a.jd_id}`}>{a.title}</Link></h2>
                  <Score value={a.total_score} band={a.band} />
                </div>
                <p className="muted">{a.full_name} · {a.email} · {a.phone} · {APP_STATUS[a.status]}</p>
                {(a.criterion_scores || []).map((s) => (
                  <div key={s.criterion_id} className="evidence">
                    <b>{s.criterion_id}: {s.raw_score}/10</b>
                    <q>{s.evidence_snippet || "Không có bằng chứng"}</q>
                    {!s.grounding_verified && s.evidence_snippet && <small className="bad">Không xác minh được trong CV</small>}
                  </div>
                ))}
                {a.gaps?.length > 0 && <><h3>Còn thiếu</h3><ul>{a.gaps.map((g, i) => <li key={i}>{g}</li>)}</ul></>}
                {a.total_score != null && (
                  <div className="row">
                    <button className="ghost" onClick={() => feedback(a, "good_match")}>Chấm đúng</button>
                    <button className="ghost" onClick={() => feedback(a, "bad_match")}>Chấm sai</button>
                  </div>
                )}
              </section>
            ))}
            {!c.applications.length && <p className="muted">Hồ sơ này do HR tải lên, chưa gắn với đơn ứng tuyển.</p>}
          </>
        );
      }}
    </Loading>
  );
}
