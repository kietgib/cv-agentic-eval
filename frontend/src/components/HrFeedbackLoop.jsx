import { useEffect, useState } from "react";

import { api } from "../api";
import { Notice, Score, useAction, useLoad } from "../ui";

export default function HrFeedbackLoop({ onDone }) {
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
