import json
import re
import sys
from math import inf
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ref_floyd import V, W, COMPARISONS, brute, floyd, trace

DEV = Path(__file__).resolve().parents[1]
VIDEO = DEV.parents[2] / "docs" / "参考视频" / "蓝不过海呀-最短路径"
page = json.loads((DEV / "截图" / "2d-check.json").read_text(encoding="utf-8"))

# 直接按用户给出的分步表抄录，独立于页面数据。
BRIEF = """弗洛伊德算法|（Floyd）
任意两点|之间的最短路径
迪杰斯特拉|只求一个起点出发
弗洛伊德|每一对都求出来
用邻接矩阵存图
13 = 0 → 2 的边
∞ = 2 → 1 没有边
对角线 = 0|自己到自己
一句话|依次把每个点当中间点
一句话|依次把每个点当中间点|去更新最短路径
D：最短路径长度|一开始 = 邻接矩阵
Path：存前一个点|终点前面那个点
对角线：−1|自己到自己不用走
有边：填起点|0 → 1 有边，填 0
没边：填 −1|2 → 1
中间点 0|i → 0 → j 更近吗？
0 行、0 列不用改|经过 0 到 0，还是原路
对角线也不用改
只剩 2 格
1 → 0 → 2|10 + 13 = 23，不比 4 小
2 → 0 → 1|5 + 6 = 11，比 ∞ 小
Path 跟着改|看后半段 0 → 1：0
前一个点|不一定是中间点
中间点 1|i → 1 → j 更近吗？
1 行、1 列、对角线|都不用改
只剩 2 格
0 → 1 → 2|6 + 4 = 10，比 13 小
Path 跟着改|看后半段 1 → 2：1
2 → 1 → 0|11 + 10 = 21，不比 5 小
中间点 2|i → 2 → j 更近吗？
2 行、2 列、对角线|都不用改
0 → 2 → 1|10 + 11 = 21，不比 6 小
1 → 2 → 0|4 + 5 = 9，比 10 小
Path 跟着改|看后半段 2 → 0：2
每个点都当过了|→ 结束
1 到 0 怎么走？|D 里是 9
Path[1][0] = 2|0 的前一个点是 2
Path[1][2] = 1|2 的前一个点是 1
1 → 2 → 0|4 + 5 = 9
从终点倒着推|推回起点就是整条路
小结|依次把每个点当中间点
小结|依次把每个点当中间点|i → k → j 更近就改
D 存长度|Path 存前一个点""".splitlines()
lines, failures = [], []


def check(label, success, details=""):
    lines.append(("通过" if success else "失败") + " | " + label + (f" | {details}" if details else ""))
    if not success:
        failures.append(label)


def printable(v):
    return "∞" if v == inf else "−1" if v == -1 else str(v)


def serial(m):
    return [[None if v == inf else v for v in row] for row in m]


def edge_list(route):
    return [f"{a}-{b}" for a, b in zip(route, route[1:])]


check("页面图的 5 条有向边和原片一致", len(page["edges"]) == len(W) and {(a, b): w for a, b, w in page["edges"]} == W)
transcript = (VIDEO / "Floyd-转写.txt").read_text(encoding="utf-8")
for phrase in ("依次将每个点作为中间点", "终点的前驱点", "不一定是中间点", "下标零这一行和下标零这一列", "倒着推"):
    check(f"转写原句「{phrase}」", phrase in transcript)

stages = floyd()
check("D(−1)、Path(−1) 九格", [page["initialD"], page["initialP"]] == [serial(m) for m in stages[0]])
for k, (d, p) in enumerate(stages, -1):
    matching = all((d[i][j], trace(p, i, j)) == brute(i, j, k) for i in V for j in V)
    check(f"k={k} 的全部距离和倒推路径与简单路径枚举一致", matching)
    if k < 0:
        continue
    round_data = page["rounds"][k]
    check(f"D({k})、Path({k}) 上一轮与本轮九格逐格一致",
          [round_data["beforeD"], round_data["beforeP"], round_data["d"], round_data["p"]] ==
          [serial(m) for m in (*stages[k], d, p)])
    prior_d, prior_p = stages[k]
    cells = [(i, j) for i in V for j in V if i != j and k not in (i, j)]
    check(f"第 {k} 轮排除本行、本列、对角线后只剩两格",
          cells == [(t["i"], t["j"]) for t in round_data["tests"]])
    for (i, j, a, b, old), test in zip(COMPARISONS[k], round_data["tests"], strict=True):
        ad, bd, update = a + b, (None if old == inf else old), a + b < old
        legs = [edge_list(trace(prior_p, i, k)), edge_list(trace(prior_p, k, j))]
        expected = dict(i=i, j=j, a=a, b=b, old=bd, sum=ad, update=update, legs=legs)
        check(f"{i}→{k}→{j}：{a} + {b} = {ad}，原值 {printable(old)}，" + ("改" if update else "保持"),
              (prior_d[i][k], prior_d[k][j], prior_d[i][j]) == (a, b, old) and expected == test
              and d[i][j] == min(old, ad) and p[i][j] == (prior_p[k][j] if update else prior_p[i][j]))

final_d, final_p = stages[-1]
for i in V:
    for j in V:
        if i == j:
            continue
        path = trace(final_p, i, j)
        length = sum(W[e] for e in zip(path, path[1:]))
        check(f"倒推 {i}→{j} 得 {'→'.join(map(str, path))}，长度 {length}", (length, path) == brute(i, j, 2))
check("读路径示例 1→0 得 1→2→0，长度 9", trace(final_p, 1, 0) == (1, 2, 0) and final_d[1][0] == 9)

counts = [4, 4, 7, 8, 6, 6, 5, 3]
positions = [(sec, n) for sec, cap in enumerate(counts, 1) for n in range(cap)]
check("8 段 43 步，段内顺序一致", [(s["sec"], s["n"]) for s in page["steps"]] == positions)
one_step = {
    3: dict(nodes=[0], graphEdges=["0-1", "1-2"]),
    6: dict(dOrange=[[0, 2]], graphEdges=["0-2"]),
    7: dict(dOrange=[[2, 1]], nodes=[2, 1]),
    8: dict(diagonal="D"), 13: dict(diagonal="Path"),
    15: dict(pOrange=[[2, 1]], nodes=[2, 1]),
    19: dict(candidates=[[1, 2], [2, 1]]), 23: dict(pOrange=[[2, 1]]),
    26: dict(candidates=[[0, 2], [2, 0]]),
    36: dict(dOrange=[[1, 0]]),
    37: dict(pOrange=[[1, 0]], graphEdges=["2-0"]),
    38: dict(pOrange=[[1, 2]], graphEdges=["1-2", "2-0"]),
    39: dict(graphEdges=["1-2", "2-0"]), 40: dict(graphEdges=["1-2", "2-0"]),
}
compare_steps = [[20, 21], [27, 29], [32, 33]]
update_steps = [21, 27, 33]
for count, (s, text) in enumerate(zip(page["steps"], BRIEF, strict=True), 1):
    glyphs = [g for g in s["glyphs"] if g["alpha"] > 0.9]
    texts = [g["s"] for g in glyphs if g["role"] in ("title", "desc")]
    check(f"第 {count:02d} 步标题和说明逐字一致", texts == text.split("|"))
    d0, p0 = stages[0]
    d = d0 if 5 <= count <= 15 else None
    p = None
    named = 11 <= count <= 40
    k = None
    expected = dict(dBlue=[], dOrange=[], pBlue=[], pOrange=[], graphEdges=[], nodes=[], candidates=[],
                    oldD=[], oldP=[], cross=False, diagonal=None)
    if 12 <= count <= 15:
        p = [[p0[i][j] if (i == j and count >= 13) or ((i, j) in W and count >= 14)
              or count == 15 else None for j in V] for i in V]
    if 16 <= count <= 34:
        k = s["sec"] - 4
        up = update_steps[k]
        d, p = stages[k]
        if count >= up:
            d = stages[k + 1][0]
        if count > up:
            p = stages[k + 1][1]
        i, j = next((i, j) for i, j, a, b, old in COMPARISONS[k] if a + b < old)
        if count >= up:
            expected["oldD"] = [[i, j, serial(stages[k][0])[i][j]]]
        if count > up:
            expected["oldP"] = [[i, j, stages[k][1][i][j]]]
        expected.update(nodes=[k], cross=count not in (16, 24, 30),
                        diagonal=None if count in (16, 17, 24, 30) else "both")
        if count in compare_steps[k]:
            test_i, test_j, *_ = COMPARISONS[k][compare_steps[k].index(count)]
            prior = stages[k][1]
            route = edge_list(trace(prior, test_i, k)) + edge_list(trace(prior, k, test_j))
            expected.update(dBlue=[[test_i, k], [k, test_j]], dOrange=[[test_i, test_j]],
                            graphEdges=list(dict.fromkeys(route)))
        if count == up + 1:
            prior = stages[k][1]
            route = edge_list(trace(prior, i, k)) + edge_list(trace(prior, k, j))
            expected.update(pBlue=[[k, j]], pOrange=[[i, j]], graphEdges=route)
    if 35 <= count <= 40:
        k, d, p = 2, final_d, final_p
    expected.update(one_step.get(count, {}))
    matrices_ok = True
    for role, matrix in (("D", d), ("Path", p)):
        drawn = {tuple(g["cell"]): g["s"] for g in glyphs if g["role"] == role}
        want = {} if matrix is None else {(i, j): printable(matrix[i][j]) for i in V for j in V if matrix[i][j] is not None}
        matrices_ok &= drawn == want
    exps = [g["s"] for g in glyphs if g["role"] == "exponent"]
    labels = [g["s"] for g in glyphs if g["role"] == "matrix"]
    expect_names = (["D"] + (["Path"] if p is not None else [])) if named else []
    matrices_ok &= labels == expect_names and exps == [f"({printable(k if k is not None else -1)})"] * len(expect_names)
    check(f"第 {count:02d} 步两个矩阵的可见格、矩阵名和上标吻合", matrices_ok)
    check(f"第 {count:02d} 步高亮、略过带与保留的旧值吻合", all(s[key] == value for key, value in expected.items()))

han = sum(len(re.findall(r"[\u3400-\u9fff]", text)) for text in BRIEF)
characters = sum(len(re.sub(r"[\s|]", "", text)) for text in BRIEF)
lines.append(f"字量（标题和说明）：汉字 {han} 个，平均 {han / len(BRIEF):.2f} 字；含算式、字母和标点共 {characters} 个非空白字符，平均 {characters / len(BRIEF):.2f}。")
summary = f"结论：{len(failures)} 项失败。" if failures else "结论：图数据、算法、43 步屏幕文字和逐步状态全部通过。"
(DEV / "核对结果.txt").write_text(summary + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
print(summary)
for failure in failures:
    print(failure)
sys.exit(bool(failures))
