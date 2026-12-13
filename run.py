"""应用启动入口。

本地开发：python run.py                   （先构建前端或另开 npm run dev）
云上运行：gunicorn run:app -b 0.0.0.0:$PORT
作者：裴杞涵 2024214392
"""
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
