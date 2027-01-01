import { useState } from "react";

import { api } from "../api";
import { date, Loading, Notice, useAction, useLoad } from "../ui";

export default function Team() {
  const users = useLoad(() => api("/auth/users"));
  const [invite, setInvite] = useState(null);
  const { busy, message, run } = useAction();
  const create = () => run(async () => setInvite(await api("/auth/invites", { method: "POST" })));
  return (
    <>
      <h1>Đội ngũ HR</h1>
      <section className="card stack">
        <p>Mỗi mã mời tạo được một tài khoản và hết hạn sau 7 ngày. Mã chỉ hiện một lần.</p>
        <div className="row"><button onClick={create} disabled={busy}>Tạo mã mời</button></div>
        {invite && (
          <div className="notice ok">
            <code className="code">{invite.code}</code> (hết hạn {date(invite.expires_at)}). Người được mời đăng ký tại {window.location.origin}/hr/register
          </div>
        )}
        <Notice message={message} />
      </section>
      <Loading state={users}>
        {(items) => (
          <section className="card scroll">
            <table>
              <thead><tr><th>Tài khoản</th><th>Vai trò</th><th>Ngày tạo</th></tr></thead>
              <tbody>{items.map((u) => <tr key={u.username}><td>{u.username}</td><td>{u.role}</td><td>{date(u.created_at)}</td></tr>)}</tbody>
            </table>
            {!items.length && <p className="muted">Chưa có tài khoản HR nào ngoài quản trị viên.</p>}
          </section>
        )}
      </Loading>
    </>
  );
}
