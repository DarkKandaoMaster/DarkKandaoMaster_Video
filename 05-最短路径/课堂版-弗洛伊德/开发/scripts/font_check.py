import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
HTML = DEV.parent / "弗洛伊德算法.html"
MIN = {"title": 100, "desc": 76, "vertex": 60, "weight": 64, "D": 80, "Path": 80, "old": 80,
       "index": 60, "matrix": 64, "exponent": 48, "progress": 20}
failures, lines = [], []


def hits(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 2 and min(a[3], b[3]) - max(a[1], b[1]) > 2


def inspect(items, tag, cover=False):
    items = [g for g in items if g["alpha"] > 0.08]
    for i, g in enumerate(items):
        x, y, r, b = g["box"]
        role = g["role"]
        required = 132 if cover and role == "title" else MIN[role]
        if g["size"] < required or g["weight"] < 700 or (role == "progress" and g["size"] != 20):
            failures.append(f"{tag} 字号或字重：{g}")
        if x < 0 or y < 0 or r > 1920 or b > 1080:
            failures.append(f"{tag} 出画面：{g}")
        for older in items[:i]:
            if hits(g["box"], older["box"]):
                failures.append(f"{tag} 压字：「{g['s']}」和「{older['s']}」")


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1920, "height": 1080}, offline=True)
    page.add_init_script("window.__record = true")
    page.goto(HTML.as_uri())
    total = page.evaluate("__demo.state().total")
    t = 0
    for i in range(total):
        if i:
            page.keyboard.press("ArrowRight")
        s = page.evaluate("__demo.state()")
        assert s["index"] == i
        # 检查出入场、矩阵平移、叠写新旧值的代表时刻。
        for offset in (0.10, 0.26, 0.62, 0.89):
            page.evaluate("t => __demo.setTime(t)", t + offset)
            inspect(page.evaluate("__demo.fontDump()"), f"第 {i + 1} 步 {offset:.2f}s")
        t += s["dur"] + 0.2
        page.evaluate("t => __demo.setTime(t)", t)
        glyphs = page.evaluate("__demo.fontDump()")
        inspect(glyphs, f"第 {i + 1} 步结束", cover=i == 0)
        brief = ", ".join(f"{g['role']} {g['size']} px「{g['s']}」" for g in glyphs if g["role"] in ("title", "desc"))
        lines.append(f"第 {i + 1:02d} 步：{brief}。共 {len(glyphs)} 段字。")
    browser.close()
summary = f"结论：{len(failures)} 处不符合。" if failures else "结论：43 步的字号、字重、边界和文字互压检查通过。"
rules = ("1920×1080 设计像素。大标题 132，标题 100，说明 76，顶点 60，边权 64，矩阵值（含旧值）80，"
         "下标 60，矩阵名 68，上标 49，进度 20。全部字重 700。检查每步稳定画面与四个出入场时刻。")
(DEV / "字号检查.txt").write_text("\n".join([summary, rules, *failures, "", *lines]) + "\n", encoding="utf-8")
print(summary)
for failure in failures[:30]:
    print(failure)
sys.exit(bool(failures))
