"""公开检索的冷建、快照加载及热请求。"""
from contextlib import closing
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from benchmarks.common import emit, fixture, measure, parser, storage
from db import connect_db, read_snapshot
from scripts.build_search_index import build
from services import index_artifact
from services.search_service import INDEX_CACHE, build_index
from services.snapshot_cache import scope_key


def benchmark(database, samples):
    artifact = database.with_name("public-search.json.gz")
    db_path = str(database)
    with closing(connect_db(database)) as db, read_snapshot(db):
        key = scope_key(db, None)
        cold = measure(lambda: build_index(db, None, "weighted"), 1, warmup=0)
    info = build(database, artifact)
    load = measure(lambda: index_artifact.load(artifact, key), 3, warmup=0)
    app = create_app({"TESTING": True, "DATABASE": db_path, "ARCHIVE_INDEX_FILE": artifact})
    client = app.test_client()
    results = {}
    for method in ("literal", "single", "weighted"):
        def request():
            result = client.get("/api/search", query_string={"q": "云箔编结", "method": method, "limit": 20})
            if result.status_code != 200 or not result.json["items"]:
                raise RuntimeError(f"检索响应异常：{method}")
        results[method] = measure(request, samples)
    return {"cold_sparse_build": cold, "artifact_load": load, "warm_api": results, "artifact": info,
            "cached_snapshots": len(INDEX_CACHE.entries), "files": storage(database)}


def main():
    args = parser(__doc__, 40).parse_args()
    with fixture(args.size) as (database, data):
        emit(data, retrieval=benchmark(database, args.samples))


if __name__ == "__main__":
    main()
