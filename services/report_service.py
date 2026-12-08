"""SQL 查询、聚合、视图和 HAVING 在后端统计中的用法。"""

from services.common import page_rows
from utils.validators import choice, integer


LOG_SOURCE = """CASE WHEN o.action GLOB 'web.*' THEN 'web'
                   WHEN o.action IN ('application.pending','application.approved','application.rejected',
                                     'application.withdrawn','license.issue') THEN 'sqlite_trigger'
                   ELSE 'other' END"""


def summary(db, minimum_events, actor=None):
    minimum = integer(minimum_events, "min_events", 1_000_000)
    is_admin = actor is None or actor["role"] == "admin"
    scope, values = "", ()
    if not is_admin:
        role = actor["role"]
        scope = {
            "user": "AND applicant_id = ?",
            "inheritor": "AND creator_id = ?",
            "expert": "AND (application_status = 'pending' OR reviewer_id = ?)",
        }[role]
        values = (actor["inheritor_id"] if role == "inheritor" else actor["user_id"],)
    # WAL 下的同一个只读事务保证多个分组使用同一数据库快照。
    db.execute("BEGIN")
    try:
        totals = dict(db.execute("""
            SELECT (SELECT count(*) FROM ich_project) AS projects,
                   (SELECT count(*) FROM inheritor) AS inheritors,
                   (SELECT count(*) FROM digital_work WHERE ? = 1 OR archive_status='published') AS works,
                   (SELECT count(*) FROM event) AS events
        """, (int(is_admin),)).fetchone())
        applications = dict(db.execute(f"""
            WITH states AS (
                SELECT count(*) FILTER (WHERE application_status='pending') AS pending,
                       count(*) FILTER (WHERE application_status='approved') AS approved,
                       count(*) FILTER (WHERE application_status='rejected') AS rejected,
                       count(*) FILTER (WHERE application_status='withdrawn') AS withdrawn,
                       count(DISTINCT work_id) FILTER (WHERE license_id IS NOT NULL) AS licensed_works
                FROM v_work_authorization WHERE application_id IS NOT NULL {scope}
            )
            SELECT *, approved + rejected AS decided,
                   round(100.0 * approved / nullif(approved + rejected, 0), 2) AS approval_rate_pct
            FROM states
        """, values).fetchone())
        licensed_works = applications.pop("licensed_works")
        regions = [dict(row) for row in db.execute("""
            SELECT region_id, region_code, region_name, parent_id, direct_project_count, subtree_project_count
            FROM v_region_statistics ORDER BY region_code
        """)]
        categories = [dict(row) for row in db.execute("""
            SELECT category, count(*) AS project_count FROM ich_project
            GROUP BY category ORDER BY project_count DESC, category
        """)]
        # 按 UTC 开始年份分组，HAVING 用于只保留达到活动数阈值的年份。
        annual_events = [dict(row) for row in db.execute("""
            SELECT cast(substr(starts_at, 1, 4) AS INTEGER) AS year, count(*) AS event_count
            FROM event GROUP BY year HAVING count(*) >= ? ORDER BY year
        """, (minimum,))]
        return {
            "totals": totals, "applications": applications, "licensed_works": licensed_works,
            "regions": regions, "categories": categories, "annual_events": annual_events,
        }
    finally:
        db.execute("ROLLBACK")


def logs(db, filters):
    # 系统记录可没有账号。左连接保留其事件但排除仅用于重置核验的内部标记。
    base = f"""SELECT o.log_id, o.actor_id, u.username AS actor_name, o.action, o.target_type,
                      o.target_key, o.occurred_at, o.detail, {LOG_SOURCE} AS source
               FROM operation_log o LEFT JOIN system_user u ON u.user_id=o.actor_id"""
    clauses, values = ["o.action NOT GLOB 'demo.seed_marker.*'"], []
    if filters.get("actor_id"):
        clauses.append("o.actor_id=?")
        values.append(integer(filters["actor_id"], "actor_id"))
    if filters.get("source"):
        clauses.append("(" + LOG_SOURCE + ")=?")
        values.append(choice(filters["source"], ("web", "sqlite_trigger", "other"), "source"))
    return page_rows(db, base, clauses, values, "o.log_id DESC", filters)
