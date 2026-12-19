"""数据管理台账、档案来源和已登记媒体。"""
import json

from flask import abort

from services import project_service, work_service
from services.common import page_rows, require_row
from services.provenance_service import asset_check

QUALITY_QUERIES = {
    "foreign_key_errors": "SELECT count(*) FROM pragma_foreign_key_check",
    "projects_without_sources": """SELECT count(*) FROM ich_project p WHERE NOT EXISTS
        (SELECT 1 FROM project_source s WHERE s.project_id=p.project_id)""",
    "works_without_assets": """SELECT count(*) FROM digital_work w WHERE NOT EXISTS
        (SELECT 1 FROM work_asset a WHERE a.work_id=w.work_id)""",
}


def dashboard(db, filters):
    batches = page_rows(db, """SELECT batch_id,source_file,format,imported_at,status,inserted_rows,quality_result
        FROM import_batch""", [], [], "batch_id DESC", filters)
    for batch in batches["items"]:
        batch["quality_result"] = json.loads(batch["quality_result"])
    counts = dict(db.execute("SELECT status,count(*) FROM import_batch GROUP BY status"))
    return {**batches, "counts": {state: counts.get(state, 0) for state in ("accepted", "rejected")},
            "quality": {name: db.execute(sql).fetchone()[0] for name, sql in QUALITY_QUERIES.items()},
            "totals": {table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                       for table in ("ich_project", "digital_work", "project_source", "work_asset")}}


def sources(db, project_id, actor, filters):
    project_service.detail(db, project_id, actor)
    return page_rows(db, """SELECT source_id,source_type,provider,external_id,collected_on
        FROM project_source""", ["project_id=?"], [project_id], "source_id", filters)


def work_context(db, work_id, actor, filters):
    work = work_service.detail(db, work_id, actor)
    work.pop("storage_path", None)
    project = project_service.detail(db, work["project_id"], actor)
    return {"work": work, "project": {key: project[key] for key in ("project_id", "project_name", "region_name", "category")},
            "techniques": page_rows(db, """SELECT technique_id,technique_code,technique_name,materials
                       FROM technique""", ["project_id=?"], [work["project_id"]], "technique_id", filters),
            "assets": page_rows(db, """SELECT asset_id,version,media_type,byte_size,sha256,registered_at
                       FROM work_asset""", ["work_id=?"], [work_id], "version DESC", filters)}


def verify_asset(db, work_id, version, root):
    row = require_row(db, "SELECT * FROM work_asset WHERE work_id=? AND version=?",
                      (work_id, version), "未找到已登记文件版本。")
    return asset_check(row, root, version)
