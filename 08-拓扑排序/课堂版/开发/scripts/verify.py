"""按任务分步表、原片和独立参考算法核对页面截图状态。"""
import json
import re
import runpy
import sys
from math import hypot
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
ref = runpy.run_path(str(Path(__file__).with_name("ref_topo.py")))
G1, G2 = ref["G1"], ref["G2"]
data = json.loads((DEV / "data" / "graph.json").read_text(encoding="utf-8"))
shots = json.loads((DEV / "截图" / "full2d-check.json").read_text(encoding="utf-8"))
transcript = (DEV.parents[2] / "docs" / "参考视频" / "蓝不过海呀-拓扑排序" / "拓扑排序-转写.txt").read_text(encoding="utf-8")
lines, failures = [], []


def check(label, condition, detail=""):
    lines.append(f"{'通过' if condition else '失败'}  {label}" + (f"  {detail}" if detail else ""))
    if not condition:
        failures.append(label)


for name, (vertices, edges) in (("G1", G1), ("G2", G2)):
    check(f"{name} 顶点及有向边与原片一致",
          set(data[name]["pos"]) == set(vertices) and set(data[name]["edges"]) == set(edges)
          and len(data[name]["edges"]) == len(edges),
          " ".join(f"{u}→{v}" for u, v in edges))

A, B, C = "aebcd", "abecd", "abced"
kahn = ref["kahn"]
check("G1 暴力枚举全部 120 个排列，只得到指定的 3 种拓扑序列",
      ref["permutations_in_order"](G1) == {A, B, C}, f"{A} / {B} / {C}")
check("独立 Kahn 算法按三种零入度选择均能排完 G1",
      [kahn(G1, p) for p in (A, B, C)] == [(p, {}) for p in (A, B, C)])
check("G2 删 a 后停住，e、c、d 入度都为 1；暴力枚举 24 个排列无法排完",
      kahn(G2, "aecd") == ("a", {"e": 1, "c": 1, "d": 1}) and not ref["permutations_in_order"](G2))
check("G2 剩余边恰为有向环 e→c→d→e",
      {e for e in G2[1] if "a" not in e} == {"ec", "cd", "de"})

phrases = [
    "每次咱们都选入度为零的点", "它可能不唯一", r"可以有[^。\n]{0,20}三个序列",
    "没有入度为零的点", "判断一个图里面有没有环",
]
for phrase in phrases:
    match = re.search(phrase, transcript)
    check(f"转写含「{phrase}」", bool(match), match[0] if match else "")

brief = """拓扑排序
不是比大小|是排先后顺序
a → e|a 在 e 前面
b → c → d|b 在 d 前面
所有点排成一行|谁先谁后不能乱

有向无环图|有向：才有先后
有向无环图|有向：才有先后|无环：后面再看

入度|= 指向它的箭头数
一句话|每次选入度为 0 的点
一句话|每次选入度为 0 的点|删掉它和它的出边

谁的入度是 0？
a → 选中
删掉 a 和出边
e、b 都是 0|→ 选哪个都行
先选 e
删掉 e 和出边
b → 选中
删掉 b 和出边
c → 选中
删掉 c 和出边
d → 选中
排完了|a e b c d
排成一行看看|箭头全朝右

回到这里|先选 b 呢？
选 b，删掉
e、c 都是 0|→ 又能二选一
先选 e|a b e c d
先选 c|a b c e d
一共 3 种|拓扑序列可能不唯一

如果有环呢？
e → c → d → e|转了一圈
先选 a，删掉
入度为 0 的点？|没有了
卡住了|排不下去
e 在 c 前面？|c 也能到 e
排不完 = 有环|→ 能用来判断有环

小结|每次选入度为 0 的点
小结|每次选入度为 0 的点|删掉它和它的出边
序列可能不唯一|排不完 = 有环"""
sections = [[line.split("|") for line in part.splitlines()] for part in brief.split("\n\n")]

snapshots = ref["snapshots"]
main = list(snapshots(G1, A))
alt = list(snapshots(G1, B))
cyclic = list(snapshots(G2, "a"))
blank = ([], [], {})


def graph(snap, badges=True, *rows, slots=5):
    vertices, edges, degrees = snap
    cells = [[row[i:i+1] for i in range(slots)] for row in rows]
    return vertices, edges, degrees if badges else {}, cells


expected = [
    [graph(main[0], False)] * 5,
    [graph(main[0], False)] * 2,
    [graph(main[0])] * 3,
    [
        graph(main[0], True, ""), graph(main[0], True, "a"),
        graph(main[1], True, "a"), graph(main[1], True, "a"),
        graph(main[1], True, "ae"), graph(main[2], True, "ae"),
        graph(main[2], True, "aeb"), graph(main[3], True, "aeb"),
        graph(main[3], True, "aebc"), graph(main[4], True, "aebc"),
        graph(main[5], True, A), graph(main[5], True, A),
        graph(main[0], False),
    ],
    [
        graph(alt[1], True, "a"), graph(alt[2], True, "ab"),
        graph(alt[2], True, "ab"), graph(alt[5], True, B),
        graph(alt[5], True, B, C), graph(alt[5], True, A, B, C),
    ],
    [graph(cyclic[0])] * 2 + [graph(cyclic[1], True, "a", slots=4)] * 5,
    [graph(blank, False)] * 3,
]
check("共 7 段 39 步", len(shots) == 39 and [len(s) for s in sections] == [5, 2, 3, 13, 6, 7, 3])
highlight = {
    (1, 3): {"edges": {"ae"}}, (1, 4): {"edges": {"bc", "cd"}},
    (4, 2): {"selected": {"a"}}, (4, 4): {"ties": {"e", "b"}},
    (4, 5): {"selected": {"e"}}, (4, 7): {"selected": {"b"}}, (4, 9): {"selected": {"c"}},
    (5, 3): {"ties": {"e", "c"}}, (6, 4): {"redBadges": {"e", "c", "d"}},
}
bad_focus = []
offset = 0
for sec, (words, states) in enumerate(zip(sections, expected, strict=True), 1):
    for n, (text, (vertices, edges, degrees, rows)) in enumerate(zip(words, states, strict=True), 1):
        shot = shots[offset]
        displayed = [word["s"] for word in shot["fonts"] if word["role"] in ("title", "desc")]
        state = (shot["vertices"], shot["edges"], shot["degrees"], shot["rows"])
        check(f"{sec} · {n:02d} 屏幕文案与分步表逐字一致", (shot["sec"], shot["n"], displayed) == (sec, n, text),
              " / ".join(displayed))
        check(f"{sec} · {n:02d} 剩余点、边、入度牌及所有序列格与参考一致",
              (set(state[0]), set(state[1]), state[2], state[3]) == (set(vertices), set(edges), degrees, rows),
              f"点 {' '.join(state[0]) or '—'}；边 {' '.join(state[1]) or '—'}；牌 {state[2]}；格 {state[3]}")
        focused = highlight.get((sec, n), {}).copy()
        if sec == 6 and n >= 2:
            focused["cycle"] = {"ec", "cd", "de"}
        actual_focus = {key: set(values) for key, values in shot["focus"].items() if values}
        if actual_focus != focused:
            bad_focus.append(f"{sec} · {n}")
        offset += 1
check("39 步的路径高亮、橙色选点、并列提示、环边及红色牌均与分步表一致",
      not bad_focus, "；".join(bad_focus))


def segment_distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def arrow_distance(p, arrow):
    a, b = arrow["points"][0], arrow["points"][-1]
    assert arrow["points"] == [a, a, b, b], "带入度牌时应为直边"
    head = arrow["head"]
    sides = list(zip(head, head[1:] + head[:1]))
    cross = [(v[0] - u[0]) * (p[1] - u[1]) - (v[1] - u[1]) * (p[0] - u[0]) for u, v in sides]
    inside = min(cross) >= 0 or max(cross) <= 0
    head_distance = 0 if inside else min(segment_distance(p, u, v) for u, v in sides)
    return min(head_distance, segment_distance(p, a, b) - arrow["width"] / 2)


def frame(sec, n):
    return next(shot for shot in shots if (shot["sec"], shot["n"]) == (sec, n))


# 两帧保留各图全部点边，G2 的环用最粗线宽。牌半径按闪圈最大外沿计。
for name, shot in (("G1", frame(3, 1)), ("G2", frame(6, 2))):
    a_badge = shot["badges"]["a"]["center"]
    a_vertex = data[name]["pos"]["a"]
    check(f"{name} 的 a 牌在顶点左上方", a_badge[0] < a_vertex[0] and a_badge[1] < a_vertex[1])
    distance, vertex, edge = min(
        (arrow_distance(badge["center"], arrow) - badge["radius"], vertex, edge)
        for vertex, badge in shot["badges"].items() for edge, arrow in shot["arrows"].items()
    )
    check(f"{name} 每块入度牌距所有边线和箭头至少 8 px", distance >= 8,
          f"最小净距 {distance:.2f} px（{vertex} 牌 / {'→'.join(edge)}）")

cycle = json.loads((DEV / "截图" / "环动画核对.json").read_text(encoding="utf-8"))
pale, orange, blue, red = ("#e6b3ae", 5), ("#c64b09", 8), ("#2166b1", 8), ("#be3030", 8)


def cycle_styles(arrows):
    return [(arrows[edge]["color"], arrows[edge]["width"]) for edge in ("ec", "cd", "de")]


check("第 6 段第 6 步先淡红，再加粗橙色 e→c，约 0.8 秒后同时加粗蓝色 c→d、d→e",
      [(item["seconds"], cycle_styles(item["arrows"])) for item in cycle] == [
          (0.10, [pale, pale, pale]), (0.55, [orange, pale, pale]),
          (0.95, [orange, pale, pale]), (1.35, [orange, blue, blue]),
      ] and cycle_styles(frame(6, 6)["arrows"]) == [orange, blue, blue])
check("第 6 段第 7 步恢复三条粗红边", cycle_styles(frame(6, 7)["arrows"]) == [red, red, red])

texts = [step for section in sections for step in section]
char_count = sum(len("".join(line.split())) for step in texts for line in step)
check("标题和说明平均不超过 10 字（含标点，空格除外）",
      char_count / len(texts) <= 10, f"{char_count} 字，平均 {char_count / len(texts):.2f}")
check("每步最多两行说明", all(len(step) <= 3 for step in texts))

headline = f"{len(lines) - len(failures)}/{len(lines)} 项通过。"
(DEV / "核对结果.txt").write_text("\n".join([headline, *lines]) + "\n", encoding="utf-8")
print(headline)
if failures:
    print("\n".join(failures))
    sys.exit(1)
