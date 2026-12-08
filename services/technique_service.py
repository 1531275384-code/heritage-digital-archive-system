"""传统技艺维护及所属项目的内连接查询。"""

from db import write_transaction
from services.common import audit, next_code, page_rows, require_row
from utils.validators import integer, only_fields, text_value


BASE = """SELECT t.*, p.project_name, p.project_code FROM technique t
          INNER JOIN ich_project p ON p.project_id = t.project_id"""
FIELDS = ("project_id", "technique_name", "description", "materials", "process_steps")


def list_techniques(db, filters):
    clauses, values = [], []
    if filters.get("project_id"):
        clauses.append("t.project_id = ?")
        values.append(integer(filters["project_id"], "project_id"))
    if filters.get("q"):
        keyword = text_value(filters["q"], "q", 100)
        clauses.append("(instr(t.technique_name, ?) > 0 OR instr(coalesce(t.materials, ''), ?) > 0)")
        values.extend((keyword, keyword))
    return page_rows(db, BASE, clauses, values, "t.technique_id", filters)


def detail(db, tid):
    return dict(require_row(db, BASE + " WHERE t.technique_id = ?", (tid,)))


def _values(data, previous=None):
    only_fields(data, FIELDS)
    data = dict(previous or {}) | data
    return (
        integer(data.get("project_id"), "project_id"),
        text_value(data.get("technique_name"), "technique_name", 120),
        text_value(data.get("description"), "description", 1500, optional=True),
        text_value(data.get("materials"), "materials", 1200, optional=True),
        text_value(data.get("process_steps"), "process_steps", 2000, optional=True),
    )


def create(db, actor, data):
    values = _values(data)
    with write_transaction(db):
        tid = db.execute(
            """INSERT INTO technique(technique_code, project_id, technique_name, description, materials, process_steps)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (next_code(db, "technique"), *values),
        ).lastrowid
        audit(db, actor, "technique.create", "technique", tid)
        return detail(db, tid)


def update(db, actor, tid, data):
    with write_transaction(db):
        old = require_row(db, "SELECT * FROM technique WHERE technique_id=?", (tid,))
        db.execute("UPDATE technique SET project_id=?,technique_name=?,description=?,materials=?,process_steps=? WHERE technique_id=?",
                   (*_values(data, old), tid))
        audit(db, actor, "technique.update", "technique", tid)
        return detail(db, tid)


def delete(db, actor, tid):
    with write_transaction(db):
        require_row(db, "SELECT technique_id FROM technique WHERE technique_id=?", (tid,))
        db.execute("DELETE FROM technique WHERE technique_id=?", (tid,))
        audit(db, actor, "technique.delete", "technique", tid)
