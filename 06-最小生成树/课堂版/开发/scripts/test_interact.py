# 交互回归测试（本机 Edge，channel="msedge"，真实时钟），在 1920×1080、1366×768、1280×1024 三种窗口下各跑两遍：
#   默认（能用 WebGL 就是 3D）和强制 2D（网址带 ?mode=2d）。每一遍：
#   打开在第 1 步；动画没放完时按一下 = 先放完（不跳步）；
#   前进：空格 / → / ↓ / PageDown / 左键点空白处 / 左键点顶点 轮流用，从第 1 步一直按到最后一步，每步检查走到了哪一步；最后一步再按不动；
#   后退：← / ↑ / PageUp / 右键 轮流用，一路退回第 1 步；第 1 步再按 ← 不动；
#   数字键 1–8 跳到各段开头（9 没有用）；Enter = 跳到本段最后一步（第 4 段 → "全部点亮"，第 6 段 → "5 条边 = N − 1"）；R = 回到本段开头；
#   D 切换 3D / 2D（强制 2D 时按 D 只提示、不报错）；F 全屏不报错；屏蔽右键菜单；
#   第 3 段（3D 城市）用真实时钟放完"楼长出来"和"压平成图"两步，不报错、没掉回 2D；
#   没有脚本错误，页面除了自己（file://）以外没有发出任何网络请求。
# 用法：python -I test_interact.py      输出：开发/交互测试结果.txt、开发/截图/交互-*.png
import sys; sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref_mst as R  # noqa: E402

DEV = Path(__file__).resolve().parents[1]
HTML = DEV.parent / "最小生成树.html"
OUT = DEV / "截图"
lines, fails = [], []
PA, KA = R.prim(1), R.kruskal()
PRIM_N = 4 + sum(2 + (len(r["ties"]) > 1) + (r["pick"] == 2) for r in PA["rounds"]) + 1      # 起步 4 步 + 每轮"找 / 点亮"（并列、"这条 3 呢"各多一步）+ 全部点亮
KRU_N = 3 + sum(2 + (j == 0) for j, s in enumerate(KA["steps"])) + 1                         # 起步 3 步 + 每条边"看 / 判"（第一条多一步讲规则）+ 结束
SEC_N = [6, 4, 6, PRIM_N, 4, KRU_N, 5, 3]
TOTAL = sum(SEC_N)
FIRST = [sum(SEC_N[:k]) for k in range(8)]


def check(name, cond, extra=""):
    s = ("通过" if cond else "失败") + " | " + name + (f" （{extra}）" if extra and not cond else "")
    print(s); lines.append(s)
    if not cond: fails.append(name)


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    for vw, vh in ((1920, 1080), (1366, 768), (1280, 1024)):
        for mode in ("auto", "2d"):
            tag = f"[{vw}×{vh} {'默认' if mode == 'auto' else '强制2D'}]"
            pg = b.new_page(viewport={"width": vw, "height": vh})
            errs, reqs = [], []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("request", lambda r: reqs.append(r.url))
            pg.goto(HTML.as_uri() + ("?mode=2d" if mode == "2d" else ""))
            pg.wait_for_function("window.__demoReady === true", timeout=20000)
            st = lambda: pg.evaluate("window.__demo.state()")
            client = lambda x, y: tuple(pg.evaluate(f"window.__demo.clientOfStage({x},{y})").values())
            wait = lambda ms: pg.wait_for_timeout(ms)
            fin = lambda: pg.evaluate("window.__demo.finishAnim()")

            s = st(); total = s["total"]
            check(f"{tag} 打开是第 1 段第 1 步", (s["idx"], s["sec"]) == (0, 1), str(s))
            check(f"{tag} 一共 {TOTAL} 步（各段 {SEC_N}）", total == TOTAL, str(total))
            want = "3d" if mode == "auto" else "2d"
            check(f"{tag} 画面模式 = {want}", s["mode"] == want, f"{s['mode']}：{s['reason']}")
            # ---- 动画没放完时按一下 = 先放完 ----
            wait(400); pg.keyboard.press("ArrowRight"); wait(60); pg.keyboard.press("ArrowRight"); wait(60); s = st()
            check(f"{tag} 动画没放完时再按一下：先放完，不跳步", s["idx"] == 1, str(s))
            pg.keyboard.press("ArrowLeft"); wait(100)
            check(f"{tag} ← 回到第 1 步", st()["idx"] == 0)
            # ---- 一路前进 ----
            ways = ["Space", "ArrowRight", "ArrowDown", "PageDown", "click", "vertex"]
            bad = []
            for k in range(1, total):
                fin(); w = ways[k % len(ways)]
                if w == "click":
                    pg.mouse.click(*client(1880, 990)); wait(60)          # 右下角空白处
                elif w == "vertex":
                    q = pg.evaluate("window.__demo.vertexStage(3)"); pg.mouse.click(*client(q["x"], q["y"])); wait(60)   # 点顶点也只是下一步
                else:
                    pg.keyboard.press(w); wait(60)
                s = st()
                if s["idx"] != k: bad.append((k, w, s["idx"]))
                if vw != 1920 and k in (3, 12, 14, 22, 28, 34, 44, 50, 58, 63):
                    wait(int(s["dur"] * 1000) + 500); pg.screenshot(path=str(OUT / f"交互-{vw}x{vh}-{mode}-{k:02d}-{s['sec']}{s['kind']}{s['n']}.png"))
            check(f"{tag} 空格 / → / ↓ / PageDown / 左键（空白处、顶点上）：从第 1 步按到第 {total} 步，每步都对", not bad, str(bad[:5]))
            s = st(); check(f"{tag} 最后一步是第 8 段小结第 3 步", (s["sec"], s["kind"], s["n"]) == (8, "end", 2), str(s))
            fin(); pg.keyboard.press("ArrowRight"); wait(80)
            check(f"{tag} 最后一步再按：不动", st()["idx"] == total - 1)
            # ---- 一路后退 ----
            backs = ["ArrowLeft", "ArrowUp", "PageUp", "rclick"]
            bad = []
            for k in range(total - 2, -1, -1):
                w = backs[k % len(backs)]
                if w == "rclick": pg.mouse.click(*client(1880, 990), button="right"); wait(40)
                else: pg.keyboard.press(w); wait(40)
                if st()["idx"] != k: bad.append((k, w, st()["idx"]))
            check(f"{tag} ← / ↑ / PageUp / 右键：从第 {total} 步退回第 1 步，每步都对", not bad, str(bad[:5]))
            pg.keyboard.press("ArrowLeft"); wait(60)
            check(f"{tag} 第 1 步再按 ←：不动", st()["idx"] == 0)
            # ---- 数字键跳段、Enter、R ----
            okj = []
            for n in range(1, 9):
                pg.keyboard.press(str(n)); wait(60); s = st()
                okj.append(s["sec"] == n and s["idx"] == FIRST[n - 1])
            check(f"{tag} 数字键 1–8 跳到各段开头", all(okj), str(okj))
            pg.keyboard.press("9"); wait(60)
            check(f"{tag} 数字键 9：没有第 9 段，不动", st()["sec"] == 8)
            pg.keyboard.press("4"); wait(80); s0 = st()
            pg.keyboard.press("Enter"); wait(80); s = st()
            check(f"{tag} Enter：第 4 段跳到最后一步（全部点亮）", s0["n"] == 0 and (s["sec"], s["kind"], s["m"]) == (4, "prim", "done"), str(s))
            wait(1800)
            if vw == 1920: pg.screenshot(path=str(OUT / f"交互-{vw}x{vh}-{mode}-第4段Enter.png"))
            pg.keyboard.press("6"); wait(80); pg.keyboard.press("Enter"); wait(80); s = st()
            check(f"{tag} Enter：第 6 段跳到最后一步（5 条边 = N − 1 → 结束）", (s["sec"], s["kind"], s["m"]) == (6, "kru", "done"), str(s))
            pg.keyboard.press("r"); wait(80); s = st()
            check(f"{tag} R：回到本段开头", (s["sec"], s["idx"]) == (6, FIRST[5]), str(s))
            # ---- D、F、右键菜单 ----
            pg.keyboard.press("3"); wait(200); m0 = st()["mode"]; pg.keyboard.press("d"); wait(200); m1 = st()["mode"]; pg.keyboard.press("d"); wait(200); m2 = st()["mode"]
            if mode == "auto": check(f"{tag} D：3D → 2D → 3D", (m0, m1, m2) == ("3d", "2d", "3d"), str((m0, m1, m2)))
            else: check(f"{tag} 强制 2D 时按 D：还是 2D（只提示），不报错", (m0, m1, m2) == ("2d", "2d", "2d"), str((m0, m1, m2)))
            pg.keyboard.press("f"); wait(300); fs = pg.evaluate("window.__demo.isFullscreen()")
            if fs: pg.keyboard.press("f"); wait(300)
            check(f"{tag} F 全屏（无头浏览器里可能不允许全屏，只检查不报错）", True, f"进入全屏：{fs}")
            prevented = pg.evaluate("""(() => { const c = document.getElementById('cv'); const e = new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 50, clientY: 50}); c.dispatchEvent(e); return e.defaultPrevented; })()""")
            check(f"{tag} 屏蔽浏览器右键菜单", prevented)
            # ---- 第 3 段（3D 城市）真实时钟 ----
            pg.keyboard.press("3"); wait(2600); s1 = st()
            pg.screenshot(path=str(OUT / f"交互-{vw}x{vh}-{mode}-城市楼长出来.png"))
            pg.keyboard.press("4"); wait(100); pg.keyboard.press("ArrowLeft"); wait(100); fin(); s2a = st()
            pg.keyboard.press("ArrowLeft"); wait(100); fin(); pg.keyboard.press(" "); wait(3000); s2 = st()
            pg.screenshot(path=str(OUT / f"交互-{vw}x{vh}-{mode}-城市压平成图.png"))
            check(f"{tag} 第 3 段两处动画（楼长出来、压平成图）用真实时钟放完不报错" + ("、没掉回 2D" if mode == "auto" else ""),
                  (s1["sec"], s1["kind"], s1["n"]) == (3, "city", 0) and (s2["sec"], s2["kind"], s2["n"]) == (3, "city", 5) and s2["mode"] == want and (s1["d3"] == (mode == "auto")), f"{s1} {s2}")
            check(f"{tag} 没有脚本错误", not errs, str(errs))
            others = [u for u in reqs if not u.startswith("file:")]
            check(f"{tag} 没有网络请求（只加载了页面本身）", not others and len(reqs) >= 1, str(others))
            pg.close()
    b.close()

n = len(lines)
(DEV / "交互测试结果.txt").write_text("\n".join(lines) + "\n\n总结： " + (f"{n} 项全部通过" if not fails else f"{len(fails)} 项失败") + "\n", encoding="utf-8")
print("\n总结：", f"{n} 项全部通过" if not fails else f"{len(fails)} 项失败：" + "；".join(fails))
sys.exit(1 if fails else 0)
