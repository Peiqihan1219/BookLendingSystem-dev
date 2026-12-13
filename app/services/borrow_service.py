"""借阅业务规则（服务层）。

路由只负责取参数、渲染页面；能不能借、能不能续借、罚多少钱，
全部在这里判断，保证规则只有一份实现。
"""
from datetime import date, timedelta

from flask import current_app

from ..extensions import db
from ..models import (
    ACTIVE_STATUSES,
    BorrowRecord,
    STATUS_BORROWED,
    STATUS_CANCELLED,
    STATUS_OVERDUE,
    STATUS_PENDING,
    STATUS_RETURNED,
)


def _rule(name: str):
    """读取 config.py 中的借阅规则参数。"""
    return current_app.config[name]


# ------------------------------------------------------------ 查询辅助
def active_borrow_count(user_id: int) -> int:
    """读者当前占用额度的册数（借出中 + 逾期）。"""
    return (
        BorrowRecord.query.filter(
            BorrowRecord.user_id == user_id,
            BorrowRecord.status.in_(ACTIVE_STATUSES),
        ).count()
    )


def overdue_records(user_id: int | None = None) -> list[BorrowRecord]:
    """逾期的借阅单，可按读者过滤。"""
    query = BorrowRecord.query.filter(BorrowRecord.status == STATUS_OVERDUE)
    if user_id is not None:
        query = query.filter(BorrowRecord.user_id == user_id)
    return query.order_by(BorrowRecord.due_date).all()


# ------------------------------------------------------------ 借阅申请
def borrow_limit_of(user) -> int:
    """读者的可借上限。

    默认取配置里的 BORROW_LIMIT；研究生（班级名含「研」）可多借 3 册，
    后续要按教师/管理员身份细分，只需在这里继续扩展。
    """
    limit = _rule("BORROW_LIMIT")
    if "研" in (getattr(user, "class_name", "") or ""):
        limit += 3
    return limit


def check_borrowable(user, book) -> tuple[bool, str]:
    """校验读者能否借这本书，返回 (是否允许, 提示语)。"""
    if book.available_copies <= 0:
        return False, "该书已全部借出，请稍后再试"

    duplicated = (
        BorrowRecord.query.filter(
            BorrowRecord.user_id == user.id,
            BorrowRecord.book_id == book.id,
            BorrowRecord.status.in_((STATUS_PENDING,) + ACTIVE_STATUSES),
        ).first()
    )
    if duplicated is not None:
        return False, "你已申请或正在借阅这本书"

    limit = borrow_limit_of(user)
    current = active_borrow_count(user.id)
    if current >= limit:
        return False, (
            f"你的可借上限是 {limit} 册，当前在借 {current} 册，"
            "请先归还部分图书后再提交申请"
        )

    if overdue_records(user.id):
        return False, "你有逾期未还的图书，请先归还后再借阅"

    return True, ""


def create_request(user, book) -> tuple[BorrowRecord | None, str]:
    """读者提交借阅申请，状态为"待审批"。"""
    ok, message = check_borrowable(user, book)
    if not ok:
        return None, message

    record = BorrowRecord(user_id=user.id, book_id=book.id, status=STATUS_PENDING)
    db.session.add(record)
    db.session.commit()
    return record, "借阅申请已提交，请等待馆员审批"


def cancel_request(record: BorrowRecord, user) -> tuple[bool, str]:
    """读者取消自己尚未审批的申请。"""
    if record.user_id != user.id:
        return False, "只能取消本人的借阅申请"
    if record.status != STATUS_PENDING:
        return False, "只有待审批的申请可以取消"

    record.status = STATUS_CANCELLED
    record.remark = "读者主动取消"
    db.session.commit()
    return True, "借阅申请已取消"


# ------------------------------------------------------------ 馆员操作
def approve(record: BorrowRecord) -> tuple[bool, str]:
    """审批通过：登记借出日期与应还日期，库存减一。"""
    if record.status != STATUS_PENDING:
        return False, "只有待审批的申请可以审批通过"

    book = record.book
    if book.available_copies <= 0:
        return False, f"《{book.title}》库存不足，无法借出"

    today = date.today()
    record.status = STATUS_BORROWED
    record.borrow_date = today
    record.due_date = today + timedelta(days=_rule("LOAN_DAYS"))
    record.remark = "审批通过"
    book.available_copies -= 1
    db.session.commit()
    return True, f"已批准《{book.title}》，应还日期 {record.due_date}"


def reject(record: BorrowRecord, reason: str = "") -> tuple[bool, str]:
    """审批驳回。"""
    if record.status != STATUS_PENDING:
        return False, "只有待审批的申请可以驳回"

    record.status = STATUS_CANCELLED
    record.remark = reason or "馆员驳回"
    db.session.commit()
    return True, "已驳回该借阅申请"


def renew(record: BorrowRecord) -> tuple[bool, str]:
    """续借：延长应还日期，次数受限，逾期或已满次数不允许。"""
    if record.status not in ACTIVE_STATUSES:
        return False, "只有借出中的图书可以续借"
    if record.status == STATUS_OVERDUE or record.days_overdue() > 0:
        return False, "图书已逾期，请先归还并缴纳罚款"

    max_renew = _rule("MAX_RENEW")
    if (record.renew_count or 0) >= max_renew:
        return False, f"每册最多续借 {max_renew} 次"

    record.renew_count = (record.renew_count or 0) + 1
    record.due_date = record.due_date + timedelta(days=_rule("RENEW_DAYS"))
    record.remark = f"续借第 {record.renew_count} 次"
    db.session.commit()
    return True, f"续借成功，新的应还日期为 {record.due_date}"


def do_return(record: BorrowRecord) -> tuple[bool, str]:
    """办理还书：状态置为已归还，计算罚款，库存加一。"""
    if not record.is_active:
        return False, "该借阅单不在借出状态，无需归还"

    today = date.today()
    fine = record.calc_fine(_rule("FINE_PER_DAY"), today)

    record.return_date = today
    record.fine = fine
    record.status = STATUS_RETURNED
    record.remark = f"已归还，逾期罚款 {fine:.2f} 元" if fine else "按期归还"

    book = record.book
    book.available_copies = min(book.available_copies + 1, book.total_copies)
    db.session.commit()

    message = f"《{book.title}》已归还"
    if fine:
        message += f"，逾期 {record.days_overdue(today)} 天，罚款 {fine:.2f} 元"
    return True, message


# ------------------------------------------------------------ 逾期扫描
def refresh_overdue() -> int:
    """扫描借阅记录，把已过应还日期的置为逾期，并刷新逾期罚款金额。

    相当于一个"定时任务"，在读者/馆员访问借阅页面时执行。
    返回本次由"借出中"变为"逾期"的记录数。
    """
    today = date.today()
    per_day = _rule("FINE_PER_DAY")
    changed = 0
    dirty = False

    records = BorrowRecord.query.filter(
        BorrowRecord.status.in_((STATUS_BORROWED, STATUS_OVERDUE))
    ).all()
    for record in records:
        if not record.due_date or record.due_date >= today:
            continue
        if record.status != STATUS_OVERDUE:
            record.status = STATUS_OVERDUE
            changed += 1
        # 罚款随逾期天数增长，每次扫描重新计算
        record.fine = record.calc_fine(per_day, today)
        dirty = True

    if dirty:
        db.session.commit()
    return changed
