/**
 * 公共组件：导航、页脚、加载态、空态、状态徽标、分页、权限守卫。
 * 作者：裴杞涵 2024214392
 */
import { Link, NavLink, Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function Navbar() {
  const { user, isLibrarian, logout } = useAuth();

  const linkClass = ({ isActive }) => (isActive ? "nav-link active" : "nav-link");

  return (
    <header className="site-header">
      <div className="container header-inner">
        <Link className="brand" to="/">
          <span className="brand-mark">📚</span>
          <span>图书借阅管理系统</span>
        </Link>

        <nav className="main-nav">
          <NavLink to="/" end className={linkClass}>首页</NavLink>
          <NavLink to="/books" className={linkClass}>图书检索</NavLink>
          {user && <NavLink to="/my-borrows" className={linkClass}>我的借阅</NavLink>}
          {isLibrarian && <NavLink to="/manage/borrows" className={linkClass}>借阅审批</NavLink>}
          {isLibrarian && <NavLink to="/manage/books" className={linkClass}>图书管理</NavLink>}
          {isLibrarian && <NavLink to="/manage/dashboard" className={linkClass}>仪表盘</NavLink>}
        </nav>

        <div className="nav-user">
          {user ? (
            <>
              <Link className="user-chip" to="/profile">
                {user.display_name}
                <span className="role-tag">{isLibrarian ? "馆员" : "读者"}</span>
              </Link>
              <button className="btn btn-ghost btn-sm" type="button" onClick={logout}>退出</button>
            </>
          ) : (
            <>
              <Link className="btn btn-ghost btn-sm" to="/login">登录</Link>
              <Link className="btn btn-primary btn-sm" to="/register">注册</Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="site-footer">
      <div className="container">
        <p>图书借阅管理系统 · 软件工程实验（实验3&4） · 裴杞涵 2024214392</p>
        <p className="muted">React 18 + Vite 前端 · Flask REST API 后端 · SQLite 持久化</p>
      </div>
    </footer>
  );
}

export function Layout() {
  return (
    <>
      <Navbar />
      <main className="container">
        <Outlet />
      </main>
      <Footer />
    </>
  );
}

export function Loading({ text = "加载中…" }) {
  return (
    <div className="loading">
      <span className="spinner" aria-hidden="true" />
      <span className="muted">{text}</span>
    </div>
  );
}

export function EmptyState({ children }) {
  return <p className="muted empty-state">{children}</p>;
}

const STATUS_TONES = {
  pending: "pending",
  borrowed: "borrowed",
  returned: "returned",
  overdue: "overdue",
  cancelled: "cancelled",
};

export function StatusBadge({ status, label }) {
  const tone = STATUS_TONES[status] || "cancelled";
  return <span className={`badge badge-${tone}`}>{label}</span>;
}

export function Pagination({ page, pages, onChange }) {
  if (!pages || pages <= 1) return null;
  return (
    <nav className="pager">
      <button className="btn btn-ghost btn-sm" type="button" disabled={page <= 1} onClick={() => onChange(page - 1)}>
        上一页
      </button>
      <span className="muted">{page} / {pages}</span>
      <button className="btn btn-ghost btn-sm" type="button" disabled={page >= pages} onClick={() => onChange(page + 1)}>
        下一页
      </button>
    </nav>
  );
}

/** 需要登录（可限定馆员）的页面守卫 */
export function RequireAuth({ librarian = false, children }) {
  const { user, loading, isLibrarian } = useAuth();
  const location = useLocation();

  if (loading) return <Loading text="正在校验登录状态…" />;
  if (!user) return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  if (librarian && !isLibrarian) {
    return (
      <div className="card center-card">
        <h2>没有访问权限</h2>
        <p className="muted">该页面仅图书管理员可访问。</p>
        <Link className="btn btn-primary" to="/">返回首页</Link>
      </div>
    );
  }
  return children;
}
