"""作品目录、创作者归属、草稿权限与生命周期。"""

import re

from flask import abort

from db import read_snapshot, write_transaction
from services.common import audit, next_code, require_row
from utils.validators import choice, date_value, integer, only_fields, text_value


FIELDS = ("project_id", "creator_id", "title", "media_type", "summary", "storage_path", "created_on")
MEDIA = ("image", "audio", "video", "document")
STATES = ("draft", "published", "archived")
BASE = """SELECT w.work_id, w.work_code, w.project_id, w.creator_id, w.title,
                 w.media_type, w.summary, w.archive_status, w.uploaded_at, w.created_on,
                 i.full_name AS creator_name, p.project_name, p.project_code
          FROM digital_work w INNER JOIN inheritor i ON i.inheritor_id = w.creator_id
          INNER JOIN ich_project p ON p.project_id = w.project_id"""

PAGE_IDS = "SELECT w.work_id FROM digital_work w"
PAGE_SQL = """WITH chosen AS MATERIALIZED ({} ORDER BY w.work_id LIMIT ? OFFSET ?)
              """ + BASE + " JOIN chosen USING(work_id) ORDER BY w.work_id"


def visibility(actor):
    role = actor["role"] if actor else None
    if role == "admin":
        return [], []
    if role == "inheritor":
        return ["w.creator_id = ?"], [actor["inheritor_id"]]
    if role == "expert":
        # 已归档作品仍可能有当前待审或由该专家经办的申请。
        return ["""(w.archive_status = 'published' OR EXISTS (
            SELECT 1 FROM v_application_status a WHERE a.work_id = w.work_id
            AND (a.status = 'pending' OR a.reviewer_id = ?)))"""], [actor["user_id"]]
    return ["w.archive_status = 'published'"], []


def list_works(db, filters, actor):
    clauses, values = visibility(actor)
    if filters.get("q"):
        query = text_value(filters["q"], "q", 100)
        clauses.append("(instr(w.title, ?) > 0 OR instr(w.work_code, ?) > 0)")
        values.extend((query, query))
    if filters.get("media_type"):
        clauses.append("w.media_type = ?")
        values.append(choice(filters["media_type"], MEDIA, "media_type"))
    for field in ("project_id", "creator_id"):
        if filters.get(field):
            clauses.append(f"w.{field} = ?")
            values.append(integer(filters[field], field))
    if filters.get("archive_status"):
        clauses.append("w.archive_status = ?")
        values.append(choice(filters["archive_status"], STATES, "archive_status"))
    page = integer(filters.get("page", 1), "page", 1_000_000)
    size = integer(filters.get("per_page", 20), "per_page", 100)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with read_snapshot(db):
        total = db.execute("SELECT count(*) FROM digital_work w" + where, values).fetchone()[0]
        rows = db.execute(PAGE_SQL.format(PAGE_IDS + where), (*values, size, (page - 1) * size))
        items = [dict(row) for row in rows]
    return {"items": items, "total": total, "page": page, "per_page": size}


def detail(db, wid, actor=None):
    clauses, values = visibility(actor)
    where = " AND ".join(["w.work_id = ?", *clauses])
    row = dict(require_row(db, BASE + " WHERE " + where, [wid, *values], "未找到可查看的作品。"))
    if actor and actor["role"] in ("admin", "inheritor"):
        row["storage_path"] = db.execute("SELECT storage_path FROM digital_work WHERE work_id=?", (wid,)).fetchone()[0]
    return row


def _storage_reference(value):
    value = text_value(value, "storage_path", 240)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./-]*", value) or any(
        part in ("", ".", "..") for part in value.split("/")
    ):
        abort(400, description="storage_path 必须是受控相对档案标识。")
    return value


def _values(db, actor, values):
    pid = integer(values.get("project_id"), "project_id")
    iid = integer(values.get("creator_id", actor.get("inheritor_id")), "creator_id")
    if actor["role"] == "inheritor" and iid != actor["inheritor_id"]:
        abort(403, description="传承人只能登记自己创作的作品。")
    if not db.execute("SELECT 1 FROM project_inheritor WHERE project_id=? AND inheritor_id=?", (pid, iid)).fetchone():
        abort(409, description="创作者须参与作品所属项目。")
    created_on = values.get("created_on")
    return (
        pid, iid, text_value(values.get("title"), "title", 120),
        choice(values.get("media_type"), MEDIA, "media_type"),
        text_value(values.get("summary"), "summary", 1500), _storage_reference(values.get("storage_path")),
        date_value(created_on, "created_on") if created_on is not None else None,
    )


def _editable(db, wid, actor):
    old = require_row(db, "SELECT * FROM digital_work WHERE work_id=?", (wid,))
    if actor["role"] == "inheritor":
        if old["creator_id"] != actor["inheritor_id"]:
            abort(404, description="未找到可管理的作品。")
        if old["archive_status"] != "draft":
            abort(409, description="传承人只能修改和删除本人的草稿。")
    return old


def create(db, actor, data):
    only_fields(data, FIELDS)
    with write_transaction(db):
        number = next_code(db, "digital_work")
        values = {"storage_path": f"demo/metadata/{number}"} | data
        wid = db.execute(
            """INSERT INTO digital_work(work_code, project_id, creator_id, title, media_type, summary, storage_path, created_on)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", (number, *_values(db, actor, values)),
        ).lastrowid
        audit(db, actor["user_id"], "work.create", "digital_work", wid, "登记数字作品草稿")
        return detail(db, wid, actor)


def update(db, actor, wid, data):
    only_fields(data, FIELDS)
    with write_transaction(db):
        old = _editable(db, wid, actor)
        db.execute(
            """UPDATE digital_work SET project_id=?, creator_id=?, title=?, media_type=?, summary=?, storage_path=?, created_on=?
               WHERE work_id=?""", (*_values(db, actor, dict(old) | data), wid),
        )
        audit(db, actor["user_id"], "work.update", "digital_work", wid, "维护数字作品元数据")
        return detail(db, wid, actor)


def set_status(db, actor, wid, data):
    only_fields(data, ("archive_status",))
    status = choice(data.get("archive_status"), ("published", "archived"), "archive_status")
    with write_transaction(db):
        old = require_row(db, "SELECT archive_status FROM digital_work WHERE work_id=?", (wid,))
        if (old["archive_status"], status) not in (("draft", "published"), ("published", "archived")):
            abort(409, description="作品只可由草稿发布，再由发布状态归档。")
        db.execute("UPDATE digital_work SET archive_status=? WHERE work_id=?", (status, wid))
        audit(db, actor["user_id"], "work.status", "digital_work", wid, f"作品更新为 {status}")
        return detail(db, wid, actor)


def delete(db, actor, wid):
    with write_transaction(db):
        if _editable(db, wid, actor)["archive_status"] != "draft":
            abort(409, description="发布和归档作品必须保留。")
        db.execute("DELETE FROM digital_work WHERE work_id=?", (wid,))
        audit(db, actor["user_id"], "work.delete", "digital_work", wid, "删除数字作品草稿")
