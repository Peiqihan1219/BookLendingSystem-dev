/**
 * 读者注册页：密码一致性在前端先校验一遍，最终以后端校验为准。
 * 作者：裴杞涵 2024214392
 */
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../context/ToastContext.jsx";

const EMPTY = { username: "", real_name: "", student_no: "", email: "", password: "", confirm: "" };

export default function Register() {
  const { register } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function update(key) {
    return (event) => setForm((prev) => ({ ...prev, [key]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (form.password !== form.confirm) {
      setError("两次输入的密码不一致");
      return;
    }

    setSubmitting(true);
    try {
      const result = await register(form);
      toast.success(result.message || "注册成功，请登录");
      navigate("/login", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-wrap">
      <div className="card auth-card">
        <h1 className="card-title">读者注册</h1>
        <form className="form" onSubmit={handleSubmit}>
          {error && <div className="form-error">{error}</div>}
          <label className="field">
            <span>用户名 *（3~20 个字符）</span>
            <input type="text" value={form.username} onChange={update("username")} minLength={3} maxLength={20} required />
          </label>
          <label className="field">
            <span>真实姓名 *</span>
            <input type="text" value={form.real_name} onChange={update("real_name")} required />
          </label>
          <div className="field-row">
            <label className="field">
              <span>学号</span>
              <input type="text" value={form.student_no} onChange={update("student_no")} />
            </label>
            <label className="field">
              <span>邮箱</span>
              <input type="email" value={form.email} onChange={update("email")} />
            </label>
          </div>
          <div className="field-row">
            <label className="field">
              <span>密码 *（至少 6 位）</span>
              <input type="password" value={form.password} onChange={update("password")} minLength={6} required />
            </label>
            <label className="field">
              <span>确认密码 *</span>
              <input type="password" value={form.confirm} onChange={update("confirm")} minLength={6} required />
            </label>
          </div>
          <button className="btn btn-primary btn-block" type="submit" disabled={submitting}>
            {submitting ? "提交中…" : "注册"}
          </button>
        </form>
        <p className="muted center">已有账号？<Link to="/login">直接登录</Link></p>
      </div>
    </div>
  );
}
