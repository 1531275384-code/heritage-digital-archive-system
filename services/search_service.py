"""同一授权候选集上的编号、SQL 字面和 TF-IDF 检索。"""
from collections import defaultdict
import re
import unicodedata

from algorithms.retrieval import DEFAULT_WEIGHTS, FIELDS, Document, ResourceIndex, version
from services import index_artifact, project_service, work_service
from services.snapshot_cache import SnapshotCache, scope_key

METHODS = ("literal", "single", "weighted")
WORK_COLUMNS = """w.work_id, w.work_code, w.title, w.summary, w.media_type,
                   p.project_id, p.project_code, p.project_name, p.category, p.level,
                   r.region_id, r.region_name, i.full_name AS creator_name"""
WORK_FROM = """ FROM digital_work w JOIN ich_project p USING(project_id)
            JOIN region r USING(region_id) JOIN inheritor i ON i.inheritor_id=w.creator_id"""


INDEX_CACHE = SnapshotCache(4)
FILTERS = {'region_id': 'r.region_id', 'category': 'p.category', 'media_type': 'w.media_type'}

def visible_sql(actor):
    works, work_params = work_service.visibility(actor)
    projects, project_params = project_service.visibility(actor)
    return [*works, *projects], [*work_params, *project_params]


def select_works(db, actor, q="", exact=False, literal=False, *, filters=None, keys=(), columns=None):
    filters = filters or {}
    clauses, params = visible_sql(actor)
    if exact:
        column = "w.work_code" if q.startswith("WRK-") else "p.project_code"
        clauses.append(f"{column} = ?")
        params.append(q)
    elif literal:
        clauses.append("(instr(w.title, ?) > 0 OR instr(w.work_code, ?) > 0)")
        params.extend((q, q))
    for field, value in filters.items():
        clauses.append(FILTERS[field] + " = ?")
        params.append(value)
    if keys:
        clauses.append("w.work_id IN (" + ",".join("?" for _ in keys) + ")")
        params.extend(keys)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    query = "SELECT " + (columns or WORK_COLUMNS) + WORK_FROM
    return db.execute(query + where + " ORDER BY w.work_id", params)


def documents_for(db, works):
    project_ids = {row["project_id"] for row in works}
    techniques = defaultdict(list)
    for pid, name, description, materials, steps in db.execute("""
        SELECT project_id, technique_name, description, materials, process_steps FROM technique ORDER BY technique_id
    """):
        if pid in project_ids:
            techniques[pid].extend(filter(None, (name, description, materials, steps)))
    return tuple(Document(
        row["work_id"], f'{row["title"]} {row["project_name"]}', " ".join(techniques[row["project_id"]]),
        row["summary"], " ".join(row[k] for k in ("creator_name", "category", "level", "region_name", "media_type")),
        row["title"],
    ) for row in works)


def build_index(db, actor, method):
    rows = list(select_works(db, actor))
    if method == "single":
        documents = tuple(Document(row["work_id"], "", "", "", "", row["title"]) for row in rows)
        fields = ("title",)
    else:
        documents = documents_for(db, rows)
        fields = FIELDS
    return version(documents), frozenset(row["work_id"] for row in rows), ResourceIndex(documents, fields)


def get_index(db, actor, method, artifact=None):
    scope = scope_key(db, actor)

    def build():
        snapshot = index_artifact.load(artifact, scope) if method == "weighted" else None
        return snapshot if snapshot is not None else build_index(db, actor, method)

    return INDEX_CACHE.get((*scope, method), build, slot=(*scope[1:3], method))


def search(db, actor, query, method="weighted", limit=10, filters=None, weights=DEFAULT_WEIGHTS, artifact=None):
    filters = filters or {}
    query = query.strip()
    code = unicodedata.normalize("NFKC", query).upper()
    exact = bool(re.fullmatch(r"(?:WRK|PRJ)-[0-9]{6}", code))
    index_version = None
    hits = []
    if query and (exact or method == "literal"):
        rows = select_works(db, actor, code if exact else query, exact=exact, literal=not exact, filters=filters)
        for row in rows:
            reason = ("work_code" if code.startswith("WRK-") else "project_code") if exact else (
                "title" if query in row["title"] else "work_code")
            hits.append(result(row, 1.0, {reason: 1.0}))
            if len(hits) == limit:
                break
    elif query:
        index_version, candidates, index = get_index(db, actor, method, artifact)
        if filters:
            candidates = {row[0] for row in select_works(db, actor, filters=filters, columns="w.work_id")}
        ranking = (index.search_title(query, candidates, limit) if method == "single"
                   else index.search(query, candidates, limit, weights))
        if ranking:
            rows = select_works(db, actor, keys=[key for key, _, _ in ranking], filters=filters)
            by_id = {row["work_id"]: row for row in rows}
            hits = [result(by_id[key], score, parts) for key, score, parts in ranking if key in by_id]
    return {"method": "exact" if exact else method, "index_version": index_version, "items": hits}


def result(row, score, contributions):
    fields = sorted(contributions, key=lambda field: (-contributions[field], field))
    return {**dict(row), "score": round(score, 12), "matched_fields": fields,
            "contributions": {field: round(contributions[field], 12) for field in fields}}
