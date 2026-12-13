/**
 * 个人中心：账号资料 + 借阅概览。
 * 作者：裴杞涵 2024214392
 */
import { useEffect, useState } from "react";
import { api } from "../api/client";
import { Loading, StatusBadge } from "../components/common.jsx";
import { useToast } from "../context/ToastContext.jsx";

export default function Profile() {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .profile()
      .then(setData)
      .catch((error) => toast.error(error.message))
      .finally(() => setLoading(false));
  }, [toast]);

  if (loading) return <Loading />;
  if (!data) return null;

  const { user, records } = data;

  return (
    <>
      <div className="card">
        <h1 className="card-title">个人中心</h1>
        <dl className="info-list">
          <div><dt>用户名</dt><dd>{user.username}</dd></div>
          <div><dt>姓名</dt><dd>{user.display_name}</dd></div>
          <div><dt>角色</dt><dd>{user.is_librarian ? "图书管理员" : "读者"}</dd></div>
          {user.is_librarian ? (
            <div><dt>工号</dt><dd>{user.employee_no || "—"}</dd></div>
          ) : (
            <div><dt>学号</dt><dd>{user.student_no || "—"}</dd></div>
          )}
          <div><dt>邮箱</dt><dd>{user.email || "—"}</dd></div>
          <div><dt>注册时间</dt><dd>{user.created_at ? user.created_at.slice(0, 16).replace("T", " ") : "—"}</dd></div>
        </dl>
      </div>

      <div className="card">
        <h2 className="card-title">借阅概览</h2>
        {records.length ? (
          <table className="table">
            <thead>
              <tr><th>图书</th><th>状态</th><th>借出日期</th><th>应还日期</th><th>归还日期</th><th>罚款</th></tr>
            </thead>
            <tbody>
              {records.map((record) => (
                <tr key={record.id}>
                  <td>{record.book?.title}</td>
                  <td><StatusBadge status={record.status} label={record.status_label} /></td>
                  <td>{record.borrow_date || "—"}</td>
                  <td>{record.due_date || "—"}</td>
                  <td>{record.return_date || "—"}</td>
                  <td>{record.fine.toFixed(2)} 元</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="muted">暂无借阅记录。</p>
        )}
      </div>
    </>
  );
}
