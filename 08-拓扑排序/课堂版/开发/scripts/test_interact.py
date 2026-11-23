"""在三种窗口尺寸下用本机 Edge 实测翻页和课堂操作。"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
HTML = (DEV.parent / "拓扑排序.html").as_uri()
FIRST = (0, 5, 7, 10, 23, 29, 36)
results, failures = [], []


def check(label, condition):
    results.append(f"{'通过' if condition else '失败'}  {tag}  {label}")
    if not condition:
        failures.append(f"{tag} {label}")


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    for w, h in ((1920, 1080), (1366, 768), (1280, 1024)):
        tag = f"{w}×{h}"
        page = browser.new_page(viewport={"width": w, "height": h})
        errors, requests = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: requests.append(request.url))
        page.goto(HTML)
        page.wait_for_function("window.__demoReady")
        state = lambda: page.evaluate("__demo.state()")
        press = page.keyboard.press
        finish = lambda: page.evaluate("__demo.finishAnim()")

        def click(x, y, button="left"):
            pos = page.evaluate("([x, y]) => __demo.clientOfStage(x, y)", [x, y])
            page.mouse.click(pos["x"], pos["y"], button=button)

        s = state()
        check("打开在第 1 段第 1 步，共 39 步", (s["idx"], s["sec"], s["n"], s["total"]) == (0, 1, 1, 39))
        finish()
        press("ArrowRight")
        before = state()
        press("PageDown")
        after = state()
        check("动画中下一步先放完当前动画", before["idx"] == after["idx"] == 1 and not before["done"] and after["done"])
        press("ArrowLeft")

        forward = (lambda: press("Space"), lambda: press("ArrowRight"), lambda: press("ArrowDown"),
                   lambda: press("PageDown"), lambda: click(1760, 970), lambda: click(148, 515))
        seen = []
        for i in range(1, 39):
            finish()
            forward[(i - 1) % len(forward)]()
            seen.append(state()["idx"])
        check("空格、右/下箭头、PageDown、点空白和点图交替走完 39 步", seen == list(range(1, 39)))
        finish()
        press("Space")
        check("最后一步继续按，停在最后一步", state()["idx"] == 38)

        back = (lambda: press("ArrowLeft"), lambda: press("ArrowUp"),
                lambda: press("PageUp"), lambda: click(1760, 970, "right"))
        seen = []
        for i in range(37, -1, -1):
            back[i % len(back)]()
            seen.append((state()["idx"], state()["done"]))
        check("左/上箭头、PageUp、右键逐步退回，落在动画结束画面",
              seen == [(i, True) for i in range(37, -1, -1)])
        press("PageUp")
        check("第一步继续退，停在第一步", state()["idx"] == 0)

        jumps = []
        for sec in range(1, 8):
            press(str(sec))
            jumps.append(state()["idx"])
        check("按 1–7 跳到对应段开头", tuple(jumps) == FIRST)
        press("8")
        press("9")
        check("超出段数的数字键保持原步", state()["idx"] == FIRST[-1])
        press("4")
        press("Enter")
        check("第 4 段 Enter 跳到排成一行", state()["idx"] == 22)
        press("6")
        press("Enter")
        check("第 6 段 Enter 跳到判环结论", state()["idx"] == 35)
        press("R")
        check("R 回本段开头", state()["idx"] == FIRST[5])
        page.wait_for_function("__demo.state().done")
        check("真实时钟放完换场，画面是 G2、入度牌齐全",
              page.evaluate("__demo.dump().degrees") == {"a": 0, "e": 2, "c": 2, "d": 1})
        press("F")
        page.wait_for_function("!!document.fullscreenElement")
        press("F")
        page.wait_for_function("!document.fullscreenElement")
        check("F 进入和退出全屏", state()["idx"] == FIRST[5])
        check("右键菜单被屏蔽", page.evaluate("""() => {
          const e = new MouseEvent('contextmenu', {bubbles: true, cancelable: true});
          document.getElementById('cv').dispatchEvent(e);
          return e.defaultPrevented;
        }"""))
        scale = min(w / 1920, h / 1080)
        left, top = (w - 1920 * scale) / 2, (h - 1080 * scale) / 2
        origin = page.evaluate("__demo.clientOfStage(0, 0)")
        corner = page.evaluate("__demo.clientOfStage(1920, 1080)")
        check("1920×1080 画面等比居中",
              all(abs(v - want) < 0.5 for v, want in zip(
                  [origin["x"], origin["y"], corner["x"], corner["y"]], [left, top, w-left, h-top])))
        check(f"无脚本错误 {errors}", not errors)
        check("只读取本地成品，无联网请求", requests == [HTML])
        page.close()
    browser.close()

headline = f"{len(results) - len(failures)}/{len(results)} 项通过。"
(DEV / "交互测试结果.txt").write_text("\n".join([headline, *results]) + "\n", encoding="utf-8")
print(headline)
if failures:
    print("\n".join(failures))
    sys.exit(1)
