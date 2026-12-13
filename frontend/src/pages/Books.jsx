/**
 * 图书检索页：关键字 + 分类 + 仅看可借 + 分页，筛选条件写入 URL，可分享/刷新保持。
 * 作者：裴杞涵 2024214392
 */
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import { EmptyState, Loading, Pagination } from "../components/common.jsx";
import { useToast } from "../context/ToastContext.jsx";

export default function Books() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [categories, setCategories] = useState([]);
  const [data, setData] = useState({ items: [], page: 1, pages: 0, total: 0 });
  const [loading, setLoading] = useState(true);
  const toast = useToast();

  const keyword = searchParams.get("q") || "";
  const category = searchParams.get("category") || "";
  const available = searchParams.get("available") === "1";
  const page = Number(searchParams.get("page") || 1);

  const [draft, setDraft] = useState(keyword);
  useEffect(() => setDraft(keyword), [keyword]);

  useEffect(() => {
    api.categories().then((res) => setCategories(res.items)).catch(() => {});
  }, []);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    api
      .books({
        q: keyword,
        category: category || undefined,
        available: available ? 1 : undefined,
        page,
      })
      .then((res) => {
        if (alive) setData(res);
      })
      .catch((error) => toast.error(error.message))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [keyword, category, available, page, toast]);

  function updateParams(patch) {
    const next = new URLSearchParams(searchParams);
    Object.entries(patch).forEach(([key, value]) => {
      if (value === undefined || value === null || value === "" || value === false) {
        next.delete(key);
      } else {
        next.set(key, String(value === true ? 1 : value));
      }
    });
    if (!("page" in patch)) next.delete("page");
    setSearchParams(next);
  }

  return (
    <>
      <div className="card">
        <h1 className="card-title">图书检索</h1>
        <form
          className="filter-bar"
          onSubmit={(event) => {
            event.preventDefault();
            updateParams({ q: draft.trim() });
          }}
        >
          <input
            type="text"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="书名 / 作者 / ISBN"
          />
          <select
            value={category}
            onChange={(event) => updateParams({ category: event.target.value })}
          >
            <option value="">全部分类</option>
            {categories.map((item) => (
              <option key={item.id} value={item.id}>{item.name}</option>
            ))}
          </select>
          <label className="inline-check">
            <input
              type="checkbox"
              checked={available}
              onChange={(event) => updateParams({ available: event.target.checked })}
            />
            仅看可借
          </label>
          <button className="btn btn-primary" type="submit">筛选</button>
        </form>
      </div>

      <div className="card">
        <div className="section-head">
          <h2>检索结果</h2>
          <span className="muted">共 {data.total} 条，第 {data.page} / {data.pages || 1} 页</span>
        </div>

        {loading ? (
          <Loading />
        ) : data.items.length ? (
          <>
            <table className="table">
              <thead>
                <tr>
                  <th>书名</th><th>作者</th><th>分类</th><th>出版社</th>
                  <th>馆藏位置</th><th>可借/总数</th><th>操作</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((book) => (
                  <tr key={book.id}>
                    <td><Link className="link" to={`/books/${book.id}`}>{book.title}</Link></td>
                    <td>{book.author}</td>
                    <td>{book.category_name}</td>
                    <td>{book.publisher || "—"}</td>
                    <td>{book.location || "—"}</td>
                    <td>
                      {book.is_available ? (
                        <span className="stock-ok">{book.available_copies}/{book.total_copies}</span>
                      ) : (
                        <span className="stock-none">0/{book.total_copies}</span>
                      )}
                    </td>
                    <td>
                      <Link className="btn btn-sm btn-ghost" to={`/books/${book.id}`}>详情</Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <Pagination page={data.page} pages={data.pages} onChange={(next) => updateParams({ page: next })} />
          </>
        ) : (
          <EmptyState>没有找到符合条件的图书，换个关键字试试。</EmptyState>
        )}
      </div>
    </>
  );
}
