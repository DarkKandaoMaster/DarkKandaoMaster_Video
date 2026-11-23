import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
HTML = DEV.parent / "弗洛伊德算法.html"
SHOT = DEV / "截图"
SHOT.mkdir(exist_ok=True)

dumps = []
with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1920, "height": 1080}, offline=True)
    page.add_init_script("window.__record = true")
    errors, requests = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: requests.append(r.url))
    page.goto(HTML.as_uri())
    time = 0
    for i in range(page.evaluate("__demo.state().total")):
        if i:
            page.keyboard.press("ArrowRight")
        state = page.evaluate("__demo.state()")
        assert state["index"] == i, state
        time += state["dur"] + 0.3
        page.evaluate("t => __demo.setTime(t)", time)
        page.screenshot(path=str(SHOT / f"2d-{i + 1:02d}.png"))
        dumps.append(json.loads(page.evaluate("JSON.stringify({...__demo.state(), ...__demo.stepDump(), glyphs: __demo.fontDump()})")))
    result = json.loads(page.evaluate("JSON.stringify(__demo.exportCheck())"))
    browser.close()
assert not errors and requests == [HTML.as_uri()], (errors, requests)
result["steps"] = dumps
(SHOT / "2d-check.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
print(f"{len(dumps)} 张步骤截图，离线运行，只加载本地 HTML。")
