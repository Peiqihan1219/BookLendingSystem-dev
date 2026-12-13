"""登录态与权限控制（REST 版）。

前端是独立的 React 单页应用，通过同源 Cookie 维持会话：
登录成功后后端写入 session，浏览器自动带着 Cookie 请求 /api/*。
作者：裴杞涵 2024214392
"""
from functools import wraps

from flask import g, jsonify, session

from .extensions import db


def unauthorized(message: str = "请先登录"):
    return jsonify(error=message), 401


def forbidden(message: str = "没有访问权限"):
    return jsonify(error=message), 403


def init_security(app) -> None:
    """每个请求都解析当前登录用户，接口里直接用 g.user。"""

    @app.before_request
    def load_logged_in_user():
        user_id = session.get("user_id")
        g.user = None
        if user_id is not None:
            from .models import User

            g.user = db.session.get(User, user_id)
            if g.user is None:
                session.clear()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            return unauthorized()
        return view(*args, **kwargs)

    return wrapped


def librarian_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = g.get("user")
        if user is None:
            return unauthorized()
        if not user.is_librarian:
            return forbidden("只有图书管理员可以执行该操作")
        return view(*args, **kwargs)

    return wrapped


def reader_required(view):
    """借阅类操作只允许读者账号发起（馆员账号不参与借阅）。"""

    @wraps(view)
    def wrapped(*args, **kwargs):
        user = g.get("user")
        if user is None:
            return unauthorized()
        if user.is_librarian:
            return forbidden("馆员账号不参与借阅，请使用读者账号")
        return view(*args, **kwargs)

    return wrapped
