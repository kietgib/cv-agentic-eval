const KEY = "hr-session";

export const session = {
  get: () => JSON.parse(sessionStorage.getItem(KEY) || "null"),
  set: (value) => sessionStorage.setItem(KEY, JSON.stringify(value)),
  clear: () => sessionStorage.removeItem(KEY),
};

export async function api(path, { method = "GET", json, form } = {}) {
  const headers = {};
  const current = session.get();
  if (current) headers.Authorization = "Bearer " + current.token;
  if (json) headers["Content-Type"] = "application/json";

  const res = await fetch(path, { method, headers, body: json ? JSON.stringify(json) : form });
  const data = await res.json().catch(() => ({}));
  // Mọi API trả {success, code, message, data, request_id}
  if (res.ok) return data.data;

  if (res.status === 401 && current && !path.startsWith("/auth/token")) {
    session.clear();
    window.location.assign("/hr/login");
  }
  let message = data.message || `Lỗi ${res.status}`;
  if (data.errors) message += ": " + data.errors.map((item) => `${item.field}: ${item.message}`).join("; ");
  if (res.status >= 500 && data.request_id) message += ` (mã lỗi: ${data.request_id})`;
  throw new Error(message);
}

export async function openCv(cvId) {
  // Mở tab trước khi chờ API để trình duyệt không chặn popup
  const tab = window.open("", "_blank");
  try {
    const { url } = await api(`/cvs/${cvId}/url`);
    if (tab) {
      tab.opener = null;
      tab.location = url;
    }
  } catch (error) {
    tab?.close();
    throw error;
  }
}
