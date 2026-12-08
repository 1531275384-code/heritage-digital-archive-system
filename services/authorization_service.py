"""授权事务。最终审核和撤回事实驱动申请状态，SQLite 负责触发审计。"""

from datetime import datetime, timezone

from flask import abort

from db import write_transaction
from services.common import next_code, page_rows, require_row
from utils.validators import choice, date_value, integer, only_fields, text_value


STATES = ("pending", "approved", "rejected", "withdrawn")
LICENSE_STATES = ("not_yet_valid", "active", "expired")
BASE = """SELECT a.*, w.media_type, w.summary, u.username AS applicant_name
          FROM v_work_authorization a INNER JOIN digital_work w ON w.work_id=a.work_id
          INNER JOIN system_user u ON u.user_id=a.applicant_id"""


def _scope(actor):
    clauses = ["a.application_id IS NOT NULL"]
    roles = actor["role"]
    if roles == "admin":
        return clauses, []
    if roles == "user":
        return [*clauses, "a.applicant_id=?"], [actor["user_id"]]
    if roles == "inheritor":
        return [*clauses, "a.creator_id=?"], [actor["inheritor_id"]]
    if roles == "expert":
        return [*clauses, "(a.application_status='pending' OR a.reviewer_id=?)"], [actor["user_id"]]
    abort(403, description="当前账号不能访问授权记录。")


def _application_dict(row):
    result = dict(row)
    result["status"] = result.pop("application_status")
    return result


def list_applications(db, actor, filters):
    clauses, values = _scope(actor)
    if filters.get("status"):
        clauses.append("a.application_status=?")
        values.append(choice(filters["status"], STATES, "status"))
    if filters.get("work_id"):
        clauses.append("a.work_id=?")
        values.append(integer(filters["work_id"], "work_id"))
    if filters.get("q"):
        keyword = text_value(filters["q"], "q", 100)
        clauses.append("""(instr(a.application_no, ?) > 0 OR instr(a.title, ?) > 0 OR
            instr(u.username, ?) > 0 OR instr(coalesce(a.license_no, ''), ?) > 0)""")
        values.extend((keyword,) * 4)
    if filters.get("license_status"):
        clauses.append("a.license_status=?")
        values.append(choice(filters["license_status"], LICENSE_STATES, "license_status"))
    if filters.get("reviewed"):
        if actor["role"] != "expert":
            abort(403, description="历史经办筛选只适用于专家。")
        clauses.append("a.reviewer_id=?")
        values.append(actor["user_id"])
    result = page_rows(db, BASE, clauses, values, "a.submitted_at DESC, a.application_id DESC", filters)
    result["items"] = [_application_dict(row) for row in result["items"]]
    return result


def pending(db, filters):
    query = """SELECT q.*, u.username AS applicant_name FROM v_pending_reviews q
               INNER JOIN system_user u ON q.applicant_id=u.user_id"""
    return page_rows(db, query, [], [],
                     "q.submitted_at, q.application_id", filters)


def _lookup(db, actor, condition, value):
    clauses, values = _scope(actor)
    row = require_row(db, BASE + " WHERE " + " AND ".join([*clauses, condition]), [*values, value],
                      "未找到可查看的授权记录。")
    return _application_dict(row)


def detail(db, actor, aid):
    return _lookup(db, actor, "a.application_id=?", aid)


def by_license(db, actor, number):
    return _lookup(db, actor, "a.license_no=?", text_value(number, "license_no", 32))


def history(db, actor, aid):
    application = detail(db, actor, aid)
    # 只读取本申请和其许可的触发器记录。无需复制一条 Web 状态日志。
    rows = db.execute(
        """SELECT log_id, actor_id, action, target_type, target_key, occurred_at, detail,
                  'sqlite_trigger' AS source
           FROM operation_log
           WHERE (target_type='authorization_application' AND target_key=?
                  AND action IN ('application.pending','application.approved','application.rejected','application.withdrawn'))
              OR (target_type='license_record' AND target_key=? AND action='license.issue')
           ORDER BY log_id""",
        (str(aid), str(application["license_id"]) if application["license_id"] is not None else None),
    )
    return {"application": application, "items": [dict(row) for row in rows]}


def _active_role(db, actor, role):
    if not db.execute(
        "SELECT 1 FROM system_user WHERE user_id=? AND role=? AND is_active=1", (actor["user_id"], role),
    ).fetchone():
        abort(403, description="当前账户没有有效的业务身份。")


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def submit(db, actor, data):
    only_fields(data, ("work_id", "purpose", "usage_scope", "requested_start_on", "requested_end_on"))
    wid = integer(data.get("work_id"), "work_id")
    purpose = text_value(data.get("purpose"), "purpose", 500)
    scope = text_value(data.get("usage_scope"), "usage_scope", 1500)
    start = date_value(data.get("requested_start_on"), "requested_start_on")
    end = date_value(data.get("requested_end_on"), "requested_end_on")
    with write_transaction(db):
        _active_role(db, actor, "user")
        require_row(db, "SELECT work_id FROM digital_work WHERE work_id=? AND archive_status='published'", (wid,),
                    "未找到可申请的已发布作品。")
        now = _now()
        if start < now[:10] or end < start:
            abort(400, description="申请日期须从 UTC 今日或之后开始，且结束日期不得早于开始日期。")
        aid = db.execute(
            """INSERT INTO authorization_application(application_no, applicant_id, work_id, purpose, usage_scope,
                       requested_start_on, requested_end_on, submitted_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (next_code(db, "authorization_application"), actor["user_id"], wid, purpose, scope, start, end, now),
        ).lastrowid
        return detail(db, actor, aid)


def _assert_pending(db, aid):
    record = require_row(db, "SELECT * FROM v_application_status WHERE application_id=?", (aid,),
                         "申请不存在。")
    if record["status"] != "pending":
        abort(409, description="申请已结束或已撤回，不能再次变更。")
    return record


def withdraw(db, actor, aid):
    with write_transaction(db):
        _active_role(db, actor, "user")
        detail(db, actor, aid)
        _assert_pending(db, aid)
        db.execute("UPDATE authorization_application SET withdrawn_at=? WHERE application_id=?", (_now(), aid))
        return detail(db, actor, aid)


def review(db, actor, aid, data):
    only_fields(data, ("decision", "review_note", "valid_from", "valid_until"))
    decision = choice(data.get("decision"), ("approved", "rejected"), "decision")
    note = text_value(data.get("review_note"), "review_note", 1200)
    if decision == "rejected" and ("valid_from" in data or "valid_until" in data):
        abort(400, description="驳回的申请不可填写许可期限。")

    # 事务和 ACID：取得写锁后重新检查角色、申请及状态。审核、许可与
    # SQLite 触发器写入的日志一起提交。提交时的延迟外键异常也会回滚。
    with write_transaction(db):
        _active_role(db, actor, "expert")
        application = _assert_pending(db, aid)
        if application["applicant_id"] == actor["user_id"]:
            abort(403, description="不能审核自己的申请。")
        now = _now()
        if now < application["submitted_at"]:
            abort(409, description="审核时间不得早于申请时间。")

        if decision == "approved":
            earliest = max(application["requested_start_on"], now[:10])
            latest = application["requested_end_on"]
            start = date_value(data.get("valid_from", earliest), "valid_from")
            end = date_value(data.get("valid_until", latest), "valid_until")
            if not earliest <= start <= end <= latest:
                abort(409, description="许可期间必须在申请期限内，且不得早于发证日。")

        db.execute(
            """INSERT INTO review_record(application_id,reviewer_id,decision,review_note,reviewed_at)
               VALUES (?, ?, ?, ?, ?)""", (aid, actor["user_id"], decision, note, now),
        )
        # 申请状态视图读取最终审核。写审核事实即更新 pending/approved/rejected，
        # 避免另存一列状态造成冲突。申请原始条款受不可变触发器保护。
        if decision == "approved":
            db.execute(
                """INSERT INTO license_record(application_id,license_no,valid_from,valid_until,issued_at)
                   VALUES (?, ?, ?, ?, ?)""", (aid, next_code(db, "license_record"), start, end, now),
            )
        return detail(db, actor, aid)
