r"""《黎曼猜想是什么》第三版专用 BGM：numpy 纯代码合成（不用采样、不下载任何东西），输出确定（固定随机种子）。

    $env:PYTHONIOENCODING="utf-8"
    & $PY scripts\synth_bgm.py          # 在 07-黎曼猜想 工程目录里跑

时长与段落锚点从时间线来（读 src/riemann/narration.generated.ts 与 timeline.ts 的 PLAN，算法同 _tools/print_timeline.py
和 timeline.ts 的 p / q），所以旁白或空档改了以后重跑一次就对得上。

第三版（用户反馈"音效刺耳、突兀、盖住人声"）：全片不要音效，这里也不再生成 public/sfx/。BGM 只用柔和的声音——
没有打击乐、没有噪声上扬、没有高音钟声；所有音头至少 20 ms 渐入；整体再过一道约 4.5 kHz 的低通，去掉尖锐的高频。

音乐（D 小调，80 BPM，安静、带一点悬念，随段落推进）：
  - 镜 1～3（素数、窗口、规律）：铺底 + 低音；"素数八音盒"（只在第 2、3、5、7、11… 个八分拍上响，音色是软正弦，音量很低）；
  - 镜 4（估算 / 实际 / 754）：铺底换 F、B♭ 色彩，八音盒退下；
  - 镜 5（会不会失控）：停在 A 挂留上，铺底压暗压轻 —— 悬着；
  - 镜 6（ζ(s)、复平面、零点）：暗一点的和声（E♭、Gm），复平面展开时铺底慢慢变亮；
  - 镜 7（1/2 线）：A 挂留 → A7 → 线画出来那一刻落到 D 大调，铺底变亮、加一层高八度的软铺底 —— 全片的小高点（没有钟声）；
  - 镜 8（误差带）：回到小调，软正弦琶音缓缓往前走，"根号 x 乘 ln x" 时落在 D 挂留；
  - 镜 9～11（结尾三段，沿用第二轮的画面）：留空 → 根节点亮起时转 F 大调小抬升 → "真的成立" 时 A7 → D 大调，最后收住、淡到 0。
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import fftconvolve, lfilter

ROOT = Path(__file__).resolve().parents[1]
SR = 48000
FPS = 30
rng = np.random.default_rng(20261123)

# ── 时间线 ──────────────────────────────────────────────────────────
PUNCT = set("，。！？、；：“”‘’（）《》〈〉【】…—·,.!?;:'\"()[]<>-~ \t\r\n\u3000")
gen = (ROOT / "src/riemann/narration.generated.ts").read_text(encoding="utf-8")
clips = {}
for m in re.finditer(r'\{ id: "([^"]+)".*?speak: "([^"]*)".*?frames: (\d+), onset: ([\d.]+), end: ([\d.]+), segs: (\[.*?\]), subs', gen):
    clips[m.group(1)] = dict(speak=m.group(2), frames=int(m.group(3)), onset=float(m.group(4)), end=float(m.group(5)),
                             segs=json.loads(m.group(6)))
tl = (ROOT / "src/riemann/timeline.ts").read_text(encoding="utf-8")
plan = [(i, int(g)) for i, g in re.findall(r'\["(\w+)", (\d+)\]', tl)]
tail = int(re.search(r"buildTimeline\(CLIPS, PLAN, (\d+)\)", tl).group(1))
AT, END = {}, {}
cur = 0
for cid, gap in plan:
    AT[cid] = cur + gap
    END[cid] = AT[cid] + math.ceil(clips[cid]["end"] * FPS)
    cur = AT[cid] + clips[cid]["frames"]
TOTAL = cur + tail


def p(cid: str, sub: str | None = None) -> int:
    c = clips[cid]
    if not sub:
        return AT[cid] + round(c["onset"] * FPS)
    pos = c["speak"].index(sub)
    acc, t = 0, c["segs"][0]["t"]
    for s in c["segs"]:
        if acc <= pos:
            t = s["t"]
        acc += len(s["text"])
    return AT[cid] + round(t * FPS)


def q(cid: str, sub: str) -> int:
    c = clips[cid]
    pos = c["speak"].index(sub)
    acc = 0
    nchar = lambda s: sum(1 for ch in s if ch not in PUNCT)
    for k, s in enumerate(c["segs"]):
        if pos < acc + len(s["text"]):
            t0 = s["t"]
            t1 = c["segs"][k + 1]["t"] if k + 1 < len(c["segs"]) else c["end"]
            frac = nchar(s["text"][: pos - acc]) / max(1, nchar(s["text"]))
            return AT[cid] + round((t0 + frac * max(0.1, t1 - t0 - 0.15)) * FPS)
        acc += len(s["text"])
    return p(cid)


sec = lambda fr: fr / FPS
T_END = sec(TOTAL)
light18 = q("s18", "真的成立")
A = {  # 与各镜 tsx 里的常量一致
    "s4": sec(AT["s4"]),
    "s5": sec(AT["s5"] - 10),
    "s8": sec(AT["s8"] - 12),
    "s9": sec(AT["s9"] - 8),
    "lift10": sec(p("s10", "而黎曼把") + 6),
    "s13": sec(AT["s13"] - 8),
    "line": sec(q("s13", "那条直线")),
    "s15": sec(AT["s15"] - 12),
    "calm15": sec(q("s15", "根号")),
    "s16": sec(AT["s16"] - 14),
    "q16": sec(p("s16", "价值")),
    "s17": sec(AT["s17"] - 6),
    "light17": sec(END["s17"] - 2),
    "s18": sec(AT["s18"] - 5),
    "alg18": sec(p("s18", "而处理")),
    "hyp18": sec(q("s18", "假设黎曼猜想")),
    "light18": sec(light18),
    "close18": sec(max(light18 + 4 + 16 + 18, p("s18", "这些加密") + 2)),
}
print(f"总长 {TOTAL} 帧 = {T_END:.2f}s；锚点：" + "  ".join(f"{k} {v:.2f}" for k, v in A.items()))

N = int(math.ceil(T_END * SR)) + SR  # 多 1 秒给混响尾巴，最后再裁
t_all = np.arange(N) / SR


# ── 小工具 ──────────────────────────────────────────────────────────
def midi(n: float) -> float:
    return 440.0 * 2 ** ((n - 69) / 12)


def lp(x: np.ndarray, fc: float) -> np.ndarray:
    a = math.exp(-2 * math.pi * fc / SR)
    return lfilter([1 - a], [1, -a], x)


def env_ar(n: int, att: float, rel: float) -> np.ndarray:
    e = np.ones(n)
    na, nr = int(att * SR), int(rel * SR)
    if na > 0:
        e[:na] = np.sin(np.linspace(0, np.pi / 2, na)) ** 2
    if nr > 0:
        e[-nr:] *= np.cos(np.linspace(0, np.pi / 2, nr)) ** 2
    return e


def add(buf: np.ndarray, x: np.ndarray, t0: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = int(t0 * SR)
    if i0 >= buf.shape[1] or i0 < 0:
        return
    x = x[: buf.shape[1] - i0]
    l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    buf[0, i0 : i0 + len(x)] += x * gain * l * 1.414
    buf[1, i0 : i0 + len(x)] += x * gain * r * 1.414


def soft_saw(f: float, n: int, harm: int = 8, phase: float = 0.0) -> np.ndarray:
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k in range(1, harm + 1):
        if f * k > 4000:
            break
        out += np.sin(2 * np.pi * f * k * t + phase * k) / (k * k ** 0.5)
    return out * 0.6


def soft_note(f: float, dur: float, att: float = 0.025) -> np.ndarray:
    """软正弦音：基频 + 很弱的二、三次谐波，指数衰减，音头 ≥ 20 ms 渐入（不会"叮"一下）。"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * t) + 0.18 * np.sin(4 * np.pi * f * t) + 0.05 * np.sin(6 * np.pi * f * t)) * np.exp(-t * 2.6 / dur * 2)
    return x * env_ar(n, att, min(0.3, dur * 0.3)) * 0.5


def reverb_ir(seconds: float = 3.0, decay: float = 2.8) -> np.ndarray:
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = np.zeros((2, n))
    for ch in range(2):
        ir[ch] = lp(rng.standard_normal(n) * np.exp(-t * decay), 3800)
    ir[:, 0] = 0
    return ir / np.sqrt(np.sum(ir**2, axis=1, keepdims=True))


def smoothstep(x: np.ndarray, a: float, b: float) -> np.ndarray:
    k = np.clip((x - a) / max(1e-6, b - a), 0, 1)
    return k * k * (3 - 2 * k)


# ── 和声 ────────────────────────────────────────────────────────────
CH = {
    "Dm9": [38, 50, 57, 60, 64, 65],
    "Bbmaj7": [34, 46, 53, 57, 62, 65],
    "Gm9": [31, 43, 50, 57, 58, 62],
    "Fmaj7": [29, 41, 48, 57, 60, 64],
    "Asus4": [33, 45, 52, 57, 62, 64],
    "A7": [33, 45, 52, 55, 61, 64],
    "Dadd9": [38, 50, 57, 62, 64, 66, 69],
    "Ebmaj7": [39, 51, 55, 58, 62, 67],
    "Dsus2": [38, 50, 57, 62, 64, 69],
    "Dmaj": [38, 50, 57, 62, 66, 69],
}
BAR = 3.0  # 80 BPM，4/4，一小节 3 秒


def cycle(ev: list, t0: float, t1: float, names: list[str], step: float = 2 * BAR) -> None:
    t, i = t0, 0
    while t < t1 - 0.5:
        ev.append((t, names[i % len(names)]))
        t += step
        i += 1


def chord_plan() -> list[tuple[float, float, str]]:
    ev: list[tuple[float, str]] = []
    cycle(ev, 0.0, A["s5"], ["Dm9", "Bbmaj7", "Dm9", "Gm9"])            # 镜 1～3
    cycle(ev, A["s5"], A["s8"], ["Fmaj7", "Bbmaj7", "Gm9"])             # 镜 4
    ev.append((A["s8"], "Asus4"))                                       # 镜 5：悬着
    cycle(ev, A["s9"], A["s13"], ["Ebmaj7", "Dm9", "Gm9", "Bbmaj7"])    # 镜 6
    ev.append((A["s13"], "Asus4"))                                      # 镜 7
    ev.append((A["line"] - BAR, "A7"))
    ev.append((A["line"], "Dadd9"))                                     # 小高点
    cycle(ev, A["s15"], A["calm15"], ["Dm9", "Bbmaj7", "Gm9"], BAR * 1.5)  # 镜 8
    ev.append((A["calm15"], "Dsus2"))
    ev.append((A["s16"], "Bbmaj7"))                                     # 镜 9：留空
    ev.append((A["q16"], "Asus4"))
    ev.append((A["s17"], "Dm9"))                                        # 镜 10
    ev.append((A["light17"], "Fmaj7"))
    ev.append((A["s18"], "Bbmaj7"))                                     # 镜 11
    ev.append((A["alg18"], "Gm9"))
    ev.append((A["hyp18"], "Asus4"))
    ev.append((A["light18"] - BAR / 2, "A7"))
    ev.append((A["light18"], "Dadd9"))
    ev.append((A["close18"], "Dmaj"))                                   # 收住
    ev.sort()
    out = []
    for k, (t0, name) in enumerate(ev):
        t1 = ev[k + 1][0] if k + 1 < len(ev) else T_END + 1.0
        out.append((t0, t1, name))
    return out


CHORDS = chord_plan()


def chord_at(t: float) -> str:
    for t0, t1, name in CHORDS:
        if t0 <= t < t1:
            return name
    return CHORDS[-1][2]


def build() -> np.ndarray:
    mus = np.zeros((2, N))

    # 1. 铺底（软锯齿，三路微失谐，慢起慢落）
    pad = np.zeros((2, N))
    for t0, t1, name in CHORDS:
        dur = t1 - t0 + 1.8
        n = int(dur * SR)
        e = env_ar(n, 1.5, 1.8)
        for m in CH[name]:
            if m < 40:
                continue
            f = midi(m)
            for d, pan in ((-5, -0.6), (0, 0.0), (5, 0.6)):
                add(pad, soft_saw(f * 2 ** (d / 1200), n, 8, phase=rng.uniform(0, 6.28)) * e, t0, 0.05, pan)
    lift = smoothstep(t_all, A["line"] - 1.0, A["line"] + 1.5) - smoothstep(t_all, A["s15"] - 1.0, A["s15"] + 1.5) \
        + 0.6 * smoothstep(t_all, A["light17"] - 0.4, A["light17"] + 1.2) - 0.6 * smoothstep(t_all, A["s18"], A["s18"] + 2.0) \
        + smoothstep(t_all, A["light18"] - 1.0, A["light18"] + 1.5)
    bright = np.clip(0.25 + 0.2 * smoothstep(t_all, A["lift10"], A["lift10"] + 3) - 0.2 * smoothstep(t_all, A["s13"] - 1, A["s13"] + 1)
                     + 0.45 * lift - 0.2 * smoothstep(t_all, A["s8"], A["s8"] + 1.5) + 0.2 * smoothstep(t_all, A["s9"] - 1, A["s9"] + 1), 0, 1)
    for ch in range(2):
        lo = lp(pad[ch], 600)
        hi_ = lp(pad[ch], 1800)
        pad[ch] = lo * (1 - bright) + hi_ * bright
    gain = 0.6 + 0.12 * smoothstep(t_all, 0, 8) - 0.2 * smoothstep(t_all, A["s8"], A["s8"] + 1.5) \
        + 0.2 * smoothstep(t_all, A["s9"] - 1, A["s9"] + 1) + 0.12 * lift \
        - 0.2 * smoothstep(t_all, A["s16"], A["s16"] + 1.5) + 0.2 * smoothstep(t_all, A["s17"] - 1, A["s17"] + 1)
    mus += pad * gain

    # 小高点 / 抬升：高八度的一层软铺底慢慢进来（代替以前的钟声）
    for ta, tb, name, g in ((A["line"], A["s15"], "Dadd9", 0.035), (A["light17"], A["s18"], "Fmaj7", 0.025),
                            (A["light18"], T_END, "Dadd9", 0.035)):
        n = int((tb - ta + 1.5) * SR)
        e = env_ar(n, 1.6, 2.0)
        for m in CH[name][2:]:
            add(mus, soft_saw(midi(m + 12), n, 4) * e, ta, g, rng.uniform(-0.5, 0.5))

    # 2. 低音：和弦根音，正弦，慢起慢落
    for t0, t1, name in CHORDS:
        f = midi(min(CH[name]))
        n = int((t1 - t0 + 1.0) * SR)
        tt = np.arange(n) / SR
        add(mus, (np.sin(2 * np.pi * f * tt) + 0.2 * np.sin(4 * np.pi * f * tt)) * env_ar(n, 0.9, 1.0), t0, 0.18)

    # 3. 素数八音盒（软正弦，八分拍计数，只在素数拍上响）：镜 1～3
    step = BAR / 8
    pset = {k for k in range(2, 400) if all(k % d for d in range(2, int(k**0.5) + 1))}
    ta, tb = 0.6, A["s5"] + 0.3
    k = 1
    while True:
        t = ta + (k - 1) * step
        if t >= tb:
            break
        if k in pset:
            tones = sorted({m % 12 for m in CH[chord_at(t)]})
            pent = [62, 65, 67, 69, 72, 74, 77]
            cand = [m for m in pent if m % 12 in tones] or pent
            m = cand[int(rng.integers(len(cand)))]
            fade = min(1.0, (t - ta) / 2.0, (tb - t) / 2.0)
            add(mus, soft_note(midi(m), 1.6), t, 0.11 * max(0.0, fade) * rng.uniform(0.75, 1.0), rng.uniform(-0.5, 0.5))
        k += 1

    # 4. 软正弦琶音：镜 8（误差带）和镜 11（加密）往前走
    for ta, tb, g in ((A["s15"] + 0.4, A["calm15"], 0.08), (A["s18"] + 0.4, A["light18"] - 0.2, 0.06)):
        t, i = ta, 0
        while t < tb:
            ns = [m for m in CH[chord_at(t)] if m >= 50]
            m = ns[[0, 2, 1, 3, 2, 4, 1, 3][i % 8] % len(ns)] + 12
            fade = min(1.0, (t - ta) / 2.0, (tb - t) / 1.0)
            add(mus, soft_note(midi(min(m, 79)), 1.2, 0.03), t, g * max(0.0, fade), [-0.4, 0.4][i % 2])
            t += BAR / 8
            i += 1

    # 混响
    ir = reverb_ir()
    wet = np.stack([fftconvolve(mus[ch], ir[ch])[:N] for ch in range(2)])
    out = mus * 0.75 + wet * 0.45
    # 去掉尖锐的高频：两级一阶低通 ≈ 4.5 kHz
    for ch in range(2):
        out[ch] = lp(lp(out[ch], 4500), 6500)

    fade_in = smoothstep(t_all, 0, 1.5)
    fade_out = 1 - smoothstep(t_all, max(A["close18"] + 0.6, T_END - 1.8), T_END - 0.1)
    out *= fade_in * fade_out
    return out[:, : int(T_END * SR)]


def write_wav(path: Path, x: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if x.ndim == 1:
        x = np.stack([x, x])
    y = np.clip(x.T, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((y * 32767).astype("<i2").tobytes())


def loudness(path: Path) -> float:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1])


def main() -> int:
    out = build()
    out = out / np.max(np.abs(out)) * 0.7
    path = ROOT / "public" / "bgm" / "riemann-mystery.wav"
    write_wav(path, out)
    lu = loudness(path)
    gain = 10 ** ((-18.0 - lu) / 20)  # 统一到约 -18 LUFS（成片里旁白时再闪避）
    if np.max(np.abs(out)) * gain > 0.95:
        gain = 0.95 / np.max(np.abs(out))
    write_wav(path, out * gain)
    print(f"BGM → {path.relative_to(ROOT)}  {out.shape[1] / SR:.2f}s  原 {lu:.1f} LUFS → {loudness(path):.1f} LUFS，峰值 {np.max(np.abs(out * gain)):.2f}")
    print("和弦：" + "  ".join(f"{t0:.1f}{name}" for t0, _, name in CHORDS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
