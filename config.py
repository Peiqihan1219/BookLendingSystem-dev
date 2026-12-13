"""项目配置。

作者：裴杞涵 2024214392

所有可调参数集中在 Config 类中，便于在云主机上通过环境变量覆盖默认值。
"""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """默认配置（开发环境与云上演示环境共用）。"""

    # 会话加密密钥：生产环境应通过环境变量 SECRET_KEY 注入
    SECRET_KEY = os.environ.get("SECRET_KEY", "booklending-2024214392-secret")

    # 数据库：默认使用项目目录下的 SQLite 文件；
    # 若云主机提供 MySQL/PostgreSQL，只需设置环境变量 DATABASE_URL 即可切换。
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "library.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ---------------- 借阅业务规则 ----------------
    BORROW_LIMIT = 5      # 单个读者最多同时"借出中"的册数
    LOAN_DAYS = 30        # 借期（天）
    RENEW_DAYS = 30       # 每次续借延长的天数
    MAX_RENEW = 1         # 每册最多续借次数
    FINE_PER_DAY = 0.5    # 逾期罚款（元/天）


class TestConfig(Config):
    """测试配置：使用内存数据库，避免污染开发数据。"""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
