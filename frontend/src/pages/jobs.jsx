import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { api, openCv } from "../api";
import { APP_STATUS, date, JOB_STATUS, Loading, Notice, PARSE, Score, useAction, useLoad, WORK_MODES } from "../ui";

export function JobList() {
  const jobs = useLoad(() => api("/jds"));
  return (
    <>
      <div className="heading"><h1>Vị trí tuyển dụng</h1><Link to="/hr/jobs/new" className="button">+ Tạo vị trí</Link></div>
      <Loading state={jobs}>
        {(items) => (
          <section className="card scroll">
            <table>
              <thead><tr><th>Vị trí</th><th>Mã</th><th>Địa điểm</th><th>Hình thức</th><th>Trạng thái</th></tr></thead>
              <tbody>
                {items.map((j) => (
                  <tr key={j.jd_id}>
                    <td><Link to={`/hr/jobs/${j.jd_id}`}>{j.title}</Link></td><td>{j.jd_id}</td>
                    <td>{j.location}</td><td>{WORK_MODES[j.work_mode]}</td>
                    <td><span className={"badge " + j.status}>{JOB_STATUS[j.status]}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
            {!items.length && <p className="muted">Chưa có vị trí nào.</p>}
          </section>
        )}
      </Loading>
    </>
  );
}

const EMPTY_JOB = {
  jd_id: "", title: "", location: "Ho Chi Minh City", work_mode: "hybrid", min_years_exp: 1,
  must_have_skills: [], nice_to_have_skills: [], description: "", benefits: "", status: "draft",
  rubric: [{ criterion_id: "chuyen_mon", name: "Chuyên môn", weight: 100, description: "" }],
};
const splitSkills = (text) => text.split(",").map((s) => s.trim()).filter(Boolean);

function JobForm({ initial, isNew, onSaved, onReload }) {
  const [job, setJob] = useState({
    ...initial,
    must: initial.must_have_skills.join(", "),
    nice: (initial.nice_to_have_skills || []).join(", "),
  });
  const { busy, message, run } = useAction();
  const set = (key) => (e) => setJob({ ...job, [key]: e.target.value });
  const setRow = (index, key, value) =>
    setJob({ ...job, rubric: job.rubric.map((r, i) => (i === index ? { ...r, [key]: value } : r)) });
  const total = job.rubric.reduce((sum, r) => sum + Number(r.weight || 0), 0);

  const uploadJdPdf = (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    run(async () => {
      const form = new FormData();
      form.append("file", file);
      const res = await api(`/jds/${job.jd_id}/pdf`, { method: "POST", form });
      if (onReload) await onReload();
      return `Đã tải lên JD PDF (${res.extracted_chars} ký tự được trích xuất).`;
    });
  };

  const submit = (event) => {
    event.preventDefault();
    run(async () => {
      if (Math.abs(total - 100) > 0.01) throw new Error(`Tổng trọng số phải bằng 100 (đang là ${total})`);
      const id = job.jd_id.trim();
      if (isNew && (await api("/jds")).some((j) => j.jd_id === id)) throw new Error("Mã vị trí đã tồn tại");
      const { must, nice, description, benefits, status, ...contract } = job;
      await api("/jds", {
        method: "POST",
        json: {
          ...contract, jd_id: id, min_years_exp: Number(job.min_years_exp),
          must_have_skills: splitSkills(must), nice_to_have_skills: splitSkills(nice),
          rubric: job.rubric.map((r) => ({ ...r, weight: Number(r.weight) })),
        },
      });
      await api(`/jds/${id}/posting`, { method: "PUT", json: { description, benefits, status } });
      onSaved(id);
      return "Đã lưu.";
    });
  };

  return (
    <form className="stack" onSubmit={submit}>
      <section className="card stack">
        <div className="grid">
          <label>Tên vị trí<input value={job.title} onChange={set("title")} required /></label>
          <label>Mã vị trí<input value={job.jd_id} onChange={set("jd_id")} required disabled={!isNew} pattern="[A-Za-z0-9_\-]+" placeholder="vd: backend_01" /></label>
          <label>Địa điểm<input value={job.location} onChange={set("location")} required /></label>
          <label>Hình thức
            <select value={job.work_mode} onChange={set("work_mode")}>
              {Object.entries(WORK_MODES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <label>Số năm kinh nghiệm tối thiểu<input type="number" min="0" step="0.5" value={job.min_years_exp} onChange={set("min_years_exp")} required /></label>
          <label>Trạng thái
            <select value={job.status} onChange={set("status")}>
              {Object.entries(JOB_STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
        </div>
        <label>Kỹ năng bắt buộc (cách nhau bằng dấu phẩy)<input value={job.must} onChange={set("must")} /></label>
        <label>Kỹ năng lợi thế<input value={job.nice} onChange={set("nice")} /></label>
        <label>Mô tả công việc (ứng viên thấy)<textarea rows={6} value={job.description} onChange={set("description")} /></label>
        <label>Quyền lợi (ứng viên thấy)<textarea rows={4} value={job.benefits} onChange={set("benefits")} /></label>
        {!isNew && (
          <div className="row">
            <label className="button ghost">
              Tải lên file JD PDF (ứng viên xem trên trang chính)
              <input type="file" accept="application/pdf" hidden onChange={uploadJdPdf} disabled={busy} />
            </label>
            {job.status === "open" && (
              <a href={`/public/jobs/${job.jd_id}/pdf`} target="_blank" rel="noreferrer" className="button ghost">
                Xem file JD PDF hiện tại ↗
              </a>
            )}
          </div>
        )}
      </section>
      <section className="card stack">
        <h2>Tiêu chí chấm điểm <small className={Math.abs(total - 100) > 0.01 ? "bad" : "muted"}>tổng {total}/100</small></h2>
        <p className="muted">Ứng viên không thấy phần này. Đổi tiêu chí sẽ xoá điểm đã chấm của vị trí.</p>
        {job.rubric.map((r, i) => (
          <div className="rubric" key={i}>
            <input aria-label="Mã tiêu chí" placeholder="ma_tieu_chi" value={r.criterion_id} onChange={(e) => setRow(i, "criterion_id", e.target.value)} required />
            <input aria-label="Tên tiêu chí" placeholder="Tên" value={r.name} onChange={(e) => setRow(i, "name", e.target.value)} required />
            <input aria-label="Trọng số" type="number" min="1" max="100" value={r.weight} onChange={(e) => setRow(i, "weight", e.target.value)} required />
            <input aria-label="Mô tả tiêu chí" placeholder="Mô tả cách đánh giá" value={r.description} onChange={(e) => setRow(i, "description", e.target.value)} required />
            <button type="button" className="ghost" disabled={job.rubric.length === 1}
              onClick={() => setJob({ ...job, rubric: job.rubric.filter((_, x) => x !== i) })}>Xoá</button>
          </div>
        ))}
        <button type="button" className="ghost" onClick={() => setJob({ ...job, rubric: [...job.rubric, { criterion_id: "", name: "", weight: 10, description: "" }] })}>+ Thêm tiêu chí</button>
      </section>
      <div className="row"><button disabled={busy}>Lưu vị trí</button><Notice message={message} /></div>
    </form>
  );
}

function Applicants({ jobId }) {
  const list = useLoad(() => api(`/jds/${jobId}/applications`), [jobId]);
  const { busy, message, run } = useAction();

  const scoreAll = (items) => run(async () => {
    const pending = items.filter((a) => a.parse_status === "parsed" && a.total_score == null).map((a) => a.cv_id);
    if (!pending.length) return "Không có hồ sơ nào cần chấm.";
    const errors = [];
    for (let i = 0; i < pending.length; i += 5) {
      const result = await api("/screen", { method: "POST", json: { jd_id: jobId, cv_ids: pending.slice(i, i + 5), limit: 5 } });
      errors.push(...result.errors);
      await list.reload();
    }
    if (errors.length) throw new Error(`${errors.length} hồ sơ chấm lỗi: ${errors[0].error}`);
    return `Đã chấm ${pending.length} hồ sơ.`;
  });

  const setStatus = (id, status) => run(async () => {
    await api(`/applications/${id}`, { method: "PATCH", json: { status } });
    await list.reload();
  });
  const reparse = (cvId) => run(async () => {
    await api(`/cvs/${cvId}/parse?force=true`, { method: "POST" });
    await list.reload();
    return "Đã phân tích lại.";
  });

  return (
    <Loading state={list}>
      {(items) => (
        <section className="card scroll">
          <div className="row">
            <button disabled={busy} onClick={() => scoreAll(items)}>{busy ? "Đang xử lý…" : "Chấm hồ sơ chưa có điểm"}</button>
            <button className="ghost" disabled={busy} onClick={list.reload}>Làm mới</button>
            <Notice message={message} />
          </div>
          <table>
            <thead><tr><th>Ứng viên</th><th>Liên hệ</th><th>Ngày nộp</th><th>CV</th><th>Điểm</th><th>Trạng thái</th></tr></thead>
            <tbody>
              {items.map((a) => (
                <tr key={a.id}>
                  <td><Link to={`/hr/candidates/${a.cv_id}`}>{a.full_name}</Link></td>
                  <td>{a.email}<br /><span className="muted">{a.phone}</span></td>
                  <td>{date(a.created_at)}</td>
                  <td>
                    <button className="link" onClick={() => run(() => openCv(a.cv_id))}>Xem PDF</button><br />
                    <span className="muted">{PARSE[a.parse_status]}</span>
                    {["failed", "pending"].includes(a.parse_status) && <button className="link" disabled={busy} onClick={() => reparse(a.cv_id)}>Phân tích lại</button>}
                  </td>
                  <td><Score value={a.total_score} band={a.band} /></td>
                  <td>
                    <select value={a.status} disabled={busy} aria-label={`Trạng thái của ${a.full_name}`} onChange={(e) => setStatus(a.id, e.target.value)}>
                      {Object.entries(APP_STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!items.length && <p className="muted">Chưa có ai nộp đơn.</p>}
        </section>
      )}
    </Loading>
  );
}

export function JobDetail() {
  const { id } = useParams();
  const isNew = id === "new";
  const navigate = useNavigate();
  const [tab, setTab] = useState("applicants");
  const job = useLoad(() => (isNew ? Promise.resolve(EMPTY_JOB) : api(`/jds/${id}`)), [id]);
  const current = isNew ? "edit" : tab;

  // Chờ dữ liệu đúng vị trí trước khi dựng form
  if (!isNew && !job.error && job.data?.jd_id !== id) return <p className="muted">Đang tải…</p>;
  return (
    <Loading state={job}>
      {(data) => (
        <>
          <Link to="/hr/jobs">← Vị trí</Link>
          <h1>{isNew ? "Tạo vị trí" : data.title}</h1>
          {!isNew && (
            <div className="tabs">
              <button className={current === "applicants" ? "on" : ""} onClick={() => setTab("applicants")}>Ứng viên</button>
              <button className={current === "edit" ? "on" : ""} onClick={() => { job.reload(); setTab("edit"); }}>Mô tả và tiêu chí</button>
              <Link to={`/hr/compare?jd=${id}`} className="button ghost">So sánh ứng viên</Link>
              {data.status === "open" && <a href={`/jobs/${id}`} target="_blank" rel="noreferrer">Xem trang công khai ↗</a>}
            </div>
          )}
          {current === "applicants"
            ? <Applicants jobId={id} />
            : <JobForm key={id} initial={data} isNew={isNew} onReload={job.reload} onSaved={(saved) => isNew && navigate(`/hr/jobs/${saved}`, { replace: true })} />}
        </>
      )}
    </Loading>
  );
}
