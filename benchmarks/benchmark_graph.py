"""关联图构建与热 BFS 请求，使用相同可见范围及两个深度。"""
from contextlib import closing
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from benchmarks.common import emit, fixture, measure, parser, storage
from db import connect_db, read_snapshot
from services.relation_service import build_graph


def main():
    args = parser(__doc__, 40).parse_args()
    with fixture(args.size) as (database, data):
        with closing(connect_db(database)) as db, read_snapshot(db):
            nodes, graph = build_graph(db, None)
            vertices, edges = len(nodes), sum(map(len, graph.values())) // 2
            build = measure(lambda: build_graph(db, None), 3, warmup=0)
        client = create_app({"TESTING": True, "DATABASE": database}).test_client()
        timings = {}
        for depth in (1, 4):
            path = f"/api/relations/work/1?depth={depth}&limit=25"

            def request():
                response = client.get(path)
                if response.status_code != 200 or not response.json["items"]:
                    raise RuntimeError("关系接口未返回结果")
                return response

            timings[str(depth)] = {"returned_nodes": len(request().json["items"]),
                                   **measure(request, args.samples)}
        emit(data, graph={"vertices": vertices, "edges": edges, "build": build, "warm_api_by_depth": timings},
             files=storage(database))


if __name__ == "__main__":
    main()
