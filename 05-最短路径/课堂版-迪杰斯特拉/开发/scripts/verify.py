"""核对本地原片、参考算法和 shoot.py 导出的两种模式。"""
import json
import runpy
import sys
from collections import Counter
from copy import deepcopy
from math import inf
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
REF = runpy.run_path(str(Path(__file__).with_name("ref_dijkstra.py")))
VERTICES, VIDEO_EDGES = REF["VERTICES"], REF["VIDEO_EDGES"]
TARGETS = VERTICES[1:]
ORDER, DIST, VIA, ROUNDS = REF["reference"]()
lines = []
failures = []


def check(label, passed, details=""):
    lines.append(("通过  " if passed else "失败  ") + label + (f" — {details}" if details else ""))
    if not passed:
        failures.append(label)


# 逐字转录任务分步表。使用另一份文本，避免拿页面输入来验证页面输出。
TEXT = """迪杰斯特拉算法|（Dijkstra）
顶点 = 城市
边 = 单行道|数字 = 路程
从 a 出发|到每座城最少走多远？
单源最短路径|一个起点 → 其余所有点

一句话|每次选离 a 最近的点
一句话|每次选离 a 最近的点|然后更新

a 是起点|不用求
5 个点 → 5 轮|每轮定下一个点

第 1 轮|a 直接连着谁？
b 2，c 5
d、e、f 连不上|→ 写 ∞
最近：b|→ 定下 b
第 2 轮|经过 b 会更近吗？
c：2 + 1 = 3|比 5 小 → 改
d：2 + 3 = 5|比 ∞ 小 → 改
最近：c|→ 定下 c
第 3 轮|经过 c 会更近吗？
d：3 + 3 = 6|比 5 大 → 不改
e：3 + 4 = 7|比 ∞ 小 → 改
f：3 + 1 = 4|比 ∞ 小 → 改
最近：f|→ 定下 f
第 4 轮|经过 f 会更近吗？
f 没有出边|→ 照抄，不用改
最近：d|→ 定下 d
第 5 轮|经过 d 会更近吗？
f 已经定下|→ 不用管
e：5 + 1 = 6|比 7 小 → 改
最近：e|→ 定下 e
全部定下|→ 结束

a 到 e 怎么走？
e 的前一个点：d
d 的前一个点：b
b 的前一个点：a
a → b → d → e|2 + 3 + 1 = 6
a → b → c → f|2 + 1 + 1 = 4

小结|选最近的 → 定下
小结|选最近的 → 定下|经过它 → 更新别的点
橙色格子|= a 到它的最短路径"""
EXPECTED = [(sec, n, s.split("|")) for sec, part in enumerate(TEXT.split("\n\n"), 1)
            for n, s in enumerate(part.splitlines())]


def cell(value=None, **props):
    return {"value": "∞" if value == inf else value, **props}


def expected_states():
    table = [[cell() for _ in TARGETS] for _ in TARGETS]
    lit, tree = [], []
    row, active = None, []
    plans = [
        ("begin", "ab ac", "unreachable", "pick"),
        ("begin", "bc", "bd", "pick"),
        ("begin", "cd", "ce", "cf", "pick"),
        ("begin", "pulse", "pick"),
        ("begin", "df", "de", "pick"),
    ]
    algorithm = []
    for r, (ref, plan) in enumerate(zip(ROUNDS, plans)):
        for event in plan:
            rejected, vertex_pulse = [], None
            if event == "begin":
                if r == 0:
                    lit = ["a"]
                row, active = r, list(ref["changes"])
                if r > 0:
                    table[r] = [cell(ref["before"].get(v)) for v in TARGETS]
            elif event == "unreachable":
                for j, v in enumerate(TARGETS):
                    if ref["after"][v] == inf:
                        table[r][j] = cell(inf, changed=True)
            elif event == "pick":
                pick, via = ref["pick"], ref["via"]
                actual_values = [c["value"] for c in table[r]]
                assert actual_values == [cell(ref["after"].get(v))["value"] for v in TARGETS]
                table[r][TARGETS.index(pick)].update(pick=True, via=via)
                lit.append(pick)
                tree.append(via + pick)
            elif event == "pulse":
                vertex_pulse = ref["from"]
            else:
                for edge in event.split():
                    change = ref["changes"][edge]
                    if change["status"] == "skip":
                        active.remove(edge)
                    elif change["status"] == "reject":
                        rejected.append(edge)
                    else:
                        table[r][TARGETS.index(change["v"])] = cell(change["candidate"], changed=True)
            algorithm.append({
                "row": row, "rows": deepcopy(table), "lit": lit.copy(), "tree": tree.copy(),
                "active": active.copy(), "rejected": rejected, "vertexPulse": vertex_pulse,
            })
    paths = [[], ["de"], ["bd", "de"], ["ab", "bd", "de"], ["ab", "bd", "de"], ["ab", "bc", "cf"]]
    focus = [[], ["e"], ["e", "d"], ["e", "d", "b"], [], []]
    for sec, n, _ in EXPECTED:
        s = {
            "start": (sec == 1 and n == 4) or sec in (2, 3),
            "cover": (sec, n) == (1, 0), "dim": sec >= 4,
            "table": (sec, n) == (3, 1) or sec >= 4, "erased": sec == 6 or (sec, n) == (4, 20),
            "row": None, "rows": [[cell() for _ in TARGETS] for _ in TARGETS],
            "lit": [], "tree": [], "active": [], "rejected": [], "path": [],
            "vertexPulse": None, "cellPulse": None, "viaFocus": [], "flash": (sec, n) == (6, 2),
        }
        if sec == 4 and n < len(algorithm):
            s.update(algorithm[n])
        elif sec >= 4:
            s.update(rows=table, lit=lit, tree=tree)
        if sec == 5:
            s.update(path=paths[n], viaFocus=focus[n], cellPulse=["e", "d", "b", None, None, None][n],
                     tree=[], lit=[list(v) for v in ("ae", "aed", "aebd", "aebd", "aebd", "afbc")][n])
        yield s


def expected_labels(sec, n, state):
    labels = [("vname", v) for v in VERTICES]
    if (sec, n) != (1, 1):
        labels += [("weight", str(w)) for a, b, w in VIDEO_EDGES if not state["erased"] or a + b in state["tree"]]
    if (sec, n) == (1, 3):
        labels += [("question", "?")] * 5
    if state["start"]:
        labels.append(("label", "起点"))
    if state["table"]:
        labels += [("tableLabel", v) for v in TARGETS]
        for i, row in enumerate(state["rows"], 1):
            labels.append(("tableLabel", f"第{i}轮"))
            for c in row:
                if c["value"] is not None:
                    labels.append(("cell", str(c["value"])))
                if c.get("via"):
                    labels.append(("via", c["via"]))
    return labels


data = json.loads((DEV / "data" / "graph.json").read_text(encoding="utf-8"))
check("10 条有向边、边权和起点与原片 00:25 高清帧一致",
      data["vertices"] == list(VERTICES) and data["start"] == "a" and [tuple(e[:3]) for e in data["edges"]] == VIDEO_EDGES)
transcript = (DEV.parents[2] / "docs" / "参考视频" / "蓝不过海呀-最短路径" / "Dijkstra-转写.txt").read_text(encoding="utf-8")
for phrase in ("每一次都选距离A最近的点然后去做更新", "不用更新", "到不了其他点", "F已经确定了"):
    check(f"本地转写含「{phrase}」", phrase in transcript)
check("五轮唯一最小值依次为 b、c、f、d、e",
      ORDER == list("abcfde") and all(r["ties"] == [r["pick"]] for r in ROUNDS))
check("结果 b2 c3 d5 e6 f4，前驱 a b b d c",
      [DIST[v] for v in TARGETS] == [2, 3, 5, 6, 4] and [VIA[v] for v in TARGETS] == list("abbdc"))
for v in TARGETS:
    routes = REF["all_simple_paths"](v)
    best = routes[0][0]
    shortest = [p for d, p in routes if d == best]
    check(f"暴力穷举 a 到 {v} 的 {len(routes)} 条简单路径", len(shortest) == 1 and
          best == DIST[v] and shortest[0][-2] == VIA[v], f"{' → '.join(shortest[0])}，{best}")
check("第 3 轮 d 的候选为 6 > 5，保留 5",
      ROUNDS[2]["changes"]["cd"]["status"] == "reject" and ROUNDS[2]["changes"]["cd"]["candidate"] == 6
      and ROUNDS[2]["before"]["d"] == ROUNDS[2]["after"]["d"] == 5)
check("第 4 轮无出边无更新，第 5 轮 f 已定下、e 改为 6",
      not ROUNDS[3]["changes"] and ROUNDS[3]["before"] == ROUNDS[3]["after"]
      and ROUNDS[4]["changes"]["df"]["status"] == "skip" and ROUNDS[4]["after"]["e"] == 6)

dumps = []
for tag in ("full3d", "full2d"):
    dump = json.loads((DEV / "截图" / f"{tag}-check.json").read_text(encoding="utf-8"))
    steps = dump.pop("stepDumps")
    dump.pop("mode")
    ref_rounds = [{k: v for k, v in r.items() if k not in ("before", "after")} for r in ROUNDS]
    check(f"{tag} 页面算法的边、轮次、候选距离、选择、前驱均一致",
          dump == dict(edges=[list(e) for e in VIDEO_EDGES], order=ORDER, dist=DIST, via=VIA, rounds=ref_rounds))
    check(f"{tag} 39 步逐字与任务一致", [(d["sec"], d["n"], d["texts"]) for d in steps] == EXPECTED)
    state_bad, labels_bad, blue_bad, path_bad = [], [], [], []
    for i, (actual, (sec, n, _), state) in enumerate(zip(steps, EXPECTED, expected_states()), 1):
        if actual["state"] != state:
            state_bad.append((i, [k for k in state if state[k] != actual["state"].get(k)]))
        expected = expected_labels(sec, n, state)
        if Counter(map(tuple, actual["labels"])) != Counter(expected):
            labels_bad.append(i)
        # 表格实际绘制的数字和前驱按行列比较，重复数字也按该行顺序读回。
        roles = {"tableLabel", "cell", "via"}
        if [tuple(x) for x in actual["labels"] if x[0] in roles] != [x for x in expected if x[0] in roles]:
            if i not in labels_bad:
                labels_bad.append(i)
        if sec >= 4:
            kind = {4: "round", 5: "path", 6: "end"}[sec]
            with Image.open(DEV / "截图" / f"{tag}-{i - 1:02d}-{sec}{kind}{n}.png") as image:
                blue = {(r, j) for r in range(5) for j in range(5)
                        if image.getpixel((1138 + 150 * j, 488 + 105 * r))[:3] == (226, 240, 252)}
            expected_blue = {(r, j) for r, row in enumerate(state["rows"]) for j, c in enumerate(row)
                             if r == state["row"] and c.get("changed") and not c.get("pick")}
            if blue != expected_blue:
                blue_bad.append((i, sorted(blue), sorted(expected_blue)))
        if sec >= 5:
            orange = set(state["path"] if sec == 5 else state["tree"])
            expected_edges = {
                a + b: (dict(c="#E8590C", a=1, w=11 if sec == 5 else 8) if a + b in orange
                        else dict(c="#CFC8BA", a=0.53 if sec == 5 else 0, w=5))
                for a, b, _ in VIDEO_EDGES
            }
            if actual["edges"] != expected_edges or set(actual["state"]["lit"]) != set(state["lit"]):
                path_bad.append(i)
    check(f"{tag} 39 步的每格、点边高亮、路径、脉冲状态一致", not state_bad and len(steps) == 39, str(state_bad) if state_bad else "")
    check(f"{tag} 表格逐格的可见文字、前驱、其他图上标签一致", not labels_bad, str(labels_bad) if labels_bad else "")
    check(f"{tag} 第 4–6 段截图逐格检查淡蓝底，只标当前轮写入或改值的未定格", not blue_bad, str(blue_bad) if blue_bad else "")
    check(f"{tag} 第 5–6 段逐步核对橙点、橙边及线宽、其余边调暗或隐去", not path_bad, str(path_bad) if path_bad else "")
    want_3d = [2, 3, 4] if tag == "full3d" else []
    check(f"{tag} 稳定画面的 3D 步号为 {want_3d}", [i for i, s in enumerate(steps, 1) if s.pop("canvas3d")] == want_3d)
    dumps.append(steps)
check("3D、2D 两套 39 步的标题说明、图上文字、表格及状态一致", dumps[0] == dumps[1])

counts = ["".join(s) for _, _, s in EXPECTED]
words = sum(ch.isalnum() for s in counts for ch in s)
chars = sum(not ch.isspace() for s in counts for ch in s)
check("标题及说明平均 ≤ 10 字，只有两处说明占两行",
      words / 39 <= 10 and [i for i, (_, _, ss) in enumerate(EXPECTED, 1) if len(ss) > 2] == [7, 38],
      f"汉字、字母、数字共 {words}，平均 {words / 39:.2f}；按先例含标点和数学符号的非空白字符计 {chars}，平均 {chars / 39:.2f}。保留任务给定原文")
result = f"{len(failures)} 项失败" if failures else f"{len(lines)} 项全部通过"
(DEV / "核对结果.txt").write_text("\n".join(lines) + f"\n\n总结：{result}\n", encoding="utf-8")
print(result, *failures, sep="\n")
sys.exit(bool(failures))
