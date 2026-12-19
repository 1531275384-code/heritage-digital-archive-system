"""SQLite 项目档案。视图用于详情，嵌套查询用于传承人范围和删除检查。"""

from flask import abort

from db import write_transaction
from services.common import audit, next_code, page_rows, require_row
from utils.validators import choice, integer, only_fields, text_value


LEVELS = ("国家级", "省级", "市级", "县级")
FIELDS = ("project_name", "region_id", "category", "level", "description")


def visibility(actor):
    if actor and actor["role"] == "inheritor":
        return ["EXISTS (SELECT 1 FROM project_inheritor pi WHERE pi.project_id = p.project_id AND pi.inheritor_id = ?)"], [actor["inheritor_id"]]
    return [], []


def list_projects(db, filters, actor):
    clauses, values = visibility(actor)
    if filters.get("q"):
        # instr 做字面匹配，输入里的百分号不会成为匹配通配符。
        keyword = text_value(filters["q"], "q", 100)
        clauses.append("(instr(p.project_name, ?) > 0 OR instr(lower(p.project_code), lower(?)) > 0)")
        values.extend((keyword, keyword))
    for key, decode in (
        ("region_id", lambda value: integer(value, "region_id")),
        ("level", lambda value: choice(value, LEVELS, "level")),
        ("category", lambda value: text_value(value, "category", 60)),
    ):
        if filters.get(key):
            clauses.append(f"p.{key} = ?")
            values.append(decode(filters[key]))
    return page_rows(db, "SELECT p.* FROM v_project_overview p", clauses, values, "p.project_id", filters)


def detail(db, project_id, actor=None):
    clauses, values = visibility(actor)
    query = "SELECT p.* FROM v_project_overview p WHERE " + " AND ".join(["p.project_id = ?", *clauses])
    row = dict(require_row(db, query, [project_id, *values], "未找到项目。"))
    row["inheritors"] = [dict(item) for item in db.execute(
        """SELECT inheritor_id, full_name, participation_role FROM v_project_inheritors
           WHERE project_id = ? ORDER BY inheritor_id""", (project_id,),
    )]
    return row


def options(db, actor):
    clauses, values = visibility(actor)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    return {
        "regions": [dict(row) for row in db.execute("SELECT region_id, region_name FROM region ORDER BY region_code")],
        "categories": [row[0] for row in db.execute(
            "SELECT DISTINCT p.category FROM ich_project p" + where + " ORDER BY p.category", values,
        )],
        "levels": LEVELS,
    }


def _values(data, previous=None):
    only_fields(data, FIELDS)
    data = dict(previous or {}) | data
    return (
        text_value(data.get("project_name"), "project_name", 120),
        integer(data.get("region_id"), "region_id"),
        text_value(data.get("category"), "category", 60),
        choice(data.get("level"), LEVELS, "level"),
        text_value(data.get("description"), "description", 1500, optional=True),
    )


def create(db, actor, data):
    values = _values(data)
    with write_transaction(db):
        pid = db.execute(
            """INSERT INTO ich_project(project_code, project_name, region_id, category, level, description)
               VALUES (?, ?, ?, ?, ?, ?)""", (next_code(db, "ich_project"), *values),
        ).lastrowid
        audit(db, actor, "project.create", "ich_project", pid, "登记非遗项目")
        return detail(db, pid)


def update(db, actor, pid, data):
    with write_transaction(db):
        old = require_row(db, "SELECT * FROM ich_project WHERE project_id = ?", (pid,))
        db.execute(
            """UPDATE ich_project SET project_name=?, region_id=?, category=?, level=?, description=?
               WHERE project_id=?""", (*_values(data, old), pid),
        )
        audit(db, actor, "project.update", "ich_project", pid, "修改非遗项目档案")
        return detail(db, pid)


def delete(db, actor, pid):
    with write_transaction(db):
        require_row(db, "SELECT project_id FROM ich_project WHERE project_id=?", (pid,))
        # 关联行曾配置 CASCADE；业务层禁止直接清除仍有传承、技艺、作品或活动的项目。
        if db.execute(
            """SELECT 1 FROM project_inheritor WHERE project_id = ?
               UNION ALL SELECT 1 FROM technique WHERE project_id = ?
               UNION ALL SELECT 1 FROM digital_work WHERE project_id = ?
               UNION ALL SELECT 1 FROM event_project WHERE project_id = ? LIMIT 1""", (pid,) * 4,
        ).fetchone():
            abort(409, description="项目存在重要关联记录，禁止直接删除。")
        db.execute("DELETE FROM ich_project WHERE project_id = ?", (pid,))
        audit(db, actor, "project.delete", "ich_project", pid, "移除无关联的非遗项目")


def replace_inheritors(db, actor, pid, data):
    only_fields(data, ("inheritors",))
    members = data.get("inheritors")
    if not isinstance(members, list) or len(members) > 200:
        abort(400, description="inheritors 必须是至多 200 项的数组。")
    proposed = {}
    for row in members:
        if not isinstance(row, dict):
            abort(400, description="每个传承关系必须是对象。")
        only_fields(row, ("inheritor_id", "participation_role"))
        iid = integer(row.get("inheritor_id"), "inheritor_id")
        if iid in proposed:
            abort(400, description="传承人关联重复。")
        proposed[iid] = text_value(row.get("participation_role"), "participation_role", 100)

    with write_transaction(db):
        require_row(db, "SELECT project_id FROM ich_project WHERE project_id=?", (pid,))
        current = {row[0] for row in db.execute("SELECT inheritor_id FROM project_inheritor WHERE project_id=?", (pid,))}
        db.executemany("DELETE FROM project_inheritor WHERE project_id=? AND inheritor_id=?",
                       [(pid, iid) for iid in sorted(current - proposed.keys())])
        db.executemany(
            """INSERT INTO project_inheritor(project_id, inheritor_id, participation_role)
               VALUES (?, ?, ?) ON CONFLICT(project_id, inheritor_id)
               DO UPDATE SET participation_role=excluded.participation_role""",
            [(pid, iid, role) for iid, role in proposed.items()],
        )
        audit(db, actor, "project.inheritors", "ich_project", pid)
        return detail(db, pid)
