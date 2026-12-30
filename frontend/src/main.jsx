import { createRoot } from "react-dom/client";
import { BrowserRouter, Link, Navigate, NavLink, Outlet, Route, Routes, useNavigate } from "react-router-dom";

import { session } from "./api";
import { company } from "./company";
import Assistant from "./pages/assistant";
import { Login, Register } from "./pages/auth";
import { CandidateDetail, Candidates } from "./pages/candidates";
import ComparePage from "./pages/compare";
import Dashboard from "./pages/dashboard";
import EvalPage from "./pages/eval";
import { JobDetail, JobList } from "./pages/jobs";
import { Home, PublicJob, PublicJobs } from "./pages/public";
import Team from "./pages/team";
import "./styles.css";

function PublicLayout() {
  return (
    <div className="public-shell">
      <header className="topbar">
        <Link to="/" className="brand">{company.name}</Link>
        <nav>
          <NavLink to="/jobs">Vị trí tuyển dụng</NavLink>
          <NavLink to="/hr/login" className="quiet">Cổng HR</NavLink>
        </nav>
      </header>
      <main className="page"><Outlet /></main>
      <footer className="footer">
        <div className="footer-inner">
          <span>{company.name} — Tuyển dụng minh bạch dựa trên năng lực thực tế.</span>
          <div className="row">
            <Link to="/jobs">Vị trí đang mở</Link>
            <Link to="/hr/login" className="quiet">Đăng nhập HR</Link>
          </div>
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
          {company.name}
          <span className="brand-sub">Cổng sàng lọc CV</span>
        </Link>
        <NavLink to="/hr/dashboard">Tổng quan</NavLink>
        <NavLink to="/hr/jobs">Vị trí tuyển dụng</NavLink>
        <NavLink to="/hr/candidates">Kho ứng viên</NavLink>
        <NavLink to="/hr/assistant">Trợ lý tuyển dụng</NavLink>
        <NavLink to="/hr/eval">Đánh giá hệ thống</NavLink>
        {user.role === "admin" && <NavLink to="/hr/team">Đội ngũ HR</NavLink>}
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

createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <Routes>
      <Route element={<PublicLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/jobs" element={<PublicJobs />} />
        <Route path="/jobs/:id" element={<PublicJob />} />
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
