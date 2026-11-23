from itertools import permutations
from math import inf

# 从原片例图和邻接矩阵抄录。None 留给页面还没填的格，距离无穷用 inf。
W = {(0, 1): 6, (0, 2): 13, (1, 0): 10, (1, 2): 4, (2, 0): 5}
V = range(3)
COMPARISONS = [
    [(1, 2, 10, 13, 4), (2, 1, 5, 6, inf)],
    [(0, 2, 6, 4, 13), (2, 0, 11, 10, 5)],
    [(0, 1, 10, 11, 6), (1, 0, 4, 5, 10)],
]


def floyd():
    d = [[0 if i == j else W.get((i, j), inf) for j in V] for i in V]
    p = [[i if (i, j) in W else -1 for j in V] for i in V]
    stages = [(d, p)]
    for k in V:
        prev_d, prev_p = stages[-1]
        d = [row[:] for row in prev_d]
        p = [row[:] for row in prev_p]
        for i in V:
            for j in V:
                candidate = prev_d[i][k] + prev_d[k][j]
                if candidate < prev_d[i][j]:
                    d[i][j] = candidate
                    p[i][j] = prev_p[k][j]
        stages.append((d, p))
    return stages


def brute(i, j, k):
    if i == j:
        return 0, (i,)
    allowed = [x for x in V if x <= k and x not in (i, j)]
    answer = (inf, ())
    for n in range(len(allowed) + 1):
        for middle in permutations(allowed, n):
            route = (i, *middle, j)
            cost = sum(W.get(e, inf) for e in zip(route, route[1:]))
            if cost < answer[0]:
                answer = cost, route
    return answer


def trace(p, i, j):
    if i != j and p[i][j] == -1:
        return ()
    rev = [j]
    while rev[-1] != i:
        x = p[i][rev[-1]]
        assert x in V and x not in rev, (i, j, p)
        rev.append(x)
    return tuple(reversed(rev))
