"""Flask 应用工厂（REST + 静态前端）。

- `/api/*`：JSON 接口，按业务拆成三个蓝图（auth / books / borrows）
- 其余路径：交给 React 打包产物 frontend/dist，未命中静态文件时回退 index.html，
  让前端路由（React Router）自己接管
作者：裴杞涵 2024214392
"""
import os

from flask import Flask, jsonify, send_from_directory

from .extensions import db
from .security import forbidden, unauthorized  # noqa: F401  （供各蓝图复用）

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
FRONTEND_DIST = os.environ.get("FRONTEND_DIST", os.path.join(BASE_DIR, "frontend", "dist"))


def create_app(config_object: str = "config.Config") -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config_object)

    db.init_app(app)

    from .security import init_security

    init_security(app)

    from .api.auth import bp as auth_bp
    from .api.books import bp as books_bp
    from .api.borrows import bp as borrows_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(borrows_bp)

    register_error_handlers(app)
    register_frontend_routes(app)

    with app.app_context():
        db.create_all()

    return app


def register_error_handlers(app: Flask) -> None:
    """接口报错统一返回 JSON，避免前端拿到 HTML 错误页。"""

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify(error=getattr(error, "description", "请求参数有误")), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify(error="资源不存在"), 404

    @app.errorhandler(500)
    def server_error(error):
        return jsonify(error="服务器内部错误"), 500


def register_frontend_routes(app: Flask) -> None:
    """把 React 打包结果挂在根路径下（部署时只需要跑一个服务）。"""

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_spa(path: str):
        if path.startswith("api/"):
            return jsonify(error="接口不存在"), 404

        target = os.path.join(FRONTEND_DIST, path)
        if path and os.path.isfile(target):
            return send_from_directory(FRONTEND_DIST, path)

        index_file = os.path.join(FRONTEND_DIST, "index.html")
        if not os.path.isfile(index_file):
            return (
                jsonify(
                    error="前端尚未构建",
                    hint="请先在 frontend 目录执行 npm install 与 npm run build",
                ),
                503,
            )
        return send_from_directory(FRONTEND_DIST, "index.html")
