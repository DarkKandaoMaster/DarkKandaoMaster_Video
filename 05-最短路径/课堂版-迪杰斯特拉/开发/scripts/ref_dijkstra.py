"""由原片高清帧独立录入边权，逐点扫描，另穷举全部简单路径。"""
from math import inf

VERTICES = "abcdef"
VIDEO_EDGES = [
    ("a", "b", 2), ("a", "c", 5), ("b", "c", 1), ("b", "d", 3),
    ("c", "d", 3), ("c", "e", 4), ("c", "f", 1), ("d", "e", 1),
    ("d", "f", 4), ("e", "f", 1),
]
WEIGHT = {(u, v): w for u, v, w in VIDEO_EDGES}


def reference():
    dist = dict.fromkeys(VERTICES, inf)
    dist["a"] = 0
    via, order, rounds = {}, ["a"], []
    settled = {"a"}
    for _ in VERTICES[1:]:
        u = order[-1]
        pending = [v for v in VERTICES[1:] if v not in settled]
        before = {v: dist[v] for v in pending}
        changes = {}
        for v in VERTICES:
            w = WEIGHT.get((u, v))
            if w is None:
                continue
            candidate = dist[u] + w
            if v in settled:
                status = "skip"
            elif candidate < dist[v]:
                dist[v], via[v] = candidate, u
                status = "update"
            else:
                status = "reject"
            changes[u + v] = {"v": v, "candidate": candidate, "status": status}
        pick = min(pending, key=dist.get)
        ties = [v for v in pending if dist[v] == dist[pick]]
        rounds.append({
            "from": u, "pick": pick, "ties": ties, "via": via[pick], "changes": changes,
            "before": before, "after": {v: dist[v] for v in pending},
        })
        order.append(pick)
        settled.add(pick)
    return order, dist, via, rounds


def all_simple_paths(target):
    def walk(path, distance):
        if path[-1] == target:
            yield distance, path
            return
        for v in VERTICES:
            w = WEIGHT.get((path[-1], v))
            if v not in path and w is not None:
                yield from walk(path + v, distance + w)

    return sorted(walk("a", 0))
