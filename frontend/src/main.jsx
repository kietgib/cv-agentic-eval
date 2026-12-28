import { createRoot } from "react-dom/client";
import { BrowserRouter, Link, Navigate, NavLink, Outlet, Route, Routes, useNavigate } from "react-router-dom";

import { session } from "./api";
import { company } from "./company";
import Assistant from "./pages/assistant";
import { Login, Register } from "./pages/auth";
import { CandidateDetail, Candidates } from "./pages/candidates";
import Dashboard from "./pages/dashboard";
import { JobDetail, JobList } from "./pages/jobs";
import { Home, PublicJob, PublicJobs } from "./pages/public";
import Team from "./pages/team";
import "./styles.css";

function PublicLayout() {
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">{company.name}</Link>
        <nav>
          <NavLink to="/jobs">Vị trí tuyển dụng</NavLink>
          <NavLink to="/hr/login" className="quiet">Dành cho HR</NavLink>
        </nav>
      </header>
      <main className="page"><Outlet /></main>
    </>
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
        <Link to="/hr/dashboard" className="brand">Cổng HR</Link>
        <NavLink to="/hr/dashboard">Tổng quan</NavLink>
        <NavLink to="/hr/jobs">Vị trí</NavLink>
        <NavLink to="/hr/candidates">Ứng viên</NavLink>
        <NavLink to="/hr/assistant">Trợ lý</NavLink>
        {user.role === "admin" && <NavLink to="/hr/team">Đội ngũ</NavLink>}
        <div className="spacer" />
        <span className="muted">{user.username}</span>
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
        <Route path="assistant" element={<Assistant />} />
        <Route path="team" element={<Team />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </BrowserRouter>,
);
