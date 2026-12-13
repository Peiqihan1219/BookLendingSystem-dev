/**
 * 借阅审批台（馆员）：待审批队列 + 最近借阅记录 + 办理还书。
 * 作者：裴杞涵 2024214392
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { EmptyState, Loading, StatusBadge } from "../components/common.jsx";
import { useToast } from "../context/ToastContext.jsx";

export default function ManageBorrows() {
  const toast = useToast();
  const [data, setData] = useState({ pending: [], records: [], stats: null });
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);

  const load = useCallback(async () => {
    try {
      setData(await api.manageBorrows());
    } catch (error) {
      toast.error(error.message);
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    load();
  }, [load]);

  async function act(action, id) {
    setBusyId(id);
    try {
      const result = await action(id);
      toast.success(result.message);
      load();
    } catch (error) {
      toast.error(error.message);
    } finally {
      setBusyId(null);
    }
  }

  function handleReject(id) {
    act((recordId) => api.rejectBorrow(recordId, "库存紧张，暂不外借"), id);
  }

  if (loading) return <Loading />;

  return (
    <>
      <div className="card">
        <div className="section-head">
          <h1 className="card-title">借阅审批台</h1>
          <Link className="btn btn-ghost btn-sm" to="/manage/dashboard">查看仪表盘</Link>
        </div>
        <div className="stat-grid stat-grid-sm">
          <div className="stat-card"><span className="stat-value">{data.stats?.pending ?? 0}</span><span className="stat-label">待审批</span></div>
          <div className="stat-card"><span className="stat-value">{data.stats?.borrowing ?? 0}</span><span className="stat-label">借出中</span></div>
          <div className="stat-card"><span className="stat-value">{data.stats?.overdue ?? 0}</span><span className="stat-label">已逾期</span></div>
          <div className="stat-card"><span className="stat-value">{data.stats?.available_copies ?? 0}</span><span className="stat-label">可借册数</span></div>
        </div>
      </div>

      <div className="card">
        <h2 className="card-title">待审批申请（{data.pending.length}）</h2>
        {data.pending.length ? (
          <table className="table">
            <thead><tr><th>#</th><th>读者</th><th>图书</th><th>库存</th><th>申请时间</th><th>操作</th></tr></thead>
            <tbody>
              {data.pending.map((record) => (
                <tr key={record.id}>
                  <td>{record.id}</td>
                  <td>{record.user?.display_name}（{record.user?.username}）</td>
                  <td>{record.book?.title}</td>
                  <td>{record.book?.available_copies}/{record.book?.total_copies}</td>
                  <td>{record.apply_date ? record.apply_date.slice(0, 16).replace("T", " ") : "—"}</td>
                  <td className="actions">
                    <button
                      className="btn btn-sm btn-primary"
                      type="button"
                      disabled={busyId === record.id}
                      onClick={() => act(api.approveBorrow, record.id)}
                    >通过</button>
                    <button
                      className="btn btn-sm btn-ghost"
                      type="button"
                      disabled={busyId === record.id}
                      onClick={() => handleReject(record.id)}
                    >驳回</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <EmptyState>暂时没有待审批的申请。</EmptyState>
        )}
      </div>

      <div className="card">
        <h2 className="card-title">最近借阅记录</h2>
        <table className="table">
          <thead>
            <tr><th>#</th><th>读者</th><th>图书</th><th>状态</th><th>借出</th><th>应还</th><th>罚款</th><th>操作</th></tr>
          </thead>
          <tbody>
            {data.records.map((record) => (
              <tr key={record.id}>
                <td>{record.id}</td>
                <td>{record.user?.display_name}</td>
                <td>{record.book?.title}</td>
                <td><StatusBadge status={record.status} label={record.status_label} /></td>
                <td>{record.borrow_date || "—"}</td>
                <td>{record.due_date || "—"}</td>
                <td>{record.fine.toFixed(2)}</td>
                <td className="actions">
                  {record.is_active ? (
                    <button
                      className="btn btn-sm btn-primary"
                      type="button"
                      disabled={busyId === record.id}
                      onClick={() => act(api.returnBorrow, record.id)}
                    >办理还书</button>
                  ) : (
                    <span className="muted">—</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
