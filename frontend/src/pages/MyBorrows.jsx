/**
 * 我的借阅：汇总卡片 + 记录表格（待审批可取消、借出中可续借）。
 * 作者：裴杞涵 2024214392
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { EmptyState, Loading, StatusBadge } from "../components/common.jsx";
import { useToast } from "../context/ToastContext.jsx";

export default function MyBorrows() {
  const toast = useToast();
  const [data, setData] = useState({ items: [], summary: null });
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);

  const load = useCallback(async () => {
    try {
      setData(await api.myBorrows());
    } catch (error) {
      toast.error(error.message);
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    load();
  }, [load]);

  async function act(action, id, successPrefix) {
    setBusyId(id);
    try {
      const result = await action(id);
      toast.success(`${successPrefix}：${result.message}`);
      load();
    } catch (error) {
      toast.error(error.message);
    } finally {
      setBusyId(null);
    }
  }

  if (loading) return <Loading />;
  const { items, summary } = data;

  return (
    <>
      <div className="card">
        <div className="section-head">
          <h1 className="card-title">我的借阅</h1>
          <span className="muted">每人最多同时借阅 5 册，借期 30 天</span>
        </div>
        <div className="stat-grid stat-grid-sm">
          <div className="stat-card"><span className="stat-value">{summary?.pending ?? 0}</span><span className="stat-label">待审批</span></div>
          <div className="stat-card"><span className="stat-value">{summary?.borrowing ?? 0}</span><span className="stat-label">借出中</span></div>
          <div className="stat-card"><span className="stat-value">{summary?.returned ?? 0}</span><span className="stat-label">已归还</span></div>
          <div className="stat-card"><span className="stat-value">{(summary?.fine ?? 0).toFixed(2)}</span><span className="stat-label">累计罚款（元）</span></div>
        </div>
      </div>

      <div className="card">
        <h2 className="card-title">借阅记录</h2>
        {items.length ? (
          <table className="table">
            <thead>
              <tr>
                <th>#</th><th>图书</th><th>状态</th><th>申请时间</th>
                <th>借出日期</th><th>应还日期</th><th>归还日期</th><th>罚款</th><th>操作</th>
              </tr>
            </thead>
            <tbody>
              {items.map((record) => (
                <tr key={record.id}>
                  <td>{record.id}</td>
                  <td><Link className="link" to={`/books/${record.book?.id}`}>{record.book?.title}</Link></td>
                  <td>
                    <StatusBadge status={record.status} label={record.status_label} />
                    {record.days_overdue > 0 && <span className="muted"> 逾期 {record.days_overdue} 天</span>}
                  </td>
                  <td>{record.apply_date ? record.apply_date.slice(0, 16).replace("T", " ") : "—"}</td>
                  <td>{record.borrow_date || "—"}</td>
                  <td>{record.due_date || "—"}</td>
                  <td>{record.return_date || "—"}</td>
                  <td>{record.fine.toFixed(2)}</td>
                  <td className="actions">
                    {record.status === "pending" && (
                      <button
                        className="btn btn-sm btn-ghost"
                        type="button"
                        disabled={busyId === record.id}
                        onClick={() => act(api.cancelBorrow, record.id, "取消申请")}
                      >取消申请</button>
                    )}
                    {record.status === "borrowed" && (
                      <button
                        className="btn btn-sm btn-ghost"
                        type="button"
                        disabled={busyId === record.id}
                        onClick={() => act(api.renewBorrow, record.id, "续借")}
                      >续借</button>
                    )}
                    {record.status !== "pending" && record.status !== "borrowed" && (
                      <span className="muted">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <EmptyState>
            还没有借阅记录，去 <Link className="link" to="/books">图书检索</Link> 挑一本吧。
          </EmptyState>
        )}
      </div>
    </>
  );
}
