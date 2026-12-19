"""项目 SQLite 的连接和显式写事务。"""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator


PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_DB_PATH = PROJECT_ROOT / "instance" / "heritage.db"


def connect_db(database: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """打开连接并启用本项目使用的完整性规则。调用方负责关闭连接。"""
    if sqlite3.sqlite_version_info < (3, 37, 0):
        raise RuntimeError(f"SQLite 至少需要 3.37，当前版本为 {sqlite3.sqlite_version}。")

    connection = sqlite3.connect(database, timeout=5.0, isolation_level=None)
    try:
        # SQLite 的外键设置按连接生效，必须在开始事务之前开启。
        connection.execute("PRAGMA foreign_keys = ON")
        # REPLACE 触发的内部删除也应经过保护历史记录的 DELETE 触发器。
        connection.execute("PRAGMA recursive_triggers = ON")
        if connection.execute("PRAGMA foreign_keys").fetchone() != (1,):
            raise RuntimeError("无法启用 SQLite 外键约束。")
        connection.row_factory = sqlite3.Row
    except BaseException:
        connection.close()
        raise
    return connection


def get_db() -> sqlite3.Connection:
    """数据库应用程序开发：同一次请求共享连接，其他请求各用自己的连接。"""
    from flask import current_app, g

    if "db" not in g:
        path = current_app.config["DATABASE"]
        if not path.is_file():
            raise sqlite3.OperationalError("project database is not initialized")
        g.db = connect_db(path)
    return g.db


def close_db(error=None) -> None:
    from flask import g

    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_app(app) -> None:
    app.teardown_appcontext(close_db)


@contextmanager
def read_snapshot(connection: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """为跨查询的只读结果固定 SQLite 读快照。"""
    connection.execute("BEGIN")
    try:
        yield connection
    finally:
        connection.execute("ROLLBACK")


@contextmanager
def write_transaction(connection: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """提前取得写锁，并在执行写入或提交失败时回滚。"""
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield connection
        # 通过审核的延迟外键会在这里检查，提交本身也可能失败。
        connection.execute("COMMIT")
    except BaseException:
        if connection.in_transaction:
            connection.execute("ROLLBACK")
        raise
