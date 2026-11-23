import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")
shot = Path(__file__).resolve().parents[1] / "截图"
files = sorted(shot.glob("2d-??.png"))
for k in range(0, len(files), 4):
    sheet = Image.new("RGB", (1920, 1080), "#E9E4DA")
    draw = ImageDraw.Draw(sheet)
    for j, path in enumerate(files[k:k + 4]):
        with Image.open(path) as frame:
            x, y = (j % 2) * 962, (j // 2) * 542
            sheet.paste(frame.resize((958, 538), Image.Resampling.LANCZOS), (x, y))
        draw.rectangle((x, y, x + 46, y + 18), fill="#555B6B")
        draw.text((x + 5, y + 3), path.stem[-2:], fill="white")
    sheet.save(shot / f"总览-{k // 4 + 1:02d}.png")
print(f"{len(files)} 步，{(len(files) + 3) // 4} 张 2×2 总览。")
