"""检查逐步截图时 Canvas 实际绘制的文字。"""
import json
import sys
from itertools import combinations
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
shots = json.loads((DEV / "截图" / "full2d-check.json").read_text(encoding="utf-8"))
sizes = {"title": 100, "desc": 76, "vertex": 60, "degree": 60, "cell": 88, "progress": 20}
details, failures = [], []
minima = {}
count = 0
for i, shot in enumerate(shots, 1):
    details.append(f"第 {i} 步（{shot['sec']} · {shot['n']}）")
    items = [item for item in shot["fonts"] if item["alpha"] > 0.05]
    for item in items:
        role, size, weight = item["role"], item["size"], item["weight"]
        need = 132 if i == 1 and role == "title" else sizes[role]
        minima[role] = min(minima.get(role, size), size)
        count += 1
        details.append(f"  {size:>3}px {weight}  {role:<8} {item['s']}")
        if size < need or weight < 700:
            failures.append(f"第 {i} 步 {item['s']} 字号或字重低于要求")
        if not (0 <= item["x0"] < item["x1"] <= 1920 and 0 <= item["y0"] < item["y1"] <= 1080):
            failures.append(f"第 {i} 步 {item['s']} 出画面")
    for a, b in combinations(items, 2):
        overlap_x = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])
        overlap_y = min(a["y1"], b["y1"]) - max(a["y0"], b["y0"])
        if overlap_x > 0 and overlap_y > 0:
            failures.append(f"第 {i} 步「{a['s']}」与「{b['s']}」重叠")

headline = f"{len(shots)} 步，共 {count} 段可见文字（含进度）。" + (
    f"{len(failures)} 处失败。" if failures else "字号和字重达标，文字无越界、无相互重叠。"
)
(DEV / "字号检查.txt").write_text(
    "\n".join([headline, f"各类最小字号 {minima}", *failures, "", *details]) + "\n", encoding="utf-8"
)
print(headline)
if failures:
    print("\n".join(failures))
    sys.exit(1)
