"""将数据内联，生成单文件课堂 HTML。"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
html = (DEV / "src" / "topo.template.html").read_text(encoding="utf-8")
for name in ("graph", "steps"):
    marker = f"/*{name.upper()}*/null"
    data = json.loads((DEV / "data" / f"{name}.json").read_text(encoding="utf-8"))
    assert html.count(marker) == 1, marker
    html = html.replace(marker, json.dumps(data, ensure_ascii=False, separators=(",", ":")))

assert not re.search(r"(?i)\b(?:https?|ftp|wss?|file)://|\bwww\.", html), "发现网址"
assert not re.search(
    r"(?i)<link\b|\bsrc\s*=|@import|\burl\s*\(|\bfetch\s*\(|XMLHttpRequest|"
    r"\bimport\s*\(|WebSocket|EventSource|sendBeacon", html
), "发现外部资源引用"
out = DEV.parent / "拓扑排序.html"
out.write_text(html, encoding="utf-8")
print(f"{out.name} · {out.stat().st_size:,} 字节 · 无网址、无外部资源")
