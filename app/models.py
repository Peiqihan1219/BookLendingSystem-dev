"""数据模型（数据持久化层）。

作者：裴杞涵 2024214392

类图对应关系：
    User（用户，抽象基类）
      ├── Reader（读者，学号、班级）
      └── Librarian（馆员，工号）
    Category  1 ── N  Book          一个分类下有多种图书
    Reader    M ── N  Book          通过 BorrowRecord 借阅单实现多对多
    BorrowRecord  N ── 1  Reader / Book
"""
from datetime import date, datetime, timedelta, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow() -> datetime:
    """当前时间（去掉时区信息，与数据库中的 naive datetime 保持一致）。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)

# ---------------- 角色常量 ----------------
ROLE_READER = "reader"
ROLE_LIBRARIAN = "librarian"

# ---------------- 借阅单状态常量 ----------------
STATUS_PENDING = "pending"      # 待审批
STATUS_BORROWED = "borrowed"    # 借出中
STATUS_RETURNED = "returned"    # 已归还
STATUS_OVERDUE = "overdue"      # 逾期
STATUS_CANCELLED = "cancelled"  # 已取消

STATUS_LABELS = {
    STATUS_PENDING: "待审批",
    STATUS_BORROWED: "借出中",
    STATUS_RETURNED: "已归还",
    STATUS_OVERDUE: "逾期",
    STATUS_CANCELLED: "已取消",
}

# 仍在占用读者借阅额度的状态
ACTIVE_STATUSES = (STATUS_BORROWED, STATUS_OVERDUE)


class User(db.Model):
    """用户基类：读者与馆员共用的登录信息。"""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    real_name = db.Column(db.String(32), nullable=False, default="")
    email = db.Column(db.String(120), default="")
    role = db.Column(db.String(16), nullable=False, default=ROLE_READER)
    created_at = db.Column(db.DateTime, default=utcnow)

    records = db.relationship(
        "BorrowRecord", back_populates="user", lazy="select", foreign_keys="BorrowRecord.user_id"
    )

    # 单表继承：用 role 字段区分具体子类
    __mapper_args__ = {
        "polymorphic_on": role,
        "polymorphic_identity": "user",
    }

    # ---------- 密码 ----------
    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    # ---------- 便捷属性 ----------
    @property
    def is_librarian(self) -> bool:
        return self.role == ROLE_LIBRARIAN

    @property
    def display_name(self) -> str:
        return self.real_name or self.username

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "real_name": self.real_name,
            "role": self.role,
        }

    def __repr__(self) -> str:  # pragma: no cover - 调试用
        return f"<User {self.username} role={self.role}>"


class Reader(User):
    """读者：可以申请借阅图书。"""

    student_no = db.Column(db.String(32))
    class_name = db.Column(db.String(64))

    __mapper_args__ = {"polymorphic_identity": ROLE_READER}


class Librarian(User):
    """图书管理员：维护图书、审批借阅、办理还书。"""

    employee_no = db.Column(db.String(32))

    __mapper_args__ = {"polymorphic_identity": ROLE_LIBRARIAN}


class Category(db.Model):
    """图书分类。"""

    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    description = db.Column(db.String(255), default="")

    books = db.relationship("Book", back_populates="category", lazy="select")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Category {self.name}>"


class Book(db.Model):
    """图书（同一 ISBN 视为同一种书，用总册数/可借册数表示库存）。"""

    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True)
    isbn = db.Column(db.String(32), unique=True, nullable=False)
    title = db.Column(db.String(128), nullable=False, index=True)
    author = db.Column(db.String(64), nullable=False)
    publisher = db.Column(db.String(64), default="")
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"))
    total_copies = db.Column(db.Integer, nullable=False, default=1)
    available_copies = db.Column(db.Integer, nullable=False, default=1)
    location = db.Column(db.String(64), default="")   # 馆藏位置，如 A区3排2层
    summary = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow)

    category = db.relationship("Category", back_populates="books")
    records = db.relationship("BorrowRecord", back_populates="book", lazy="select")

    @property
    def is_available(self) -> bool:
        return self.available_copies > 0

    @property
    def borrowed_copies(self) -> int:
        return self.total_copies - self.available_copies

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Book {self.title} 可借{self.available_copies}/{self.total_copies}>"


class BorrowRecord(db.Model):
    """借阅单：读者与图书之间的多对多关联实体，同时承载状态机。"""

    __tablename__ = "borrow_records"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)

    status = db.Column(db.String(16), nullable=False, default=STATUS_PENDING)
    apply_date = db.Column(db.DateTime, default=utcnow)   # 申请时间
    borrow_date = db.Column(db.Date)                               # 实际借出日期
    due_date = db.Column(db.Date)                                  # 应还日期
    return_date = db.Column(db.Date)                               # 实际归还日期
    renew_count = db.Column(db.Integer, default=0)                 # 已续借次数
    fine = db.Column(db.Float, default=0.0)                        # 逾期罚款（元）
    remark = db.Column(db.String(255), default="")

    user = db.relationship("User", back_populates="records", foreign_keys=[user_id])
    book = db.relationship("Book", back_populates="records")

    # ---------- 展示用属性 ----------
    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, self.status) or str(self.status)

    @property
    def is_active(self) -> bool:
        """是否仍占用读者额度（借出中或逾期）。"""
        return self.status in ACTIVE_STATUSES

    def days_overdue(self, today: date | None = None) -> int:
        """已逾期天数；未逾期返回 0。"""
        if not self.due_date or self.status not in ACTIVE_STATUSES:
            return 0
        today = today or date.today()
        delta = (today - self.due_date).days
        return max(delta, 0)

    def calc_fine(self, per_day: float, today: date | None = None) -> float:
        """按逾期天数计算罚款金额。"""
        return round(self.days_overdue(today) * per_day, 2)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<BorrowRecord #{self.id} {self.status}>"
