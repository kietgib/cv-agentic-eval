import { Link, useLocation, useNavigate } from "react-router-dom";

import { api, session } from "../api";
import { Notice, useAction } from "../ui";

export function Login() {
  const { busy, message, run } = useAction();
  const navigate = useNavigate();
  const registered = useLocation().state?.registered;
  const submit = (event) => {
    event.preventDefault();
    const { username, password } = Object.fromEntries(new FormData(event.target));
    run(async () => {
      const data = await api("/auth/token", { method: "POST", json: { username, password } });
      session.set({ token: data.access_token, role: data.role, username });
      navigate("/hr/dashboard");
    });
  };
  return (
    <form className="card stack narrow" onSubmit={submit}>
      <h1>Đăng nhập HR</h1>
      {registered && <p className="notice ok">Đã tạo tài khoản. Mời bạn đăng nhập.</p>}
      <label>Tên đăng nhập<input name="username" required autoComplete="username" /></label>
      <label>Mật khẩu<input name="password" type="password" required autoComplete="current-password" /></label>
      <button disabled={busy}>Đăng nhập</button>
      <Notice message={message} />
      <p className="muted">Có mã mời? <Link to="/hr/register">Tạo tài khoản</Link></p>
    </form>
  );
}

export function Register() {
  const { busy, message, run } = useAction();
  const navigate = useNavigate();
  const submit = (event) => {
    event.preventDefault();
    const { confirm, ...data } = Object.fromEntries(new FormData(event.target));
    run(async () => {
      if (confirm !== data.password) throw new Error("Mật khẩu nhập lại không khớp");
      await api("/auth/register", { method: "POST", json: data });
      navigate("/hr/login", { state: { registered: true } });
    });
  };
  return (
    <form className="card stack narrow" onSubmit={submit}>
      <h1>Đăng ký tài khoản HR</h1>
      <label>Mã mời<input name="invite_code" required minLength={8} /></label>
      <label>Tên đăng nhập<input name="username" required minLength={3} maxLength={32} pattern="[A-Za-z0-9_.\-]+" autoComplete="username" /></label>
      <label>Mật khẩu (từ 8 ký tự)<input name="password" type="password" required minLength={8} autoComplete="new-password" /></label>
      <label>Nhập lại mật khẩu<input name="confirm" type="password" required autoComplete="new-password" /></label>
      <button disabled={busy}>Tạo tài khoản</button>
      <Notice message={message} />
      <p className="muted"><Link to="/hr/login">← Quay lại đăng nhập</Link></p>
    </form>
  );
}
