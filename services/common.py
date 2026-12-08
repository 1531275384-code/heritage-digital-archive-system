"""各业务服务共享的 SQL 查询和审计操作。"""

from flask import abort

from utils.validators import integer


def require_row(connection, query, params=(), message="记录不存在。"):
    if any(type(value) is int and not -(2**63) <= value < 2**63 for value in params):
        abort(404, description=message)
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


CODE_COLUMNS = {
    "ich_project": ("project_code", "PRJ"),
    "inheritor": ("inheritor_code", "IHR"),
    "technique": ("technique_code", "TEC"),
    "digital_work": ("work_code", "WRK"),
    "event": ("event_code", "EVT"),
    "authorization_application": ("application_no", "APP"),
    "license_record": ("license_no", "LIC"),
}


def next_code(connection, table):
    # 用内部固定映射选择标识符，此函数只在 BEGIN IMMEDIATE 内分配业务编号。
    column, prefix = CODE_COLUMNS[table]
    sequence = connection.execute("SELECT seq FROM sqlite_sequence WHERE name = ?", (table,)).fetchone()
    used = connection.execute(f"SELECT coalesce(max(cast(substr({column}, 5) AS INTEGER)), 0) FROM {table}").fetchone()[0]
    number = max(sequence[0] if sequence else 0, used) + 1
    if number > 999999:
        abort(409, description="业务编号已用完。")
    return f"{prefix}-{number:06d}"


def page_rows(connection, query, clauses, values, order, filters):
    # 查询模板、筛选列、排序只来自服务代码。请求参数全部通过占位符绑定。
    page = integer(filters.get("page", 1), "page", 1_000_000)
    size = integer(filters.get("per_page", 20), "per_page", 100)
    body = query + (" WHERE " + " AND ".join(clauses) if clauses else "")
    total = connection.execute("SELECT count(*) FROM (" + body + ") AS matching", values).fetchone()[0]
    rows = connection.execute(body + f" ORDER BY {order} LIMIT ? OFFSET ?", (*values, size, (page - 1) * size))
    return {"items": [dict(row) for row in rows], "total": total, "page": page, "per_page": size}
