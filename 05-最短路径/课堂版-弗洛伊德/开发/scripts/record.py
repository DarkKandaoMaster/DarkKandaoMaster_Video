import base64
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
HTML = DEV.parent / "弗洛伊德算法.html"
OUT = DEV.parent / "弗洛伊德算法-备份.mp4"
FPS = 30
HOLD_LONG = {2, 19, 20, 21, 26, 28, 31, 32, 38, 43}

def jpeg(page, t):
    encoded = page.evaluate(
        """t => {
            __demo.setTime(t);
            return document.getElementById('cv').toDataURL('image/jpeg', 0.94).split(',')[1];
        }""", t,
    )
    return base64.b64decode(encoded)


cmd = [
    "ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS),
    "-c:v", "mjpeg", "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast",
    "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT),
]
marks = ["起始秒	总步	段	段内步	停留秒"]
frames = 0
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ff, sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1920, "height": 1080}, offline=True)
    page.add_init_script("window.__record = true")
    page.goto(HTML.as_uri())
    for i in range(page.evaluate("__demo.state().total")):
        if i:
            page.keyboard.press("ArrowRight")
        s = page.evaluate("__demo.state()")
        assert s["index"] == i, s
        hold = 3.4 if i + 1 in HOLD_LONG else 2.3
        marks.append(f"{frames / FPS:.3f}	{i + 1}	{s['sec']}	{s['n'] + 1}	{hold:.1f}")
        if i == 0:
            page.evaluate("__demo.finishAnim()")
        else:
            for _ in range(round(s["dur"] * FPS)):
                frames += 1
                ff.stdin.write(jpeg(page, frames / FPS))
        count = round(hold * FPS)
        still = jpeg(page, (frames + 1) / FPS + (0.001 if i else 0))
        for _ in range(count):
            ff.stdin.write(still)
        frames += count
        page.evaluate("t => __demo.setTime(t)", frames / FPS)
        print(f"录完第 {i + 1} 步，累计 {frames / FPS:.1f} 秒", flush=True)
    browser.close()
    ff.stdin.close()
    assert ff.wait() == 0
(DEV / "录屏时间点.txt").write_text("\n".join(marks) + f"\n全片 {frames / FPS:.3f} 秒，{frames} 帧，1920×1080 / 30 fps。\n", encoding="utf-8")
