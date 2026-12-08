"""传承人档案、独立等级与参与项目联接。"""

from flask import abort

from db import write_transaction
from services.common import audit, next_code, page_rows, require_row
from services.project_service import LEVELS
from utils.validators import choice, only_fields, text_value


FIELDS = ("full_name", "biography", "inheritor_level", "organization")


def list_inheritors(db, filters):
    clauses, values = [], []
    if filters.get("level"):
        clauses.append("i.inheritor_level = ?")
        values.append(choice(filters["level"], ("未定级", *LEVELS), "level"))
    if filters.get("q"):
        keyword = text_value(filters["q"], "q", 100)
        clauses.append("(instr(i.full_name, ?) > 0 OR instr(coalesce(i.organization, ''), ?) > 0)")
        values.extend((keyword, keyword))
    return page_rows(db, """SELECT i.*,
        (SELECT group_concat(project_name, '、') FROM (
            SELECT project_name FROM v_project_inheritors
            WHERE inheritor_id = i.inheritor_id ORDER BY project_id
        )) AS project_names FROM inheritor i""", clauses, values, "i.inheritor_id", filters)


def detail(db, iid):
    row = dict(require_row(db, "SELECT * FROM inheritor WHERE inheritor_id = ?", (iid,)))
    row["projects"] = [dict(item) for item in db.execute(
        """SELECT project_id, project_code, project_name, participation_role
           FROM v_project_inheritors WHERE inheritor_id = ? ORDER BY project_id""", (iid,),
    )]
    return row


def _values(data, prior=None):
    only_fields(data, FIELDS)
    data = dict(prior or {}) | data
    return (
        text_value(data.get("full_name"), "full_name", 100),
        text_value(data.get("biography"), "biography", 1500, optional=True),
        choice(data.get("inheritor_level", "未定级"), ("未定级", *LEVELS), "inheritor_level"),
        text_value(data.get("organization"), "organization", 160, optional=True),
    )


def create(db, actor, data):
    values = _values(data)
    with write_transaction(db):
        iid = db.execute(
            """INSERT INTO inheritor(inheritor_code, full_name, biography, inheritor_level, organization)
               VALUES (?, ?, ?, ?, ?)""",
            (next_code(db, "inheritor"), *values),
        ).lastrowid
        audit(db, actor, "inheritor.create", "inheritor", iid)
        return detail(db, iid)


def update(db, actor, iid, data):
    with write_transaction(db):
        old = require_row(db, "SELECT * FROM inheritor WHERE inheritor_id = ?", (iid,))
        db.execute("UPDATE inheritor SET full_name=?, biography=?, inheritor_level=?, organization=? WHERE inheritor_id=?",
                   (*_values(data, old), iid))
        audit(db, actor, "inheritor.update", "inheritor", iid)
        return detail(db, iid)


def delete(db, actor, iid):
    with write_transaction(db):
        require_row(db, "SELECT inheritor_id FROM inheritor WHERE inheritor_id=?", (iid,))
        if db.execute(
            """SELECT 1 FROM project_inheritor WHERE inheritor_id = ?
               UNION ALL SELECT 1 FROM digital_work WHERE creator_id = ?
               UNION ALL SELECT 1 FROM system_user WHERE inheritor_id = ? LIMIT 1""", (iid,) * 3,
        ).fetchone():
            abort(409, description="传承人仍有项目、作品或账号关联。")
        db.execute("DELETE FROM inheritor WHERE inheritor_id=?", (iid,))
        audit(db, actor, "inheritor.delete", "inheritor", iid)
