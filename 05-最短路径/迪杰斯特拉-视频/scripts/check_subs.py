# -*- coding: utf-8 -*-
r"""核对屏幕字幕与定稿 字幕-v2.md 逐字一致，并检查读法版 speak 只改了读法。

    $env:PYTHONIOENCODING="utf-8"
    & D:\Programs\DevEnvironments\Anaconda\anaconda3\envs\myenv\python.exe -I scripts\check_subs.py

1. narration.json 里所有 subs[].text 按顺序拼起来，和 字幕-v2.md 正文（去掉标题行、引用行、换行）逐字比较。
2. 每条 speak 把读法换回去（三十二号楼 → 32号楼）后，要和这一条字幕拼起来的文字完全一样。
3. 每屏字幕的中文字数、at 是否在 speak 里。
4. 画面源码和字幕里不许出现"锁定"二字。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NARR = ROOT / "src" / "dijkstra" / "narration.json"
V2 = ROOT / "字幕-v2.md"
READ_BACK = [("三十二号楼", "32号楼")]   # speak 里的读法 → 屏幕写法

items = json.loads(NARR.read_text(encoding="utf-8"))
lines = [ln.strip() for ln in V2.read_text(encoding="utf-8").splitlines()]
v2 = "".join(ln for ln in lines if ln and not ln.startswith("#") and not ln.startswith(">"))

bad = 0
joined = ""
for it in items:
    one = ""
    for sub in it["subs"]:
        one += sub["text"]
        han = len(re.findall(r"[一-鿿]", sub["text"]))
        flag = "" if han <= 24 else "  <- 超过 24 字"
        bad += han > 24
        if sub["at"] not in it["speak"]:
            print(f"[ERR] {it['id']} 的 at「{sub['at']}」不在 speak 里")
            bad += 1
        if not sub.get("en"):
            print(f"[ERR] {it['id']} 缺英文字幕")
            bad += 1
        print(f"  {it['id']:<5} {han:2d} 字  {sub['text']}{flag}")
    sp = it["speak"]
    for a, b in READ_BACK:
        sp = sp.replace(a, b)
    if sp != one:
        print(f"[ERR] {it['id']} 的 speak（换回写法后）和字幕不一致：\n   speak：{sp}\n   字幕 ：{one}")
        bad += 1
    joined += one

if joined == v2:
    print(f"\n字幕与 字幕-v2.md 逐字一致（{len(v2)} 字符）")
else:
    bad += 1
    n = next((k for k in range(min(len(joined), len(v2))) if joined[k] != v2[k]), min(len(joined), len(v2)))
    print(f"\n[ERR] 第 {n} 个字符起不一致：\n  字幕：…{joined[max(0, n - 15):n + 25]}\n  v2  ：…{v2[max(0, n - 15):n + 25]}")

hits = []
for p in list((ROOT / "src").rglob("*.ts")) + list((ROOT / "src").rglob("*.tsx")) + [NARR]:
    if "锁定" in p.read_text(encoding="utf-8"):
        hits.append(str(p.relative_to(ROOT)))
if hits:
    print(f"[ERR] 这些文件里出现了“锁定”：{hits}")
    bad += 1
else:
    print("src/ 与 narration.json 里没有“锁定”二字")

print("全部通过" if bad == 0 else f"有 {bad} 处问题")
sys.exit(1 if bad else 0)
