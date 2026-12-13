"""借阅接口：读者申请/取消/续借，馆员审批/还书/仪表盘。

业务规则全部复用 services/borrow_service.py，这里只做参数与 JSON 转换。
作者：裴杞涵 2024214392
"""
from flask import Blueprint, abort, g, jsonify, request

from ..extensions import db
from ..models import Book, BorrowRecord, STATUS_PENDING
from ..security import librarian_required, login_required, reader_required
from ..serializers import record_to_dict
from ..services import borrow_service
from ..services.stats import overview_stats

bp = Blueprint("borrows", __name__, url_prefix="/api")


# ------------------------------------------------------------ 读者
@bp.post("/borrows")
@reader_required
def apply_borrow():
    payload = request.get_json(silent=True) or {}
    book_id = payload.get("book_id") or request.args.get("book_id", type=int)
    book = db.session.get(Book, int(book_id)) if book_id else None
    if book is None:
        return jsonify(error="请选择要借阅的图书"), 400

    borrow_service.refresh_overdue()
    record, message = borrow_service.create_request(g.user, book)
    if record is None:
        return jsonify(error=message), 400

    return jsonify(record=record_to_dict(record), message=message), 201


@bp.get("/borrows/my")
@login_required
def my_borrows():
    borrow_service.refresh_overdue()
    records = sorted(g.user.records, key=lambda r: r.id, reverse=True)

    summary = {
        "pending": sum(1 for r in records if r.status == STATUS_PENDING),
        "borrowing": sum(1 for r in records if r.is_active),
        "returned": sum(1 for r in records if r.status == "returned"),
        "fine": round(sum(r.fine or 0 for r in records), 2),
    }
    return jsonify(items=[record_to_dict(r) for r in records], summary=summary)


@bp.post("/borrows/<int:record_id>/cancel")
@login_required
def cancel_borrow(record_id: int):
    record = db.session.get(BorrowRecord, record_id)
    if record is None:
        abort(404)

    ok, message = borrow_service.cancel_request(record, g.user)
    if not ok:
        return jsonify(error=message), 400
    return jsonify(record=record_to_dict(record), message=message)


@bp.post("/borrows/<int:record_id>/renew")
@login_required
def renew_borrow(record_id: int):
    record = db.session.get(BorrowRecord, record_id)
    if record is None:
        abort(404)
    if record.user_id != g.user.id:
        return jsonify(error="只能续借本人的借阅记录"), 403

    ok, message = borrow_service.renew(record)
    if not ok:
        return jsonify(error=message), 400
    return jsonify(record=record_to_dict(record), message=message)


# ------------------------------------------------------------ 馆员
@bp.get("/manage/borrows")
@librarian_required
def manage_borrows():
    borrow_service.refresh_overdue()

    pending = (
        BorrowRecord.query.filter(BorrowRecord.status == STATUS_PENDING)
        .order_by(BorrowRecord.apply_date)
        .all()
    )
    records = BorrowRecord.query.order_by(BorrowRecord.id.desc()).limit(50).all()
    return jsonify(
        pending=[record_to_dict(r) for r in pending],
        records=[record_to_dict(r) for r in records],
        stats=overview_stats(),
    )


@bp.post("/manage/borrows/<int:record_id>/approve")
@librarian_required
def approve_borrow(record_id: int):
    record = db.session.get(BorrowRecord, record_id)
    if record is None:
        abort(404)

    ok, message = borrow_service.approve(record)
    if not ok:
        return jsonify(error=message), 400
    return jsonify(record=record_to_dict(record), message=message)


@bp.post("/manage/borrows/<int:record_id>/reject")
@librarian_required
def reject_borrow(record_id: int):
    record = db.session.get(BorrowRecord, record_id)
    if record is None:
        abort(404)

    payload = request.get_json(silent=True) or {}
    ok, message = borrow_service.reject(record, (payload.get("reason") or "").strip())
    if not ok:
        return jsonify(error=message), 400
    return jsonify(record=record_to_dict(record), message=message)


@bp.post("/manage/borrows/<int:record_id>/return")
@librarian_required
def return_book(record_id: int):
    record = db.session.get(BorrowRecord, record_id)
    if record is None:
        abort(404)

    ok, message = borrow_service.do_return(record)
    if not ok:
        return jsonify(error=message), 400
    return jsonify(record=record_to_dict(record), message=message)


@bp.get("/manage/dashboard")
@librarian_required
def dashboard():
    borrow_service.refresh_overdue()

    overdue = borrow_service.overdue_records()
    recent = BorrowRecord.query.order_by(BorrowRecord.id.desc()).limit(8).all()
    return jsonify(
        stats=overview_stats(),
        overdue=[record_to_dict(r) for r in overdue],
        recent=[record_to_dict(r) for r in recent],
        total_fine=round(sum(r.fine or 0 for r in overdue), 2),
    )
