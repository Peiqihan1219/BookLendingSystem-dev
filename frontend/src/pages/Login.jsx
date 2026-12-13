/**
 * 登录页：登录成功后回到来源页面（或首页）。
 * 作者：裴杞涵 2024214392
 */
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../context/ToastContext.jsx";

export default function Login() {
  const { login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function update(key) {
    return (event) => setForm((prev) => ({ ...prev, [key]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const result = await login(form.username.trim(), form.password);
      toast.success(result.message);
      navigate(location.state?.from || "/", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-wrap">
      <div className="card auth-card">
        <h1 className="card-title">账号登录</h1>
        <p className="muted">演示账号：管理员 admin / admin123，读者 reader / reader123</p>
        <form className="form" onSubmit={handleSubmit}>
          {error && <div className="form-error">{error}</div>}
          <label className="field">
            <span>用户名</span>
            <input type="text" value={form.username} onChange={update("username")} required autoFocus />
          </label>
          <label className="field">
            <span>密码</span>
            <input type="password" value={form.password} onChange={update("password")} required />
          </label>
          <button className="btn btn-primary btn-block" type="submit" disabled={submitting}>
            {submitting ? "登录中…" : "登录"}
          </button>
        </form>
        <p className="muted center">还没有账号？<Link to="/register">注册读者账号</Link></p>
      </div>
    </div>
  );
}
