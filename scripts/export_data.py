"""将非遗课程库的 13 张核心表导出为经过字段筛选的 CSV。"""

import argparse
from contextlib import closing
import csv
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory


if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from db import DEFAULT_DB_PATH, PROJECT_ROOT, connect_db


DEFAULT_EXPORT_DIR = PROJECT_ROOT / "exports"
# 只导出明确列出的字段。新加的字段不会自动流入导出文件。
EXPORT_COLUMNS = {
    "region": "region_id,region_code,region_name,region_level,parent_id",
    "ich_project": "project_id,project_code,project_name,region_id,category,level,description",
    "inheritor": "inheritor_id,inheritor_code,full_name,biography,inheritor_level,organization",
    "project_inheritor": "project_id,inheritor_id,participation_role",
    "technique": "technique_id,technique_code,project_id,technique_name,description,materials,process_steps",
    "digital_work": "work_id,work_code,project_id,creator_id,title,media_type,summary,archive_status,uploaded_at,created_on",
    "event": "event_id,event_code,event_name,event_type,venue,starts_at,ends_at,description",
    "event_project": "event_id,project_id",
    "system_user": "user_id,role,inheritor_id,is_active,created_at",
    "authorization_application": (
        "application_id,application_no,applicant_id,work_id,purpose,usage_scope,"
        "requested_start_on,requested_end_on,submitted_at,withdrawn_at"
    ),
    "review_record": "application_id,reviewer_id,decision,reviewed_at",
    "license_record": "license_id,application_id,license_no,valid_from,valid_until,issued_at",
    "operation_log": "log_id,actor_id,action,target_type,target_key,occurred_at",
}


def spreadsheet_cell(value: object) -> object:
    """文本在 Excel 打开时不应被解释为公式，整数和空值继续原样导出。"""
    if isinstance(value, str) and (value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))):
        return "'" + value
    return value


def export_database(database: Path, directory: Path) -> dict[str, int]:
    if not database.is_file():
        raise RuntimeError("未找到 SQLite 数据库，请先初始化并生成模拟数据。")
    directory.mkdir(parents=True, exist_ok=True)
    if database.resolve() in {(directory / f"{table}.csv").resolve() for table in EXPORT_COLUMNS}:
        raise RuntimeError("导出文件路径与数据库重合。")

    counts = {}
    with TemporaryDirectory(dir=directory, prefix=".csv-export-") as staging:
        stage = Path(staging)
        with closing(connect_db(database)) as connection:
            connection.execute("PRAGMA query_only = ON")
            # 所有文件使用同一读事务的快照，避免一半来自生成前、一半来自生成后。
            connection.execute("BEGIN")
            for table, columns in EXPORT_COLUMNS.items():
                order = "1, 2" if table in ("project_inheritor", "event_project") else "1"
                records = connection.execute(f"SELECT {columns} FROM {table} ORDER BY {order}")
                with (stage / f"{table}.csv").open("w", encoding="utf-8-sig", newline="") as output:
                    writer = csv.writer(output)
                    writer.writerow([name[0] for name in records.description])
                    count = 0
                    for row in records:
                        writer.writerow([spreadsheet_cell(value) for value in row])
                        count += 1
                    counts[table] = count

        # 每个成品只有在全部查询和写入成功后才被发布。
        for table in EXPORT_COLUMNS:
            name = f"{table}.csv"
            (stage / name).replace(directory / name)
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="导出非遗课程库的 CSV 文件。")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="SQLite 数据库文件")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_EXPORT_DIR, help="本地 CSV 输出目录")
    parser.add_argument("--format", choices=("csv", "catalog-csv", "json"), default="csv",
                        help="13 表白名单 CSV 快照，或可往返的目录交换包")
    args = parser.parse_args()
    try:
        directory = args.output_dir.expanduser().resolve()
        if args.format != "csv":
            from scripts.catalog_exchange import export_catalog
            export_catalog(args.db, directory, "csv" if args.format == "catalog-csv" else "json")
            print(f"已导出目录交换包：{directory}")
            return 0
        counts = export_database(args.db.expanduser().resolve(), directory)
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as error:
        print(f"数据导出失败：{error}", file=sys.stderr)
        return 1
    print(f"已导出 {len(counts)} 份 CSV，共 {sum(counts.values())} 条记录。目录：{directory}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
