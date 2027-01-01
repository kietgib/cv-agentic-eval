import { useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api } from "../api";
import { company } from "../company";
import { ChatIcon, CodeIcon, SearchIcon, ShieldCheckIcon, SparkIcon, UploadIcon } from "../components/Icons";
import { Loading, Notice, useAction, useLoad, WORK_MODES } from "../ui";

const HIGHLIGHT_ICONS = [ShieldCheckIcon, CodeIcon, SparkIcon];
const PROCESS_ICONS = [UploadIcon, SearchIcon, ChatIcon];

const JobCard = ({ job, featured = false }) => (
  <div className={`card job ${featured ? "job-featured" : ""}`}>
    <div className="heading">
      <div>
        <span className="badge open">Đang mở</span>
        <h3><Link to={`/jobs/${job.jd_id}`}>{job.title}</Link></h3>
      </div>
    </div>
    <p className="muted">{job.location} · {WORK_MODES[job.work_mode]} · từ {job.min_years_exp} năm kinh nghiệm</p>
    {job.description && (
      <p className="job-desc">
        {job.description.slice(0, 160)}{job.description.length > 160 ? "…" : ""}
      </p>
    )}
    <div className="chips">{job.must_have_skills.map((skill) => <span key={skill}>{skill}</span>)}</div>
    <div className="row job-actions">
      <Link to={`/jobs/${job.jd_id}`} className="button">Xem chi tiết &amp; Ứng tuyển</Link>
      <a href={`/public/jobs/${job.jd_id}/pdf`} target="_blank" rel="noreferrer" className="button ghost">
        Đọc JD (PDF) ↗
      </a>
    </div>
  </div>
);

export function Home() {
  const jobs = useLoad(() => api("/public/jobs"));
  return (
    <>
      <section className="hero-card">
        <div>
          <span className="eyebrow">Cơ hội nghề nghiệp tại {company.name}</span>
          <h1>{company.tagline}</h1>
          <p>{company.about}</p>
          <div className="row">
            <Link to="/jobs" className="button">Xem vị trí đang tuyển</Link>
            <a href="#quy-trinh" className="button ghost">Quy trình ứng tuyển</a>
          </div>
        </div>
        <img className="hero-img" src="/images/hero-recruitment.jpg" alt="Đội ngũ tuyển dụng và ứng viên tại HireGuard Talent" />
      </section>

      <section className="featured-jobs">
        <div className="heading">
          <div>
            <h2>Vị trí mới nhất đang tuyển</h2>
            <p className="subtitle">Thông tin tuyển dụng cập nhật trực tiếp — xem mô tả chi tiết, đọc bản PDF JD và nộp CV ngay.</p>
          </div>
          <Link to="/jobs" className="button ghost">Xem tất cả vị trí →</Link>
        </div>
        <Loading state={jobs}>
          {(items) => items.length
            ? <div className="grid">{items.slice(0, 4).map((job) => <JobCard job={job} featured key={job.jd_id} />)}</div>
            : <p className="card muted">Hiện chưa có vị trí nào đang mở.</p>}
        </Loading>
      </section>

      <section className="grid three">
        {company.highlights.map(([title, text], idx) => {
          const IconComp = HIGHLIGHT_ICONS[idx % HIGHLIGHT_ICONS.length];
          return (
            <div className="card" key={title}>
              <div className="icon-badge"><IconComp /></div>
              <h3>{title}</h3>
              <p className="muted">{text}</p>
            </div>
          );
        })}
      </section>
      <section id="quy-trinh" className="card">
        <h2>Quy trình ứng tuyển minh bạch</h2>
        <p className="subtitle">Mọi hồ sơ được xem xét công bằng dựa trên kinh nghiệm thực tế và kỹ năng phù hợp với vị trí.</p>
        <div className="grid three">
          {(company.process || []).map(([step, desc], idx) => {
            const StepIcon = PROCESS_ICONS[idx % PROCESS_ICONS.length];
            return (
              <div key={step}>
                <div className="icon-badge"><StepIcon /></div>
                <h3>{step}</h3>
                <p className="muted">{desc}</p>
              </div>
            );
          })}
        </div>
      </section>
      <section className="trust-strip">
        <div className="heading">
          <h2>Cam kết bảo mật &amp; công bằng</h2>
          <Link to="/policy">Xem chính sách chi tiết →</Link>
        </div>
        <div className="grid three">
          {(company.trust || []).map(([title, desc]) => (
            <div key={title}>
              <h3>{title}</h3>
              <p className="muted">{desc}</p>
            </div>
          ))}
        </div>
      </section>
    </>
  );
}

export function PublicJobs() {
  const jobs = useLoad(() => api("/public/jobs"));
  const [location, setLocation] = useState("");
  return (
    <Loading state={jobs}>
      {(items) => {
        const shown = items.filter((job) => !location || job.location === location);
        return (
          <>
            <div className="heading">
              <div>
                <h1>Vị trí đang tuyển</h1>
                <p className="subtitle">Chọn vị trí phù hợp để xem mô tả chi tiết, yêu cầu kỹ năng và nộp CV PDF trực tiếp.</p>
              </div>
              <select value={location} onChange={(e) => setLocation(e.target.value)} aria-label="Lọc theo địa điểm">
                <option value="">Mọi địa điểm</option>
                {[...new Set(items.map((job) => job.location))].map((value) => <option key={value}>{value}</option>)}
              </select>
            </div>
            <div className="grid">{shown.map((job) => <JobCard job={job} key={job.jd_id} />)}</div>
            {!shown.length && <p className="muted">Chưa có vị trí phù hợp.</p>}
          </>
        );
      }}
    </Loading>
  );
}

function ApplyForm({ jobId }) {
  const { busy, message, run } = useAction();
  const [done, setDone] = useState(false);
  const submit = (event) => {
    event.preventDefault();
    const form = new FormData(event.target);
    form.set("consent", "true");
    run(async () => {
      if (form.get("file").size > 10 * 1024 * 1024) throw new Error("File vượt quá 10 MB");
      await api(`/public/jobs/${jobId}/apply`, { method: "POST", form });
      setDone(true);
    });
  };
  if (done) return <div className="card"><h2>Đã nộp hồ sơ</h2><p>Cảm ơn bạn. Bộ phận tuyển dụng sẽ liên hệ qua email nếu phù hợp.</p></div>;
  return (
    <form className="card stack" onSubmit={submit}>
      <h2>Nộp hồ sơ ứng tuyển</h2>
      <p className="muted">Hồ sơ của bạn được bảo mật và chỉ sử dụng cho mục đích tuyển dụng tại {company.name}.</p>
      <label>Họ và tên<input name="full_name" required minLength={2} maxLength={100} autoComplete="name" /></label>
      <label>Email<input name="email" type="email" required autoComplete="email" /></label>
      <label>Số điện thoại<input name="phone" pattern="[0-9+ .\(\)\-]*" maxLength={20} autoComplete="tel" /></label>
      <label>CV (PDF, tối đa 10 MB)<input name="file" type="file" accept="application/pdf" required /></label>
      <label className="check">
        <input type="checkbox" required />
        <span>Tôi đồng ý cho công ty lưu và xử lý dữ liệu cá nhân trong hồ sơ để phục vụ tuyển dụng, bao gồm phân tích CV bằng công cụ AI.</span>
      </label>
      <button disabled={busy}>{busy ? "Đang gửi…" : "Nộp hồ sơ"}</button>
      <Notice message={message} />
    </form>
  );
}

export function PublicJob() {
  const { id } = useParams();
  const [showPdf, setShowPdf] = useState(false);
  const job = useLoad(() => api(`/public/jobs/${encodeURIComponent(id)}`), [id]);
  return (
    <Loading state={job}>
      {(data) => (
        <div className="split">
          <article className="stack">
            <Link to="/jobs">← Tất cả vị trí</Link>
            <h1>{data.title}</h1>
            <p className="muted">{data.location} · {WORK_MODES[data.work_mode]} · từ {data.min_years_exp} năm kinh nghiệm</p>
            <div className="row">
              <button type="button" className="ghost" onClick={() => setShowPdf((v) => !v)}>
                {showPdf ? "Ẩn bản JD PDF" : "Xem bản JD PDF trực tiếp"}
              </button>
              <a href={`/public/jobs/${data.jd_id}/pdf`} target="_blank" rel="noreferrer" className="button ghost">
                Mở file JD PDF ↗
              </a>
            </div>
            {showPdf && (
              <iframe
                className="pdf-frame"
                title={`JD PDF ${data.title}`}
                src={`/public/jobs/${data.jd_id}/pdf`}
              />
            )}
            {data.description && <><h2>Mô tả công việc</h2><p className="pre">{data.description}</p></>}
            <h2>Yêu cầu</h2>
            <div className="chips">{data.must_have_skills.map((s) => <span key={s}>{s}</span>)}</div>
            {data.nice_to_have_skills?.length > 0 && (
              <><h3>Là lợi thế</h3><div className="chips">{data.nice_to_have_skills.map((s) => <span key={s}>{s}</span>)}</div></>
            )}
            {data.benefits && <><h2>Quyền lợi</h2><p className="pre">{data.benefits}</p></>}
          </article>
          <ApplyForm jobId={data.jd_id} key={data.jd_id} />
        </div>
      )}
    </Loading>
  );
}

export function PolicyPage() {
  return (
    <div className="stack">
      <div>
        <Link to="/">← Trang chủ</Link>
        <h1>Chính sách bảo mật &amp; Cam kết tuyển dụng</h1>
        <p className="subtitle">
          Thông tin về cách {company.name} xử lý dữ liệu cá nhân, ẩn danh PII và đảm bảo công bằng khi sàng lọc hồ sơ.
        </p>
      </div>
      {company.policies.map((item) => (
        <section className="card" key={item.title}>
          <h2>{item.title}</h2>
          <p className="muted">{item.body}</p>
        </section>
      ))}
      <section className="card">
        <h2>Liên hệ phụ trách dữ liệu</h2>
        <p className="muted">
          {company.contact.address} · Email:{" "}
          <a href={`mailto:${company.contact.email}`}>{company.contact.email}</a> · Hotline: {company.contact.phone}
        </p>
      </section>
    </div>
  );
}
