# 交互测试（本机 Edge，真实时钟），1920×1080、1366×768 两种窗口 × 默认（能用 WebGL 就是 3D）/ 强制 2D：
#   打开在第 1 步；动画没放完时按一下 = 先放完（不跳步）；
#   前进：空格 / → / ↓ / PageDown / 左键 轮流用，从第 1 步按到最后一步，最后一步再按不动；
#   后退：← / ↑ / PageUp / 右键 轮流用，一路退回第 1 步，第 1 步再按不动；
#   数字键 1–5 跳到各段开头；Enter = 本段最后一步；R = 本段开头；D 切换 3D / 2D（强制 2D 时只提示）；F 全屏不报错；
#   没有脚本错误；除页面本身（file://）外没有任何网络请求。每种窗口存一张截图。
# 用法：python -I test_interact.py      输出：开发/交互测试结果.txt、开发/截图/交互-*.png
import sys; sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path

from playwright.sync_api import sync_playwright

DEV = Path(__file__).resolve().parents[1]
HTML = DEV.parent / "图的遍历-导入.html"
OUT = DEV / "截图"
TOTAL = 21
SEC_FIRST = {1: 0, 2: 5, 3: 8, 4: 14, 5: 17}
SEC_LAST = {1: 4, 2: 7, 3: 13, 4: 16, 5: 20}
lines, fails = [], []


def check(name, cond, extra=""):
    s = ("通过" if cond else "失败") + " | " + name + (f" （{extra}）" if extra and not cond else "")
    print(s); lines.append(s)
    if not cond: fails.append(name)


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    for vw, vh in ((1920, 1080), (1366, 768)):
        for mode in ("auto", "2d"):
            tag = f"[{vw}×{vh} {'默认' if mode == 'auto' else '强制2D'}]"
            pg = b.new_page(viewport={"width": vw, "height": vh})
            errs, reqs = [], []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("request", lambda r: reqs.append(r.url))
            pg.goto(HTML.as_uri() + ("?mode=2d" if mode == "2d" else ""))
            pg.wait_for_function("window.__demoReady === true", timeout=20000)
            st = lambda: pg.evaluate("window.__demo.state()")
            wait = lambda ms: pg.wait_for_timeout(ms)
            fin = lambda: pg.evaluate("window.__demo.finishAnim()")
            s = st()
            check(f"{tag} 打开是第 1 步、一共 {TOTAL} 步", s["idx"] == 0 and s["total"] == TOTAL, str(s))
            want = "3d" if mode == "auto" else "2d"
            check(f"{tag} 画面模式 = {want}", s["mode"] == want, f"{s['mode']}：{s['reason']}")
            # 动画没放完时按一下 = 先放完
            fin(); pg.keyboard.press("ArrowRight"); wait(150)          # 第 2 步，动画（同学一个个出来）正在放
            pg.keyboard.press("ArrowRight"); wait(60)
            s1 = st()                                                  # 还在第 2 步（只是放完）
            pg.keyboard.press("ArrowRight"); wait(60)
            s2 = st()                                                  # 第 3 步
            check(f"{tag} 动画没放完时按一下只是放完，不跳步", s1["idx"] == 1 and s2["idx"] == 2, f"{s1['idx']} → {s2['idx']}")
            pg.evaluate("window.__demo.goStep(0)")
            # 前进
            keys = ["Space", "ArrowRight", "ArrowDown", "PageDown", "click"]
            ok = True
            for k in range(1, TOTAL):
                fin()
                key = keys[k % len(keys)]
                if key == "click": pg.mouse.click(vw * 0.5, vh * 0.55)
                else: pg.keyboard.press(key)
                wait(40)
                if st()["idx"] != k: ok = False; break
            check(f"{tag} 空格 / → / ↓ / PageDown / 左键 从第 1 步按到第 {TOTAL} 步", ok, str(st()))
            fin(); pg.keyboard.press("ArrowRight"); wait(40)
            check(f"{tag} 最后一步再按不动", st()["idx"] == TOTAL - 1)
            pg.screenshot(path=str(OUT / f"交互-{vw}x{vh}-{want}-最后一步.png"))
            # 后退
            back = ["ArrowLeft", "ArrowUp", "PageUp", "right"]
            ok = True
            for k in range(TOTAL - 2, -1, -1):
                key = back[k % len(back)]
                if key == "right": pg.mouse.click(vw * 0.5, vh * 0.55, button="right")
                else: pg.keyboard.press(key)
                wait(40)
                if st()["idx"] != k: ok = False; break
            check(f"{tag} ← / ↑ / PageUp / 右键 一路退回第 1 步", ok, str(st()))
            pg.keyboard.press("ArrowLeft"); wait(40)
            check(f"{tag} 第 1 步再按 ← 不动", st()["idx"] == 0)
            # 跳段
            ok = all((pg.keyboard.press(str(n)), wait(40), st()["idx"] == SEC_FIRST[n])[-1] for n in range(1, 6))
            check(f"{tag} 数字键 1–5 跳到各段开头", ok)
            pg.keyboard.press("3"); wait(40); pg.keyboard.press("Enter"); wait(40)
            check(f"{tag} 第 3 段按 Enter 跳到本段最后一步（一路退回小红）", st()["idx"] == SEC_LAST[3])
            pg.keyboard.press("r"); wait(40)
            check(f"{tag} R 回到本段开头", st()["idx"] == SEC_FIRST[3])
            pg.keyboard.press("d"); wait(60)
            s = st()
            check(f"{tag} D 切换 3D / 2D", (s["mode"] == ("2d" if want == "3d" else "2d")) and not errs, f"{s['mode']} {errs[:2]}")
            if want == "3d": pg.keyboard.press("d"); wait(60)
            pg.keyboard.press("f"); wait(200)
            check(f"{tag} F 全屏不报错", not errs, str(errs[:2]))
            pg.screenshot(path=str(OUT / f"交互-{vw}x{vh}-{want}-第3段.png"))
            others = [u for u in reqs if not u.startswith("file:")]
            check(f"{tag} 没有脚本错误", not errs, str(errs[:3]))
            check(f"{tag} 除页面本身外没有网络请求", not others and len(reqs) == 1, str(reqs))
            pg.close()
    b.close()

res = f"结论：全部通过（{len(lines)} 项）" if not fails else f"结论：{len(fails)} 项失败"
print(res)
(DEV / "交互测试结果.txt").write_text(res + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
sys.exit(1 if fails else 0)
