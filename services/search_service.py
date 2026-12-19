"""同一授权候选集上的编号、SQL 字面和 TF-IDF 检索。"""
from collections import defaultdict
from functools import lru_cache
import re
import unicodedata

from algorithms.retrieval import DEFAULT_WEIGHTS, FIELDS, Document, ResourceIndex, version
from services import project_service, work_service

METHODS = ("literal", "single", "weighted")
SELECT = """SELECT w.work_id, w.work_code, w.title, w.summary, w.media_type,
                   p.project_id, p.project_code, p.project_name, p.category, p.level,
                   r.region_id, r.region_name, i.full_name AS creator_name
            FROM digital_work w JOIN ich_project p USING(project_id)
            JOIN region r USING(region_id) JOIN inheritor i ON i.inheritor_id=w.creator_id"""


@lru_cache(maxsize=4)
def cached_index(documents, fields=FIELDS):
    return version(documents), ResourceIndex(documents, fields)


def visible_sql(actor):
    works, work_params = work_service.visibility(actor)
    projects, project_params = project_service.visibility(actor)
    return [*works, *projects], [*work_params, *project_params]


def select_works(db, actor, q="", exact=False, literal=False):
    clauses, params = visible_sql(actor)
    if exact:
        column = "w.work_code" if q.startswith("WRK-") else "p.project_code"
        clauses.append(f"{column} = ?")
        params.append(q)
    elif literal:
        clauses.append("(instr(w.title, ?) > 0 OR instr(w.work_code, ?) > 0)")
        params.extend((q, q))
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    return db.execute(SELECT + where + " ORDER BY w.work_id", params)


def matches(row, filters):
    return all(row[field] == value for field, value in filters.items())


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


def search(db, actor, query, method="weighted", limit=10, filters=None, weights=DEFAULT_WEIGHTS):
    filters = filters or {}
    query = query.strip()
    code = unicodedata.normalize("NFKC", query).upper()
    exact = bool(re.fullmatch(r"(?:WRK|PRJ)-[0-9]{6}", code))
    index_version = None
    hits = []
    if query and (exact or method == "literal"):
        rows = select_works(db, actor, code if exact else query, exact=exact, literal=not exact)
        for row in rows:
            if not matches(row, filters):
                continue
            reason = ("work_code" if code.startswith("WRK-") else "project_code") if exact else (
                "title" if query in row["title"] else "work_code")
            hits.append(result(row, 1.0, {reason: 1.0}))
            if len(hits) == limit:
                break
    elif query:
        rows = list(select_works(db, actor))
        by_id = {row["work_id"]: row for row in rows if matches(row, filters)}
        if method == "single":
            titles = tuple(Document(row["work_id"], "", "", "", "", row["title"]) for row in rows)
            index_version, index = cached_index(titles, ("title",))
            ranking = index.search_title(query, by_id, limit)
        else:
            index_version, index = cached_index(documents_for(db, rows))
            ranking = index.search(query, by_id, limit, weights)
        for key, score, parts in ranking:
            hits.append(result(by_id[key], score, parts))
    return {"method": "exact" if exact else method, "index_version": index_version, "items": hits}


def result(row, score, contributions):
    fields = sorted(contributions, key=lambda field: (-contributions[field], field))
    return {**dict(row), "score": round(score, 12), "matched_fields": fields,
            "contributions": {field: round(contributions[field], 12) for field in fields}}
