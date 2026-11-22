# -*- coding: utf-8 -*-
r"""核对《迪杰斯特拉算法》视频里的每一个数字，并生成画面用的数据。

用法（在工程目录里）：
    & D:\Programs\DevEnvironments\Anaconda\anaconda3\envs\myenv\python.exe -X utf8 scripts\check_numbers.py [字幕文件]

做四件事：
1. 用 8 个顶点、9 条边（导航演示 README「路网」表的显示值）独立跑一遍迪杰斯特拉（朴素 O(n^2)，起点 G，终点 C，
   终点被挑出就停），记下每一轮挑出谁、改了哪些 dist / path；枚举所有简单路径核对最短路唯一、第二短 300。
   边长和 ..\导航演示\开发\data\network.json 里的 w 逐条比对（画面上的坐标、道路折线都取自那份文件）。
2. 把字幕（默认 字幕-v2.md）里每一句带数字的说法对应到上面算出的结果，逐条断言；字幕里出现的数字都要在核对过的集合里。
3. 画面上要出现的每个数字 / 算式（各轮 dist / path 表、算式 120 + 180 = 300 …、挑出顺序、"为什么"那一镜数轴上的
   各点距离、最终路径和 130 + 70 + 80 = 280、导航卡片 280 米）都从这次运行的结果生成，写进
   src/dijkstra/data.generated.ts；画面代码只读这份文件，不手写数字。
4. 顺带从 导航演示 的底图 basemap.svg 生成 public/dijkstra/basemap.png（3D 地图贴图）和楼块多边形（3D 楼块）。
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SUB = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "字幕-v2.md"
NAV = ROOT.parent / "导航演示" / "开发" / "data"
OUT_TS = ROOT / "src" / "dijkstra" / "data.generated.ts"
OUT_PNG = ROOT / "public" / "dijkstra" / "basemap.png"

# 导航演示 README「路网」表的显示值（米）
EDGES = [
    ("H", "F", 210), ("F", "C", 180), ("C", "A", 100), ("F", "E", 130), ("F", "G", 120),
    ("G", "D", 130), ("C", "B", 80), ("A", "B", 170), ("B", "D", 70),
]
V = sorted({x for e in EDGES for x in e[:2]})
W = {}
for a, b, w in EDGES:
    W[(a, b)] = W[(b, a)] = w
NB = {v: sorted(u for (x, u) in W if x == v) for v in V}
INF = float("inf")
SRC, DST = "G", "C"

fails = []
n_ok = 0


def check(cond, msg):
    global n_ok
    print(("  ok  " if cond else "  FAIL ") + msg)
    if cond:
        n_ok += 1
    else:
        fails.append(msg)


# ---------- 0. 和 network.json 对上 ----------
net = json.loads((NAV / "network.json").read_text(encoding="utf-8"))
id2l = {v["id"]: v["letter"] for v in net["vertices"]}
XY = {v["letter"]: tuple(v["xy"]) for v in net["vertices"]}
NET_E = {}
for e in net["edges"]:
    a, b = id2l[e["u"]], id2l[e["v"]]
    NET_E[(a, b)] = e
print("network.json：")
check(sorted(XY) == V, "顶点字母一致（A–H）")
check(len(NET_E) == len(EDGES) and all(W.get(k) == e["w"] for k, e in NET_E.items()),
      "9 条边的长度和 network.json 的 w 一致")
check(id2l[net["default"]["start"]] == SRC and id2l[net["default"]["end"]] == DST, "默认起点 G、终点 C")

# ---------- 1. 迪杰斯特拉（带过程记录） ----------
dist = {v: INF for v in V}
path = {v: None for v in V}
dist[SRC] = 0
S = [SRC]
for u in NB[SRC]:
    dist[u], path[u] = W[(SRC, u)], SRC
init_dist, init_path = dict(dist), dict(path)
rounds = []  # {pick, d, before: {v: dist}, ups: [...]}
while DST not in S:
    cand = [v for v in V if v not in S and dist[v] < INF]
    m = min(dist[v] for v in cand)
    ties = [v for v in cand if dist[v] == m]
    assert len(ties) == 1, f"同距离平局 {ties}"
    u = ties[0]
    before = {v: dist[v] for v in V if v not in S}
    S.append(u)
    ups = []
    if u != DST:   # 终点被挑出就停，不再用它更新
        for v in NB[u]:
            if v in S:
                continue
            nd = dist[u] + W[(u, v)]
            if nd < dist[v]:
                ups.append(dict(v=v, old=None if dist[v] == INF else dist[v], new=nd,
                                oldPath=path[v], newPath=u, w=W[(u, v)],
                                expr=f"{dist[u]} + {W[(u, v)]} = {nd}"))
                dist[v], path[v] = nd, u
    rounds.append(dict(pick=u, d=dist[u], cand=sorted(cand), before=before, ups=ups))

print("\n过程（起点 G）：")
print("  初始化：", {v: init_dist[v] for v in V if init_dist[v] < INF})
for i, r in enumerate(rounds, 1):
    print(f"  第{i}轮 挑出 {r['pick']}({r['d']})  更新：",
          ", ".join(f"{x['v']}:{x['old'] if x['old'] is not None else '∞'}->{x['new']}（{x['expr']}）" for x in r["ups"]) or "无")

chain = [DST]
while chain[-1] != SRC:
    chain.append(path[chain[-1]])
route = chain[::-1]
legs = [W[(a, b)] for a, b in zip(route, route[1:])]

all_paths = []


def dfs(v, seen, length, p):
    if v == DST:
        all_paths.append((length, p[:]))
        return
    for u in NB[v]:
        if u not in seen:
            seen.add(u); p.append(u)
            dfs(u, seen, length + W[(v, u)], p)
            p.pop(); seen.remove(u)


dfs(SRC, {SRC}, 0, [SRC])
all_paths.sort()

# ---------- 2. 逐句核对字幕里的说法 ----------
print("\n字幕里的说法：")
check(len(V) == 8 and len(EDGES) == 9, "图有 8 个顶点、9 条边")
check(init_dist["D"] == 130 and init_dist["F"] == 120
      and sorted(v for v in V if init_dist[v] < INF and v != SRC) == ["D", "F"],
      "一开始只有 G 的两个邻居有路：D 130、F 120，其余无穷大")
r1, r2, r3, r4, r5 = rounds
check(len(rounds) == 5, "一共 5 轮，第 5 轮挑出终点就停")
check(r1["pick"] == "F" and r1["d"] == 120, "第一轮挑出 F，120")
up1 = {x["v"]: x for x in r1["ups"]}
check(up1["C"]["new"] == 300 and up1["C"]["expr"] == "120 + 180 = 300", "到 32 号楼 C：120 + 180 = 300（经 F，沿明达路）")
check(NET_E.get(("F", "C"), NET_E.get(("C", "F")))["road"] == "明达路", "F–C 这段是明达路")
check(up1["E"]["new"] == 250, "到北门 E：250")
check(up1["H"]["new"] == 330, "到和润楼 H：330")
check(r2["pick"] == "D" and r2["d"] == 130, "第二轮挑出 D，130")
up2 = {x["v"]: x for x in r2["ups"]}
check(list(up2) == ["B"] and up2["B"]["expr"] == "130 + 70 = 200", "从 D 到 B：130 + 70 = 200（第二轮只更新 B）")
check(r3["pick"] == "B" and r3["d"] == 200, "第三轮挑出 B，200")
up3 = {x["v"]: x for x in r3["ups"]}
check(up3["C"]["old"] == 300 and up3["C"]["new"] == 280 and up3["C"]["expr"] == "200 + 80 = 280"
      and up3["C"]["oldPath"] == "F" and up3["C"]["newPath"] == "B",
      "32 号楼：200 + 80 = 280 < 300，dist 改成 280，path 由 F 改成 B")
check(up3["A"]["old"] is None and up3["A"]["new"] == 370 and up3["A"]["expr"] == "200 + 170 = 370",
      "第三轮还顺带更新 A：200 + 170 = 370（字幕没说，画面上轻轻带过）")
check(r4["pick"] == "E" and r4["d"] == 250 and r4["before"]["C"] == 280 and 250 < 280, "第四轮挑出北门 E（250 < 280）")
check(r4["ups"] == [], "E 的邻居只有 F（已确定），第四轮没有更新")
check(r5["pick"] == "C" and r5["d"] == 280, "第五轮挑出 32 号楼 C（280），终点确定，停")
check(path["C"] == "B" and path["B"] == "D" and path["D"] == "G", "倒推：C 的前一个 B，B 的前一个 D，D 的前一个 G")
check(route == ["G", "D", "B", "C"], f"正向 {'→'.join(route)}")
check(legs == [130, 70, 80] and sum(legs) == 280 == dist["C"], "路线 G→D→B→C：130 + 70 + 80 = 280 米 = dist[C]")
check(all_paths[0] == (280, ["G", "D", "B", "C"]) and all_paths[1][0] > 280, "最短路唯一（280）")
check(all_paths[1] == (300, ["G", "F", "C"]), f"第二短 = 300，经 F 沿梁希路、明达路：{all_paths[1]}")
check(all(w >= 0 for *_, w in EDGES), "边长都非负")
check([r["pick"] for r in rounds] == ["F", "D", "B", "E", "C"], "挑出顺序 F D B E C")
check(all(len({r['before'][v] for v in r['cand']}) == len(r['cand']) for r in rounds), "每轮候选的 dist 互不相同（挑谁没有歧义）")

# "为什么"那一镜：第三轮挑出 B 之前的状态
why_before = r3["before"]
settled_before = ["G", "F", "D"]
check([v for v in V if v not in why_before] == sorted(settled_before), "第三轮之前已确定：G、F、D")
check({v: why_before[v] for v in why_before} == {"A": INF, "B": 200, "C": 300, "E": 250, "H": 330},
      "第三轮之前没确定的：A ∞、B 200、C 300、E 250、H 330")
check(min(x for x in why_before.values()) == 200 and all(why_before[v] >= 200 for v in why_before),
      "B 的 200 是没确定的点里最小的，其他没确定的点都 ≥ 200")
final_dist = dict(dist)
check(final_dist["A"] == 370 and final_dist["H"] == 330 and "A" not in S and "H" not in S,
      "结束时 A 370、H 330 没确定（终点确定就停）")

# ---------- 2b. 二维表（2026-11-23）：行 = 第 1–5 轮（这一轮开始挑之前），列 = 除起点外的顶点 ----------
# 每行写还没确定的点当前的 dist（∞ 也写）；已确定的点那一列留空；只有这一轮挑中的点标前一个点（path）。
js = lambda v: None if v == INF else v
COLS = [v for v in V if v != SRC]
table_rows = []
for i, r in enumerate(rounds, 1):
    cells = {v: r["before"][v] for v in COLS if v in r["before"]}          # 还没确定的点（含 ∞）
    prev_round = rounds[i - 2] if i >= 2 else None
    upd = {x["v"]: x for x in prev_round["ups"]} if prev_round else {}
    fresh = sorted(upd)                                                     # 上一轮改过的值（这一行里要突出的）
    copied = sorted(v for v in cells if v not in upd)                        # 没变、照抄下来的
    # 挑中的点的前一个点：取它被挑出那一刻的 path（独立于上面的 path 字典，按过程重算）
    pick_prev = None
    for j in range(i - 1, -1, -1):
        if j == 0:
            pick_prev = init_path[r["pick"]]
            break
        hit = [x for x in rounds[j - 1]["ups"] if x["v"] == r["pick"]]
        if hit:
            pick_prev = hit[0]["newPath"]
            break
    table_rows.append(dict(no=i, cells=[dict(v=v, d=js(cells[v]) if v in cells else None, done=v not in cells) for v in COLS],
                           pick=r["pick"], d=r["d"], prev=pick_prev, fresh=fresh, copied=copied))


def dijkstra_heap():
    """第二份实现（堆 + 懒删除，和上面的朴素版写法完全不同）：记下每一轮挑之前的 dist 快照、挑中的点和它的前一个点。"""
    import heapq
    d = {v: INF for v in V}
    pre = {v: None for v in V}
    d[SRC] = 0
    done = {SRC}
    for u in NB[SRC]:
        d[u], pre[u] = W[(SRC, u)], SRC
    heap = [(d[v], v) for v in V if v not in done and d[v] < INF]
    heapq.heapify(heap)
    snaps = []
    while heap:
        du, u = heapq.heappop(heap)
        if u in done or du != d[u]:
            continue
        snaps.append(dict(row={v: d[v] for v in V if v not in done and v != SRC}, pick=u, d=du, prev=pre[u]))
        done.add(u)
        if u == DST:
            break
        for v in NB[u]:
            if v not in done and du + W[(u, v)] < d[v]:
                d[v], pre[v] = du + W[(u, v)], u
                heapq.heappush(heap, (d[v], v))
    return snaps


print("\n二维表（行 = 第几轮开始挑之前；[ ] = 这一轮挑中，后面是它的前一个点；空 = 已确定）：")
print("        " + "".join(f"{v:>10}" for v in COLS))
for row in table_rows:
    s = ""
    for c in row["cells"]:
        if c["done"]:
            s += f"{'':>10}"
        else:
            t = "∞" if c["d"] is None else str(c["d"])
            s += f"{('[' + t + ' ' + row['prev'] + ']') if c['v'] == row['pick'] else t:>10}"
    print(f"  第{row['no']}轮" + s)

snaps = dijkstra_heap()
check(len(snaps) == len(table_rows) == 5, "二维表 5 行 = 独立实现（堆）跑出的轮数")
for row, sn in zip(table_rows, snaps):
    mine = {c["v"]: (INF if c["d"] is None else c["d"]) for c in row["cells"] if not c["done"]}
    check(mine == sn["row"], f"第 {row['no']} 行的 dist（含 ∞、留空的列）和独立实现一致：{ {k: ('∞' if x == INF else x) for k, x in sn['row'].items()} }")
    check(row["pick"] == sn["pick"] and row["d"] == sn["d"] and row["prev"] == sn["prev"],
          f"第 {row['no']} 行挑中 {row['pick']} {row['d']}，前一个点 {row['prev']}（独立实现：{sn['pick']} {sn['d']} {sn['prev']}）")
    check(row["d"] == min(x for x in mine.values()) and list(mine.values()).count(row["d"]) == 1,
          f"第 {row['no']} 行挑中的是这一行里唯一最小的")
check([c["d"] for c in table_rows[0]["cells"]] == [None, None, None, 130, None, 120, None],
      "第 1 行（初值）：D 130、F 120，其余 ∞")
check(table_rows[1]["fresh"] == ["C", "E", "H"] and table_rows[2]["fresh"] == ["B"]
      and table_rows[3]["fresh"] == ["A", "C"] and table_rows[4]["fresh"] == [],
      "每行里变了的值：第 2 行 C E H，第 3 行 B，第 4 行 A C，第 5 行无（第 4 轮没有更新）")
c3 = next(c for c in table_rows[2]["cells"] if c["v"] == "C")["d"]
c4 = next(c for c in table_rows[3]["cells"] if c["v"] == "C")["d"]
check(c3 == 300 and c4 == 280, "第 3 行 C 300、第 4 行 C 280（上下一对比就看出变小了）")
check(all(next(c for c in table_rows[k]["cells"] if c["v"] == v)["done"] == (v in S[:k + 1])
          for k in range(5) for v in COLS),
      "每行留空的列 = 这一轮开始前已经确定的点")
# 往回读：C 那格（第 5 行）的前一个 B → B 那格（第 3 行）的前一个 D → D 那格（第 2 行）的前一个 G
rowof = {row["pick"]: row for row in table_rows}
chain_t = ["C"]
while chain_t[-1] != SRC:
    chain_t.append(rowof[chain_t[-1]]["prev"])
check(chain_t == ["C", "B", "D", "G"] and [rowof[v]["no"] for v in "CBD"] == [5, 3, 2],
      "表里往回读：第 5 行 C→B、第 3 行 B→D、第 2 行 D→G")

# ---------- 3. 字幕里出现的数字 ----------
text = SUB.read_text(encoding="utf-8")
body = [ln for ln in text.splitlines()[1:] if ln.strip() and not ln.startswith(">")]
body_text = "\n".join(body)
nums = sorted({int(x) for x in re.findall(r"\d+", body_text)})
allowed = {32, 120, 130, 70, 180, 80, 200, 250, 280, 300, 330}
print("\n字幕正文里的数字：", nums)
check(set(nums) <= allowed, f"字幕数字都在核对过的集合里（多出：{sorted(set(nums) - allowed)}）")
check("锁定" not in body_text, "字幕里没有“锁定”")

# ---------- 4. 画面数据 ----------
NAMES = {"G": "生科院", "C": "32号楼", "E": "北门", "H": "和润楼", "D": "图书馆", "A": "明达楼"}
edges_out = []
for a, b, w in EDGES:
    e = NET_E.get((a, b))
    pts = e["pts"] if e else NET_E[(b, a)]["pts"][::-1]
    road = (e or NET_E[(b, a)])["road"]
    assert tuple(pts[0]) == XY[a] and tuple(pts[-1]) == XY[b]
    edges_out.append(dict(u=a, v=b, w=w, road=road, pts=pts))


def route_pts(seq):
    out = []
    for a, b in zip(seq, seq[1:]):
        e = next(x for x in edges_out if {x["u"], x["v"]} == {a, b})
        p = e["pts"] if e["u"] == a else e["pts"][::-1]
        out.extend(p if not out else p[1:])
    return out


data = dict(
    letters=V, src=SRC, dst=DST,
    verts={v: dict(x=XY[v][0], y=XY[v][1], name=NAMES.get(v)) for v in V},
    edges=edges_out,
    init=dict(dist={v: js(init_dist[v]) for v in V}, path={v: init_path[v] for v in V}),
    rounds=[dict(pick=r["pick"], d=r["d"], cand=r["cand"], ups=r["ups"]) for r in rounds],
    table=dict(cols=COLS, rows=[dict(no=t["no"], cells=t["cells"], pick=t["pick"], d=t["d"], prev=t["prev"],
                                     fresh=t["fresh"], copied=t["copied"]) for t in table_rows]),
    final=dict(dist={v: js(final_dist[v]) for v in V}, path={v: path[v] for v in V}, settled=S),
    route=route, routeLegs=legs, routeTotal=sum(legs), routeExpr=" + ".join(map(str, legs)) + f" = {sum(legs)}",
    alt=all_paths[1][1], altTotal=all_paths[1][0],
    navRoute=route_pts(route), altRoute=route_pts(all_paths[1][1]),
    why=dict(pick="B", settled=[dict(v=v, d=init_dist[v] if v == SRC else next(r["d"] for r in rounds if r["pick"] == v)) for v in settled_before],
             open=[dict(v=v, d=js(why_before[v])) for v in sorted(why_before, key=lambda k: why_before[k])]),
)
check(data["navRoute"][0] == list(XY["G"]) and data["navRoute"][-1] == list(XY["C"]), "导航蓝线 = 迪杰斯特拉路径的道路折线（G 起、C 止）")

# 导航风格底图上的文字（和 导航演示 demo.template.html 的 MAP_LABELS 一样）、手绘图上两栋楼的位置
MAP_LABELS = [
    dict(kind="bld", text="生命科学学院", x=4470, y=2008), dict(kind="bld", text="32号教学楼", x=4028, y=1556),
    dict(kind="bld", text="数字图书馆", x=3812, y=2020), dict(kind="bld", text="明达楼", x=3545, y=1812),
    dict(kind="bld", text="和润楼", x=4846, y=1282), dict(kind="bld", text="北门", x=4203, y=1300),
    dict(kind="poi", text="工学院", x=4150, y=1800), dict(kind="poi", text="30号教学楼", x=4520, y=1450),
    dict(kind="poi", text="创新创业中心", x=3760, y=1458), dict(kind="poi", text="国际学院", x=4040, y=1428),
    dict(kind="poi", text="鹊望亭", x=4492, y=1772), dict(kind="poi", text="安吉园", x=4800, y=1950),
    dict(kind="water", text="德清湖", x=4660, y=1680),
    dict(kind="road", text="明达路", x=4560, y=1537, a=[4500, 1550], b=[4600, 1524]),
    dict(kind="road", text="梁希路", x=4288, y=1735, a=[4290, 1700], b=[4318, 1800]),
    dict(kind="road", text="郑凝路", x=3862, y=1758, a=[3862, 1700], b=[3862, 1800]),
]
HAND = dict(src=[1305, 515], dst=[1205, 280], w=1920, h=942)

# 底图：PNG 贴图 + 楼块多边形
svg_path = NAV / "basemap.svg"
svg = svg_path.read_text(encoding="utf-8")
vb = [float(x) for x in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
buildings = []
try:
    from shapely.geometry import Polygon
    bpath = re.search(r'<path d="([^"]*)" fill="#E9E5DE"', svg).group(1)
    rings = []
    for sub in re.findall(r"M[^M]*", bpath):
        pts = [(float(a), float(b)) for a, b in re.findall(r"(-?\d+(?:\.\d+)?)[ ,](-?\d+(?:\.\d+)?)", sub.replace("L", " L ").replace("M", "")) ]
        pts = [tuple(map(float, p)) for p in re.findall(r"(-?\d+\.?\d*)\s+(-?\d+\.?\d*)", re.sub(r"[MLZ]", " ", sub))] or pts
        if len(pts) >= 3:
            rings.append(Polygon(pts).buffer(0))
    # evenodd：被别的环包住的环是洞
    outers = []
    for i, r in enumerate(rings):
        if not any(j != i and rings[j].contains(r) for j in range(len(rings))):
            outers.append(r)
    for o in outers:
        holes = [r for r in rings if r is not o and o.contains(r)]
        poly = o
        for h in holes:
            poly = poly.difference(h)
        poly = poly.simplify(1.5)
        geoms = [poly] if poly.geom_type == "Polygon" else list(poly.geoms)
        for g in geoms:
            if g.area < 200:
                continue
            buildings.append(dict(outer=[[round(x), round(y)] for x, y in list(g.exterior.coords)[:-1]],
                                  holes=[[[round(x), round(y)] for x, y in list(h.coords)[:-1]] for h in g.interiors]))
except ImportError:
    pass
check(len(buildings) >= 10, f"底图楼块 {len(buildings)} 个")

import fitz  # PyMuPDF：把 SVG 渲染成贴图
OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
doc = fitz.open(stream=svg.encode("utf-8"), filetype="svg")
pix = doc[0].get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
pix.save(str(OUT_PNG))
print(f"  底图贴图 {OUT_PNG.relative_to(ROOT)}：{pix.width}×{pix.height}")

lines = [
    "// 由 scripts/check_numbers.py 生成，勿手改。画面上的数字只从这里取。",
    "/* eslint-disable */",
    f"export const DATA = {json.dumps(data, ensure_ascii=False)} as const;",
    f"export const MAP_LABELS = {json.dumps(MAP_LABELS, ensure_ascii=False)} as const;",
    f"export const HAND = {json.dumps(HAND)} as const;",
    f"export const MAP_VIEWBOX = {json.dumps(vb)} as const;",
    f"export const BUILDINGS: ReadonlyArray<{{ outer: number[][]; holes: number[][][] }}> = {json.dumps(buildings)};",
    "",
]
OUT_TS.write_text("\n".join(lines), encoding="utf-8")
print(f"  写出 {OUT_TS.relative_to(ROOT)}")

# 画面里会出现的全部数字（data 里所有数值，不含坐标）
screen_nums = set()
screen_nums |= {d for d in data["init"]["dist"].values() if d is not None}
for r in rounds:
    screen_nums.add(r["d"])
    for x in r["ups"]:
        screen_nums |= {x["new"], x["w"]} | ({x["old"]} if x["old"] is not None else set())
screen_nums |= set(legs) | {sum(legs)} | {w for *_, w in EDGES}
screen_nums |= {x["d"] for x in data["why"]["settled"]} | {x["d"] for x in data["why"]["open"] if x["d"] is not None}
print("\n画面上会出现的数字：", sorted(screen_nums))

print(f"\n结果：通过 {n_ok} 项，", "全部通过" if not fails else f"{len(fails)} 项失败")
sys.exit(1 if fails else 0)
