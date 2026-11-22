# 独立的 Python 参考实现（不复用页面的 JS，写法也不同）：
#   - 边权：从原片高清帧手抄一份（VIDEO_W），和 data/graph.json 比；另附教材图 7.16 的原权值，标出视频改了哪条；
#   - 暴力：C(10,5) = 252 个 5 条边的子集逐个判断是不是生成树（并查集），求最小边权和、列出全部最小生成树；
#   - Prim：每一轮对每个没点亮的点扫一遍所有边求"离点亮部分最近"（页面是对每条横跨边打擂台，结果应一致）；
#   - Kruskal：并查集判断两端是否已连通（页面是在森林里 BFS 找路）；成环时另用 DFS 找出森林里那条路。
import json
from itertools import combinations
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
DATA = json.loads((DEV / "data" / "graph.json").read_text(encoding="utf-8"))

# 原片 3:10 高清帧（docs\参考视频\蓝不过海呀-最小生成树\高清帧\t190.jpg）逐条读出的权值
VIDEO_W = {(1, 2): 6, (1, 3): 1, (1, 4): 5, (2, 3): 5, (3, 4): 4, (2, 5): 3, (3, 5): 6, (3, 6): 4, (4, 6): 2, (5, 6): 6}
# 严蔚敏《数据结构（C语言版）》图 7.16(a) 的权值（视频把 (v3,v4) 从 5 改成了 4）
TEXTBOOK_W = dict(VIDEO_W); TEXTBOOK_W[(3, 4)] = 5
N = DATA["G"]["n"]
EDGES = [(a, b, w) for a, b, w in DATA["G"]["edges"]]
W = {(a, b): w for a, b, w in EDGES}
W.update({(b, a): w for a, b, w in EDGES})
key = lambda a, b: (min(a, b), max(a, b))


class DSU:
    def __init__(self, n): self.p = list(range(n + 1))
    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]; x = self.p[x]
        return x
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb: return False
        self.p[ra] = rb; return True


def is_spanning_tree(es, n=N):
    if len(es) != n - 1: return False
    d = DSU(n)
    return all(d.union(a, b) for a, b in es)


def all_msts():
    trees = []
    for sub in combinations([key(a, b) for a, b, _ in EDGES], N - 1):
        if is_spanning_tree(sub): trees.append((sum(W[e] for e in sub), frozenset(sub)))
    best = min(t[0] for t in trees)
    return len(trees), best, [t[1] for t in trees if t[0] == best]


def prim(start=1, prefer=None):
    lit, tree, rounds = [start], [], []
    while len(lit) < N:
        dist = {}
        for v in range(1, N + 1):
            if v in lit: continue
            cands = [(W[(u, v)], u) for u in lit if (u, v) in W]
            dist[v] = min(cands) if cands else None          # (距离, 经过哪个点亮的点)；并列取编号小的
        m = min(d[0] for d in dist.values() if d)
        ties = sorted(v for v, d in dist.items() if d and d[0] == m)
        pick = prefer if (len(ties) > 1 and prefer in ties) else ties[0]
        cross = sorted(key(a, b) for a, b, _ in EDGES if (a in lit) != (b in lit))
        rounds.append({"lit": list(lit), "tree": list(tree), "dist": dist, "min": m, "ties": ties, "pick": pick,
                       "edge": key(dist[pick][1], pick), "via": dist[pick][1], "cross": cross})
        lit.append(pick); tree.append(key(dist[pick][1], pick))
    return {"lit": lit, "tree": tree, "rounds": rounds, "sum": sum(W[e] for e in tree)}


def forest_path(tree, a, b):
    nb = {v: [] for v in range(1, N + 1)}
    for x, y in tree: nb[x].append(y); nb[y].append(x)
    def dfs(u, seen):
        if u == b: return [u]
        for w in sorted(nb[u]):
            if w not in seen:
                r = dfs(w, seen | {w})
                if r: return [u] + r
        return None
    return dfs(a, {a})


def kruskal(prefer=None):
    order = sorted([key(a, b) for a, b, _ in EDGES], key=lambda e: (W[e], e))
    if prefer is not None:
        order.remove(prefer); i = next(k for k, e in enumerate(order) if W[e] == W[prefer]); order.insert(i, prefer)
    d, tree, steps = DSU(N), [], []
    for e in order:
        if len(tree) == N - 1: break
        before = list(tree)
        ok = d.find(e[0]) != d.find(e[1])
        # 同权、还没看过、此刻两端也不连通的边 ≥ 2 条 = 真正可以任选
        dd = DSU(N)
        for x, y in before: dd.union(x, y)
        rest = [x for x in order[order.index(e):] if W[x] == W[e] and dd.find(x[0]) != dd.find(x[1])]
        steps.append({"e": e, "ok": ok, "before": before, "path": None if ok else forest_path(before, e[0], e[1]),
                      "tie": rest if ok and len(rest) >= 2 else None})
        if ok: d.union(*e); tree.append(e)
    return {"order": order, "steps": steps, "tree": tree, "sum": sum(W[e] for e in tree)}


def example_tree():
    return [key(a, b) for a, b in DATA["exampleTree"]]
