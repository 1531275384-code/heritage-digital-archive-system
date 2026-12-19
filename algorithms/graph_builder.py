"""带类型节点和双向导航边的邻接表。"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Node:
    kind: str
    id: int
    code: str
    label: str

    @property
    def key(self):
        return self.kind, self.id


@dataclass(frozen=True)
class Arc:
    target: tuple[str, int]
    relation: str
    reverse: bool


def adjacency(nodes, edges):
    graph = {key: [] for key in nodes}
    for source, target, relation in edges:
        if source in graph and target in graph:
            graph[source].append(Arc(target, relation, False))
            graph[target].append(Arc(source, relation, True))
    for arcs in graph.values():
        arcs.sort(key=lambda arc: (arc.target, arc.relation, arc.reverse))
    return graph
