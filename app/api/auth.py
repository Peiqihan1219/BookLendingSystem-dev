"""用户接口：注册、登录、退出、当前登录用户。

作者：裴杞涵 2024214392
"""
from flask import Blueprint, g, jsonify, request, session

from ..extensions import db
from ..models import Reader, User
from ..security import login_required
from ..serializers import user_to_dict

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/register")
def register():
    """读者注册。馆员账号由初始化脚本创建，避免任何人注册成管理员。"""
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    real_name = (data.get("real_name") or "").strip()
    student_no = (data.get("student_no") or "").strip()
    password = data.get("password") or ""
    confirm = data.get("confirm") if data.get("confirm") is not None else password

    errors = []
    if not (3 <= len(username) <= 20):
        errors.append("用户名长度需在 3~20 个字符之间")
    if not real_name:
        errors.append("请填写真实姓名")
    if len(password) < 6:
        errors.append("密码至少 6 位")
    if password != confirm:
        errors.append("两次输入的密码不一致")
    if username and User.query.filter_by(username=username).first():
        errors.append("用户名已被占用")

    if errors:
        return jsonify(error=errors[0], details=errors), 400

    reader = Reader(
        username=username,
        real_name=real_name,
        student_no=student_no,
        email=(data.get("email") or "").strip(),
    )
    reader.set_password(password)
    db.session.add(reader)
    db.session.commit()

    return jsonify(user=user_to_dict(reader), message="注册成功，请登录"), 201


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    user = User.query.filter_by(username=username).first()
    if user is None or not user.check_password(password):
        return jsonify(error="用户名或密码错误"), 401

    session.clear()
    session["user_id"] = user.id
    return jsonify(user=user_to_dict(user), message=f"欢迎回来，{user.display_name}")


@bp.post("/logout")
def logout():
    session.clear()
    return "", 204


@bp.get("/me")
def me():
    if g.get("user") is None:
        return jsonify(error="未登录"), 401
    return jsonify(user=user_to_dict(g.user))


@bp.get("/profile")
@login_required
def profile():
    """个人中心：资料 + 借阅记录概览。"""
    from ..serializers import record_to_dict

    records = sorted(g.user.records, key=lambda r: r.id, reverse=True)
    return jsonify(
        user=user_to_dict(g.user),
        records=[record_to_dict(record) for record in records],
    )
