"""用本机 Edge 逐帧录制，静止时复用画面，输出无声 H.264。"""
import base64
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
HTML = DEV.parent / "拓扑排序.html"
OUT = DEV.parent / "拓扑排序-备份.mp4"
FPS = 30
INTERACTION = {(4, 1), (4, 4), (5, 1), (5, 3), (6, 4)}
marks = ["起始秒\t全片步\t段\t段内步\t停留至（秒）"]
frame = 0

command = [
    "ffmpeg", "-n", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
    "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
    "-movflags", "+faststart", str(OUT),
]
assert not OUT.exists(), f"请先将现有录屏移到待删除目录：{OUT}"
with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder, sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    page.goto(HTML.as_uri())
    page.wait_for_function("window.__demoReady")
    page.evaluate("__demo.useClock()")
    for i in range(page.evaluate("__demo.state().total")):
        if i:
            page.keyboard.press("ArrowRight")
        s = page.evaluate("__demo.state()")
        assert s["idx"] == i, s
        length = round(s["dur"] * FPS)
        rest = round((3.2 if (s["sec"], s["n"]) in INTERACTION else 2.6) * FPS)
        marks.append(f"{frame / FPS:.2f}\t{i + 1}\t{s['sec']}\t{s['n']}\t{(frame + length + rest) / FPS:.2f}")
        for start in range(1, length + 1, 12):
            times = [(frame + k) / FPS for k in range(start, min(length + 1, start + 12))]
            images = page.evaluate("""times => times.map(t => {
              __demo.setTime(t);
              return document.getElementById('cv').toDataURL('image/jpeg', 0.95).split(',')[1];
            })""", times)
            for data in images:
                jpeg = base64.b64decode(data)
                encoder.stdin.write(jpeg)
        # 跨过浮点舍入误差，停在严格结束后的同一帧。
        page.evaluate("t => __demo.setTime(t)", (frame + length + rest) / FPS)
        for _ in range(rest):
            encoder.stdin.write(jpeg)
        frame += length + rest
        print(f"{i + 1:02d}/39 · {frame / FPS:.1f}s", flush=True)
    browser.close()
    encoder.stdin.close()
    assert encoder.wait() == 0, "ffmpeg 编码失败"

(DEV / "录屏时间点.txt").write_text("\n".join(marks) + "\n", encoding="utf-8")
print(f"{OUT.name} · {frame} 帧 · {frame / FPS:.1f} 秒")
