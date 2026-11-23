# 字号检查（和 DFS / BFS 课堂版第三版同一个做法）：页面里每画一段字都会记下"实际像素字号 / 字重 / 用途 / 位置"（window.__demo.fontDump()），
# 这里在 3D 和强制 2D 两种模式下把每一步放到动画结束，逐段检查：
#   - 首屏标题 132px，其余标题 100px，说明 76px，顶点名 60px，边权 64px；
#   - 表格距离 72–80px，前驱 ≥ 56px，表头和行名 ≥ 60px，进度 20px，所有字重 ≥ 700；
#   - 没有字出画面（1920×1080）；没有两段字互相压住（外框相交）。
# 输出：开发/字号检查.txt（结论 + 每一步每一段字的字号和字重）。用法：python -I font_check.py
import sys; sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path

from playwright.sync_api import sync_playwright

DEV = Path(__file__).resolve().parents[1]
HTML = DEV.parent / "迪杰斯特拉算法.html"
EXACT = {"title": 100, "desc": 76, "weight": 64, "vname": 60, "toast": 60, "progress": 20}
lines, bad = [], []


def boxes_hit(a, b):
    ax0, ax1, ay0, ay1 = a["x"], a["x"] + a["w"], a["y"] - 0.42 * a["h"], a["y"] + 0.42 * a["h"]
    bx0, bx1, by0, by1 = b["x"], b["x"] + b["w"], b["y"] - 0.42 * b["h"], b["y"] + 0.42 * b["h"]
    return min(ax1, bx1) - max(ax0, bx0) > 3 and min(ay1, by1) - max(ay0, by0) > 3


with sync_playwright() as p:
    br = p.chromium.launch(channel="msedge", headless=True)
    for mode in ("3d", "2d"):
        pg = br.new_page(viewport={"width": 1920, "height": 1080})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.add_init_script("window.__classroomCapture = true")
        pg.goto(HTML.as_uri() + ("?mode=2d" if mode == "2d" else ""))
        pg.wait_for_function("window.__demoReady === true", timeout=20000)
        total = pg.evaluate("window.__demo.state().total")
        T = 1.0
        nsz, smin = 0, {}
        for i in range(total):
            pg.evaluate(f"window.__demo.goStep({i})"); T += 0.5; pg.evaluate(f"window.__demo.setTime({T})")
            st = pg.evaluate("window.__demo.state()")
            T += st["dur"] + 3.0; pg.evaluate(f"window.__demo.setTime({T})")
            items = [d for d in pg.evaluate("window.__demo.fontDump()") if d["alpha"] > 0.05]
            tag = f"[{mode}] 第 {i + 1} 步（第 {st['sec']} 段第 {st['n'] + 1} 步）"
            lines.append(f"\n{tag}")
            vis = [d for d in items if d["role"] != "progress"]
            for d in items:
                lines.append(f"    {d['size']:>5}px {d['weight']}  {d['role']:<6} {d['s']}")
                nsz += 1
                role, size = d["role"], d["size"]
                smin[role] = min(smin.get(role, 999), size)
                if i == 0 and role == "title": valid = size == 132
                elif role in EXACT: valid = size == EXACT[role]
                elif role == "cell": valid = 72 <= size <= 80
                else: valid = size >= (56 if role == "via" else 60)
                if not valid: bad.append(f"{tag} 字号 {size} 不符合 {role} 要求：{d['s']}")
                if d["weight"] < 700: bad.append(f"{tag} 字重 {d['weight']}：{d['s']}")
                if d["x"] < -2 or d["x"] + d["w"] > 1922 or d["y"] - d["h"] / 2 < -2 or d["y"] + d["h"] / 2 > 1082:
                    bad.append(f"{tag} 出画面：{d['s']}（x {d['x']}..{d['x'] + d['w']}，y {d['y']}）")
            for a in range(len(vis)):
                for b in range(a + 1, len(vis)):
                    same = vis[a]["s"] == vis[b]["s"] and abs(vis[a]["x"] - vis[b]["x"]) < 3 and abs(vis[a]["y"] - vis[b]["y"]) < 3   # 同一段字原地重画，不算压字
                    if not same and vis[a]["alpha"] > 0.3 and vis[b]["alpha"] > 0.3 and boxes_hit(vis[a], vis[b]):
                        bad.append(f"{tag} 字压字：「{vis[a]['s']}」({vis[a]['x']},{vis[a]['y']}) 和「{vis[b]['s']}」({vis[b]['x']},{vis[b]['y']})")
        pg.evaluate("window.__demo.goStep(0)")
        pg.keyboard.press("d")
        toasts = [d for d in pg.evaluate("window.__demo.fontDump()") if d["role"] == "toast"]
        if len(toasts) != 1:
            bad.append(f"[{mode}] D 键没有显示一条模式提示")
        else:
            tip = toasts[0]
            nsz += 1
            smin["toast"] = tip["size"]
            lines.append(f"[{mode}] D 键提示 {tip['size']}px {tip['weight']}  {tip['s']}")
            if tip["size"] != 60 or tip["weight"] < 700 or tip["x"] < 0 or tip["x"] + tip["w"] > 1920:
                bad.append(f"[{mode}] 模式提示字号、字重或位置不符合：{tip}")
        head = f"[{mode}] {total} 步，检查了 {nsz} 段字；各类最小字号：" + "，".join(f"{k} {v}px" for k, v in sorted(smin.items()))
        print(head); lines.insert(0, head)
        if errs: bad.append(f"[{mode}] 脚本错误：{errs[:3]}")
        pg.close()
    br.close()

rule = "规则：标题 100px（首屏 132px），说明 76px，顶点 60px，边权 64px，距离 72–80px，前驱 ≥ 56px，表头和行名 ≥ 60px，进度 20px，字重 ≥ 700；不出画面；字不压字。"
res = "结论：全部符合" if not bad else f"结论：{len(bad)} 处不符合"
out = [rule, res] + [f"  {b}" for b in bad] + [""] + lines
(DEV / "字号检查.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(res)
for b in bad[:60]: print("  " + b)
sys.exit(1 if bad else 0)
