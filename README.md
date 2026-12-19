# 图书借阅管理系统（BookLendingSystem-dev）

**裴杞涵　2024214392　重庆邮电大学 软件工程学院**
软件工程 实验三 & 四 —— 基于项目管理平台的软件系统完整开发实践

这是我给学校图书室做的借还书小系统：读者查书、申请借阅、续借、看自己的记录和罚款；馆员维护书目、审批申请、办还书；
到期未还的由程序自动标逾期并按天累计罚款。

- 公网体验：<http://49.232.36.190:8000>
- 演示账号：馆员 `admin` / `admin123`；读者 `reader` / `reader123`、`zhangsan` / `reader123`（预置一条逾期记录）

![首页](docs/screenshots/01_首页.png)

## 两分钟跑起来

```bash
# 后端
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python seed.py                       # 5 个分类 / 12 种图书 / 3 个账号 + 一条逾期演示数据
python run.py                        # http://127.0.0.1:5000

# 前端（另开一个终端）
cd frontend && npm install && npm run build
# 构建完刷新 http://127.0.0.1:5000 就是完整页面；开发时可 npm run dev（5173 端口，/api 代理到 5000）
```

## 三类使用者各自能做什么

**读者**——注册、登录后可以按书名 / 作者 / ISBN 检索，分类筛选、只看可借、翻页；进入详情页看馆藏位置和余量，
有书就提交借阅申请；在「我的借阅」里看自己的申请和借出记录，能取消申请、续借，也能看到罚款；还能在个人中心改资料。

**图书管理员**——上架新书、编辑图书、删除没有借阅记录的书；在借阅审批台处理申请（通过 / 驳回）、办理还书；
在馆员仪表盘看逾期清单和罚款合计。

**系统定时任务**——每次访问借阅相关接口时顺手扫一遍到期记录：借出中 → 逾期，按天累计罚款。

两个核心业务功能是「借阅闭环」（申请 → 审批通过库存减一 → 续借 → 归还库存加一 → 逾期计费）和
「图书管理」（增删改，含 ISBN 唯一校验、库存下限、有借阅历史不许删）。

## 借阅规则（都在 `config.py`）

- `BORROW_LIMIT = 5`：同时「借出中 + 逾期」的上限；研究生（班级名含「研」）可多借 3 册
- `LOAN_DAYS = 30`：借期 30 天
- `RENEW_DAYS = 30`、`RENEW_LIMIT = 1`：每次续借 +30 天，最多续 1 次
- `FINE_PER_DAY = 0.5`：逾期每天 0.5 元

另外几条写在服务层：同一本书在「待审批 / 借出中 / 逾期」期间不能重复申请；有逾期未还的书不能借新书；
库存不足申请会被拒、审批时再查一次；编辑图书时总册数不能小于已借出册数；有借阅历史的书不能删。

## 接口

**公开（不用登录）**
- `POST /api/auth/register`、`POST /api/auth/login`、`POST /api/auth/logout`
- `GET /api/categories`、`GET /api/books`（q / category / available / page）、`GET /api/books/<id>`
- `GET /api/stats/overview`

**登录后**
- `GET /api/auth/me`、`GET /api/auth/profile`
- `GET /api/borrows/my`、`POST /api/borrows/<id>/cancel`、`POST /api/borrows/<id>/renew`

**读者**
- `POST /api/borrows`（提交申请）

**馆员**
- `POST /api/books`、`PUT /api/books/<id>`、`DELETE /api/books/<id>`
- `GET /api/manage/borrows`、`POST /api/manage/borrows/<id>/approve`、`/reject`、`/return`
- `GET /api/manage/dashboard`

错误统一 `{"error": "…", "details": [...]}`，状态码用 400 / 401 / 403 / 404 区分。

## 数据表（SQLite 单文件 `library.db`）

- `users`：单表继承，`role` 列区分读者 / 馆员，读者的 `student_no` 与馆员的 `employee_no` 在同一张表
- `categories`：分类
- `books`：`total_copies` 总册数、`available_copies` 可借册数（只由借阅服务修改）
- `borrow_records`：借阅单，状态 `pending / borrowed / overdue / returned / cancelled`，带
  `apply_date / borrow_date / due_date / return_date / renew_count / fine`

## 目录

```
BookLendingSystem-dev/
├── app/
│   ├── __init__.py           应用工厂：蓝图、JSON 错误处理、托管 frontend/dist
│   ├── models.py             User / Reader / Librarian / Category / Book / BorrowRecord
│   ├── security.py           g.user 钩子 + login_required / librarian_required / reader_required
│   ├── services/borrow_service.py   借阅规则唯一实现处
│   ├── services/stats.py     概览统计
│   └── api/                  auth.py  books.py  borrows.py
├── frontend/                 React 18 + Vite（构建产物 dist/ 交给 Flask 托管）
├── tests/test_api.py         12 个接口测试
├── docs/                     uml/  wiki/  screenshots/  实验报告草稿.md  部署说明.md  任务拆分与迭代计划.md
└── config.py  run.py  seed.py  requirements*.txt  Procfile  render.yaml
```

## 分支与合并

- `feature/manage-pages`：馆员端 4 个页面（审批台、仪表盘、图书管理、图书表单）在分支上做了 2 个提交，然后 `--no-ff` 合回 `main`
- `feature/borrow-limit`：加「研究生多 3 册」规则并调整上限提示语；和 `main` 改到 `app/services/borrow_service.py` 同一行 →
  `CONFLICT (content)`，手工合并成「分支的文案 + 主分支的两行排版」，12 个用例通过后合并（`7ef6db7`）
- 提交信息前缀 `feat / fix / docs / style / test / chore / merge`；作者统一 `裴杞涵 <2024214392@stu.cqupt.edu.cn>`

## 测试

```bash
python -m unittest discover -s tests -v     # 12 个用例
```

覆盖注册登录退出、检索与分页、申请→审批→还书的库存变化、借阅上限拒绝、逾期计费、权限 401/403、
ISBN 唯一、库存下限、有记录不许删书。

## UML 设计图

- 用例图 `docs/uml/images/01_用例图.png`：3 参与者、12 用例、5 处 `«include»`、1 处 `«extend»`
- 类图 `docs/uml/images/02_类图.png`：6 个类，`User` 继承出 `Reader` / `Librarian`，`Category`—`Book`—`BorrowRecord`
- 状态图 `docs/uml/images/03_状态图.png`：借阅单 5 个状态

三张图由 `docs/uml/generate_diagrams.py` 输出 SVG，再用浏览器按 2 倍导出 PNG。

## 文档导航

- Wiki《系统设计说明》：`docs/wiki/系统设计说明.md`（GitHub Wiki 同步）
- Wiki《开发记录》：`docs/wiki/开发记录.md`（GitHub Wiki 同步）
- 工作项与迭代：`docs/任务拆分与迭代计划.md`
- 实验报告底稿：`docs/实验报告草稿.md`
- 部署步骤与排错：`docs/部署说明.md`
