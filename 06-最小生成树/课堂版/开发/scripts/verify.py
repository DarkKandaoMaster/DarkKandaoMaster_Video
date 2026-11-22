# 独立核对（Python 自己算，不复用页面的 JS），输出 开发/核对结果.txt：
#   1. 数据：graph.json 的 10 条边 = 从原片高清帧手抄的权值（ref_mst.VIDEO_W）；和教材图 7.16 只差 (v3,v4) 一条；
#      转写里讲到的两个算法过程（Prim 点亮顺序、Kruskal 每条边加不加）和算出来的一致，转写里确实提到了这些端点；
#      第 1 段的树、第 2 段举例的生成树（边权和 24）。
#   2. 算法：暴力枚举 252 个 5 边子集：最小边权和 15，最小生成树正好 2 棵 = 页面的两种结果；
#      页面导出的 Prim（两种选法）每一轮（点亮了谁、每个点离点亮部分多近、横跨的边、最小值、并列、选谁、带哪条边）、
#      Kruskal（两种选法）每一条边（顺序、加不加、成环时的那条路、并列）都和 Python 一致。
#   3. 逐步核对（shoot.py 导出 截图/full3d-check.json、截图/full2d-check.json）：步骤表、每一步屏幕上的每一行字（Python 按 README 的规则独立生成）、
#      每一步结束时的状态（点亮 / 树边 / 右边的"离点亮部分最近" / 横跨边 / 并列 / 不算的那条 3 / 森林 / 边的小牌子 / 成环的路 / 两种结果 / 城市和路）。
#   4. 3D 模式和 2D 模式导出的每一步完全相同。
#   5. 每步屏幕字数（只算标题和说明句子），和 DFS / BFS 课堂版比。
# 用法：python -I verify.py
import sys; sys.stdout.reconfigure(encoding="utf-8")
import json
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref_mst as R  # noqa: E402

DEV = Path(__file__).resolve().parents[1]
SHOT = DEV / "截图"
VIDEO_DIR = DEV.parents[2]
TRANSCRIPT = VIDEO_DIR / "docs" / "参考视频" / "蓝不过海呀-最小生成树" / "最小生成树-转写.txt"
OTHERS = {"DFS": VIDEO_DIR / "03-图的深度优先遍历" / "课堂版" / "开发" / "截图" / "full3d-check.json",
          "BFS": VIDEO_DIR / "04-图的广度优先遍历" / "课堂版" / "开发" / "截图" / "full3d-check.json"}
lines, fails = [], []


def check(name, cond, extra=""):
    s = ("通过" if cond else "失败") + " | " + name + (f" （{extra}）" if extra and not cond else "")
    print(s); lines.append(s)
    if not cond: fails.append(name)


def info(s):
    print("    " + s); lines.append("    " + s)


def head(s):
    print("\n== " + s); lines.append("\n== " + s)


vn = lambda v: f"v{v}"
W = R.W
en = lambda e: f"v{e[0]}–v{e[1]}:{W[e]}"
enl = lambda es: sorted(en(e) for e in es)
ename = lambda e: f"v{e[0]}–v{e[1]}"
N = R.N

# ---------------------------------------------------------------- 1. 数据
head("1. 数据（边权以视频画面为准）")
gw = {R.key(a, b): w for a, b, w in R.EDGES}
check("graph.json 的 10 条边和权值 = 从原片高清帧手抄的一份", gw == R.VIDEO_W and len(R.EDGES) == 10, str(gw))
info("边权表：" + "，".join(f"(v{a},v{b})={w}" for (a, b), w in sorted(R.VIDEO_W.items())))
diff = {e: (R.TEXTBOOK_W[e], R.VIDEO_W[e]) for e in R.VIDEO_W if R.TEXTBOOK_W[e] != R.VIDEO_W[e]}
check("和教材图 7.16 只差一条：(v3,v4) 教材 5 → 视频 4（和 (v3,v6)=4 并列，用来讲不唯一）", diff == {(3, 4): (5, 4)}, str(diff))
tr = TRANSCRIPT.read_text(encoding="utf-8")
PA, PB = R.prim(1), None
pa_order = [vn(v) for v in PA["lit"]]
check("转写的 Prim 过程：v1 → v3 → v4（v4、v6 都是 4，先加 v4）→ v6（2）→ v2（5）→ v5（3），和算出来的一致",
      pa_order == ["v1", "v3", "v4", "v6", "v2", "v5"] and [r["min"] for r in PA["rounds"]] == [1, 4, 2, 5, 3] and PA["rounds"][1]["ties"] == [4, 6],
      str((pa_order, [r["min"] for r in PA["rounds"]])))
check("转写里确实这样讲：「V三最近」「V四和V六…都是四」「先加V四」「这有个二…V六」「只能是五了…V二」「三这条边…V五」",
      all(k in tr for k in ["V三最近", "V四和V六", "都是四", "先加V四", "这有个二", "只能是五了", "V二", "V五"]))
KA = R.kruskal()
seq = [(ename(s["e"]), W[s["e"]], s["ok"]) for s in KA["steps"]]
want = [("v1–v3", 1, True), ("v4–v6", 2, True), ("v2–v5", 3, True), ("v3–v4", 4, True), ("v3–v6", 4, False), ("v1–v4", 5, False), ("v2–v3", 5, True)]
check("转写的 Kruskal 过程：1 加、2（v4,v6）加、3（v2,v5）加、两条 4 先加（v3,v4）、另一条 4（v3,v6）成环不加、5（v1,v4）成环不加、5（v2,v3）加，加满 5 条结束",
      seq == want, str(seq))
check("转写里确实提到这些端点：V四和V六、V二和V五、V三和V四、V三和V六、V一和V四、V二和V三",
      all(k in tr for k in ["V四和V六", "V二和V五", "V三和V四", "V三和V六", "V一和V四", "V二和V三"]))
T = DATA_T = R.DATA["tree"]
tes = [tuple(e) for e in T["edges"]]
check("第 1 段的树：5 个点、4 条边、无环、连通", T["n"] == 5 and len(tes) == 4 and R.is_spanning_tree(tes, 5))
EX = R.example_tree()
check(f"第 2、3 段举例的生成树 {[ename(e) for e in EX]}：5 条边、无环、连通所有点，边权和 {sum(W[e] for e in EX)} = 24",
      R.is_spanning_tree(EX) and sum(W[e] for e in EX) == 24)

# ---------------------------------------------------------------- 2. 算法
head("2. 算法")
ntree, best, msts = R.all_msts()
PB = R.prim(1, prefer=6)
KB = R.kruskal(prefer=(3, 6))
info(f"暴力枚举：C(10,5) = 252 个子集里有 {ntree} 棵生成树，最小边权和 {best}，最小生成树 {len(msts)} 棵：" + "；".join(" ".join(sorted(f"{ename(e)}({W[e]})" for e in t)) for t in msts))
check("最小边权和 = 15，最小生成树正好 2 棵", best == 15 and len(msts) == 2)
TA, TB = frozenset(PA["tree"]), frozenset(PB["tree"])
check("Prim 先选 v4 / 先选 v6 得到的两棵树正好就是那 2 棵，边权和都是 15", {TA, TB} == set(msts) and PA["sum"] == PB["sum"] == 15)
check("Kruskal 先看 v3–v4 / 先看 v3–v6 得到的也是这 2 棵（和 Prim 两种结果一一对应），边权和都是 15",
      frozenset(KA["tree"]) == TA and frozenset(KB["tree"]) == TB and KA["sum"] == KB["sum"] == 15)
check("两棵树只差一条边：v3–v4(4) ↔ v3–v6(4)", (TA - TB, TB - TA) == ({(3, 4)}, {(3, 6)}))
for r_i, r in enumerate(PA["rounds"]):
    info(f"Prim 第 {r_i + 1} 轮：点亮 {' '.join(map(vn, r['lit']))}；离点亮部分最近 " + "，".join(f"{vn(v)} {d[0] if d else '∞'}" for v, d in sorted(r['dist'].items())) +
         f"；最小 {r['min']}{'（并列 ' + '、'.join(map(vn, r['ties'])) + '）' if len(r['ties']) > 1 else ''} → 点亮 {vn(r['pick'])}，带上 {ename(r['edge'])}")
for s in KA["steps"]:
    info(f"Kruskal：{ename(s['e'])}（{W[s['e']]}）" + ("不连通 → 加" if s["ok"] else f"已连通（{'–'.join(map(vn, s['path']))}）→ 不加") + ("（同权 " + "、".join(ename(x) for x in s["tie"]) + " 任选）" if s["tie"] else ""))
TRAP_R = next(i for i, r in enumerate(PA["rounds"]) if r["pick"] == 2)          # 视频在点亮 v2 那一轮专门指出那条 3 不算
tr_r = PA["rounds"][TRAP_R]
TRAP_E = min((R.key(a, b) for a, b, w in R.EDGES if a not in tr_r["lit"] and b not in tr_r["lit"] and w < tr_r["min"]), key=lambda e: W[e])
check(f"第 4 段'这条 3 呢？'：点亮 v2 那一轮，{ename(TRAP_E)}（{W[TRAP_E]}）两头都没点亮，比这一轮的最小值 {tr_r['min']} 还小，所以要专门说'不算'", TRAP_E == (2, 5) and W[TRAP_E] < tr_r["min"])


def prim_export(run):
    return {"start": 1, "sum": run["sum"], "tree": enl(run["tree"]), "rounds": [{
        "lit": [vn(v) for v in r["lit"]], "dist": {vn(v): (d[0] if d else None) for v, d in sorted(r["dist"].items())}, "min": r["min"],
        "ties": [vn(v) for v in r["ties"]], "pick": vn(r["pick"]), "edge": en(r["edge"]), "cross": enl(r["cross"])} for r in run["rounds"]]}


def kru_export(run):
    return {"sum": run["sum"], "tree": enl(run["tree"]), "order": [en(e) for e in run["order"]], "steps": [{
        "e": en(s["e"]), "ok": s["ok"], "path": [vn(v) for v in s["path"]] if s["path"] else None, "tie": enl(s["tie"]) if s["tie"] else None} for s in run["steps"]]}


# ---------------------------------------------------------------- 3. 逐步
SEC_NAMES = ["树", "生成树", "城市修路", "Prim 加点法", "Prim 小结", "Kruskal 加边法", "Kruskal 小结", "小结"]


def prim_plan():
    S = [("intro", {}), ("start", {}), ("dim", {}), ("light0", {})]
    for k, r in enumerate(PA["rounds"]):
        S.append(("ask", {"r": k}))
        if len(r["ties"]) > 1: S.append(("tie", {"r": k}))
        if k == TRAP_R: S.append(("trap", {"r": k}))
        S.append(("light", {"r": k}))
    S.append(("done", {}))
    return S


def kru_plan():
    S = [("intro", {}), ("unplug", {}), ("sort", {})]
    for j, s in enumerate(KA["steps"]):
        if j == 0: S += [("first", {"j": 0}), ("rule", {"j": 0})]
        elif s["tie"]: S.append(("tie", {"j": j}))
        else: S.append(("ask", {"j": j}))
        S.append(("ok" if s["ok"] else "rej", {"j": j}))
    S.append(("done", {}))
    return S


PLAN = []
PLAN += [(1, "intro", n, "", False, {}) for n in range(6)]
PLAN += [(2, "span", n, "", False, {}) for n in range(4)]
PLAN += [(3, "city", n, "", True, {}) for n in range(6)]
PLAN += [(4, "prim", n, m, False, x) for n, (m, x) in enumerate(prim_plan())]
PLAN += [(5, "pcmp", n, "", False, {}) for n in range(4)]
PLAN += [(6, "kru", n, m, False, x) for n, (m, x) in enumerate(kru_plan())]
PLAN += [(7, "kcmp", n, "", False, {}) for n in range(5)]
PLAN += [(8, "end", n, "", False, {}) for n in range(3)]

INTRO_ROWS = ["5 个点，4 条边", "N 个点 → N − 1 条边", "没有环", "看成无向图：连通"]
SUM_ROWS = [["加点法", "加边法"], ["更适合稠密图", "更适合稀疏图"], ["最小生成树可能不唯一，边权和唯一"]]
TIE_R = next(i for i, r in enumerate(PA["rounds"]) if len(r["ties"]) > 1)
KTIE = next(s for s in KA["steps"] if s["tie"])
K_OTHER = next(e for e in KTIE["tie"] if e != KTIE["e"])


def expected_texts(sec, kind, n, m, x):
    if kind == "intro":
        return ["最小生成树"] if n == 0 else (["先回顾：树"] if n == 1 else [INTRO_ROWS[n - 2]])
    if kind == "span":
        ex = [str(W[e]) for e in EX]
        return [["生成树", "从图里摘出一棵树"], ["生成树", f"{N - 1} 条边 = N − 1", "没有环", "连通所有点"],
                [f"边权和 = {sum(W[e] for e in EX)}"], ["最小生成树", "= 边权和最小"]][n]
    if kind == "city":
        return [["顶点 = 城市"], ["边 = 修路的成本"], ["怎么修最省钱？"], ["至少修几条路？"],
                [f"{N - 1} 条 = N − 1", f"花 {sum(W[e] for e in EX)}"], ["路是双向的", "→ 针对无向图"]][n]
    if kind == "prim":
        r = PA["rounds"][x["r"]] if "r" in x else None
        return {"intro": ["Prim 算法", "（普里姆）加点法"], "start": ["从 v1 开始", "任意点都行"], "dim": ["先把图调暗"],
                "light0": ["点亮 v1", "= 已在树里"],
                "ask": ["谁最近？", "看连着点亮部分的边"] if x.get("r") == 0 else ["再找：谁最近？"],
                "tie": [f"{'、'.join(map(vn, r['ties'])) if r else ''} 都是 {r['min'] if r else ''}", "→ 不唯一，任选"],
                "trap": [f"这条 {W[TRAP_E]} 呢？", "没连着点亮部分 → 不算"],
                "light": [(f"先选 {vn(r['pick'])} → 点亮" if len(r["ties"]) > 1 else f"{vn(r['pick'])} 最近 → 点亮") if r else ""],
                "done": ["全部点亮", "→ 最小生成树"]}[m]
    if kind in ("pcmp", "kcmp"):
        if kind == "pcmp":
            t = [f"先选 {vn(PB['rounds'][TIE_R]['pick'])} 呢？", "最小生成树可能不唯一", "以点为核心", "与边数无关"][n]
            out = [t] + (["边是顺带的"] if n == 2 else ["→ 更适合稠密图"] if n == 3 else [])
            la = [vn(PA["rounds"][TIE_R]["pick"]), vn(PB["rounds"][TIE_R]["pick"])]
        else:
            t = [f"先选 {ename(K_OTHER)} 呢？", "最小生成树可能不唯一", "但边权和一定唯一", "以边为核心", "与点数无关"][n]
            out = [t] + (["每条边：加或不加"] if n == 3 else ["→ 更适合稀疏图"] if n == 4 else [])
            la = [ename(KTIE["e"]), ename(K_OTHER)]
        mid = n >= (2 if kind == "pcmp" else 3)       # 第二版：后两步（以点/边为核心、稠密/稀疏图）只留正中一张原图，没有树下面的标签
        if mid: return out
        out += [f"先选 {la[0]}"] + ([f"先选 {la[1]}"] if n >= 1 else [])      # 第二版：两棵树放大到半屏，去掉了左边小的原图
        if kind == "kcmp" and n >= 2: out += [f"边权和 {KA['sum']}", f"边权和 {KB['sum']}"]
        return out
    if kind == "kru":
        s = KA["steps"][x["j"]] if "j" in x else None
        e = s["e"] if s else None
        both = f"{vn(e[0])}、{vn(e[1])}" if e else ""
        if m == "ask":
            t = [f"{both} 连通吗？"]
        else:
            t = {"intro": ["Kruskal 算法", "（克鲁斯卡尔）加边法"], "unplug": ["先把边抽掉"], "sort": ["边：从小到大"],
                 "first": [f"最小的：{W[e] if e else ''}"], "rule": [f"{both} 连通吗？", "连通就行，不必直连"],
                 "tie": [f"两条 {W[e] if e else ''}：任选一条", f"先看 {ename(e) if e else ''}"], "ok": ["不连通 → 加"],
                 "rej": ["已连通 → 不加", "加了就成环"], "done": [f"{N - 1} 条边 = N − 1", "→ 结束"]}[m]
        return t                                       # 第二版：一张大图，不再有"原图 / 生成树"两个标签
    if kind == "end":
        out = ["小结", "Prim", "Kruskal"]
        for k in range(n + 1): out += SUM_ROWS[k]
        return out
    return None


def panel_of(r, extra=None):
    return ["✓" if (v in r["lit"] or v == extra) else (str(r["dist"][v][0]) if r["dist"][v] else "∞") for v in range(1, N + 1)]


def expected_state(kind, n, m, x):
    d = {}
    if kind == "span": d["tree"] = enl(EX) if n <= 2 else []
    if kind == "city": d.update(cities=0 if n == 5 else N, planned=0 if n == 0 else len(R.EDGES), paved=enl(EX) if n == 4 else [], flat=n == 5)
    if kind == "prim":
        r = PA["rounds"][x["r"]] if "r" in x else None
        lit, tree, cross, panel, ring, trap, tie, erased = [], [], [], None, [], None, [], False
        if m == "light0": lit = [1]
        if m in ("ask", "tie", "trap"):
            lit, tree, cross, panel = r["lit"], r["tree"], r["cross"], panel_of(r)
            if m == "tie": ring = r["ties"]; tie = [R.key(r["dist"][v][1], v) for v in r["ties"]]
            if m == "trap": trap = en(TRAP_E)
        if m == "light": lit, tree, panel, ring = r["lit"] + [r["pick"]], r["tree"] + [r["edge"]], panel_of(r, r["pick"]), [r["pick"]]
        if m == "done": lit, tree, panel, erased = PA["lit"], PA["tree"], ["✓"] * N, True
        d.update(lit=[vn(v) for v in sorted(lit)], tree=enl(tree), dim=m not in ("intro", "start"), cross=enl(cross), panel=panel,
                 ring=[vn(v) for v in ring], trap=trap, tie=enl(tie), erased=erased)
    if kind in ("pcmp", "kcmp"):
        A, B = (PA["tree"], PB["tree"]) if kind == "pcmp" else (KA["tree"], KB["tree"])
        d.update(A=enl(A), B=enl(B) if n >= 1 else None, diff=enl([e for e in A if e not in B] + [e for e in B if e not in A]) if n == 1 else [])
    if kind == "kru":
        steps = KA["steps"]
        j = x.get("j", len(steps) if m == "done" else None)
        done = {s["e"]: ("✓" if s["ok"] else "✗") for s in steps[:j]} if j is not None else {}
        cur = []
        forest = []
        path = None
        if m in ("first", "rule", "ask", "ok", "rej"): cur = [steps[j]["e"]]
        if m == "tie": cur = steps[j]["tie"]
        if j is not None: forest = steps[j]["before"] if j < len(steps) else KA["tree"]
        if m == "ok": forest = forest + [steps[j]["e"]]
        if m == "rej": path = [vn(v) for v in steps[j]["path"]]
        chips = None
        if m not in ("intro", "unplug"):
            chips = [f"{W[e]}{done.get(e, '*' if e in cur else ('-' if m == 'done' else ''))}" for e in KA["order"]]
        d.update(forest=enl(forest), cur=enl(cur), chips=chips, path=path, fShown=m != "intro")
    if kind == "end": d["rows"] = SUM_ROWS[:n + 1]
    return d


def check_dumps(tag):
    f = SHOT / f"{tag}-check.json"
    if not f.exists():
        check(f"有 {f.name}（先跑 shoot.py）", False); return None
    D = json.loads(f.read_text(encoding="utf-8"))
    head(f"3. 逐步核对（{tag}，页面模式 = {D['mode']}）")
    check("页面的图 = graph.json = 视频的边权", {R.key(a, b): w for a, b, w in D["G"]["edges"]} == R.VIDEO_W)
    check("页面举例的生成树和边权和（24）一致", D["example"] == enl(EX) and D["exampleSum"] == 24)
    check("页面的 Prim（先选 v4）每一轮都一致：点亮了谁、每个点离点亮部分多近、横跨的边、最小值、并列、点亮谁、带哪条边", D["primA"] == prim_export(PA), str(D["primA"])[:300])
    check("页面的 Prim（先选 v6）每一轮都一致", D["primB"] == prim_export(PB))
    check("页面的 Kruskal（先看 v3–v4）每条边都一致：排序、加不加、成环的那条路、并列", D["kruA"] == kru_export(KA), str(D["kruA"])[:300])
    check("页面的 Kruskal（先看 v3–v6）每条边都一致", D["kruB"] == kru_export(KB))
    check(f"'这条 3 不算'在第 {TRAP_R + 1} 轮、是 {ename(TRAP_E)}", D["trap"] == {"round": TRAP_R, "edge": en(TRAP_E)})
    plan = [[s, k, n, m, d3] for s, k, n, m, d3, _ in PLAN]
    check(f"步骤表一致：一共 {len(PLAN)} 步（段 / 类型 / 段内第几 / 小类 / 是否 3D）", D["steps"] == len(PLAN) and D["plan"] == plan, str([p for p, q in zip(D["plan"], plan) if p != q][:3]))
    ds = D["stepDumps"]
    bad_t, bad_s = [], []
    for d, (s, k, n, m, d3, x) in zip(ds, PLAN):
        if d["texts"] != expected_texts(s, k, n, m, x): bad_t.append((d["idx"], d["texts"], expected_texts(s, k, n, m, x)))
        es = expected_state(k, n, m, x)
        got = {kk: d.get(kk) for kk in es}
        if got != es: bad_s.append((d["idx"], {kk: (got[kk], es[kk]) for kk in es if got[kk] != es[kk]}))
    nl = sum(len(d["texts"]) for d in ds)
    check(f"每一步屏幕上的每一行字（共 {nl} 行）和 Python 按规则生成的完全一致", not bad_t and len(ds) == len(PLAN), str(bad_t[:2]))
    check("每一步结束时的状态（点亮 / 树边 / 离点亮部分最近 / 横跨边 / 并列 / 不算的边 / 森林 / 边的小牌子 / 成环的路 / 两种结果 / 城市和路 / 小结）都一致", not bad_s, str(bad_s[:2]))
    return D


D3 = check_dumps("full3d")
D2 = check_dumps("full2d")

# ---------------------------------------------------------------- 4. 3D / 2D 一样
head("4. 3D 模式和 2D 模式")
if D3 and D2:
    check("页面在 3D 测试里是 3D 模式、在 2D 测试里是 2D 模式", D3["mode"] == "3d" and D2["mode"] == "2d")
    strip = lambda ds: [{k: v for k, v in d.items() if k != "idx"} for d in ds]
    check(f"两种模式步数相同（{len(D3['stepDumps'])} 步），每一步导出的字和状态完全相同", strip(D3["stepDumps"]) == strip(D2["stepDumps"]))
    check("两种模式导出的整套数据完全相同", {k: v for k, v in D3.items() if k not in ("stepDumps", "mode")} == {k: v for k, v in D2.items() if k not in ("stepDumps", "mode")})

# ---------------------------------------------------------------- 5. 字数
head("5. 每步屏幕字数（只算标题和说明句子，不算面板、边权、顶点名字、'原图'这类小标签；空格不算）")
cnt = lambda d: sum(len(re.sub(r"\s", "", t)) for t, r in zip(d["texts"], d["roles"]) if r in ("title", "desc"))
if D3:
    ds = D3["stepDumps"]
    info("段 | 步数 | 平均字数 | 最多")
    for s in range(1, 9):
        nn = [cnt(d) for d in ds if d["sec"] == s]
        info(f"{s} {SEC_NAMES[s - 1]} | {len(nn)} | {sum(nn) / len(nn):.1f} | {max(nn)}")
    tot = [cnt(d) for d in ds]
    info(f"全片 | {len(tot)} | {sum(tot) / len(tot):.1f} | {max(tot)}")
    for k, f in OTHERS.items():
        if f.exists():
            o = json.loads(f.read_text(encoding="utf-8"))["stepDumps"]
            on = [sum(len(re.sub(r"\s", "", t)) for t in d["texts"]) for d in o]
            info(f"参考：{k} 课堂版第三版 {len(on)} 步，平均 {sum(on) / len(on):.1f} 字")
    check(f"全片每步平均不超过 10 字（实际 {sum(tot) / len(tot):.1f}）", sum(tot) / len(tot) <= 10)
    body = [d for d in ds if d["kind"] not in ("end",)]
    two = lambda d: len([r for r in d["roles"] if r in ("title", "desc")])
    over = [(d["idx"], d["texts"]) for d in body if two(d) > 2 and d["kind"] not in ("intro", "span", "pcmp", "kcmp")]
    check("除了第 2 段的三条、小结以外，每一步最多 2 行字（标题 + 一行说明）", not over, str(over[:3]))
    long = [d["texts"][0] for d in ds if len(re.sub(r"\s", "", d["texts"][0])) > 16]
    check("每一步的标题都不超过 16 个字（v 编号算 2 个字）", not long, str(long))
    info("最长的标题：" + max((d["texts"][0] for d in ds), key=lambda t: len(re.sub(r"\s", "", t))))

n = len([l for l in lines if l.startswith(("通过", "失败"))])
(DEV / "核对结果.txt").write_text("\n".join(lines) + "\n\n总结： " + (f"{n} 项全部通过" if not fails else f"{len(fails)} 项失败") + "\n", encoding="utf-8")
print("\n总结：", f"{n} 项全部通过" if not fails else f"{len(fails)} 项失败：" + "；".join(fails))
sys.exit(1 if fails else 0)
