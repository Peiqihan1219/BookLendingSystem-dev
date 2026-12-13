"""图书接口：分类、检索、详情、新增/编辑/删除、馆藏统计。

作者：裴杞涵 2024214392
"""
from flask import Blueprint, abort, jsonify, request
from sqlalchemy import or_

from ..extensions import db
from ..models import Book, Category
from ..security import librarian_required
from ..serializers import book_to_dict, record_to_dict
from ..services.stats import overview_stats

bp = Blueprint("books", __name__, url_prefix="/api")

PER_PAGE = 8


@bp.get("/categories")
def list_categories():
    categories = Category.query.order_by(Category.name).all()
    return jsonify(items=[{"id": c.id, "name": c.name} for c in categories])


@bp.get("/stats/overview")
def overview():
    """首页/仪表盘用的汇总数字（公开接口）。"""
    return jsonify(stats=overview_stats())


@bp.get("/books")
def list_books():
    """检索：关键字（书名/作者/ISBN）+ 分类 + 仅看可借 + 分页。"""
    keyword = (request.args.get("q") or "").strip()
    category_id = request.args.get("category", type=int)
    only_available = request.args.get("available") in ("1", "true", "True")
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = request.args.get("per_page", PER_PAGE, type=int)

    query = Book.query
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            or_(Book.title.like(like), Book.author.like(like), Book.isbn.like(like))
        )
    if category_id:
        query = query.filter(Book.category_id == category_id)
    if only_available:
        query = query.filter(Book.available_copies > 0)

    pagination = query.order_by(Book.title).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify(
        items=[book_to_dict(book) for book in pagination.items],
        page=pagination.page,
        pages=pagination.pages,
        total=pagination.total,
        per_page=pagination.per_page,
    )


@bp.get("/books/<int:book_id>")
def book_detail(book_id: int):
    book = db.session.get(Book, book_id)
    if book is None:
        abort(404)

    active = [record_to_dict(r) for r in book.records if r.is_active]
    return jsonify(book=book_to_dict(book, with_detail=True), active_records=active)


# ---------------------------------------------------------------- 维护
def _validate_book(payload: dict, book: Book | None = None) -> tuple[Book, list[str]]:
    book = book or Book()
    errors: list[str] = []

    isbn = (payload.get("isbn") or "").strip()
    title = (payload.get("title") or "").strip()
    author = (payload.get("author") or "").strip()
    try:
        total = int(payload.get("total_copies") or 0)
    except (TypeError, ValueError):
        total = 0

    if not isbn:
        errors.append("ISBN 不能为空")
    if not title:
        errors.append("书名不能为空")
    if not author:
        errors.append("作者不能为空")
    if total < 1:
        errors.append("总册数至少为 1")

    duplicated = Book.query.filter(Book.isbn == isbn, Book.id != (book.id or 0)).first()
    if isbn and duplicated is not None:
        errors.append("该 ISBN 已存在，请检查是否重复录入")

    book.isbn = isbn
    book.title = title
    book.author = author
    book.publisher = (payload.get("publisher") or "").strip()
    category_id = payload.get("category_id")
    book.category_id = int(category_id) if category_id else None
    book.total_copies = total
    book.location = (payload.get("location") or "").strip()
    book.summary = (payload.get("summary") or "").strip()
    return book, errors


@bp.post("/books")
@librarian_required
def create_book():
    book, errors = _validate_book(request.get_json(silent=True) or {})
    if errors:
        return jsonify(error=errors[0], details=errors), 400

    book.available_copies = book.total_copies
    db.session.add(book)
    db.session.commit()
    return jsonify(book=book_to_dict(book, with_detail=True), message=f"已新增《{book.title}》"), 201


@bp.put("/books/<int:book_id>")
@librarian_required
def update_book(book_id: int):
    book = db.session.get(Book, book_id)
    if book is None:
        abort(404)

    booked = book.borrowed_copies
    book, errors = _validate_book(request.get_json(silent=True) or {}, book)
    if book.total_copies < booked:
        errors.append(f"总册数不能小于当前已借出的 {booked} 册")
    if errors:
        return jsonify(error=errors[0], details=errors), 400

    book.available_copies = max(book.total_copies - booked, 0)
    db.session.commit()
    return jsonify(book=book_to_dict(book, with_detail=True), message=f"《{book.title}》已更新")


@bp.delete("/books/<int:book_id>")
@librarian_required
def delete_book(book_id: int):
    book = db.session.get(Book, book_id)
    if book is None:
        abort(404)

    if book.records:
        active = sum(1 for record in book.records if record.is_active)
        return (
            jsonify(
                error=f"《{book.title}》存在 {len(book.records)} 条借阅记录"
                      f"（在借 {active} 册），为保护借阅历史不能删除"
            ),
            400,
        )

    title = book.title
    db.session.delete(book)
    db.session.commit()
    return jsonify(message=f"已删除《{title}》")
