"""模拟数据的查询验收、指纹与报告。"""

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sqlite3
from tempfile import NamedTemporaryFile


SEED = 2026
DEMO_ROLES = {"admin": 1, "expert": 3, "inheritor": 4, "user": 4}
TARGET_COUNTS = {
    "region": 15, "ich_project": 50, "inheritor": 100, "project_inheritor": 150,
    "technique": 150, "digital_work": 200, "event": 40, "event_project": 80,
    "system_user": 12, "authorization_application": 100, "review_record": 70,
    "license_record": 50, "operation_log": 300,
}
TARGET_STATES = {"pending": 30, "approved": 50, "rejected": 20}
MARKER_ACTION = "demo.seed_marker.v1"

# 显式核对主码和业务候选码，包括两张桥接表的联合主码。
UNIQUE_KEYS = {
    "region": ("region_id", "region_code"),
    "ich_project": ("project_id", "project_code"),
    "inheritor": ("inheritor_id", "inheritor_code"),
    "project_inheritor": ("project_id, inheritor_id",),
    "technique": ("technique_id", "technique_code"),
    "digital_work": ("work_id", "work_code"),
    "event": ("event_id", "event_code"),
    "event_project": ("event_id, project_id",),
    "system_user": ("user_id", "username", "inheritor_id"),
    "authorization_application": ("application_id", "application_no"),
    "review_record": ("application_id",),
    "license_record": ("license_id", "application_id", "license_no"),
    "operation_log": ("log_id",),
}

ISSUE_QUERIES = {
    "项目没有传承人": """SELECT count(*) FROM ich_project p
        WHERE NOT EXISTS (SELECT 1 FROM project_inheritor pi WHERE pi.project_id = p.project_id)""",
    "作品没有有效项目创作者关系": """SELECT count(*) FROM digital_work w
        LEFT JOIN project_inheritor pi ON pi.project_id = w.project_id AND pi.inheritor_id = w.creator_id
        WHERE pi.inheritor_id IS NULL""",
    "活动没有关联项目": """SELECT count(*) FROM event e
        WHERE NOT EXISTS (SELECT 1 FROM event_project ep WHERE ep.event_id = e.event_id)""",
    "申请关联非普通用户或未发布作品": """SELECT count(*) FROM authorization_application a
        JOIN system_user u ON u.user_id = a.applicant_id JOIN digital_work w ON w.work_id = a.work_id
        WHERE u.role <> 'user' OR u.is_active <> 1 OR w.archive_status <> 'published'""",
    "审核人不是有效专家": """SELECT count(*) FROM review_record r
        JOIN system_user u ON u.user_id = r.reviewer_id WHERE u.role <> 'expert' OR u.is_active <> 1""",
    "申请状态、审核及许可不匹配": """SELECT count(*) FROM v_application_status a
        LEFT JOIN review_record r ON r.application_id = a.application_id
        LEFT JOIN license_record l ON l.application_id = a.application_id
        WHERE (a.status = 'pending' AND (r.application_id IS NOT NULL OR l.license_id IS NOT NULL))
           OR (a.status = 'approved' AND (r.decision IS NOT 'approved' OR l.license_id IS NULL))
           OR (a.status = 'rejected' AND (r.decision IS NOT 'rejected' OR l.license_id IS NOT NULL))
           OR a.status NOT IN ('pending', 'approved', 'rejected')""",
    "活动日期错误": """SELECT count(*) FROM event
        WHERE starts_at > ends_at OR datetime(starts_at, '+0 seconds') IS NOT starts_at
            OR datetime(ends_at, '+0 seconds') IS NOT ends_at""",
    "申请或审核日期错误": """SELECT count(*) FROM authorization_application a
        JOIN digital_work w ON w.work_id = a.work_id
        LEFT JOIN review_record r ON r.application_id = a.application_id
        WHERE a.requested_start_on > a.requested_end_on
           OR a.requested_start_on < substr(a.submitted_at, 1, 10)
           OR a.submitted_at < w.uploaded_at
           OR r.reviewed_at < a.submitted_at
           OR date(a.requested_start_on, '+0 days') IS NOT a.requested_start_on
           OR date(a.requested_end_on, '+0 days') IS NOT a.requested_end_on""",
    "许可期限或发证时间错误": """SELECT count(*) FROM license_record l
        JOIN authorization_application a ON a.application_id = l.application_id
        LEFT JOIN review_record r ON r.application_id = l.application_id
        WHERE l.valid_from > l.valid_until OR l.valid_from < a.requested_start_on
           OR l.valid_until > a.requested_end_on OR l.valid_from < substr(l.issued_at, 1, 10)
           OR l.issued_at < r.reviewed_at OR r.application_id IS NULL
           OR date(l.valid_from, '+0 days') IS NOT l.valid_from
           OR date(l.valid_until, '+0 days') IS NOT l.valid_until""",
    "日志引用不存在的责任账号": """SELECT count(*) FROM operation_log o
        LEFT JOIN system_user u ON u.user_id = o.actor_id
        WHERE o.actor_id IS NOT NULL AND u.user_id IS NULL""",
}


@dataclass(frozen=True)
class DataReport:
    counts: dict[str, int]
    states: dict[str, int]
    decisions: dict[str, int]
    roles: dict[str, int]
    categories: dict[str, int]
    levels: dict[str, int]
    audit: dict[str, int]
    issues: dict[str, int]
    fingerprint: str


def row_counts(connection: sqlite3.Connection) -> dict[str, int]:
    return {table: connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in TARGET_COUNTS}


def dataset_digest(connection: sqlite3.Connection, *, include_hashes: bool = False, legacy: bool = False,
                   archive_legacy: bool = False) -> str:
    """按主码顺序编码数据。业务指纹跳过账号哈希和本地所有权标记。"""
    result = hashlib.sha256()
    for table in TARGET_COUNTS:
        # SQL 标识符仅来自本模块固定的表名和列名。
        columns = ("user_id, username, role, inheritor_id, is_active, created_at"
                   if table == "system_user" and not include_hashes else "*")
        if table == "inheritor" and legacy:
            columns = "inheritor_id, inheritor_code, full_name, biography"
        elif archive_legacy:
            columns = {
                "inheritor": "inheritor_id, inheritor_code, full_name, biography, inheritor_level",
                "technique": "technique_id, technique_code, project_id, technique_name, description",
                "digital_work": "work_id, work_code, project_id, creator_id, title, media_type, summary, storage_path, archive_status, uploaded_at",
            }.get(table, columns)
        order = UNIQUE_KEYS[table][0]
        if table == "operation_log":
            rows = connection.execute(f"SELECT {columns} FROM {table} WHERE action <> ? ORDER BY {order}", (MARKER_ACTION,))
        else:
            rows = connection.execute(f"SELECT {columns} FROM {table} ORDER BY {order}")
        for row in rows:
            payload = json.dumps([table, list(row)], ensure_ascii=False, separators=(",", ":"))
            result.update(payload.encode("utf-8") + b"\n")
    return result.hexdigest()


def duplicate_groups(connection: sqlite3.Connection) -> int:
    total = 0
    for table, keys in UNIQUE_KEYS.items():
        for key in keys:
            present = " AND ".join(f"{field.strip()} IS NOT NULL" for field in key.split(","))
            total += connection.execute(
                f"""SELECT count(*) FROM (
                        SELECT 1 FROM {table} WHERE {present}
                        GROUP BY {key} HAVING count(*) > 1
                    )"""
            ).fetchone()[0]
    return total


SCALE_FACTORS = {"small": 1, "medium": 8, "large": 82}


def expected_counts(factor):
    counts = {table: n * factor for table, n in TARGET_COUNTS.items()}
    counts.update(region=15, system_user=12, operation_log=220 * factor + 80)
    return counts


def verify_data(connection: sqlite3.Connection, factor=1) -> DataReport:
    """使用实际查询验证规模、引用、授权和日期事实。失败时不返回通过报告。"""
    counts = row_counts(connection)
    states = dict(connection.execute("SELECT status, count(*) FROM v_application_status GROUP BY status"))
    decisions = dict(connection.execute("SELECT decision, count(*) FROM review_record GROUP BY decision"))
    roles = dict(connection.execute("SELECT role, count(*) FROM system_user GROUP BY role"))
    categories = dict(connection.execute("SELECT category, count(*) FROM ich_project GROUP BY category"))
    levels = dict(connection.execute("SELECT level, count(*) FROM ich_project GROUP BY level"))
    audit = dict(connection.execute("SELECT action, count(*) FROM operation_log GROUP BY action"))
    issues = {
        "PRAGMA foreign_key_check 发现的违规": len(connection.execute("PRAGMA foreign_key_check").fetchall()),
        "重复主码或业务键分组": duplicate_groups(connection),
        **{label: connection.execute(sql).fetchone()[0] for label, sql in ISSUE_QUERIES.items()},
    }
    if counts != expected_counts(factor) or states != {s: n * factor for s, n in TARGET_STATES.items()} or roles != DEMO_ROLES:
        raise RuntimeError(f"数量或分布未达预期。记录数 {counts}，授权状态 {states}，角色 {roles}。")
    if decisions != {"approved": 50 * factor, "rejected": 20 * factor} or len(categories) != 7 or len(levels) != 4:
        raise RuntimeError("审核决定、项目类别或级别分布未达预期。")
    trigger_logs = {
        "application.pending": 100, "application.approved": 50, "application.rejected": 20, "license.issue": 50,
    }
    if {action: audit.get(action, 0) for action in trigger_logs} != {k: v * factor for k, v in trigger_logs.items()} or audit.get(MARKER_ACTION) != 1:
        raise RuntimeError("授权触发器日志或模拟库标记数量不匹配。")
    failures = {name: number for name, number in issues.items() if number}
    if failures:
        raise RuntimeError(f"模拟数据一致性检查失败：{failures}")
    return DataReport(counts, states, decisions, roles, categories, levels, audit, issues, dataset_digest(connection))


def report_markdown(data: DataReport) -> str:
    lines = [
        "# 非遗课程模拟数据生成报告", "",
        f"本报告由实际 SQLite 查询生成。随机种子为 `{SEED}`，共 **{sum(data.counts.values()):,} 条**记录。",
        "全部档案和账号属于课程虚构样本，媒体定位符不指向真实非遗作品。", "",
        "## 表记录数量", "",
        "| 数据表 | 目标 | 实际 |", "| --- | ---: | ---: |",
    ]
    targets = expected_counts(data.counts["ich_project"] // TARGET_COUNTS["ich_project"])
    lines.extend(f"| `{name}` | {targets[name]} | {count} |" for name, count in data.counts.items())

    lines.extend(["", "## 业务分布", "", "| 项目 | 值 | 实际 |", "| --- | --- | ---: |"])
    for label, group in (
        ("申请状态", data.states), ("最终审核", data.decisions), ("账号角色", data.roles),
        ("项目类别", data.categories), ("项目级别", data.levels),
    ):
        lines.extend(f"| {label} | {key} | {count} |" for key, count in group.items())

    trigger_count = sum(data.audit[action] for action in (
        "application.pending", "application.approved", "application.rejected", "license.issue",
    ))
    lines.extend([
        "", f"日志总计 {data.counts['operation_log']} 条。其中 {trigger_count} 条由授权触发器写入，"
        f"其余为 {data.counts['operation_log'] - trigger_count - data.audit[MARKER_ACTION]} 条档案操作和 "
        f"{data.audit[MARKER_ACTION]} 条本地模拟库核验记录。",
        "", "## 一致性检查", "", "| 检查 | 问题数 |", "| --- | ---: |",
    ])
    lines.extend(f"| {name} | {count} |" for name, count in data.issues.items())
    lines.extend([
        "", f"业务数据 SHA-256 为 `{data.fingerprint}`。",
        "指纹按主码排序，排除账号哈希和本地模拟库标记，便于比较独立生成和重置结果。",
        "", "【对应《数据库系统概论》知识点】", "",
        "SQL INSERT、SQL 查询与分组统计、外键、参照完整性、完整性约束、事务、数据库应用程序及数据管理。",
    ])
    return "\n".join(lines) + "\n"


def write_report(path: Path, data: DataReport) -> None:
    """在同一目录完整写入后替换报告，避免中断留下半份 Markdown。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", delete=False,
                                dir=path.parent, prefix=".seed-report-", suffix=".tmp") as handle:
            temp_path = Path(handle.name)
            handle.write(report_markdown(data))
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
