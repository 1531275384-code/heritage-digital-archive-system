"""活动时间筛选和活动项目的多对多维护。"""

from flask import abort

from db import write_transaction
from services.common import audit, next_code, page_rows, require_row
from utils.validators import choice, date_value, integer, only_fields, text_value, utc_timestamp


TYPES = ("workshop", "exhibition", "performance", "lecture", "other")
FIELDS = ("event_name", "event_type", "venue", "starts_at", "ends_at", "description")
BASE = "SELECT e.* FROM event e"


def list_events(db, filters):
    clauses, values = [], []
    if filters.get("q"):
        query = text_value(filters["q"], "q", 100)
        clauses.append("(instr(e.event_name, ?) > 0 OR instr(e.venue, ?) > 0)")
        values.extend((query, query))
    start = date_value(filters["from"], "from") if filters.get("from") else None
    end = date_value(filters["to"], "to") if filters.get("to") else None
    if start and end and start > end:
        abort(400, description="日期筛选范围无效。")
    if start:
        clauses.append("e.ends_at >= ?")
        values.append(start + " 00:00:00")
    if end:
        clauses.append("e.starts_at <= ?")
        values.append(end + " 23:59:59")
    if filters.get("event_type"):
        clauses.append("e.event_type = ?")
        values.append(choice(filters["event_type"], TYPES, "event_type"))
    if filters.get("project_id"):
        clauses.append("EXISTS (SELECT 1 FROM event_project ep WHERE ep.event_id=e.event_id AND ep.project_id=?)")
        values.append(integer(filters["project_id"], "project_id"))
    # 聚合多对多关联，保证每个活动在分页表格中只出现一次。
    listing = """SELECT e.*, (SELECT group_concat(p.project_name, '、')
        FROM event_project ep JOIN ich_project p ON p.project_id=ep.project_id
        WHERE ep.event_id=e.event_id) AS project_names FROM event e"""
    return page_rows(db, listing, clauses, values, "e.starts_at, e.event_id", filters)


def detail(db, eid):
    event = dict(require_row(db, BASE + " WHERE e.event_id=?", (eid,)))
    event["projects"] = [dict(row) for row in db.execute(
        """SELECT p.project_id, p.project_code, p.project_name FROM event_project ep
           INNER JOIN ich_project p ON p.project_id=ep.project_id WHERE ep.event_id=? ORDER BY p.project_id""",
        (eid,),
    )]
    return event


def _values(data, previous=None):
    only_fields(data, (*FIELDS, "project_ids"))
    data = dict(previous or {}) | data
    starts = utc_timestamp(data.get("starts_at"), "starts_at")
    ends = utc_timestamp(data.get("ends_at"), "ends_at")
    if ends < starts:
        abort(400, description="结束时间不得早于开始时间。")
    return (
        text_value(data.get("event_name"), "event_name", 120),
        choice(data.get("event_type"), TYPES, "event_type"),
        text_value(data.get("venue"), "venue", 160), starts, ends,
        text_value(data.get("description"), "description", 1500, optional=True),
    )


def _replace_links(db, eid, ids):
    if not isinstance(ids, list) or len(ids) > 200:
        abort(400, description="project_ids 必须是至多 200 项的数组。")
    ids = [integer(value, "project_ids") for value in ids]
    if len(ids) != len(set(ids)):
        abort(400, description="关联项目不能重复。")
    db.execute("DELETE FROM event_project WHERE event_id=?", (eid,))
    db.executemany("INSERT INTO event_project(event_id, project_id) VALUES (?, ?)", [(eid, pid) for pid in ids])


def create(db, actor, data):
    values = _values(data)
    with write_transaction(db):
        eid = db.execute(
            """INSERT INTO event(event_code,event_name,event_type,venue,starts_at,ends_at,description)
               VALUES (?, ?, ?, ?, ?, ?, ?)""", (next_code(db, "event"), *values),
        ).lastrowid
        _replace_links(db, eid, data.get("project_ids", []))
        audit(db, actor, "event.create", "event", eid)
        return detail(db, eid)


def update(db, actor, eid, data):
    with write_transaction(db):
        old = require_row(db, "SELECT * FROM event WHERE event_id=?", (eid,))
        db.execute("""UPDATE event SET event_name=?,event_type=?,venue=?,starts_at=?,ends_at=?,description=?
                   WHERE event_id=?""", (*_values(data, old), eid))
        if "project_ids" in data:
            _replace_links(db, eid, data["project_ids"])
        audit(db, actor, "event.update", "event", eid)
        return detail(db, eid)
