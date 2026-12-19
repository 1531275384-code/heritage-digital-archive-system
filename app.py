"""Flask 工厂与 HTTP 错误边界。业务读写由路由调用数据库服务。"""

import os
from pathlib import Path
import sqlite3

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from config import configure
from db import get_db, init_app
from routes import register_blueprints
from routes.pages import page_access


def create_app(overrides=None):
    instance = os.environ.get('HERITAGE_INSTANCE')
    app = Flask(__name__, instance_path=str(Path(instance).resolve()) if instance else None)
    configure(app, overrides)
    init_app(app)
    register_blueprints(app)

    @app.get("/")
    @page_access()
    def home():
        return render_template("home.html", page_title="档案总览")

    @app.get("/health")
    def health():
        result = get_db().execute("SELECT count(*) AS projects FROM ich_project").fetchone()
        return {"database": "sqlite", "projects": result["projects"], "status": "ok"}

    @app.errorhandler(sqlite3.IntegrityError)
    def integrity_error(error):
        # 不把 SQLite 原始错误和内部写入细节返回给浏览器。
        return jsonify(error="写入违反数据约束，操作未保存。"), 409

    @app.errorhandler(sqlite3.Error)
    def database_error(error):
        app.logger.error("SQLite request error: %s", type(error).__name__)
        return jsonify(error="数据库暂时无法处理请求。"), 503

    @app.errorhandler(HTTPException)
    def http_error(error):
        if request.path.startswith("/ui/"):
            return render_template("error.html", page_title="访问提示", error=error), error.code
        return jsonify(error=error.description), error.code

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
