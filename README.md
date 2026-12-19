# 图书借阅管理系统（BookLendingSystem-dev）

> 作者：裴杞涵　学号：2024214392　重庆邮电大学 软件工程学院
> 课程：软件工程 实验三 & 四 —— 基于项目管理平台的软件系统完整开发实践
> 技术栈：React 18 + Vite 5 前端 ｜ Flask 3 REST API ｜ SQLite ｜ gunicorn

这是我给学校图书室做的一个借还书小系统：读者可以查书、提交借阅申请、续借、看自己的借阅记录和罚款；馆员可以维护书目、审批申请、办理还书；系统会自动把到期未还的记录标成逾期并累计罚款。

- 公网访问（腾讯云轻量）：http://49.232.36.190:8000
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

## 三个角色能做什么

| 角色 | 能做的事 |
| --- | --- |
| 读者 | 注册、登录、检索图书（关键字 / 分类 / 仅看可借 / 分页）、查看详情、提交借阅申请、取消申请、续借、查看自己的借阅记录与罚款、修改个人资料 |
| 图书管理员 | 上架新书、编辑图书信息、删除无借阅记录的书；借阅审批台（通过 / 驳回）、办理还书；馆员仪表盘（逾期清单、罚款汇总） |
| 系统定时任务 | 每次访问借阅相关接口时扫描到期记录：借出中 → 逾期，按天累计罚款 |

两个核心业务功能：**借阅闭环**（申请 → 审批通过库存 −1 → 续借 → 归还库存 +1 → 逾期计费）、**图书管理**（增删改 + ISBN 唯一校验 + 有历史记录不许删）。

## 借阅规则（都在 `config.py` 里，改配置即可）

| 参数 | 默认 | 含义 |
| --- | --- | --- |
| `BORROW_LIMIT` | 5 | 同时「借出中 + 逾期」的上限；研究生（班级名含「研」）可多借 3 册 |
| `LOAN_DAYS` | 30 | 借期 |
| `RENEW_DAYS` / `RENEW_LIMIT` | 30 / 1 | 每次续借 30 天，最多续借 1 次 |
| `FINE_PER_DAY` | 0.5 元 | 逾期每天罚款 |

另外：同一本书在「待审批 / 借出中 / 逾期」期间不能重复申请；有逾期未还的书不能借新书；库存不足申请会被拒，审批时再校验一次；编辑图书时总册数不能小于已借出册数。

## 页面与接口

React 端共 12 个页面组件：首页、图书检索、图书详情、登录、注册、我的借阅、个人中心、借阅审批台、馆员仪表盘、图书管理、图书表单（新增/编辑共用）、404。

| 方法 | 路径 | 权限 | 用途 |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | 公开 | 读者注册 |
| POST | `/api/auth/login` / `/logout` | 公开 | 登录 / 退出 |
| GET | `/api/auth/me` | 公开 | 当前登录用户 |
| GET | `/api/auth/profile` | 登录 | 个人中心（资料 + 记录） |
| GET | `/api/categories` | 公开 | 分类 |
| GET | `/api/books` | 公开 | 检索（q / category / available / page） |
| GET | `/api/books/<id>` | 公开 | 详情 + 当前在借 |
| POST / PUT / DELETE | `/api/books[/:id]` | 馆员 | 新增 / 编辑 / 删除 |
| GET | `/api/stats/overview` | 公开 | 概览统计 |
| POST | `/api/borrows` | 读者 | 提交申请 |
| GET | `/api/borrows/my` | 登录 | 我的借阅 |
| POST | `/api/borrows/<id>/cancel` \| `/renew` | 登录 | 取消 / 续借 |
| GET | `/api/manage/borrows` | 馆员 | 审批队列 + 最近记录 |
| POST | `/api/manage/borrows/<id>/approve` \| `/reject` \| `/return` | 馆员 | 通过 / 驳回 / 还书 |
| GET | `/api/manage/dashboard` | 馆员 | 仪表盘 |

错误统一返回 `{"error": "...", "details": [...]}`，状态码区分 400 / 401 / 403 / 404。

## 数据表（SQLAlchemy，单文件 `library.db`）

- `users`：单表继承，`role` 列区分读者（`reader`）/馆员（`librarian`），读者的 `student_no`、馆员的 `employee_no` 同表；
- `categories`：分类；
- `books`：`total_copies` 总册数、`available_copies` 可借册数，后者的变化只由借阅服务读写；
- `borrow_records`：借阅单，状态 `pending / borrowed / overdue / returned / cancelled`，带 `apply_date / borrow_date / due_date / return_date / fine / renew_count`。

## 目录结构

```
BookLendingSystem-dev/
├── app/
│   ├── __init__.py           应用工厂：蓝图、JSON 错误处理、托管 frontend/dist
│   ├── models.py             User / Reader / Librarian / Category / Book / BorrowRecord
│   ├── security.py           g.user 钩子 + login_required / librarian_required / reader_required
│   ├── services/borrow_service.py   借阅规则唯一实现处（资格校验、审批、还书、续借、逾期扫描）
│   ├── services/stats.py     概览统计
│   └── api/                  auth.py  books.py  borrows.py
├── frontend/                 React 18 + Vite 前端（构建产物 dist/ 由 Flask 托管）
├── tests/test_api.py         12 个接口测试（unittest，内存库）
├── docs/                     uml/  wiki/  screenshots/  实验报告草稿.md  部署说明.md  任务拆分与迭代计划.md
├── config.py  run.py  seed.py  requirements*.txt  Procfile  render.yaml
```

## Git：分支与合并冲突

- `feature/manage-pages`：馆员端 4 个页面（审批台、仪表盘、图书管理、图书表单）在分支上开发（2 个提交）后 `--no-ff` 合并；
- `feature/borrow-limit`：给「借阅上限」加研究生多 3 册的规则并调整提示语，和 `main` 改了 `app/services/borrow_service.py` 同一行 → 产生 `CONFLICT (content)`，手工合并后 12 个用例全过，合并提交 `7ef6db7`；
- 提交信息统一 `feat / fix / docs / style / test / chore / merge` 前缀，作者统一为 `裴杞涵 <2024214392@stu.cqupt.edu.cn>`。

## 测试

```bash
python -m unittest discover -s tests -v     # 12 个用例
```

覆盖：注册登录退出、检索与分页、申请→审批→还书的库存变化、借阅上限拒绝、逾期计费、
权限 401/403、ISBN 唯一、库存下限、有记录不许删书。

## UML 设计图

| 图 | 文件 | 要点 |
| --- | --- | --- |
| 用例图 | `docs/uml/images/01_用例图.png` | 3 参与者、12 用例、5 处 «include»、1 处 «extend» |
| 类图 | `docs/uml/images/02_类图.png` | 6 个类：User 继承出 Reader / Librarian，Category—Book—BorrowRecord |
| 状态图 | `docs/uml/images/03_状态图.png` | 借阅单 5 状态（待审批/借出中/逾期/已归还/已取消） |

图由 `docs/uml/generate_diagrams.py` 生成 SVG，再用浏览器按 2 倍导出 PNG。

## 文档在哪

| 文档 | 位置 |
| --- | --- |
| Wiki《系统设计说明》 | `docs/wiki/系统设计说明.md`（同时发在 GitHub Wiki） |
| Wiki《开发记录》 | `docs/wiki/开发记录.md`（同时发在 GitHub Wiki） |
| 工作项与迭代 | `docs/任务拆分与迭代计划.md` |
| 实验报告底稿 | `docs/实验报告草稿.md` |
| 部署步骤与排错 | `docs/部署说明.md` |
