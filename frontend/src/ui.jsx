import { useCallback, useEffect, useState } from "react";

export const WORK_MODES = { onsite: "Tại văn phòng", hybrid: "Kết hợp", remote: "Từ xa" };
export const JOB_STATUS = { draft: "Nháp", open: "Đang mở", closed: "Đã đóng" };
export const APP_STATUS = { new: "Mới", screening: "Đang xét", interview: "Phỏng vấn", rejected: "Từ chối", hired: "Đã nhận" };
export const BANDS = { shortlist: "Nổi bật", borderline: "Cân nhắc", below_threshold: "Chưa đạt" };
export const PARSE = { pending: "Đang chờ", parsed: "Đã phân tích", failed: "Lỗi", needs_ocr: "File scan", needs_review: "Cần kiểm tra" };

export function useLoad(loader, deps = []) {
  const [state, setState] = useState({ data: null, error: "", loading: true });
  const reload = useCallback(async () => {
    try {
      const data = await loader();
      setState({ data, error: "", loading: false });
    } catch (error) {
      setState({ data: null, error: error.message, loading: false });
    }
  }, deps); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { reload(); }, [reload]);
  return { ...state, reload };
}

export function useAction() {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);
  const run = async (task) => {
    setBusy(true);
    setMessage(null);
    try {
      const text = await task();
      if (text) setMessage({ type: "ok", text });
    } catch (error) {
      setMessage({ type: "error", text: error.message });
    } finally {
      setBusy(false);
    }
  };
  return { busy, message, run };
}

export const Notice = ({ message }) =>
  message ? <p className={"notice " + message.type} role="status">{message.text}</p> : null;

export function Loading({ state, children }) {
  if (state.loading) return <p className="muted">Đang tải…</p>;
  if (state.error) return <p className="notice error">{state.error}</p>;
  return children(state.data);
}

export const Score = ({ value, band }) =>
  value == null ? <span className="muted">Chưa chấm</span> : <span className={"badge " + band}>{value} · {BANDS[band]}</span>;

export const date = (value) => new Date(value).toLocaleDateString("vi-VN");
