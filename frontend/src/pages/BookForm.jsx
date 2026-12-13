/**
 * 图书新增 / 编辑表单（同一个组件，按路由参数区分）。
 * 作者：裴杞涵 2024214392
 */
import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import { Loading } from "../components/common.jsx";
import { useToast } from "../context/ToastContext.jsx";

const EMPTY = {
  isbn: "",
  title: "",
  author: "",
  publisher: "",
  category_id: "",
  total_copies: 1,
  location: "",
  summary: "",
};

export default function BookForm() {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const navigate = useNavigate();
  const toast = useToast();

  const [form, setForm] = useState(EMPTY);
  const [categories, setCategories] = useState([]);
  const [borrowed, setBorrowed] = useState(0);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(isEdit);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api.categories().then((res) => setCategories(res.items)).catch(() => {});
  }, []);

  useEffect(() => {
    if (!isEdit) return;
    let alive = true;
    api
      .book(id)
      .then((data) => {
        if (!alive) return;
        const book = data.book;
        setForm({
          isbn: book.isbn,
          title: book.title,
          author: book.author,
          publisher: book.publisher,
          category_id: book.category_id ?? "",
          total_copies: book.total_copies,
          location: book.location,
          summary: book.summary || "",
        });
        setBorrowed(book.borrowed_copies);
      })
      .catch((err) => toast.error(err.message))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [id, isEdit, toast]);

  function update(key) {
    return (event) => setForm((prev) => ({ ...prev, [key]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);

    const payload = {
      ...form,
      total_copies: Number(form.total_copies) || 0,
      category_id: form.category_id ? Number(form.category_id) : null,
    };

    try {
      const result = isEdit ? await api.updateBook(id, payload) : await api.createBook(payload);
      toast.success(result.message);
      navigate(`/books/${result.book.id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <Loading />;

  return (
    <>
      <div className="breadcrumb">
        <Link to="/manage/books">图书管理</Link> / {isEdit ? "编辑图书" : "新增图书"}
      </div>
      <div className="card">
        <h1 className="card-title">{isEdit ? "编辑图书" : "新增图书"}</h1>
        <form className="form" onSubmit={handleSubmit}>
          {error && <div className="form-error">{error}</div>}
          <div className="field-row">
            <label className="field">
              <span>ISBN *</span>
              <input type="text" value={form.isbn} onChange={update("isbn")} required />
            </label>
            <label className="field">
              <span>书名 *</span>
              <input type="text" value={form.title} onChange={update("title")} required />
            </label>
          </div>
          <div className="field-row">
            <label className="field">
              <span>作者 *</span>
              <input type="text" value={form.author} onChange={update("author")} required />
            </label>
            <label className="field">
              <span>出版社</span>
              <input type="text" value={form.publisher} onChange={update("publisher")} />
            </label>
          </div>
          <div className="field-row">
            <label className="field">
              <span>分类</span>
              <select value={form.category_id} onChange={update("category_id")}>
                <option value="">未分类</option>
                {categories.map((item) => (
                  <option key={item.id} value={item.id}>{item.name}</option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>总册数 *</span>
              <input type="number" min="1" value={form.total_copies} onChange={update("total_copies")} required />
              {isEdit && <small className="muted">当前已借出 {borrowed} 册，总册数不能小于该值</small>}
            </label>
          </div>
          <label className="field">
            <span>馆藏位置</span>
            <input type="text" value={form.location} onChange={update("location")} placeholder="例如 A区1排2层" />
          </label>
          <label className="field">
            <span>内容简介</span>
            <textarea value={form.summary} onChange={update("summary")} />
          </label>
          <div className="actions">
            <button className="btn btn-primary" type="submit" disabled={submitting}>
              {submitting ? "保存中…" : isEdit ? "保存修改" : "确认新增"}
            </button>
            <Link className="btn btn-ghost" to="/manage/books">返回列表</Link>
          </div>
        </form>
      </div>
    </>
  );
}
