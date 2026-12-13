"""统计查询：首页概览与馆员仪表盘共用。"""
from sqlalchemy import func

from ..extensions import db
from ..models import (
    Book,
    BorrowRecord,
    STATUS_BORROWED,
    STATUS_OVERDUE,
    STATUS_PENDING,
    User,
)


def overview_stats() -> dict:
    """返回首页/仪表盘需要的汇总数字。"""
    total_titles = db.session.query(func.count(Book.id)).scalar() or 0
    total_copies = db.session.query(func.coalesce(func.sum(Book.total_copies), 0)).scalar() or 0
    borrowed_copies = db.session.query(func.coalesce(func.sum(Book.total_copies - Book.available_copies), 0)).scalar() or 0
    pending = db.session.query(func.count(BorrowRecord.id)).filter(BorrowRecord.status == STATUS_PENDING).scalar() or 0
    overdue = db.session.query(func.count(BorrowRecord.id)).filter(BorrowRecord.status == STATUS_OVERDUE).scalar() or 0
    borrowing = db.session.query(func.count(BorrowRecord.id)).filter(BorrowRecord.status == STATUS_BORROWED).scalar() or 0
    readers = db.session.query(func.count(User.id)).scalar() or 0

    return {
        "total_titles": total_titles,
        "total_copies": int(total_copies),
        "borrowed_copies": int(borrowed_copies),
        "available_copies": int(total_copies) - int(borrowed_copies),
        "pending": pending,
        "overdue": overdue,
        "borrowing": borrowing,
        "readers": readers,
    }
