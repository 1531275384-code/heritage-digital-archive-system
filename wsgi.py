"""生产 WSGI 工厂与跨平台 Waitress 启动入口。"""
import argparse
from contextlib import closing

from app import create_app
from db import connect_db, read_snapshot
from services.search_service import get_index


def create_wsgi_app():
    app = create_app()
    database = app.config["DATABASE"]
    if not database.is_file():
        raise RuntimeError("启动前请初始化 SQLite 数据库。")
    with closing(connect_db(database)) as db, read_snapshot(db):
        get_index(db, None, "weighted", app.config["ARCHIVE_INDEX_FILE"])
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or not 1 <= args.threads <= 32:
        parser.error("port 范围 1–65535，threads 范围 1–32。")
    from waitress import serve

    app = create_wsgi_app()
    serve(app, host=args.host, port=args.port, threads=args.threads,
          max_request_body_size=app.config["MAX_CONTENT_LENGTH"])


if __name__ == "__main__":
    main()
