"""从 SQLite 外键和桥表构造当前角色可见子图。"""
from dataclasses import asdict

from algorithms.graph_builder import Node, adjacency
from algorithms.graph_traversal import traverse
from services.search_service import select_works
from services.project_service import visibility
from services.snapshot_cache import SnapshotCache, scope_key

GRAPH_CACHE = SnapshotCache(4)

NODE_QUERIES = {
    "inheritor": "SELECT inheritor_id,inheritor_code,full_name FROM inheritor",
    "technique": "SELECT technique_id,technique_code,technique_name FROM technique",
    "event": "SELECT event_id,event_code,event_name FROM event",
    "region": "SELECT region_id,region_code,region_name FROM region",
}
RELATIONS = (
    ("project", "region", "located_in", "SELECT project_id,region_id FROM ich_project"),
    ("region", "region", "part_of", "SELECT region_id,parent_id FROM region WHERE parent_id IS NOT NULL"),
    ("project", "inheritor", "has_inheritor", "SELECT project_id,inheritor_id FROM project_inheritor"),
    ("technique", "project", "belongs_to_project", "SELECT technique_id,project_id FROM technique"),
    ("work", "project", "belongs_to_project", "SELECT work_id,project_id FROM digital_work"),
    ("work", "inheritor", "created_by", "SELECT work_id,creator_id FROM digital_work"),
    ("event", "project", "features_project", "SELECT event_id,project_id FROM event_project"),
)


def load_nodes(db, actor):
    clauses, params = visibility(actor)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    projects = db.execute("SELECT project_id,project_code,project_name FROM ich_project p" + where, params)
    nodes = [Node("project", *row) for row in projects]
    nodes.extend(Node("work", row["work_id"], row["work_code"], row["title"]) for row in select_works(db, actor, columns="w.work_id,w.work_code,w.title"))
    for kind, sql in NODE_QUERIES.items():
        nodes.extend(Node(kind, *row) for row in db.execute(sql))
    return {node.key: node for node in nodes}


def build_graph(db, actor):
    nodes = load_nodes(db, actor)
    edges = (((source_kind, a), (target_kind, b), name)
             for source_kind, target_kind, name, sql in RELATIONS for a, b in db.execute(sql))
    return nodes, adjacency(nodes, edges)


def relations(db, actor, kind, key, depth, limit):
    scope = scope_key(db, actor)
    nodes, graph = GRAPH_CACHE.get(scope, lambda: build_graph(db, actor), slot=scope[1:3])
    start = (kind, key)
    if start not in nodes:
        return None
    results = []
    for target, distance, path in traverse(graph, start, depth, limit):
        steps = []
        for source, arc in path:
            steps.append({"from": asdict(nodes[source]), "to": asdict(nodes[arc.target]),
                          "relation": arc.relation, "reverse": arc.reverse})
        results.append({"node": asdict(nodes[target]), "distance": distance, "path": steps})
    return {"start": asdict(nodes[start]), "items": results,
            "recommendations": [item for item in results if item["node"]["kind"] == "work"]}
