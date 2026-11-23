import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
DEV = Path(__file__).resolve().parents[1]
out = DEV.parent / "弗洛伊德算法.html"
template = (DEV / "src" / "floyd.template.html").read_text(encoding="utf-8")
data = json.loads((DEV / "data" / "floyd.json").read_text(encoding="utf-8"))
slot = "/*DATA*/null"
assert template.count(slot) == 1
contents = template.replace(slot, json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c"))
bad = re.findall(r"(?i)\b(?:https?|ftp|wss?)://|\bwww\.|<link\b|\bsrc\s*=|@import|\burl\(|\bfetch\(|XMLHttpRequest|\bimport\(|WebSocket|EventSource|sendBeacon", contents)
assert not bad, f"发现网址或外部资源：{bad}"
out.write_text(contents, encoding="utf-8")
print(f"{out.name}，{out.stat().st_size:,} 字节；通过网址和外部资源检查。")
