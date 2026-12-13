/**
 * 首页：馆藏概览、检索入口、最新上架、借阅规则。
 * 作者：裴杞涵 2024214392
 */
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { Loading, EmptyState } from "../components/common.jsx";
import { useToast } from "../context/ToastContext.jsx";

export default function Home() {
  const [stats, setStats] = useState(null);
  const [latest, setLatest] = useState([]);
  const [keyword, setKeyword] = useState("");
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  const toast = useToast();

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const [overview, books] = await Promise.all([
          api.overview(),
          api.books({ page: 1, per_page: 6 }),
        ]);
        if (!alive) return;
        setStats(overview.stats);
        setLatest(books.items);
      } catch (error) {
        toast.error(error.message);
      } finally {
        if (alive) setLoading(false);
      }
    })();
    return () => {
      alive = false;
    };
  }, [toast]);

  function handleSearch(event) {
    event.preventDefault();
    navigate(`/books?q=${encodeURIComponent(keyword.trim())}`);
  }

  if (loading) return <Loading />;

  return (
    <>
      <section className="hero">
        <h1>查书 · 借书 · 还书，一站完成</h1>
        <p>馆藏检索、在线借阅申请、到期提醒与逾期计费，读者与馆员各司其职。</p>
        <form className="search-bar" onSubmit={handleSearch}>
          <input
            type="text"
            value={keyword}
            onChange={(event) => setKeyword(event.target.value)}
            placeholder="输入书名 / 作者 / ISBN"
            aria-label="检索关键字"
          />
          <button className="btn btn-primary" type="submit">检索图书</button>
        </form>
      </section>

      <section className="stat-grid">
        <div className="stat-card">
          <span className="stat-value">{stats?.total_titles ?? 0}</span>
          <span className="stat-label">在馆书目（种）</span>
        </div>
        <div className="stat-card">
          <span className="stat-value">{stats?.available_copies ?? 0}</span>
          <span className="stat-label">可借册数</span>
        </div>
        <div className="stat-card">
          <span className="stat-value">{stats?.borrowed_copies ?? 0}</span>
          <span className="stat-label">已借出册数</span>
        </div>
        <div className="stat-card">
          <span className="stat-value">{stats?.readers ?? 0}</span>
          <span className="stat-label">注册用户</span>
        </div>
      </section>

      <section className="section">
        <div className="section-head">
          <h2>最新上架</h2>
          <Link className="link" to="/books">查看全部 →</Link>
        </div>
        {latest.length ? (
          <div className="book-grid">
            {latest.map((book) => (
              <Link className="book-card" key={book.id} to={`/books/${book.id}`}>
                <span className="book-cat">{book.category_name}</span>
                <h3 className="book-title">{book.title}</h3>
                <p className="book-author">{book.author}</p>
                <p className="book-stock">
                  {book.is_available ? (
                    <span className="stock-ok">可借 {book.available_copies} / {book.total_copies}</span>
                  ) : (
                    <span className="stock-none">已借完</span>
                  )}
                </p>
              </Link>
            ))}
          </div>
        ) : (
          <EmptyState>暂无图书，管理员登录后可在「图书管理」中添加。</EmptyState>
        )}
      </section>

      <section className="section">
        <div className="section-head"><h2>借阅规则</h2></div>
        <ul className="rule-list">
          <li>每人同时借阅不超过 5 册，借期 30 天，可续借 1 次。</li>
          <li>提交申请后由图书管理员审批，审批通过即算借出。</li>
          <li>超过应还日期未归还自动记为逾期，按 0.5 元/天计算罚款。</li>
        </ul>
      </section>
    </>
  );
}
