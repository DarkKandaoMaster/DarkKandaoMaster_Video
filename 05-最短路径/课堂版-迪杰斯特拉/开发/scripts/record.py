"""用本机 Edge 的手动时钟录完整流程并编码为 1080p30 无声 H.264。"""
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
HTML = DEV.parent / "迪杰斯特拉算法.html"
OUT = DEV.parent / "迪杰斯特拉算法-备份.mp4"
FPS = 30
PAUSE = {"open": 2.8, "rule": 2.8, "table": 2.9, "round": 2.45, "path": 2.75, "end": 3.0}
QUESTIONS = {0, 4, 8, 9, 13, 16}


def record(pg, pipe):
    state = lambda: pg.evaluate("window.__demo.state()")
    s = state()
    assert s["mode"] == "3d", s
    time = frames = 0
    marks = []
    for i in range(s["total"]):
        if i:
            pg.keyboard.press("ArrowRight")
        s = state()
        assert s["idx"] == i, (s, i)
        marks.append(f"{frames / FPS:.2f}\t{i + 1}\t{s['sec']}\t{s['n'] + 1}")
        pause = PAUSE[s["kind"]]
        if s["kind"] == "round" and s["n"] in QUESTIONS:
            pause += 0.75
        moving = 1 if i == 0 else round(s["dur"] * FPS) + 1
        hold = round(pause * FPS)
        # 城市提问的绿色脉冲会循环；全段都按实际帧捕获。
        if i == 3:
            moving += hold
            hold = 0
        for _ in range(moving):
            time += 1
            pg.evaluate("t => window.__demo.setTime(t)", time / FPS)
            still = pg.screenshot(type="jpeg", quality=94, timeout=20000)
            pipe.write(still)
        for _ in range(hold):
            pipe.write(still)
        time += hold
        frames += moving + hold
        pg.evaluate("t => window.__demo.setTime(t)", time / FPS)
        print(f"{i + 1:02d}/{s['total']}  {frames / FPS:.2f} 秒", flush=True)
    return marks, frames


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1920, "height": 1080}, offline=True)
    page.add_init_script("window.__classroomCapture = true")
    page.goto(HTML.as_uri())
    page.wait_for_function("window.__demoReady === true")
    with subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(OUT),
    ], stdin=subprocess.PIPE) as ff:
        try:
            marks, frames = record(page, ff.stdin)
        finally:
            ff.stdin.close()
        assert ff.wait() == 0, "ffmpeg 编码失败"
    browser.close()
(DEV / "录屏时间点.txt").write_text("起始秒\t全片步号\t段\t段内步号\n" + "\n".join(marks) + "\n", encoding="utf-8")
print(f"{OUT.name}，{frames} 帧，{frames / FPS:.2f} 秒")
