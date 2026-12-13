"""初始化演示数据。

用法：
    python seed.py            # 数据库中已有图书时跳过
    python seed.py --reset    # 清空后重新写入（会删除所有业务数据）
"""
import sys
from datetime import date, timedelta

from app import create_app
from app.extensions import db
from app.models import (
    Book,
    BorrowRecord,
    Category,
    Librarian,
    Reader,
    STATUS_BORROWED,
    STATUS_OVERDUE,
    utcnow,
)

CATEGORIES = [
    ("计算机", "程序设计、算法、人工智能与系统工程"),
    ("文学", "中外小说、散文与诗歌"),
    ("历史", "中国史、世界史与人物传记"),
    ("经济管理", "经济学、管理学与商业实务"),
    ("科普", "自然科学普及读物"),
]

BOOKS = [
    # (ISBN, 书名, 作者, 出版社, 分类, 总册数, 馆藏位置)
    ("9787111213826", "Java 编程思想", "Bruce Eckel", "机械工业出版社", "计算机", 4, "A区1排2层"),
    ("9787115546081", "深入理解计算机系统", "Randal E. Bryant", "人民邮电出版社", "计算机", 3, "A区1排3层"),
    ("9787115472160", "Python 编程：从入门到实践", "Eric Matthes", "人民邮电出版社", "计算机", 5, "A区2排1层"),
    ("9787121362132", "深入浅出设计模式", "刘伟", "电子工业出版社", "计算机", 2, "A区2排2层"),
    ("9787020002207", "红楼梦", "曹雪芹", "人民文学出版社", "文学", 6, "B区1排1层"),
    ("9787020090006", "活着", "余华", "作家出版社", "文学", 4, "B区1排2层"),
    ("9787532776771", "百年孤独", "加西亚·马尔克斯", "南海出版公司", "文学", 3, "B区1排3层"),
    ("9787108009821", "万历十五年", "黄仁宇", "生活·读书·新知三联书店", "历史", 3, "C区1排1层"),
    ("9787508647357", "人类简史", "尤瓦尔·赫拉利", "中信出版社", "历史", 4, "C区1排2层"),
    ("9787508660752", "国富论", "亚当·斯密", "中信出版社", "经济管理", 2, "D区1排1层"),
    ("9787111213827", "管理学原理", "罗宾斯", "中国人民大学出版社", "经济管理", 3, "D区1排2层"),
    ("9787535732309", "时间简史", "史蒂芬·霍金", "湖南科学技术出版社", "科普", 3, "E区1排1层"),
]

# 演示借阅记录：(读者用户名, ISBN, 状态, 借出天数前, 借期天数)
DEMO_RECORDS = [
    ("reader", "9787115472160", STATUS_BORROWED, 5, 30),    # 正常借出中
    ("zhangsan", "9787020090006", STATUS_OVERDUE, 45, 30),  # 已逾期 15 天
]


def reset_data() -> None:
    BorrowRecord.query.delete()
    Book.query.delete()
    Category.query.delete()
    Reader.query.delete()
    Librarian.query.delete()
    db.session.commit()


def create_users() -> None:
    admin = Librarian(
        username="admin",
        real_name="裴杞涵",
        employee_no="2024214392",
        email="2024214392@stu.cqupt.edu.cn",
    )
    admin.set_password("admin123")

    reader = Reader(username="reader", real_name="李明", student_no="2024210101")
    reader.set_password("reader123")

    zhangsan = Reader(username="zhangsan", real_name="张三", student_no="2024210102")
    zhangsan.set_password("reader123")

    db.session.add_all([admin, reader, zhangsan])
    db.session.commit()


def create_books() -> dict[str, Book]:
    categories = {}
    for name, description in CATEGORIES:
        category = Category(name=name, description=description)
        db.session.add(category)
        categories[name] = category
    db.session.commit()

    books: dict[str, Book] = {}
    for offset, (isbn, title, author, publisher, category_name, copies, location) in enumerate(BOOKS):
        book = Book(
            isbn=isbn,
            title=title,
            author=author,
            publisher=publisher,
            category_id=categories[category_name].id,
            total_copies=copies,
            available_copies=copies,
            location=location,
            summary=f"《{title}》由{author}撰写，{publisher}出版，是{category_name}类目的常用馆藏图书。",
        )
        # 让"最新上架"有先后顺序
        book.created_at = utcnow() - timedelta(days=offset)
        db.session.add(book)
        books[isbn] = book
    db.session.commit()
    return books


def create_demo_records(books: dict[str, Book]) -> None:
    for username, isbn, status, days_ago, loan_days in DEMO_RECORDS:
        user = Reader.query.filter_by(username=username).first()
        book = books[isbn]
        borrow_date = date.today() - timedelta(days=days_ago)
        record = BorrowRecord(
            user_id=user.id,
            book_id=book.id,
            status=status,
            borrow_date=borrow_date,
            due_date=borrow_date + timedelta(days=loan_days),
        )
        book.available_copies = max(book.available_copies - 1, 0)
        db.session.add(record)
    db.session.commit()


def main() -> None:
    app = create_app()
    with app.app_context():
        if "--reset" in sys.argv:
            reset_data()
            print("已清空原有业务数据")

        if Book.query.count() > 0:
            print("数据库中已有图书数据，未重复写入（如需重建请加 --reset）")
            return

        create_users()
        books = create_books()
        create_demo_records(books)
        print(f"演示数据写入完成：图书 {Book.query.count()} 种，用户 {Reader.query.count() + Librarian.query.count()} 个")
        print("管理员账号 admin / admin123，读者账号 reader / reader123")


if __name__ == "__main__":
    main()
