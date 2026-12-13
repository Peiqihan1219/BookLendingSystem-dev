/**
 * 路由表：公共页面 + 登录后页面 + 馆员页面（用 RequireAuth 守卫）。
 * 作者：裴杞涵 2024214392
 */
import { Route, Routes } from "react-router-dom";

import { Layout, RequireAuth } from "./components/common.jsx";
import Home from "./pages/Home.jsx";
import Books from "./pages/Books.jsx";
import BookDetail from "./pages/BookDetail.jsx";
import Login from "./pages/Login.jsx";
import Register from "./pages/Register.jsx";
import MyBorrows from "./pages/MyBorrows.jsx";
import Profile from "./pages/Profile.jsx";
import ManageBorrows from "./pages/ManageBorrows.jsx";
import ManageBooks from "./pages/ManageBooks.jsx";
import BookForm from "./pages/BookForm.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import NotFound from "./pages/NotFound.jsx";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        <Route path="/books" element={<Books />} />
        <Route path="/books/:id" element={<BookDetail />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        <Route
          path="/my-borrows"
          element={
            <RequireAuth>
              <MyBorrows />
            </RequireAuth>
          }
        />
        <Route
          path="/profile"
          element={
            <RequireAuth>
              <Profile />
            </RequireAuth>
          }
        />

        <Route
          path="/manage/borrows"
          element={
            <RequireAuth librarian>
              <ManageBorrows />
            </RequireAuth>
          }
        />
        <Route
          path="/manage/books"
          element={
            <RequireAuth librarian>
              <ManageBooks />
            </RequireAuth>
          }
        />
        <Route
          path="/manage/books/new"
          element={
            <RequireAuth librarian>
              <BookForm />
            </RequireAuth>
          }
        />
        <Route
          path="/manage/books/:id/edit"
          element={
            <RequireAuth librarian>
              <BookForm />
            </RequireAuth>
          }
        />
        <Route
          path="/manage/dashboard"
          element={
            <RequireAuth librarian>
              <Dashboard />
            </RequireAuth>
          }
        />

        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
