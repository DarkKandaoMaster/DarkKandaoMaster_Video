"""从原片抄录的图，以及独立的 Kahn 算法和排列枚举。"""
from collections import Counter, deque
from itertools import permutations

G1 = (tuple("aebcd"), ("ae", "ab", "ac", "bc", "ed", "cd"))
G2 = (tuple("aecd"), ("ae", "ac", "ec", "cd", "de"))


def kahn(graph, preference):
    vertices, edges = graph
    degree = Counter(v for _, v in edges)
    ready = deque(v for v in vertices if degree[v] == 0)
    order = []
    while ready:
        v = min(ready, key=preference.index)
        ready.remove(v)
        order.append(v)
        for edge in edges:
            if edge[0] == v:
                degree[edge[1]] -= 1
                if degree[edge[1]] == 0:
                    ready.append(edge[1])
    return "".join(order), {v: degree[v] for v in vertices if v not in order}


def permutations_in_order(graph):
    vertices, edges = graph
    return {
        "".join(p)
        for p in permutations(vertices)
        if all(p.index(u) < p.index(v) for u, v in edges)
    }


def snapshots(graph, order):
    vertices, edges = graph
    degree = {v: sum(e[1] == v for e in edges) for v in vertices}
    yield list(vertices), list(edges), degree.copy()
    for v in order:
        assert degree.pop(v) == 0, (order, v)
        for u, w in edges:
            if u == v:
                degree[w] -= 1
        yield list(degree), [e for e in edges if set(e) <= degree.keys()], degree.copy()
