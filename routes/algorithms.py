"""检索、关联路径和授权证据的只读 API。"""
from pathlib import Path

from flask import Blueprint, abort, current_app, g, request

from algorithms.retrieval import DEFAULT_WEIGHTS
from db import get_db, read_snapshot
from services import provenance_service, relation_service, search_service, work_service
from utils.decorators import require_roles
from utils.validators import choice, integer, text_value

bp = Blueprint("archive_algorithms", __name__, url_prefix="/api")


@bp.get("/search")
def search():
    args = request.args
    raw = args.get("q", "")
    query = text_value(raw, "q", 100) if raw.strip() else ""
    method = choice(args.get("method", "weighted"), search_service.METHODS, "method")
    limit = integer(args.get("limit", 10), "limit", 100)
    page = integer(args.get("page", 1), "page", 100)
    per_page = integer(args.get("per_page", limit), "per_page", 100)
    sort = choice(args.get("sort", "relevance"), ("relevance", "title"), "sort")
    filters = {}
    if "region_id" in args:
        filters["region_id"] = integer(args["region_id"], "region_id")
    if "category" in args:
        filters["category"] = text_value(args["category"], "category", 60)
    if "media_type" in args:
        filters["media_type"] = choice(args["media_type"], work_service.MEDIA, "media_type")
    with read_snapshot(get_db()) as db:
        data = search_service.search(db, g.user, query, method, limit, filters,
                                     current_app.config.get("ARCHIVE_SEARCH_WEIGHTS", DEFAULT_WEIGHTS),
                                     current_app.config.get("ARCHIVE_INDEX_FILE"))
    items = data["items"]
    if sort == "title":
        items.sort(key=lambda row: (row["title"], row["work_id"]))
    start = (page - 1) * per_page
    return {**data, "items": items[start:start + per_page], "total": len(items),
            "page": page, "per_page": per_page, "sort": sort}


@bp.get("/relations/<kind>/<int:key>")
def relations(kind, key):
    choice(kind, (*relation_service.NODE_QUERIES, "project", "work"), "kind")
    key = integer(key, "id")
    depth = integer(request.args.get("depth", 2), "depth", 4)
    limit = integer(request.args.get("limit", 25), "limit", 100)
    with read_snapshot(get_db()) as db:
        data = relation_service.relations(db, g.user, kind, key, depth, limit)
    if data is None:
        abort(404, description="未找到可查看的档案节点。")
    return data


@bp.get("/authorizations/<int:application_id>/evidence")
@require_roles()
def provenance(application_id):
    application_id = integer(application_id, "application_id")
    version = integer(request.args["version"], "version") if "version" in request.args else None
    root = current_app.config.get("ARCHIVE_MEDIA_ROOT", Path(current_app.instance_path) / "media")
    return provenance_service.evidence(get_db(), g.user, application_id, Path(root), version)
