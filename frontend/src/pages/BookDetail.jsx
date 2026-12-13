/**
 * 图书详情：馆藏信息 + 当前在借 + 申请借阅（读者）/ 编辑（馆员）。
 * 作者：裴杞涵 2024214392
 */
import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client";
import { EmptyState, Loading, StatusBadge } from "../components/common.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../context/ToastContext.jsx";

export default function BookDetail() {
  const { id } = useParams();
  const { user, isLibrarian } = useAuth();
  const toast = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setData(await api.book(id));
    } catch (error) {
      toast.error(error.message);
      setData(null);
    } finally {
      setLoading(false);
    }
  }, [id, toast]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleApply() {
    setSubmitting(true);
    try {
      const result = await api.applyBorrow(Number(id));
      toast.success(result.message);
      load();
    } catch (error) {
      toast.error(error.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <Loading />;
  if (!data) {
    return (
      <div className="card center-card">
        <h2 className="error-code">404</h2>
        <p className="muted">图书不存在或已被删除。</p>
        <Link className="btn btn-primary" to="/books">返回检索</Link>
      </div>
    );
  }

  const { book, active_records: activeRecords } = data;

  return (
    <>
      <div className="breadcrumb">
        <Link to="/books">图书检索</Link> / {book.title}
      </div>

      <div className="card book-detail">
        <div>
          <h1 className="card-title">{book.title}</h1>
          <dl className="info-list">
            <div><dt>作者</dt><dd>{book.author}</dd></div>
            <div><dt>ISBN</dt><dd>{book.isbn}</dd></div>
            <div><dt>出版社</dt><dd>{book.publisher || "—"}</dd></div>
            <div><dt>分类</dt><dd>{book.category_name}</dd></div>
            <div><dt>馆藏位置</dt><dd>{book.location || "—"}</dd></div>
            <div><dt>库存</dt><dd>可借 {book.available_copies} 册 / 共 {book.total_copies} 册</dd></div>
          </dl>
          {book.summary && (
            <>
              <h3 className="muted" style={{ margin: "20px 0 8px" }}>内容简介</h3>
              <p>{book.summary}</p>
            </>
          )}
        </div>

        <aside className="book-detail-side">
          <div className={`stock-panel ${book.is_available ? "ok" : "none"}`}>
            <strong>{book.is_available ? "可借阅" : "已借完"}</strong>
            <span>{book.is_available ? `剩余 ${book.available_copies} 册` : "请在归还后再来"}</span>
          </div>

          {!user && (
            <Link className="btn btn-primary btn-block" to="/login">登录后借阅</Link>
          )}
          {user && isLibrarian && (
            <>
              <Link className="btn btn-primary btn-block" to={`/manage/books/${book.id}/edit`}>编辑此书</Link>
              <p className="muted center">馆员账号不参与借阅</p>
            </>
          )}
          {user && !isLibrarian && book.is_available && (
            <>
              <button className="btn btn-primary btn-block" type="button" disabled={submitting} onClick={handleApply}>
                {submitting ? "提交中…" : "申请借阅"}
              </button>
              <p className="muted">借期 30 天，需馆员审批通过</p>
            </>
          )}
          {user && !isLibrarian && !book.is_available && (
            <button className="btn btn-block" type="button" disabled>暂无库存</button>
          )}
        </aside>
      </div>

      <div className="card">
        <h2 className="card-title">当前借阅</h2>
        {activeRecords.length ? (
          <table className="table">
            <thead><tr><th>借阅人</th><th>状态</th><th>借出日期</th><th>应还日期</th></tr></thead>
            <tbody>
              {activeRecords.map((record) => (
                <tr key={record.id}>
                  <td>{record.user?.display_name}</td>
                  <td><StatusBadge status={record.status} label={record.status_label} /></td>
                  <td>{record.borrow_date || "—"}</td>
                  <td>{record.due_date || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <EmptyState>这本书当前没有在借记录。</EmptyState>
        )}
      </div>
    </>
  );
}
