"""在同一数据库的两个副本检查执行计划、结果等价性及索引成本。"""
from contextlib import closing
import json
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks.common import emit, fixture, measure, parser, storage
from db import connect_db
from scripts.catalog_exchange import apply_batch
from services.work_service import BASE, PAGE_IDS, PAGE_SQL

INDEXES = ("idx_log_target", "idx_project_region_category", "idx_work_public_order")


QUERIES = (
    ("authorization_history", """SELECT log_id,actor_id,action,target_type,target_key,occurred_at,detail
        FROM operation_log
        WHERE (target_type='authorization_application' AND target_key=?
                  AND action IN ('application.pending','application.approved','application.rejected','application.withdrawn'))
           OR (target_type='license_record' AND target_key=? AND action='license.issue') ORDER BY log_id""", ("31", "1")),
    ("project_region_category", """SELECT project_id FROM ich_project
        WHERE region_id=? AND category=? ORDER BY project_id LIMIT 20""", (1, "传统技艺")),
    ("work_join_filters", """SELECT w.work_id FROM ich_project p JOIN digital_work w USING(project_id)
        JOIN region r USING(region_id) WHERE r.region_id=? AND p.category=?
        AND w.archive_status='published' AND w.media_type=? ORDER BY w.work_id LIMIT 20""", (1, "传统技艺", "image")),
    ("public_offset_page", BASE + " WHERE w.archive_status='published' ORDER BY w.work_id LIMIT ? OFFSET ?", None),
    ("graph_project_neighborhood", """SELECT ep.event_id, pi.inheritor_id FROM event_project ep
        JOIN project_inheritor pi USING(project_id) WHERE pi.project_id=? ORDER BY ep.event_id,pi.inheritor_id""", (1,)),
)


def benchmark_import(database, samples):
    source = database.with_name("bulk.json")
    inserted = 0
    projects_per_batch = 400
    lookups = []
    with closing(connect_db(database)) as db:
        def run():
            nonlocal inserted
            projects = [{"project_code": f"PRJ-{500000+inserted+i:06d}", "project_name": f"批量样本{i}",
                         "region_code": "RGN-000001", "category": "传统技艺", "level": "县级", "description": None,
                         "techniques": [], "sources": []} for i in range(projects_per_batch)]
            source.write_text(json.dumps({"schema_version": 1, "regions": [], "projects": projects}, ensure_ascii=False),
                              encoding="utf-8")
            result = apply_batch(db, source, "json", source.name)
            if result["inserted"] != projects_per_batch:
                raise RuntimeError("批量导入响应异常")
            inserted += projects_per_batch

        def trace(statement):
            if statement.startswith("SELECT region_id FROM region WHERE region_code="):
                lookups.append(1)

        db.set_trace_callback(trace)
        try:
            results = measure(run, samples, warmup=0)
        finally:
            db.set_trace_callback(None)
    return {**results, "rows_per_batch": projects_per_batch,
            "region_lookup_statements": len(lookups), "batches_including_memory_replay": inserted // projects_per_batch,
            "rows_per_second": round(projects_per_batch * results["throughput_per_second"], 2)}


def benchmark(database, samples, *, measure_case=measure):
    baseline = database.with_name("without-v7-indexes.db")
    with closing(connect_db(database)) as source, closing(connect_db(baseline)) as target:
        source.backup(target)
    with closing(connect_db(baseline)) as before, closing(connect_db(database)) as after:
        for name in INDEXES:
            before.execute(f"DROP INDEX {name}")
        before.execute("VACUUM")
        after.execute("VACUUM")
        for db in (before, after):
            db.execute("ANALYZE")
        result = {}
        offset = min(8000, after.execute("SELECT count(*) FROM digital_work WHERE archive_status='published'").fetchone()[0] // 2)
        for name, sql, params in QUERIES:
            optimized = sql
            if name == "authorization_history":
                pair = after.execute("SELECT application_id,license_id FROM license_record ORDER BY license_id LIMIT 1").fetchone()
                params = tuple(str(value) for value in pair)
            if params is None:
                params = (20, offset)
                optimized = PAGE_SQL.format(PAGE_IDS + " WHERE w.archive_status='published'")
            expected = [tuple(row) for row in before.execute(sql, params)]
            actual = [tuple(row) for row in after.execute(optimized, params)]
            if actual != expected:
                raise RuntimeError(f"{name} 查询结果发生变化")
            result[name] = {"returned_rows": len(actual), "parameters": params}
            for label, db, query in (("before", before, sql), ("after", after, optimized)):
                plan = [row["detail"] for row in db.execute("EXPLAIN QUERY PLAN " + query, params)]
                result[name][label] = {"plan": plan, **measure_case(lambda: db.execute(query, params).fetchall(), samples)}
        pages = {name: count for name, count in after.execute("""
            SELECT name, sum(pgsize) FROM dbstat
            WHERE name IN (?, ?, ?) GROUP BY name
        """, INDEXES)} if any("ENABLE_DBSTAT_VTAB" in row[0] for row in after.execute("PRAGMA compile_options")) else None
    return result, {"before": storage(baseline), "after": storage(database), "added_index_page_bytes": pages}


def main():
    args = parser(__doc__, 80).parse_args()
    with fixture(args.size) as (database, data):
        results, files = benchmark(database, args.samples)
        importing = benchmark_import(database, min(args.samples, 10))
        emit(data, sql=results, files=files, batch_import=importing)


if __name__ == "__main__":
    main()
