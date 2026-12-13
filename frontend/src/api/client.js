/**
 * 接口请求封装：统一 JSON 解析、错误抛出与凭据携带。
 * 作者：裴杞涵 2024214392
 */
export class ApiError extends Error {
  constructor(message, status, details = []) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

async function request(path, { method = "GET", body, signal } = {}) {
  const options = {
    method,
    credentials: "same-origin",
    signal,
    headers: {},
  };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  const response = await fetch(path, options);
  if (response.status === 204) return null;

  let data = {};
  try {
    data = await response.json();
  } catch {
    data = {};
  }

  if (!response.ok) {
    throw new ApiError(data.error || `请求失败（${response.status}）`, response.status, data.details || []);
  }
  return data;
}

function query(params) {
  const search = new URLSearchParams();
  Object.entries(params || {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, value);
    }
  });
  const text = search.toString();
  return text ? `?${text}` : "";
}

export const api = {
  // ---- 用户 ----
  login: (payload) => request("/api/auth/login", { method: "POST", body: payload }),
  register: (payload) => request("/api/auth/register", { method: "POST", body: payload }),
  logout: () => request("/api/auth/logout", { method: "POST" }),
  me: () => request("/api/auth/me"),
  profile: () => request("/api/auth/profile"),

  // ---- 图书 ----
  overview: () => request("/api/stats/overview"),
  categories: () => request("/api/categories"),
  books: (params) => request(`/api/books${query(params)}`),
  book: (id) => request(`/api/books/${id}`),
  createBook: (payload) => request("/api/books", { method: "POST", body: payload }),
  updateBook: (id, payload) => request(`/api/books/${id}`, { method: "PUT", body: payload }),
  deleteBook: (id) => request(`/api/books/${id}`, { method: "DELETE" }),

  // ---- 借阅（读者） ----
  applyBorrow: (bookId) => request("/api/borrows", { method: "POST", body: { book_id: bookId } }),
  myBorrows: () => request("/api/borrows/my"),
  cancelBorrow: (id) => request(`/api/borrows/${id}/cancel`, { method: "POST" }),
  renewBorrow: (id) => request(`/api/borrows/${id}/renew`, { method: "POST" }),

  // ---- 馆员 ----
  manageBorrows: () => request("/api/manage/borrows"),
  approveBorrow: (id) => request(`/api/manage/borrows/${id}/approve`, { method: "POST" }),
  rejectBorrow: (id, reason) =>
    request(`/api/manage/borrows/${id}/reject`, { method: "POST", body: { reason } }),
  returnBorrow: (id) => request(`/api/manage/borrows/${id}/return`, { method: "POST" }),
  dashboard: () => request("/api/manage/dashboard"),
};
