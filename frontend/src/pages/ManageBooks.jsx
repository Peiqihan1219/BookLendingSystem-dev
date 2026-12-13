/**
 * 图书管理（馆员）：关键词过滤、编辑入口、删除（二次确认）。
 * 作者：裴杞涵 2024214392
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { EmptyState, Loading } from "../components/common.jsx";
import { useToast } from "../context/ToastContext.jsx";

export default function ManageBooks() {
  const toast = useToast();
  const [keyword, setKeyword] = useState("");
  const [data, setData] = useState({ items: [], total: 0 });
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);

  const load = useCallback(
    async (q = "") => {
      setLoading(true);
      try {
        setData(await api.books({ q, per_page: 100 }));
      } catch (error) {
        toast.error(error.message);
      } finally {
        setLoading(false);
      }
    },
    [toast],
  );

  useEffect(() => {
    load("");
  }, [load]);

  async function handleDelete(book) {
    if (!window.confirm(`确定删除《${book.title}》吗？该操作不可恢复。`)) return;
    setBusyId(book.id);
    try {
      const result = await api.deleteBook(book.id);
      toast.success(result.message);
      load(keyword.trim());
    } catch (error) {
      toast.error(error.message);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <>
      <div className="card">
        <div className="section-head">
          <h1 className="card-title">图书管理</h1>
          <Link className="btn btn-primary btn-sm" to="/manage/books/new">+ 新增图书</Link>
        </div>
        <form
          className="filter-bar"
          onSubmit={(event) => {
            event.preventDefault();
            load(keyword.trim());
          }}
        >
          <input
            type="text"
            value={keyword}
            onChange={(event) => setKeyword(event.target.value)}
            placeholder="按书名 / 作者 / ISBN 筛选"
          />
          <button className="btn btn-primary" type="submit">筛选</button>
          <button
            className="btn btn-ghost"
            type="button"
            onClick={() => {
              setKeyword("");
              load("");
            }}
          >重置</button>
        </form>
      </div>

      <div className="card">
        <div className="section-head">
          <h2>馆藏图书（{data.total} 种）</h2>
        </div>
        {loading ? (
          <Loading />
        ) : data.items.length ? (
          <table className="table">
            <thead>
              <tr>
                <th>#</th><th>ISBN</th><th>书名</th><th>作者</th>
                <th>分类</th><th>可借/总</th><th>位置</th><th>操作</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((book) => (
                <tr key={book.id}>
                  <td>{book.id}</td>
                  <td>{book.isbn}</td>
                  <td><Link className="link" to={`/books/${book.id}`}>{book.title}</Link></td>
                  <td>{book.author}</td>
                  <td>{book.category_name}</td>
                  <td>{book.available_copies}/{book.total_copies}</td>
                  <td>{book.location || "—"}</td>
                  <td className="actions">
                    <Link className="btn btn-sm btn-ghost" to={`/manage/books/${book.id}/edit`}>编辑</Link>
                    <button
                      className="btn btn-sm btn-ghost"
                      type="button"
                      disabled={busyId === book.id}
                      onClick={() => handleDelete(book)}
                    >删除</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <EmptyState>没有匹配的图书。</EmptyState>
        )}
      </div>
    </>
  );
}
