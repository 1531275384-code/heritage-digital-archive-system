"""各业务服务共享的 SQL 查询和审计操作。"""

from flask import abort


def require_row(connection, query, params=(), message="记录不存在。"):
    row = connection.execute(query, params).fetchone()
    if row is None:
        abort(404, description=message)
    return row


def audit(connection, actor_id, action, target_type, target_key, detail=None):
    # web. 前缀标记业务层写入。授权状态日志由 SQLite 触发器写入。
    connection.execute(
        """INSERT INTO operation_log(actor_id, action, target_type, target_key, detail)
           VALUES (?, ?, ?, ?, ?)""",
        (actor_id, f"web.{action}", target_type, str(target_key), detail),
    )
