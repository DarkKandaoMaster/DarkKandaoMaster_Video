"""用本机 Edge 逐步截图，并导出同一帧实际绘制的状态。"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
HTML = DEV.parent / "拓扑排序.html"
OUT = DEV / "截图"
OUT.mkdir(exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(HTML.as_uri())
    page.wait_for_function("window.__demoReady")
    page.evaluate("__demo.useClock()")
    clock = 0
    dumps, cycle = [], []
    for i in range(page.evaluate("__demo.state().total")):
        if i:
            page.keyboard.press("ArrowRight")
        state = page.evaluate("__demo.state()")
        assert state["idx"] == i, state
        if (state["sec"], state["n"]) == (6, 6):
            for label, seconds in (("淡红", 0.10), ("橙色前向", 0.55), ("蓝色回路前", 0.95), ("蓝色回路", 1.35)):
                page.evaluate("t => __demo.setTime(t)", clock + seconds)
                if label != "蓝色回路前":
                    page.screenshot(path=str(OUT / f"环动画-{seconds:.2f}-{label}.png"))
                cycle.append({"seconds": seconds, "arrows": page.evaluate("__demo.dump().arrows")})
        clock += state["dur"] + 0.25
        page.evaluate("t => __demo.setTime(t)", clock)
        page.screenshot(path=str(OUT / f"full2d-{i + 1:02d}-{state['sec']}-{state['n']:02d}.png"))
        dumps.append({"sec": state["sec"], "n": state["n"], **page.evaluate("__demo.dump()")})
    browser.close()
    assert not errors, errors

(OUT / "full2d-check.json").write_text(json.dumps(dumps, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "环动画核对.json").write_text(json.dumps(cycle, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"已截图并导出 {len(dumps)} 步")
