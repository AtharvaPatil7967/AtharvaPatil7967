"""Deterministic search on valid zero days. Coordinates are (week, weekday)."""
from collections import deque
from dataclasses import dataclass

from scripts.contribution_calendar import Point

STEPS = ((1, 0), (0, 1), (-1, 0), (0, -1))


@dataclass(frozen=True)
class Route:
    points: tuple[Point, ...] = ()
    closed: bool = False


def graph_for(empty):
    return {p: tuple(q for dx, dy in STEPS if (q := (p[0]+dx, p[1]+dy)) in empty)
            for p in sorted(empty)}


def cycles(graph, bias):
    """Each DFS back edge closes a simple path on the active stack."""
    visited, path, positions = set(), [], {}

    def visit(p):
        visited.add(p)
        positions[p] = len(path)
        path.append(p)
        neighbors = graph[p]
        # Vary the preferred turn by grid region to avoid a rigid raster scan.
        k = (bias + p[0] // (2 + bias % 5) + p[1] * (bias // 4)) % 4
        for q in neighbors[k:] + neighbors[:k]:
            if q not in visited:
                yield from visit(q)
            elif q in positions and len(path) - positions[q] >= 4:
                yield tuple(path[positions[q]:])
        path.pop()
        del positions[p]

    for p in graph:
        if p not in visited:
            yield from visit(p)


def longest_corridor(graph):
    """Two BFS sweeps per tree find its diameter after cycle search fails."""
    def sweep(start):
        queue = deque([start])
        parent = {start: None}
        while queue:
            p = queue.popleft()
            for q in graph[p]:
                if q not in parent:
                    parent[q] = p
                    queue.append(q)
        return p, parent

    best, seen = (), set()
    for root in graph:
        if root in seen:
            continue
        end, component = sweep(root)
        seen.update(component)
        p, parents = sweep(end)
        chain = []
        while p is not None:
            chain.append(p)
            p = parents[p]
        if len(chain) > max(1, len(best)):
            best = tuple(chain)
    return best


def plan(empty):
    graph = graph_for(empty)
    best = ()
    for bias in range(12):
        for loop in cycles(graph, bias):
            if len(loop) > len(best):
                best = loop
    if not best:
        return Route(longest_corridor(graph))
    # Start near the middle on a straight run. No duplicate end vertex.
    middle = (min(empty)[0] + max(empty)[0]) / 2

    def priority(i):
        a, b, c = best[i-1], best[i], best[(i+1) % len(best)]
        return (a[1] != c[1], abs(b[0]-middle), abs(b[1]-3))

    i = min(range(len(best)), key=priority)
    return Route(best[i:] + best[:i], True)
