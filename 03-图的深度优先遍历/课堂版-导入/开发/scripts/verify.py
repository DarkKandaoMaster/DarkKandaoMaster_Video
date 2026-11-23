# 独立核对（Python 自己算，不复用页面的 JS），输出 开发/核对结果.txt：
#   1. 数据：graph.json 的 11 条边 = 照老师截图用英文名手抄的边（ref.TEACHER_EDGES）；9 个人、名字都是 2 个字、起点 = 小红（Alice）；
#   2. 算法：页面导出的方式一（按层）顺序 / 每层 / 谁通知谁，方式二（一路到底再回头）顺序 / 每个事件 / 切成的 6 段，"重复通知"的例子，都和 ref.py 一样；
#   3. 逐步核对（shoot.py 导出 截图/full3d-check.json = 3D、截图/full2d-check.json = 强制 2D）：
#      步骤表（段 / 类型 / 版式 / 哪几步 3D）、每一步屏幕上的每一行字（按 README 的规则由 Python 独立生成）、
#      每一步结束时谁收到了（亮着）、谁是深色、彩色的传递线、信封在哪、红圈 / 虚线圈、旗子、名字还是 v1…v9、右边"通知顺序"每一行；
#   4. 3D 和 2D 两种模式导出的每一步完全一样；
#   5. 字数：每步标题 + 说明的字数、最多几行。
# 用法：python -I verify.py
import sys; sys.stdout.reconfigure(encoding="utf-8")
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref as R  # noqa: E402

DEV = Path(__file__).resolve().parents[1]
SHOT = DEV / "截图"
lines, fails = [], []


def check(name, cond, extra=""):
    s = ("通过" if cond else "失败") + " | " + name + (f" （{extra}）" if extra and not cond else "")
    print(s); lines.append(s)
    if not cond: fails.append(name)


def info(s):
    print("    " + s); lines.append("    " + s)


def head(s):
    print("\n== " + s); lines.append("\n== " + s)


NM = R.NAME
nm = lambda v: NM[v]
nl = lambda a: [NM[v] for v in a]

# ---------------------------------------------------------------- 1. 数据
head("1. 数据")
G = json.loads((DEV / "data" / "graph.json").read_text(encoding="utf-8"))
check("9 位同学，编号 1…9", sorted(p["v"] for p in G["people"]) == list(range(1, 10)))
check("名字都是 2 个字、互不相同", all(len(p["name"]) == 2 for p in G["people"]) and len({p["name"] for p in G["people"]}) == 9)
check("英文名和老师截图里的 9 个人一样", {p["en"] for p in G["people"]} == {"Alice", "Vincent", "Will", "Pete", "Bob", "John", "Joseph", "Dom", "Marie"})
check("graph.json 的 11 条边 = 截图上的边（按英文名换成编号后比）", sorted(tuple(sorted(e)) for e in G["edges"]) == R.EDGES and len(G["edges"]) == 11)
check("起点 = 小红（Alice）", G["start"] == R.EN["Alice"] and nm(G["start"]) == "小红")
info("对照：" + "，".join(f"{p['name']}={p['en']}=v{p['v']}" for p in G["people"]))

# ---------------------------------------------------------------- 参考结果
B, D, DUPS = R.B, R.D, R.DUPS
LAYERS = B["layers"]
MAXL = len(LAYERS) - 1
SEGS = D["segs"]                      # [{kind, ev:[(t, v, other)]}]


def replay(upto_seg):
    """按 ref 的事件把方式二放到第 upto_seg 段结束：返回 visited 集合、栈、序列、上一个事件"""
    vis, stack, seq = set(), [], []
    last = None
    for k, s in enumerate(SEGS):
        if k > upto_seg: break
        for e in s["ev"]:
            t, v, o = e
            if t == "visit": vis.add(v); stack.append(v); seq.append(v)
            else: stack.pop()
            last = e
    return vis, stack, seq, last


def seg_info(k):
    vis, stack, seq, last = replay(k)
    if not stack: return dict(final=True, top=None, dead=None, cand=None, vis=vis, stack=stack, seq=seq)
    top = stack[-1]; U = [w for w in R.ADJ[top] if w not in vis]
    return dict(final=False, top=top, dead=top if SEGS[k]["kind"] == "go" and not U else None,
                cand=U[0] if SEGS[k]["kind"] == "back" and U else None, vis=vis, stack=stack, seq=seq)


# ---------------------------------------------------------------- 2. 算法（页面导出 vs Python）
head("2. 两种传法（页面导出 vs Python 独立算）")
C3 = json.loads((SHOT / "full3d-check.json").read_text(encoding="utf-8"))
C2 = json.loads((SHOT / "full2d-check.json").read_text(encoding="utf-8"))
check("页面里的边 = 截图上的边", sorted(tuple(sorted(e)) for e in C3["edges"]) == R.EDGES)
check("页面里的人名 / 英文名对照 = graph.json", [tuple(x) for x in C3["people"]] == [(p["v"], p["name"], p["en"]) for p in G["people"]])
check("方式一 通知顺序一样", C3["bfs"]["order"] == B["order"], f"页面 {nl(C3['bfs']['order'])}")
check("方式一 每一层一样", C3["bfs"]["layers"] == LAYERS)
check("方式一 谁通知谁一样", {int(k): v for k, v in C3["bfs"]["parent"].items()} == B["parent"])
check("方式二 通知顺序一样", C3["dfs"]["seq"] == D["seq"], f"页面 {nl(C3['dfs']['seq'])}")
check("方式二 每个事件（传给谁 / 退回谁 / 结束）一样", [tuple(e) for e in C3["dfs"]["ev"]] == D["ev"])
pseg = [(k, b - a + 1) for k, a, b in C3["dfs"]["segs"]]
check("方式二 切成的段（一路到底 / 回头）一样", pseg == [(s["kind"], len(s["ev"])) for s in SEGS] and len(SEGS) == 6, str(pseg))
check("方式二 谁通知谁一样", {int(k): v for k, v in C3["dfs"]["parent"].items()} == D["parent"])
first_dup = next(((L, w, ss) for L in sorted(DUPS) for w, ss in DUPS[L].items()), None)
check("重复通知的例子一样（第几层、谁、被谁）", C3["dup"] and (C3["dup"]["L"], C3["dup"]["target"], C3["dup"]["senders"]) == first_dup, str(C3["dup"]))
info("方式一：" + " | ".join(f"第 {L} 层 " + " ".join(nl(vs)) for L, vs in enumerate(LAYERS)))
info("方式二：" + " ".join(nl(D["seq"])) + f"（同时在传递链上最多 {D['maxdepth']} 人：{' '.join(nl(D['deep']))}）")
for k, s in enumerate(SEGS):
    info(f"方式二 第 {k + 1} 段 {'一路到底' if s['kind'] == 'go' else '回头'}：" + "，".join((f"传给 {nm(v)}" if t == "visit" else f"{nm(v)} 退回 {nm(o)}" if t == "back" else f"回到 {nm(v)}，结束") for t, v, o in s["ev"]))
info(f"重复通知：每人收到就转给所有好友时，第 {first_dup[0]} 层的 {nm(first_dup[1])} 同时被 {'、'.join(nl(first_dup[2]))} 通知")

# ---------------------------------------------------------------- 3. 步骤表 + 逐步
head("3. 步骤表")
PLAN = ([(1, k, "center", True) for k in ("title", "people", "edges", "got", "ask")]
        + [(2, "bfs", "side", True)] * MAXL + [(3, "dfs", "side", True)] * len(SEGS)
        + [(4, "diff", "dual", True), (4, "dup", "center", True), (4, "flag", "center", True)]
        + [(5, "vertex", "center", True), (5, "trav", "center", True), (5, "names", "dual", True), (5, "today", "text", False)])
got = [(p[0], p[1], p[3], p[4]) for p in C3["plan"]]
check(f"一共 {len(PLAN)} 步（15～22 步之内）", C3["steps"] == len(PLAN) and 15 <= len(PLAN) <= 22, str(C3["steps"]))
check("步骤表（段 / 类型 / 版式 / 是否 3D）一致", got == PLAN, str(got))
secn = {s: sum(1 for p in PLAN if p[0] == s) for s in range(1, 6)}
info("每段步数：" + "，".join(f"第 {s} 段 {n} 步" for s, n in secn.items()))

ALL = set(range(1, 10))


def bfs_tree(L):
    return sorted(f"{nm(B['parent'][v])}-{nm(v)}" for v in B["order"] if 0 < B["layer"][v] <= L)


def dfs_tree(vis):
    return sorted(f"{nm(D['parent'][v])}-{nm(v)}" for v in vis if D["parent"][v])


def expect(i, p):
    """第 i 步（从 0 起）应有的：字、亮着的人、深色的人、传递线、信封、红圈、虚线圈、旗子、名字 / v、通知顺序、第二张图"""
    sec, kind, lay, d3 = p
    E = dict(texts=None, lit=set(), full=set(), tree=[], envs=[], pulses=[], rings=[], flags=set(), labels="name", rows=None, people=9, edges=11, board2=None, board=True)
    if kind == "title": E.update(texts=["一条消息如何传遍全班？"], people=0, edges=0, envs=["（空中）"])
    if kind == "people": E.update(texts=["全班 9 位同学"], edges=0)
    if kind == "edges": E.update(texts=["连线 = 好朋友"])
    if kind in ("got", "ask"):
        E.update(lit={1}, full={1}, envs=["小红"])
        E["texts"] = ["小红 收到一条通知"] if kind == "got" else ["你会怎么传？", "只能传给好朋友"]
    if kind == "bfs":
        L = i - 4
        E["texts"] = ["方式一：先通知所有好友"] if L == 1 else ["再通知好友的好友"] if L == 2 else ["一层层向外扩散"]
        E.update(lit={v for v in B["order"] if B["layer"][v] <= L}, full=set(LAYERS[L]), tree=bfs_tree(L))
        E["rows"] = [["起点" if j == 0 else f"第 {j} 层", nl(LAYERS[j])] for j in range(L + 1)]
    if kind == "dfs":
        k = i - 5 - MAXL
        si = seg_info(k)
        if SEGS[k]["kind"] == "go": E["texts"] = (["方式二：一路传到底"] if k == 0 else ["接着一路传到底"]) + [f"{nm(si['dead'])} 没有新朋友"]
        elif not si["final"]: E["texts"] = [f"回到 {nm(si['top'])}", f"还能传给 {nm(si['cand'])}"]
        else: E["texts"] = ["一路退回 小红", "全班都知道了"]
        E.update(lit=si["vis"], full=set(si["stack"]), tree=dfs_tree(si["vis"]), envs=[nm(si["top"])] if si["top"] else [],
                 pulses=[nm(si["dead"])] if si["dead"] else [], rings=[nm(si["cand"])] if si["cand"] else [])
        rows = []
        for kk, s in enumerate(SEGS):
            if kk > k or s["kind"] != "go": continue
            rows.append(["", nl([v for t, v, o in s["ev"] if t == "visit"])])
        E["rows"] = rows
    if kind in ("diff", "names"):
        E.update(lit=ALL, full={v for v in ALL if B["layer"][v] == 1}, tree=bfs_tree(MAXL))
        dd = {}
        for t, v, o in D["ev"]: pass
        E["board2"] = dict(lit=ALL, tree=dfs_tree(ALL))
        E["texts"] = ["有什么区别？", "方式一", "方式二"] if kind == "diff" else ["两种遍历", "方式一", "广度优先 BFS", "方式二", "深度优先 DFS"]
        if kind == "names": E["labels"] = "v"
    if kind == "dup":
        L, w, ss = first_dup
        E.update(texts=["只通知一次、不遗漏？", f"{nm(w)} 收到 2 次"], lit={v for v in B["order"] if B["layer"][v] < L} | {w}, full=set(ss) | {w},
                 tree=sorted(bfs_tree(L - 1) + [f"{nm(s)}-{nm(w)}" for s in ss]), pulses=[nm(w)])
    if kind == "flag": E.update(texts=["通知过就插旗", "不重复、不遗漏"], lit=ALL, tree=bfs_tree(MAXL), flags=ALL)
    if kind == "vertex": E.update(texts=["同学 → 顶点", "好友关系 → 边"], labels="v")
    if kind == "trav": E.update(texts=["图的遍历", "从一个顶点出发，访遍所有顶点"], lit=ALL, labels="v")
    if kind == "today": E.update(texts=["今天学：图的遍历", "①", "深度优先遍历", "DFS", "②", "广度优先遍历", "BFS"], board=False, labels="v")
    if kind in ("dup", "flag"): pass
    return E


head("4. 逐步核对（3D 和强制 2D 各 21 步）")
for tag, C in (("3D", C3), ("2D", C2)):
    dumps = C["stepDumps"]
    check(f"[{tag}] 导出了 {len(PLAN)} 步", len(dumps) == len(PLAN))
    bad = []
    for i, (p, d) in enumerate(zip(PLAN, dumps)):
        E = expect(i, p)
        where = f"第 {i + 1} 步（{p[1]}）"
        if d["texts"] != E["texts"]: bad.append(f"{where} 字：{d['texts']} ≠ {E['texts']}")
        if d["labels"] != E["labels"]: bad.append(f"{where} 名字 / v：{d['labels']}")
        bd = d["board"]
        if not E["board"]:
            if bd is not None: bad.append(f"{where} 应该没有图")
            continue
        if set(bd["lit"]) != set(nl(E["lit"])): bad.append(f"{where} 亮着的人：{bd['lit']} ≠ {nl(sorted(E['lit']))}")
        full = {k for k, v in bd["state"].items() if v == "full"}
        if p[1] not in ("diff", "names") and full != set(nl(E["full"])): bad.append(f"{where} 深色的人：{sorted(full)} ≠ {nl(sorted(E['full']))}")
        if sorted(bd["tree"]) != sorted(E["tree"]): bad.append(f"{where} 传递线：{sorted(bd['tree'])} ≠ {sorted(E['tree'])}")
        if bd["envs"] != E["envs"]: bad.append(f"{where} 信封：{bd['envs']} ≠ {E['envs']}")
        if bd["pulses"] != E["pulses"]: bad.append(f"{where} 红圈：{bd['pulses']} ≠ {E['pulses']}")
        if bd["rings"] != E["rings"]: bad.append(f"{where} 虚线圈：{bd['rings']} ≠ {E['rings']}")
        if set(bd["flags"]) != set(nl(E["flags"])): bad.append(f"{where} 旗子：{bd['flags']}")
        if bd["people"] != E["people"] or bd["edges"] != E["edges"]: bad.append(f"{where} 人 / 边数：{bd['people']} / {bd['edges']}")
        if E["rows"] is not None and d.get("rows") != E["rows"]: bad.append(f"{where} 通知顺序：{d.get('rows')} ≠ {E['rows']}")
        if E["rows"] is None and d.get("rows"): bad.append(f"{where} 不该有通知顺序")
        if E["board2"]:
            b2 = d["board2"]
            if not b2 or set(b2["lit"]) != set(nl(E["board2"]["lit"])) or sorted(b2["tree"]) != sorted(E["board2"]["tree"]): bad.append(f"{where} 第二张图：{b2}")
        elif d["board2"] is not None: bad.append(f"{where} 不该有第二张图")
    check(f"[{tag}] 每一步的字、亮着的人、深色的人、传递线、信封、红圈、虚线圈、旗子、名字 / v、通知顺序、第二张图都对", not bad, "；".join(bad[:8]))
check("3D 和 2D 两种模式每一步导出完全一样", C3["stepDumps"] == C2["stepDumps"])

# 一步一步打出来（给人看）
for i, (p, d) in enumerate(zip(PLAN, C3["stepDumps"])):
    rows = " / ".join((r[0] + " " if r[0] else "") + " ".join(r[1]) for r in d.get("rows") or [])
    info(f"第 {i + 1:>2} 步 [{p[0]}·{p[1]}] " + " ｜ ".join(d["texts"]) + (f"  〔通知顺序：{rows}〕" if rows else ""))

# ---------------------------------------------------------------- 5. 字数
head("5. 每步屏幕上的字（标题 + 说明；不算图上名字、通知顺序方块、两张图下面的说明）")
cnt = []
for p, d in zip(PLAN, C3["stepDumps"]):
    t = d["texts"]
    main = t[:2] if p[1] not in ("diff", "names", "today") else t[:1]
    cnt.append(sum(len(s.replace(" ", "")) for s in main))
check("每步标题 + 说明最多 2 行", all(len(d["texts"]) <= 2 for p, d in zip(PLAN, C3["stepDumps"]) if p[1] not in ("diff", "names", "today")))
check("每步平均 ≤ 11 字（DFS 课堂版第三版 9.8、BFS 9.9）", sum(cnt) / len(cnt) <= 11, f"{sum(cnt) / len(cnt):.1f}")
info(f"平均每步 {sum(cnt) / len(cnt):.1f} 字，最多一步 {max(cnt)} 字（第 {cnt.index(max(cnt)) + 1} 步）；逐步：{cnt}")

res = "结论：全部通过（%d 项）" % sum(1 for l in lines if l.startswith("通过")) if not fails else f"结论：{len(fails)} 项失败：{fails}"
print("\n" + res)
(DEV / "核对结果.txt").write_text(res + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
sys.exit(1 if fails else 0)
