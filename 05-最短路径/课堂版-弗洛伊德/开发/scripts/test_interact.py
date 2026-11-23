import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
HTML = DEV.parent / "弗洛伊德算法.html"
COUNTS = [4, 4, 7, 8, 6, 6, 5, 3]
TOTAL = sum(COUNTS)
lines, failures = [], []


def check(label, success):
    lines.append(("通过" if success else "失败") + " | " + label)
    if not success:
        failures.append(label)


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    for w, h in ((1920, 1080), (1366, 768), (1280, 1024)):
        label = f"{w}×{h}"
        page = browser.new_page(viewport={"width": w, "height": h}, offline=True)
        errors, requests = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.url))
        page.goto(HTML.as_uri())
        idx = lambda: page.evaluate("__demo.state().index")
        finish = lambda: page.evaluate("__demo.finishAnim()")
        fit = page.evaluate("__demo.viewport()")
        scale = min(w / 1920, h / 1080)
        check(f"{label} 首屏、第 1 步与等比居中", idx() == 0 and page.evaluate("__demo.state().total") == TOTAL
              and abs(fit["s"] - scale) < 1e-6 and abs(fit["x"] * 2 + 1920 * scale - w) < 1e-6
              and abs(fit["y"] * 2 + 1080 * scale - h) < 1e-6)
        xy = lambda x, y: (fit["x"] + x * scale, fit["y"] + y * scale)
        finish()
        page.keyboard.press("ArrowRight")
        page.keyboard.press("ArrowRight")
        check(f"{label} 动画未完再按，只放完当前步", idx() == 1)
        page.keyboard.press("ArrowRight")
        check(f"{label} 再按一次才进入下一步", idx() == 2)
        page.keyboard.press("1")
        forwards = ["Space", "ArrowRight", "ArrowDown", "PageDown", None, None]
        forward_ok = []
        for i in range(1, TOTAL + 1):
            finish()
            key = forwards[(i - 1) % len(forwards)]
            if key:
                page.keyboard.press(key)
            else:
                page.mouse.click(*xy(155, 359) if (i - 1) % len(forwards) == 5 else xy(850, 980))
            forward_ok.append(idx() == min(i, TOTAL - 1))
        check(f"{label} 四种前进键与空白、顶点左键走过全部步骤，末尾停住", all(forward_ok))
        backwards = ["ArrowLeft", "ArrowUp", "PageUp", None]
        reverse_ok = []
        for i in range(TOTAL - 2, -2, -1):
            key = backwards[(TOTAL - 2 - i) % len(backwards)]
            if key:
                page.keyboard.press(key)
            else:
                page.mouse.click(*xy(850, 980), button="right")
            reverse_ok.append(idx() == max(i, 0))
        check(f"{label} 三种后退键与右键回到首步，开头停住", all(reverse_ok))
        jumps = []
        for sec, count in enumerate(COUNTS, 1):
            start = sum(COUNTS[:sec - 1])
            page.keyboard.press(str(sec))
            jumps.append(idx() == start)
            page.keyboard.press("Enter")
            jumps.append(idx() == start + count - 1)
            page.keyboard.press("r")
            jumps.append(idx() == start)
        check(f"{label} 数字 1–8、Enter、R 每段都正确", all(jumps))
        page.evaluate("""() => {
            window.__rightEvent = new Event('contextmenu', { cancelable: true });
            document.querySelector('canvas').dispatchEvent(window.__rightEvent);
        }""")
        check(f"{label} 右键菜单已阻止", page.evaluate("__rightEvent.defaultPrevented"))
        page.keyboard.press("f")
        page.wait_for_function("document.fullscreenElement !== null")
        page.keyboard.press("f")
        page.wait_for_function("document.fullscreenElement === null")
        check(f"{label} F 进入和退出全屏", True)
        check(f"{label} 无脚本错误，只请求本地 HTML", not errors and requests == [HTML.as_uri()])
        page.close()
    browser.close()

summary = f"结论：{len(failures)} 项失败。" if failures else "结论：Edge 三种窗口的手动步进、跳段、全屏和离线检查全部通过。"
(DEV / "交互测试结果.txt").write_text(summary + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
print(summary)
for failure in failures:
    print(failure)
sys.exit(bool(failures))
