"""JSON 序列化：把模型对象转换成前端可直接使用的字典。

集中放在这里，保证同一个实体在各个接口里的字段结构一致。
作者：裴杞涵 2024214392
"""
from .models import Book, BorrowRecord, User


def user_to_dict(user: User) -> dict:
    data = {
        "id": user.id,
        "username": user.username,
        "real_name": user.real_name,
        "display_name": user.display_name,
        "role": user.role,
        "is_librarian": user.is_librarian,
        "email": user.email or "",
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }
    if user.is_librarian:
        data["employee_no"] = getattr(user, "employee_no", None) or ""
    else:
        data["student_no"] = getattr(user, "student_no", None) or ""
        data["class_name"] = getattr(user, "class_name", None) or ""
    return data


def book_to_dict(book: Book, with_detail: bool = False) -> dict:
    data = {
        "id": book.id,
        "isbn": book.isbn,
        "title": book.title,
        "author": book.author,
        "publisher": book.publisher or "",
        "category_id": book.category_id,
        "category_name": book.category.name if book.category else "未分类",
        "total_copies": book.total_copies,
        "available_copies": book.available_copies,
        "borrowed_copies": book.borrowed_copies,
        "is_available": book.is_available,
        "location": book.location or "",
    }
    if with_detail:
        data["summary"] = book.summary or ""
        data["created_at"] = book.created_at.isoformat() if book.created_at else None
    return data


def record_to_dict(record: BorrowRecord) -> dict:
    book = record.book
    user = record.user
    return {
        "id": record.id,
        "status": record.status,
        "status_label": record.status_label,
        "apply_date": record.apply_date.isoformat() if record.apply_date else None,
        "borrow_date": record.borrow_date.isoformat() if record.borrow_date else None,
        "due_date": record.due_date.isoformat() if record.due_date else None,
        "return_date": record.return_date.isoformat() if record.return_date else None,
        "renew_count": record.renew_count or 0,
        "fine": round(record.fine or 0, 2),
        "days_overdue": record.days_overdue(),
        "remark": record.remark or "",
        "is_active": record.is_active,
        "book": {
            "id": book.id,
            "title": book.title,
            "author": book.author,
            "isbn": book.isbn,
            "available_copies": book.available_copies,
            "total_copies": book.total_copies,
        } if book else None,
        "user": {
            "id": user.id,
            "username": user.username,
            "display_name": user.display_name,
        } if user else None,
    }
