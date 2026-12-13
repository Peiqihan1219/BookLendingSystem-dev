# BookLendingSystem-dev

> 图书借阅管理系统 —— 软件工程实验（实验3&4：基于项目管理平台的软件系统完整开发实践）
>
> 作者：裴杞涵　学号：2024214392　重庆邮电大学 软件工程
>
> 技术架构：**前后端分离**，前端 React 18（Vite 构建）+ 后端 Flask REST API + SQLite 持久化

![首页](docs/screenshots/01_首页.png)

## 一、系统简介

面向高校/社区图书室的 Web 图书借阅系统。读者登录后可检索图书、提交借阅申请、续借、查看借阅记录与罚款；
图书管理员可维护图书信息、审批借阅、办理还书、查看逾期清单与统计。

核心业务模块：

| 模块 | 主要功能 |
| --- | --- |
| 图书模块 | 关键字检索（书名/作者/ISBN）、分类筛选、仅看可借、分页、图书详情；馆员新增/编辑/删除 |
| 借阅模块 | 借阅申请、馆员审批、借出、续借、还书、逾期自动标记与罚款计算 |
| 用户模块 | 读者注册/登录/退出、个人中心；角色区分读者与图书管理员 |

## 二、技术架构

```
┌──────────────────────────┐        JSON / Cookie 会话        ┌──────────────────────────┐
│  React 18 单页应用         │  ───────────────────────────▶  │  Flask REST API           │
│  Vite 构建 + React Router │  ◀───────────────────────────  │  蓝图：auth/books/borrows  │
│  原生 CSS（无 UI 框架）     │         /api/* 接口            │  服务层：借阅规则            │
└──────────────────────────┘                                └────────────┬─────────────┘
                                                                          │ SQLAlchemy
                                                                          ▼
                                                                     SQLite（library.db）
```

| 层次 | 选型 | 说明 |
| --- | --- | --- |
| 前端 | React 18 + Vite 5 + React Router 6 | 组件化单页应用，路由切换不刷新页面；Vite 负责开发热更新与打包 |
| 前端样式 | 手写 CSS（`src/styles/global.css`） | 不依赖 UI 框架与外部 CDN，云主机与离线环境表现一致 |
| 前端状态 | Context + hooks（`AuthContext`） | 登录态、提示消息集中管理，页面只关心自己的数据 |
| 接口 | Flask 3 蓝图 + JSON | 纯数据接口，不含任何模板渲染 |
| 会话 | Flask session（签名 Cookie） | 前后端同源部署，浏览器自动携带 Cookie，无需 JWT 管理 |
| 数据访问 | SQLAlchemy 2.0 / Flask-SQLAlchemy | 模型即文档；换 MySQL 只改连接串 |
| 数据库 | SQLite | 零安装，随项目部署 |
| 测试 | unittest + Flask 测试客户端 | 覆盖接口权限、借还闭环、逾期计费等 12 个用例 |

部署形态：`npm run build` 产出 `frontend/dist`，由 Flask 托管静态文件并回退到 `index.html`，
**一个进程、一个端口、一个公网 URL**。

## 三、目录结构

```
BookLendingSystem-dev/
├── run.py                      # 后端启动入口
├── config.py                   # 配置（密钥/数据库/借阅规则）
├── seed.py                     # 演示数据初始化
├── requirements.txt            # 开发依赖
├── requirements-prod.txt       # 云上依赖（含 gunicorn）
├── Procfile / render.yaml      # PaaS 部署描述
├── app/                        # ---------- 后端 ----------
│   ├── __init__.py             # 应用工厂：注册蓝图 + 托管前端产物
│   ├── extensions.py           # db 实例
│   ├── security.py             # 会话登录态与权限装饰器（401/403）
│   ├── models.py               # User/Reader/Librarian/Category/Book/BorrowRecord
│   ├── serializers.py          # 模型 → JSON
│   ├── api/
│   │   ├── auth.py             # /api/auth/*  注册 登录 退出 当前用户 个人中心
│   │   ├── books.py            # /api/books/* 检索 详情 增删改 统计
│   │   └── borrows.py          # /api/borrows/* 申请 取消 续借；/api/manage/* 审批 还书 仪表盘
│   └── services/
│       ├── borrow_service.py   # 借阅规则（上限/逾期/罚款/库存）
│       └── stats.py            # 统计查询
├── frontend/                   # ---------- 前端 ----------
│   ├── package.json            # 依赖与脚本（dev / build / preview）
│   ├── vite.config.js          # 开发代理 /api → 127.0.0.1:5000
│   ├── index.html              # SPA 入口
│   └── src/
│       ├── main.jsx            # 挂载 + 路由表
│       ├── App.jsx             # 布局与路由出口
│       ├── api/client.js       # fetch 封装（统一错误处理）
│       ├── context/AuthContext.jsx
│       ├── components/         # Navbar / Toast / StatusBadge / Pagination / RequireAuth
│       ├── pages/              # 首页 检索 详情 登录 注册 我的借阅 审批台 仪表盘 图书管理 个人中心
│       └── styles/global.css
├── tests/test_api.py           # 后端接口测试
└── docs/
    ├── uml/                    # UML 生成脚本 + SVG/PNG
    ├── wiki/                   # 系统设计说明、开发记录（同步到平台 Wiki）
    ├── screenshots/            # 功能演示截图
    ├── 任务拆分与迭代计划.md
    ├── 部署说明.md
    └── 实验报告草稿.md
```

## 四、本地运行

### 1. 后端

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python seed.py                     # 初始化演示数据
python run.py                      # http://127.0.0.1:5000
```

### 2. 前端（开发模式）

```bash
cd frontend
npm install
npm run dev                        # http://127.0.0.1:5173，/api 自动代理到后端
```

### 3. 前端（生产构建）

```bash
cd frontend && npm run build       # 产出 frontend/dist
python run.py                      # 直接访问 http://127.0.0.1:5000 即为完整系统
```

### 演示账号

| 角色 | 用户名 | 密码 | 说明 |
| --- | --- | --- | --- |
| 图书管理员 | `admin` | `admin123` | 维护图书、审批借阅、办理还书 |
| 读者 | `reader` | `reader123` | 检索图书、申请借阅、续借 |
| 读者 | `zhangsan` | `reader123` | 预置一条逾期记录，用于演示罚款 |

## 五、接口一览

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | 公开 | 读者注册 |
| POST | `/api/auth/login` | 公开 | 登录（写入会话） |
| POST | `/api/auth/logout` | 公开 | 退出 |
| GET | `/api/auth/me` | 登录 | 当前用户 |
| GET | `/api/auth/profile` | 登录 | 个人中心（资料 + 借阅记录） |
| GET | `/api/categories` | 公开 | 分类列表 |
| GET | `/api/books` | 公开 | 检索（q / category / available / page） |
| GET | `/api/books/<id>` | 公开 | 图书详情 + 当前在借 |
| POST/PUT/DELETE | `/api/books[/<id>]` | 馆员 | 图书增改删 |
| GET | `/api/stats/overview` | 公开 | 馆藏概览统计 |
| POST | `/api/borrows` | 读者 | 提交借阅申请 |
| GET | `/api/borrows/my` | 登录 | 我的借阅 + 汇总 |
| POST | `/api/borrows/<id>/cancel` \| `/renew` | 登录 | 取消申请 / 续借 |
| GET | `/api/manage/borrows` | 馆员 | 待审批队列 + 最近记录 |
| POST | `/api/manage/borrows/<id>/approve` \| `/reject` \| `/return` | 馆员 | 审批 / 驳回 / 办理还书 |
| GET | `/api/manage/dashboard` | 馆员 | 仪表盘（逾期清单、罚款汇总） |

统一错误格式：`{"error": "提示语", "details": ["..."]}`，状态码 400/401/403/404/500。

## 六、借阅业务规则

1. 每人同时「借出中 + 逾期」不超过 5 册（`config.BORROW_LIMIT`）。
2. 借期 30 天，每册可续借 1 次（+30 天）；逾期不允许续借。
3. 逾期罚款 0.5 元/天，每次访问借阅页面自动扫描重算。
4. 库存不足、借满上限、存在逾期未还时不允许借阅。
5. 借阅单状态：`待审批 → 借出中 → 已归还`，另有 `已取消`、`逾期`。

## 七、UML 设计图

| 图 | 文件 | 要点 |
| --- | --- | --- |
| 用例图 | `docs/uml/images/01_用例图.png` | 3 个参与者、12 个用例、5 处 include、1 处 extend |
| 类图 | `docs/uml/images/02_类图.png` | 6 个类，含继承、一对多、多对多 |
| 状态图 | `docs/uml/images/03_状态图.png` | 借阅单 5 个状态与触发事件 |

由 `python docs/uml/generate_diagrams.py` 生成（SVG 源 + 2 倍 PNG）。

## 八、Git 分支与协作流程

```bash
git checkout -b feature/manage-pages    # 馆员页面（审批台/仪表盘/图书管理）
git checkout main && git merge --no-ff feature/manage-pages

git checkout -b feature/borrow-limit     # 与 main 改同一处规则代码，触发冲突
git merge main                           # 手动解决冲突
```

提交信息采用 `feat/fix/docs/style/test/chore` 前缀，一个提交只做一件事。

## 九、文档索引

- 系统设计说明：`docs/wiki/系统设计说明.md`
- 开发记录：`docs/wiki/开发记录.md`
- 工作项与迭代拆分：`docs/任务拆分与迭代计划.md`
- 部署说明：`docs/部署说明.md`
- 实验报告草稿：`docs/实验报告草稿.md`
