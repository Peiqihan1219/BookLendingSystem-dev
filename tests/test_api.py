"""后端接口测试：用 Flask 测试客户端跑一遍核心业务。

运行：python -m unittest discover -s tests -v
作者：裴杞涵 2024214392
"""
import unittest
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
    STATUS_PENDING,
    STATUS_RETURNED,
)


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app("config.TestConfig")
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        self._seed()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    # ---------------- 测试数据 ----------------
    def _seed(self):
        category = Category(name="计算机", description="测试分类")
        db.session.add(category)
        db.session.commit()

        admin = Librarian(username="admin", real_name="管理员", employee_no="2024214392")
        admin.set_password("admin123")
        reader = Reader(username="reader", real_name="读者甲", student_no="2024210101")
        reader.set_password("reader123")
        db.session.add_all([admin, reader])
        db.session.commit()

        db.session.add_all([
            Book(isbn="9780000000001", title="测试驱动开发", author="Kent Beck",
                 category_id=category.id, total_copies=2, available_copies=2),
            Book(isbn="9780000000002", title="重构", author="Martin Fowler",
                 category_id=category.id, total_copies=1, available_copies=1),
        ])
        db.session.commit()

    # ---------------- 工具 ----------------
    def login(self, username, password):
        return self.client.post("/api/auth/login", json={"username": username, "password": password})

    def logout(self):
        return self.client.post("/api/auth/logout")

    # ---------------- 用例 ----------------
    def test_overview_is_public(self):
        response = self.client.get("/api/stats/overview")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["stats"]["total_titles"], 2)

    def test_book_search(self):
        hit = self.client.get("/api/books?q=测试驱动").get_json()
        self.assertEqual(len(hit["items"]), 1)
        self.assertEqual(hit["items"][0]["title"], "测试驱动开发")

        miss = self.client.get("/api/books?q=不存在的书名").get_json()
        self.assertEqual(miss["items"], [])
        self.assertEqual(miss["total"], 0)

    def test_book_detail_with_active_records(self):
        book = Book.query.filter_by(isbn="9780000000001").first()
        payload = self.client.get(f"/api/books/{book.id}").get_json()
        self.assertEqual(payload["book"]["isbn"], "9780000000001")
        self.assertEqual(payload["active_records"], [])

    def test_register_login_me_logout(self):
        created = self.client.post("/api/auth/register", json={
            "username": "newbie", "real_name": "新同学", "password": "abc123",
        })
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.get_json()["user"]["role"], "reader")

        bad = self.login("newbie", "wrong-pass")
        self.assertEqual(bad.status_code, 401)

        ok = self.login("newbie", "abc123")
        self.assertEqual(ok.status_code, 200)

        me = self.client.get("/api/auth/me").get_json()
        self.assertEqual(me["user"]["username"], "newbie")

        self.logout()
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    def test_borrow_endpoints_require_login(self):
        self.assertEqual(self.client.get("/api/borrows/my").status_code, 401)
        self.assertEqual(self.client.post("/api/borrows", json={"book_id": 1}).status_code, 401)

    def test_full_borrow_cycle(self):
        book = Book.query.filter_by(isbn="9780000000001").first()

        self.login("reader", "reader123")
        created = self.client.post("/api/borrows", json={"book_id": book.id})
        self.assertEqual(created.status_code, 201)
        record_id = created.get_json()["record"]["id"]
        self.assertEqual(created.get_json()["record"]["status"], STATUS_PENDING)

        self.logout()
        self.login("admin", "admin123")
        approved = self.client.post(f"/api/manage/borrows/{record_id}/approve")
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.get_json()["record"]["status"], STATUS_BORROWED)

        book = db.session.get(Book, book.id)
        self.assertEqual(book.available_copies, 1)

        returned = self.client.post(f"/api/manage/borrows/{record_id}/return")
        self.assertEqual(returned.status_code, 200)
        self.assertEqual(returned.get_json()["record"]["status"], STATUS_RETURNED)
        self.assertEqual(db.session.get(Book, book.id).available_copies, 2)

    def test_borrow_limit_rejected(self):
        self.app.config["BORROW_LIMIT"] = 1
        reader = Reader.query.first()
        first = Book.query.filter_by(isbn="9780000000001").first()
        second = Book.query.filter_by(isbn="9780000000002").first()

        db.session.add(BorrowRecord(
            user_id=reader.id, book_id=first.id, status=STATUS_BORROWED,
            borrow_date=date.today(), due_date=date.today() + timedelta(days=30),
        ))
        first.available_copies = 1
        db.session.commit()

        self.login("reader", "reader123")
        response = self.client.post("/api/borrows", json={"book_id": second.id})
        self.assertEqual(response.status_code, 400)
        # 提示语文案随后续调整可能变化，这里只断言"被上限规则拦下"
        self.assertIn("上限", response.get_json()["error"])

    def test_overdue_fine(self):
        reader = Reader.query.first()
        book = Book.query.first()
        record = BorrowRecord(
            user_id=reader.id, book_id=book.id, status=STATUS_OVERDUE,
            borrow_date=date.today() - timedelta(days=40),
            due_date=date.today() - timedelta(days=10),
        )
        db.session.add(record)
        db.session.commit()

        self.assertEqual(record.days_overdue(), 10)
        self.assertEqual(record.calc_fine(0.5), 5.0)

        self.login("admin", "admin123")
        dashboard = self.client.get("/api/manage/dashboard").get_json()
        self.assertEqual(dashboard["overdue"][0]["fine"], 5.0)
        self.assertEqual(dashboard["total_fine"], 5.0)

    def test_librarian_endpoints_permission(self):
        self.login("reader", "reader123")
        self.assertEqual(self.client.get("/api/manage/borrows").status_code, 403)
        self.assertEqual(self.client.post("/api/books", json={"isbn": "1"}).status_code, 403)
        self.assertEqual(
            self.client.post("/api/borrows", json={"book_id": 1}).status_code != 403, True
        )

        self.logout()
        self.login("admin", "admin123")
        self.assertEqual(self.client.get("/api/manage/borrows").status_code, 200)
        # 馆员账号不参与借阅
        self.assertEqual(
            self.client.post("/api/borrows", json={"book_id": 1}).status_code, 403
        )

    def test_book_create_and_isbn_unique(self):
        self.login("admin", "admin123")
        payload = {"isbn": "9780000000009", "title": "重构（第二版）", "author": "Martin Fowler",
                   "total_copies": 3}
        created = self.client.post("/api/books", json=payload)
        self.assertEqual(created.status_code, 201)

        duplicated = self.client.post("/api/books", json=payload)
        self.assertEqual(duplicated.status_code, 400)
        self.assertIn("ISBN", duplicated.get_json()["error"])

    def test_book_update_cannot_shrink_below_borrowed(self):
        book = Book.query.filter_by(isbn="9780000000001").first()
        reader = Reader.query.first()
        db.session.add(BorrowRecord(
            user_id=reader.id, book_id=book.id, status=STATUS_BORROWED,
            borrow_date=date.today(), due_date=date.today() + timedelta(days=30),
        ))
        book.available_copies = 1
        db.session.commit()

        self.login("admin", "admin123")
        response = self.client.put(f"/api/books/{book.id}", json={
            "isbn": book.isbn, "title": book.title, "author": book.author, "total_copies": 1,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["book"]["available_copies"], 0)

        rejected = self.client.put(f"/api/books/{book.id}", json={
            "isbn": book.isbn, "title": book.title, "author": book.author, "total_copies": 0,
        })
        self.assertEqual(rejected.status_code, 400)

    def test_delete_book_with_history_rejected(self):
        book = Book.query.filter_by(isbn="9780000000001").first()
        reader = Reader.query.first()
        db.session.add(BorrowRecord(
            user_id=reader.id, book_id=book.id, status=STATUS_RETURNED,
            borrow_date=date.today() - timedelta(days=60),
            due_date=date.today() - timedelta(days=30),
            return_date=date.today() - timedelta(days=40),
        ))
        db.session.commit()

        self.login("admin", "admin123")
        response = self.client.delete(f"/api/books/{book.id}")
        self.assertEqual(response.status_code, 400)

        other = Book.query.filter_by(isbn="9780000000002").first()
        self.assertEqual(self.client.delete(f"/api/books/{other.id}").status_code, 200)


if __name__ == "__main__":
    unittest.main()
