"""在 Windows PowerShell 中可直接运行 python scripts/init_db.py。"""

import argparse
from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3
import sys


# 直接运行脚本时，Python 的导入目录是 scripts，而 db.py 位于项目根目录。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from db import DEFAULT_DB_PATH, PROJECT_ROOT, connect_db, write_transaction


SQL_DIR = PROJECT_ROOT / "sql"
SQL_FILES = ("01_schema.sql", "02_constraints.sql", "03_views.sql", "04_indexes.sql", "05_triggers.sql")
SCHEMA_VERSION = 7
MIGRATIONS = {
    2: "06_inheritor_level.sql",
    3: "07_authorization_audit_details.sql",
    4: "08_archive_profile.sql",
    5: "09_chinese_usernames.sql",
    6: "10_data_governance.sql",
    7: "11_cpu_query_paths.sql",
}
REQUIRED_OBJECTS = {
    "table": """
        region ich_project inheritor project_inheritor technique digital_work event event_project
        system_user authorization_application review_record license_record operation_log
    """.split(),
    "view": """
        v_project_overview v_project_inheritors v_application_status
        v_work_authorization v_pending_reviews v_region_statistics
    """.split(),
    "index": """
        idx_project_category idx_project_level idx_work_project idx_application_status
        idx_application_work idx_review_application idx_event_start_date idx_region_parent
        idx_project_region idx_project_inheritor_inheritor idx_technique_project idx_work_creator
        idx_event_project_project idx_application_applicant idx_review_reviewer idx_operation_log_actor
    """.split(),
    "trigger": """
        trg_region_parent_insert trg_region_parent_update trg_work_initial_status trg_work_lifecycle
        trg_work_keep_published trg_user_keep_role_binding trg_application_validate_insert
        trg_application_content_immutable trg_application_keep_history trg_review_requires_pending
        trg_review_immutable_update trg_review_immutable_delete trg_license_immutable_update
        trg_license_immutable_delete trg_log_immutable_update trg_log_immutable_delete
        trg_application_status_transition trg_license_approved_only trg_license_date_check
        trg_application_submitted_log trg_application_status_log trg_application_withdrawn_log
        trg_license_issue_log
    """.split(),
}


EXTENSIONS = {
    "table": ["project_source", "work_asset", "import_batch"],
    "index": ["idx_source_project", "idx_source_batch", "idx_asset_digest", "idx_work_asset_type"],
}
RUNTIME_OBJECTS = {
    "table": ["archive_revision"],
    "index": ["idx_log_target", "idx_project_region_category", "idx_work_public_order"],
    "trigger": [
        f"trg_revision_{table}_{action}"
        for table in ("region", "ich_project", "inheritor", "technique", "digital_work", "event", "event_project",
                      "project_inheritor", "authorization_application", "review_record")
        for action in ("insert", "update", "delete")
    ],
}
for objects in (EXTENSIONS, RUNTIME_OBJECTS):
    for kind, names in objects.items():
        REQUIRED_OBJECTS[kind].extend(names)


def execute_sql_file(connection: sqlite3.Connection, path: Path) -> None:
    """逐条执行项目 SQL，保持外层事务，正确读取触发器的 BEGIN/END。"""
    pending = []
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        if not pending and (not line.strip() or line.lstrip().startswith("--")):
            continue
        pending.append(line)
        statement = "".join(pending)
        if sqlite3.complete_statement(statement):
            try:
                connection.execute(statement)
            except sqlite3.Error as error:
                raise RuntimeError(f"{path.name} 执行失败：{error}") from error
            pending.clear()

    if pending:
        raise ValueError(f"{path.name} 结尾有未完成的 SQL 语句。")


def schema_state(connection: sqlite3.Connection) -> tuple[int, set[tuple[str, str]]]:
    """判断文件是已登记的项目库，还是可供首次初始化的空库。"""
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    objects = {
        (row["type"], row["name"])
        for row in connection.execute(
            "SELECT type, name FROM sqlite_schema WHERE name NOT GLOB 'sqlite_*'"
        )
    }
    if 1 <= version <= SCHEMA_VERSION:
        return version, objects
    if version == 0 and not objects:
        return 0, objects
    raise RuntimeError(f"目标含有未登记或不兼容的数据库结构（user_version={version}）。请另选空路径。")


def validate_schema(connection: sqlite3.Connection, present: set[tuple[str, str]]) -> None:
    required = {(kind, name) for kind, names in REQUIRED_OBJECTS.items() for name in names}
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    for minimum, objects in ((6, EXTENSIONS), (7, RUNTIME_OBJECTS)):
        if version < minimum:
            required -= {(kind, name) for kind, names in objects.items() for name in names}
    if version >= 7 and connection.execute("SELECT id FROM archive_revision WHERE id=1").fetchone() is None:
        raise RuntimeError("数据库缺少计算版本记录。")
    missing = sorted(required - present)
    if missing:
        raise RuntimeError("数据库缺少对象：" + ", ".join(name for _, name in missing))

    if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise RuntimeError("数据库外键完整性检查未通过。")
    if [row[0] for row in connection.execute("PRAGMA quick_check")] != ["ok"]:
        raise RuntimeError("数据库结构快速检查未通过。")


@contextmanager
def schema_transaction(connection, rebuild_user_table):
    if rebuild_user_table:
        # SQLite 重建被引用的表时，在事务外调整此连接的设置。
        # 旧表与新表换名期间，其他表的外键及触发器继续引用 system_user。
        connection.execute("PRAGMA foreign_keys = OFF")
        connection.execute("PRAGMA legacy_alter_table = ON")
    try:
        with write_transaction(connection):
            yield
    finally:
        if rebuild_user_table:
            connection.execute("PRAGMA legacy_alter_table = OFF")
            connection.execute("PRAGMA foreign_keys = ON")


def initialize(database: Path, sql_dir: Path = SQL_DIR) -> bool:
    """创建并核验数据库。返回 True 表示首次创建，False 表示已存在且通过验证。"""
    database.parent.mkdir(parents=True, exist_ok=True)

    with closing(connect_db(database)) as connection:
        version, present = schema_state(connection)
        if version:
            validate_schema(connection, present)

        # journal_mode 需要在写事务外设置，之后再以锁内检查为准。
        mode = connection.execute("PRAGMA journal_mode = WAL").fetchone()[0]
        if mode.lower() != "wal":
            raise RuntimeError(f"无法启用 WAL，实际模式为 {mode}。")

        with schema_transaction(connection, rebuild_user_table=version < 5):
            version, present = schema_state(connection)
            if version == SCHEMA_VERSION:
                validate_schema(connection, present)
                validate_catalog_version(connection)
                return False

            created = version == 0
            if created:
                for filename in SQL_FILES:
                    execute_sql_file(connection, sql_dir / filename)
                version = 1
            for next_version in range(version + 1, SCHEMA_VERSION + 1):
                execute_sql_file(connection, sql_dir / MIGRATIONS[next_version])

            # user_version 和 DDL 一起提交，失败时不会留下部分建表记录。
            connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            _, present = schema_state(connection)
            validate_schema(connection, present)
            validate_catalog_version(connection)
        return created


def validate_catalog_version(connection: sqlite3.Connection) -> None:
    for table, expected in {
        "inheritor": {"inheritor_level", "organization"},
        "technique": {"materials", "process_steps"},
        "digital_work": {"created_on"},
    }.items():
        columns = {row["name"] for row in connection.execute(f"PRAGMA table_info({table})")}
        if not expected <= columns:
            raise RuntimeError(f"{table} 存在未应用的档案字段迁移。")


def main() -> int:
    parser = argparse.ArgumentParser(description="初始化并检查非遗档案 SQLite 数据库。")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="数据库文件路径")
    args = parser.parse_args()

    try:
        database = args.db.expanduser().resolve()
        created = initialize(database)
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as error:
        print(f"初始化失败：{error} 未提交的结构变更已回滚。", file=sys.stderr)
        return 1

    result = "初始化成功" if created else "数据库已初始化，检查通过"
    counts = REQUIRED_OBJECTS
    print(f"{result}。文件：{database}")
    print(
        f"SQLite {sqlite3.sqlite_version} · WAL · 外键已启用 · "
        f"13 张核心表、3 张扩展表、1 张运行元数据表 · {len(counts['view'])} 个视图 · "
        f"{len(counts['index'])} 个显式索引 · {len(counts['trigger'])} 个触发器"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
