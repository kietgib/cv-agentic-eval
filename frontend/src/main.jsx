import { createRoot } from "react-dom/client";
import { BrowserRouter, Link, Navigate, NavLink, Outlet, Route, Routes, useNavigate } from "react-router-dom";

import { session } from "./api";
import { company } from "./company";
import {
  BrandLogo,
  BriefcaseIcon,
  ChartIcon,
  ChatIcon,
  DashboardIcon,
  LockIcon,
  UsersIcon,
} from "./components/Icons";
import Assistant from "./pages/assistant";
import { Login, Register } from "./pages/auth";
import { CandidateDetail, Candidates } from "./pages/candidates";
import ComparePage from "./pages/compare";
import Dashboard from "./pages/dashboard";
import EvalPage from "./pages/eval";
import { JobDetail, JobList } from "./pages/jobs";
import { Home, PolicyPage, PublicJob, PublicJobs } from "./pages/public";
import Team from "./pages/team";
import "./styles.css";

function PublicLayout() {
  return (
    <div className="public-shell">
      <header className="topbar">
        <Link to="/" className="brand brand-row">
          <BrandLogo />
          <span>{company.name}</span>
        </Link>
        <nav>
          <NavLink to="/jobs">Vị trí tuyển dụng</NavLink>
          <NavLink to="/policy">Chính sách &amp; Bảo mật</NavLink>
          <NavLink to="/hr/login" className="quiet">Cổng HR</NavLink>
        </nav>
      </header>
      <main className="page"><Outlet /></main>
      <footer className="footer">
        <div className="footer-grid">
          <div className="footer-col">
            <div className="brand-row">
              <BrandLogo />
              <h4>{company.name}</h4>
            </div>
            <span>{company.contact.address}</span>
            <span>Email: <a href={`mailto:${company.contact.email}`}>{company.contact.email}</a></span>
            <span>Hotline: {company.contact.phone} · {company.contact.hours}</span>
          </div>
          <div className="footer-col">
            <h4>Tuyển dụng</h4>
            <Link to="/jobs">Vị trí đang mở</Link>
            <a href="/#quy-trinh">Quy trình ứng tuyển</a>
            <Link to="/hr/login">Đăng nhập Cổng HR</Link>
          </div>
          <div className="footer-col">
            <h4>Chính sách &amp; Bảo mật</h4>
            <Link to="/policy">Bảo mật dữ liệu cá nhân (PII)</Link>
            <Link to="/policy">Cam kết đánh giá công bằng</Link>
            <Link to="/policy">Điều khoản xử lý hồ sơ</Link>
          </div>
        </div>
        <div className="footer-bottom">
          <span>© {new Date().getFullYear()} {company.name}. Mọi quyền được bảo lưu.</span>
          <span className="brand-row"><LockIcon /> Dữ liệu CV được mã hóa và ẩn danh PII tự động</span>
        </div>
      </footer>
    </div>
  );
}

function HrLayout() {
  const user = session.get();
  const navigate = useNavigate();
  if (!user) return <Navigate to="/hr/login" replace />;
  const logout = () => { session.clear(); navigate("/hr/login"); };
  return (
    <div className="shell">
      <aside>
        <Link to="/hr/dashboard" className="brand">
          <span className="brand-row">
            <BrandLogo />
            <span>
              {company.name}
              <span className="brand-sub">Cổng sàng lọc CV</span>
            </span>
          </span>
        </Link>
        <NavLink to="/hr/dashboard" className="nav-item"><DashboardIcon /><span>Tổng quan</span></NavLink>
        <NavLink to="/hr/jobs" className="nav-item"><BriefcaseIcon /><span>Vị trí tuyển dụng</span></NavLink>
        <NavLink to="/hr/candidates" className="nav-item"><UsersIcon /><span>Kho ứng viên</span></NavLink>
        <NavLink to="/hr/assistant" className="nav-item"><ChatIcon /><span>Trợ lý tuyển dụng</span></NavLink>
        <NavLink to="/hr/eval" className="nav-item"><ChartIcon /><span>Đánh giá hệ thống</span></NavLink>
        {user.role === "admin" && <NavLink to="/hr/team" className="nav-item"><ShieldCheckNav /><span>Đội ngũ HR</span></NavLink>}
        <div className="spacer" />
        <div className="user-pill">
          <b>{user.username}</b><br />
          <span className="muted">{user.role === "admin" ? "Quản trị viên" : "Chuyên viên HR"}</span>
        </div>
        <button className="ghost" onClick={logout}>Đăng xuất</button>
      </aside>
      <main className="page"><Outlet /></main>
    </div>
  );
}

function ShieldCheckNav() {
  return (
    <svg className="icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 3l7 3v5c0 5-3.5 9.4-7 10.7C8.5 20.4 5 16 5 11V6l7-3z" />
      <path d="M9 12l2 2 4-4" />
    </svg>
  );
}

createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <Routes>
      <Route element={<PublicLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/jobs" element={<PublicJobs />} />
        <Route path="/jobs/:id" element={<PublicJob />} />
        <Route path="/policy" element={<PolicyPage />} />
        <Route path="/hr/login" element={<Login />} />
        <Route path="/hr/register" element={<Register />} />
      </Route>
      <Route path="/hr" element={<HrLayout />}>
        <Route index element={<Navigate to="dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="jobs" element={<JobList />} />
        <Route path="jobs/:id" element={<JobDetail />} />
        <Route path="candidates" element={<Candidates />} />
        <Route path="candidates/:id" element={<CandidateDetail />} />
        <Route path="compare" element={<ComparePage />} />
        <Route path="assistant" element={<Assistant />} />
        <Route path="eval" element={<EvalPage />} />
        <Route path="team" element={<Team />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </BrowserRouter>,
);
