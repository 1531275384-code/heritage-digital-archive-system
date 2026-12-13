"""在成对的临时模拟库运行 EXPLAIN QUERY PLAN 并核对结果集。"""

from contextlib import closing
from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

# 支持从项目根目录直接运行此脚本。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from db import connect_db, write_transaction
from scripts.seed_data import seed_database


@dataclass(frozen=True)
class Query:
    name: str
    sql: str
    parameters: tuple
    index: str


QUERIES = (
    Query("project_category", "SELECT project_id, project_name FROM ich_project WHERE category=? ORDER BY project_id",
          ("传统技艺",), "idx_project_category"),
    Query("project_level", "SELECT project_id, project_name FROM ich_project WHERE level=? ORDER BY project_id",
          ("省级",), "idx_project_level"),
    Query("work_project", "SELECT work_id, title FROM digital_work WHERE project_id=? ORDER BY work_id",
          (1,), "idx_work_project"),
    Query("application_status", """SELECT application_id FROM v_application_status
                                      WHERE status=? ORDER BY submitted_at, application_id""",
          ("pending",), "idx_application_status"),
    Query("review_application", "SELECT application_id, decision FROM review_record WHERE application_id=?",
          (31,), "idx_review_application"),
    Query("pending_queue", "SELECT application_id FROM v_pending_reviews ORDER BY submitted_at, application_id",
          (), "idx_application_status"),
    Query("review_decision", "SELECT application_id FROM review_record WHERE decision=? ORDER BY application_id",
          ("rejected",), "idx_review_application"),
)


def collect(db, query):
    rows = [tuple(row) for row in db.execute(query.sql, query.parameters)]
    plan = [row["detail"] for row in db.execute("EXPLAIN QUERY PLAN " + query.sql, query.parameters)]
    return rows, plan


def run_experiment(directory: Path) -> dict:
    indexed = directory / "indexed.db"
    baseline = directory / "baseline.db"
    seeded = seed_database(indexed)
    with closing(connect_db(indexed)) as on, closing(connect_db(baseline)) as off:
        on.backup(off)
        with write_transaction(off):
            # 仅在副本删除实验涉及的显式索引，保留主键、唯一约束及其他索引。
            for index in sorted({query.index for query in QUERIES}):
                off.execute("DROP INDEX " + index)
        for connection in (on, off):
            connection.execute("ANALYZE")

        results = {}
        pending_sets = {}
        for query in QUERIES:
            before_rows, before = collect(off, query)
            after_rows, after = collect(on, query)
            if before_rows != after_rows:
                raise AssertionError(f"索引对照结果不一致：{query.name}")
            if query.name in ("application_status", "pending_queue"):
                pending_sets[query.name] = after_rows
            results[query.name] = {
                "sql": " ".join(query.sql.split()), "parameters": query.parameters, "rows": len(after_rows),
                "index": query.index, "without": before, "with": after,
            }

        if pending_sets["application_status"] != pending_sets["pending_queue"]:
            raise AssertionError("待审核队列与状态查询的结果不一致。")

        work = next(query for query in QUERIES if query.name == "work_project")
        existing_rows, _ = collect(on, work)
        candidate_sql = "CREATE INDEX idx_experiment_work_project_order ON digital_work(project_id, work_id)"
        on.execute(candidate_sql)
        on.execute("ANALYZE idx_experiment_work_project_order")
        candidate_rows, candidate_plan = collect(on, work)
        if existing_rows != candidate_rows:
            raise AssertionError("作品排序候选索引改变了查询结果。")
        return {
            "sqlite_version": sqlite3.sqlite_version,
            "fixture_rows": sum(seeded.report.counts.values()),
            "automatic_index": on.execute("PRAGMA automatic_index").fetchone()[0],
            "queries": results,
            "work_order_candidate": {"create_sql": candidate_sql, "plan": candidate_plan},
        }


def main():
    with TemporaryDirectory(prefix="heritage-plans-") as folder:
        results = run_experiment(Path(folder))
        print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
