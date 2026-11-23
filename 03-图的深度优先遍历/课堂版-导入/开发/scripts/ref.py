# 独立的 Python 参考实现（不读页面的 JS），给 verify.py 用；单独跑会打印全部要用到的数字。
#   - 边：照刘老师截图（开发/老师给的图/1-图与提问.png）用英文名手抄一遍（TEACHER_EDGES），再按 graph.json 的 en 名字换成编号；
#   - 方式一（广度）：队列，邻接点按编号（学号）从小到大；记下每个人在第几层、是谁通知的；
#   - 方式二（深度）：显式栈 + 每人一个"看到第几个好友"的游标（页面是递归写法，两边独立算再比）；
#     事件 visit(v, from) / back(v → to) / done；再按"连续的 visit 合成一段 = 一路传到底，连续的 back 合成一段 = 回头"切成每一步；
#   - 钩子"重复通知"：如果每人收到就转给所有好友，第 2 层的人往外传时，谁会收到不止一次。
# 用法：python -I ref.py
import sys; sys.stdout.reconfigure(encoding="utf-8")
import json
from collections import deque
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
G = json.loads((DEV / "data" / "graph.json").read_text(encoding="utf-8"))

# 截图里的 11 条边（英文名，逐条看图抄的）
TEACHER_EDGES = [
    ("Alice", "Vincent"), ("Alice", "Will"), ("Alice", "Pete"),
    ("Vincent", "Will"), ("Vincent", "Bob"),
    ("Pete", "Joseph"), ("Pete", "John"),
    ("Joseph", "Dom"), ("Joseph", "Marie"),
    ("Bob", "John"), ("Bob", "Marie"),
]
EN = {p["en"]: p["v"] for p in G["people"]}
NAME = {p["v"]: p["name"] for p in G["people"]}
N = len(G["people"])
START = G["start"]
EDGES = sorted(tuple(sorted((EN[a], EN[b]))) for a, b in TEACHER_EDGES)


def adj(edges):
    a = {v: set() for v in range(1, N + 1)}
    for u, w in edges:
        a[u].add(w); a[w].add(u)
    return {v: sorted(a[v]) for v in a}


ADJ = adj(EDGES)


def bfs(start=START):
    layer, parent, order = {start: 0}, {start: None}, [start]
    q = deque([start])
    while q:
        u = q.popleft()
        for w in ADJ[u]:
            if w not in layer:
                layer[w] = layer[u] + 1; parent[w] = u; order.append(w); q.append(w)
    layers = [[v for v in order if layer[v] == L] for L in range(max(layer.values()) + 1)]
    return dict(order=order, layer=layer, parent=parent, layers=layers)


def dfs(start=START):
    vis = {start}
    ev = [("visit", start, None)]
    seq = [start]
    stack = [[start, 0]]
    parent = {start: None}
    maxdepth, deep_stack = 1, [start]
    while stack:
        top = stack[-1]
        u, i = top
        nb = ADJ[u]
        while i < len(nb) and nb[i] in vis:
            i += 1
        top[1] = i
        if i < len(nb):
            w = nb[i]; top[1] = i + 1
            vis.add(w); parent[w] = u; seq.append(w); stack.append([w, 0]); ev.append(("visit", w, u))
            if len(stack) > maxdepth:
                maxdepth, deep_stack = len(stack), [x[0] for x in stack]
        else:
            stack.pop()
            ev.append(("back", u, stack[-1][0]) if stack else ("done", u, None))
    # 切步：连续 visit 一段（第一段包含起点）、连续 back/done 一段
    segs = []
    for e in ev:
        kind = "go" if e[0] == "visit" else "back"
        if segs and segs[-1]["kind"] == kind:
            segs[-1]["ev"].append(e)
        else:
            segs.append({"kind": kind, "ev": [e]})
    return dict(seq=seq, ev=ev, parent=parent, segs=segs, maxdepth=maxdepth, deep=deep_stack)


def naive_dups(B):
    """每人收到就转给所有好友（不看对方收没收到过）：第 L 层的人一起往外传时，没收到过的人里谁会被同时通知 ≥ 2 次。"""
    out = {}
    for L in range(1, len(B["layers"])):
        senders = B["layers"][L - 1]
        hit = {}
        for s in senders:
            for w in ADJ[s]:
                if B["layer"][w] == L:
                    hit.setdefault(w, []).append(s)
        out[L] = {w: ss for w, ss in hit.items() if len(ss) >= 2}
    return out


B = bfs()
D = dfs()
DUPS = naive_dups(B)

if __name__ == "__main__":
    nm = lambda a: " ".join(NAME[v] for v in a)
    print("边（编号）:", EDGES)
    print("graph.json 边 = 截图边:", sorted(tuple(sorted(e)) for e in G["edges"]) == EDGES)
    print("邻接（按学号从小到大）:", {f"{v}{NAME[v]}": [f"{w}{NAME[w]}" for w in ADJ[v]] for v in ADJ})
    print("方式一 顺序:", nm(B["order"]))
    for L, vs in enumerate(B["layers"]):
        print(f"  第 {L} 层:", nm(vs), " 由", [NAME[B['parent'][v]] if B['parent'][v] else '-' for v in vs], "通知")
    print("方式二 顺序:", nm(D["seq"]), " 最深一条（同时在传递链上的人数）:", D["maxdepth"], nm(D["deep"]))
    for k, s in enumerate(D["segs"]):
        print(f"  第 {k + 1} 段 {s['kind']}:", [(e[0], NAME[e[1]], NAME[e[2]] if e[2] else None) for e in s["ev"]])
    print("重复通知（每人收到就转给所有好友，第 L 层同时被 ≥ 2 人通知的）:", {L: {NAME[w]: [NAME[s] for s in ss] for w, ss in d.items()} for L, d in DUPS.items()})
