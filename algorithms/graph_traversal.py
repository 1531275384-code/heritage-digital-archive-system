"""BFS 在入队时去重，记录一条确定的最短路径。"""
from collections import deque


def traverse(graph, start, depth, limit):
    if start not in graph:
        return
    parents = {start: None}
    queue = deque([(start, 0)])
    emitted = 0
    while queue:
        source, distance = queue.popleft()
        if distance:
            yield source, distance, path_to(parents, source)
            emitted += 1
            if emitted == limit:
                return
        if distance < depth and len(parents) <= limit:
            for arc in graph[source]:
                if arc.target not in parents:
                    parents[arc.target] = source, arc
                    queue.append((arc.target, distance + 1))
                    if len(parents) > limit:
                        break


def path_to(parents, target):
    steps = []
    while parents[target] is not None:
        source, arc = parents[target]
        steps.append((source, arc))
        target = source
    return steps[::-1]
