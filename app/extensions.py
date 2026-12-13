"""Flask 扩展实例。

单独成文件，避免 app 工厂与模型文件互相 import 造成循环依赖。
"""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
