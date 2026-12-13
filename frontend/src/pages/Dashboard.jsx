/**
 * 馆员仪表盘：馆藏统计、逾期清单、罚款汇总、最近动态。
 * 作者：裴杞涵 2024214392
 */
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { EmptyState, Loading, StatusBadge } from "../components/common.jsx";
import { useToast } from "../context/ToastContext.jsx";

export default function Dashboard() {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .dashboard()
      .then(setData)
      .catch((error) => toast.error(error.message))
      .finally(() => setLoading(false));
  }, [toast]);

  if (loading) return <Loading />;
  if (!data) return null;

  return (
    <>
      <div className="card">
        <div className="section-head">
          <h1 className="card-title">馆员仪表盘</h1>
          <Link className="btn btn-ghost btn-sm" to="/manage/borrows">前往审批台</Link>
        </div>
        <div className="stat-grid">
          <div className="stat-card"><span className="stat-value">{data.stats.total_titles}</span><span className="stat-label">书目种类</span></div>
          <div className="stat-card"><span className="stat-value">{data.stats.borrowed_copies}</span><span className="stat-label">已借出册数</span></div>
          <div className="stat-card"><span className="stat-value">{data.stats.overdue}</span><span className="stat-label">逾期未还</span></div>
          <div className="stat-card"><span className="stat-value">{data.total_fine.toFixed(2)}</span><span className="stat-label">待收罚款（元）</span></div>
        </div>
      </div>

      <div className="card">
        <h2 className="card-title">逾期清单（{data.overdue.length}）</h2>
        {data.overdue.length ? (
          <table className="table">
            <thead><tr><th>#</th><th>读者</th><th>图书</th><th>应还日期</th><th>逾期天数</th><th>罚款</th></tr></thead>
            <tbody>
              {data.overdue.map((record) => (
                <tr key={record.id}>
                  <td>{record.id}</td>
                  <td>{record.user?.display_name}</td>
                  <td>{record.book?.title}</td>
                  <td>{record.due_date}</td>
                  <td>{record.days_overdue}</td>
                  <td>{record.fine.toFixed(2)} 元</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <EmptyState>没有逾期记录，馆藏状态良好。</EmptyState>
        )}
      </div>

      <div className="card">
        <h2 className="card-title">最近动态</h2>
        <table className="table">
          <thead><tr><th>#</th><th>读者</th><th>图书</th><th>状态</th><th>备注</th></tr></thead>
          <tbody>
            {data.recent.map((record) => (
              <tr key={record.id}>
                <td>{record.id}</td>
                <td>{record.user?.display_name}</td>
                <td>{record.book?.title}</td>
                <td><StatusBadge status={record.status} label={record.status_label} /></td>
                <td className="muted">{record.remark || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
