"""在本机 Edge 的三种窗口下走完全部按键，核对动画与离线加载。"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
HTML = DEV.parent / "迪杰斯特拉算法.html"
FIRST = [0, 5, 7, 9, 30, 36]
TOTAL = 39
lines, failed = [], []


def check(tag, name, passed):
    lines.append(f"{'通过' if passed else '失败'}  [{tag}] {name}")
    if not passed:
        failed.append(f"{tag} {name}")


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    for w, h in ((1920, 1080), (1366, 768), (1280, 1024)):
        for mode in ("3d", "2d"):
            tag = f"{w}×{h} {mode}"
            pg = browser.new_page(viewport={"width": w, "height": h}, offline=True)
            errors, requests = [], []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("request", lambda r: requests.append(r.url))
            file_url = HTML.as_uri() + ("?mode=2d" if mode == "2d" else "")
            pg.goto(file_url)
            pg.wait_for_function("window.__demoReady === true")

            def state():
                return pg.evaluate("window.__demo.state()")

            key = pg.keyboard.press
            finish = lambda: pg.evaluate("window.__demo.finishAnim()")
            click_x, click_y = w * 0.47, h * 0.46
            check(tag, "首页、步数和模式", (state()["idx"], state()["total"], state()["mode"]) == (0, TOTAL, mode))
            key("ArrowRight")
            key("ArrowRight")
            check(tag, "动画播放中再按只播完本步", state()["idx"] == 1)
            key("ArrowRight")
            check(tag, "播完后再按才进入下一步", state()["idx"] == 2)
            key("1")
            forwards = ["Space", "ArrowRight", "ArrowDown", "PageDown", "click", "vertex"]
            actual = []
            for i in range(1, TOTAL):
                finish()
                action = forwards[(i - 1) % len(forwards)]
                if action == "click":
                    pg.mouse.click(click_x, click_y)
                elif action == "vertex":
                    scale = min(w / 1920, h / 1080)
                    pg.mouse.click((w - 1920 * scale) / 2 + 125 * scale, (h - 1080 * scale) / 2 + 545 * scale)
                else:
                    key(action)
                actual.append(state()["idx"])
            check(tag, "空格、右、下、PageDown、左键（含顶点）逐步推进", actual == list(range(1, TOTAL)))
            finish()
            key("Space")
            check(tag, "最后一步保持", state()["idx"] == TOTAL - 1)
            backwards = ["ArrowLeft", "ArrowUp", "PageUp", "right"]
            actual = []
            for i in range(TOTAL - 2, -1, -1):
                action = backwards[i % len(backwards)]
                if action == "right":
                    pg.mouse.click(click_x, click_y, button="right")
                else:
                    key(action)
                actual.append(state()["idx"])
            check(tag, "左、上、PageUp、右键逐步返回", actual == list(range(TOTAL - 2, -1, -1)))
            key("ArrowLeft")
            check(tag, "第一步保持", state()["idx"] == 0)
            actual = []
            for sec in range(1, 7):
                key(str(sec))
                actual.append(state()["idx"])
            check(tag, "数字键 1–6 跳至各段开头", actual == FIRST)
            key("7")
            check(tag, "数字键 7 无动作", state()["idx"] == FIRST[-1])
            key("4")
            key("Enter")
            check(tag, "Enter 到第 4 段末步", state()["idx"] == 29)
            key("r")
            check(tag, "R 回本段首步", state()["idx"] == FIRST[3])
            key("d")
            after_d = state()["mode"]
            key("d")
            check(tag, "D 切换，强制 2D 时保持", after_d == "2d" and state()["mode"] == mode)
            key("f")
            pg.wait_for_function("!!document.fullscreenElement")
            key("f")
            pg.wait_for_function("!document.fullscreenElement")
            check(tag, "F 进入和退出全屏", True)
            prevented = pg.eval_on_selector("#cv", """c => {
                const e = new MouseEvent('contextmenu', {bubbles: true, cancelable: true});
                c.dispatchEvent(e);
                return e.defaultPrevented;
            }""")
            check(tag, "右键菜单被屏蔽", prevented)
            key("1")
            finish()
            key("ArrowRight")
            pg.wait_for_timeout(2350)
            city = state()
            check(tag, "真实时钟播放城市长出动画", city["idx"] == 1 and city["d3"] == (mode == "3d"))
            key("ArrowRight")
            finish()
            key("ArrowRight")
            finish()
            key("ArrowRight")
            pg.wait_for_timeout(2800)
            flat = state()
            check(tag, "真实时钟播放压平动画并回到平面图", flat["idx"] == 4 and not flat["d3"] and flat["mode"] == mode)
            check(tag, "无页面脚本错误", not errors)
            check(tag, "离线运行，全程仅加载本地 HTML", requests == [file_url])
            pg.close()
    browser.close()

result = f"{len(failed)} 项失败" if failed else f"{len(lines)} 项全部通过"
(DEV / "交互测试结果.txt").write_text("\n".join(lines) + f"\n\n总结：{result}\n", encoding="utf-8")
print(result, *failed, sep="\n")
sys.exit(bool(failed))
