"""核对成片里的 BGM：旁白段 BGM 比人声低多少、人声频段让没让、BGM 在成片里的位置对不对（2026-11-22）。

    $PY = D:\\Programs\\DevEnvironments\\Anaconda\\anaconda3\\envs\\myenv\\python.exe
    & $PY -I scripts\\check_bgm.py                     # 默认比对 out\\Dijkstra.mp4（render 原片，finish 之前）
    & $PY -I scripts\\check_bgm.py 迪杰斯特拉算法.mp4    # 也可以比对成片
    & $PY -I scripts\\check_bgm.py out\\Dijkstra-bgm02a.mp4 --bgm public\\bgm\\dijkstra-02a.wav   # 试做版（11-22 加 --bgm；临时文件和包络图放 out\\bgm-build-v2\\）

做法：照 src\\components\\bgm.ts + Narration.tsx 的公式（duck 0.16 / gap 0.3 / edge 0.42，level 0.6）在 Python 里重算闪避曲线，
把 public\\bgm\\dijkstra-01.wav 乘上它 = "成片里的 BGM"；旁白 mp3 按时间线摆好 = "成片里的人声"。
1. 旁白段（tl.speech 区间）两者的 LUFS 差、400 ms 窗口 RMS 差的中位数 / 最小值、1–4 kHz 频段能量差；
2. 视频音轨减去模拟人声，剩下的（BGM + 音效）和模拟 BGM 做互相关：滞后应为 0、相关系数应接近 1；
3. 画一张包络图（out\\bgm-build\\check.png）：成片音轨 / 模拟人声 / 模拟 BGM 的 100 ms 电平 + 段落线。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compose_bgm import BUILD, FPS, OUT_WAV, PROJ, load_timeline, lufs, sections  # noqa: E402

SR = 48000
LEVEL, DUCK, GAP, EDGE = 0.6, 0.16, 0.3, 0.42


def bezier(x1: float, y1: float, x2: float, y2: float):
    def bx(t, a, b):
        return 3 * a * t * (1 - t) ** 2 + 3 * b * t ** 2 * (1 - t) + t ** 3

    def f(x: float) -> float:
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if bx(mid, x1, x2) < x:
                lo = mid
            else:
                hi = mid
        return bx((lo + hi) / 2, y1, y2)
    return f


EASE_OUT = bezier(0.16, 1, 0.3, 1)


def progress(f: float, start: float, dur: float) -> float:
    x = min(1.0, max(0.0, (f - start) / max(1, dur)))
    return EASE_OUT(x)


def ducked(speech, total):
    intro, outro = speech[0][0], speech[-1][1]

    def v(f: int) -> float:
        d = float("inf")
        for a, b in speech:
            if a <= f <= b:
                d = 0
                break
            d = min(d, a - f if f < a else f - b)
        k = min(1.0, max(0.0, (d - 2) / 14))
        smooth = k * k * (3 - 2 * k)
        base = DUCK + (GAP - DUCK) * smooth
        lvl = max(base, EDGE if f < intro else 0, EDGE * progress(f, outro, 14))
        return lvl * progress(f, 0, 8) * (1 - progress(f, total - 24, 24)) * LEVEL
    return v


def decode(path: Path) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def db(x: np.ndarray) -> float:
    return float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12))


def lufs_of(x: np.ndarray, name: str) -> float:
    p = BUILD / name
    sf.write(str(p), x.astype(np.float32), SR, subtype="FLOAT")
    return lufs(p)[0]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("video", nargs="?", default="out/Dijkstra.mp4")
    ap.add_argument("--bgm", default=None, help="BGM wav（默认 public/bgm/dijkstra-01.wav）；给了就把临时文件放 out/bgm-build-v2/")
    args = ap.parse_args()
    global BUILD
    bgm_path = OUT_WAV
    if args.bgm:
        bgm_path = PROJ / args.bgm
        BUILD = PROJ / "out" / "bgm-build-v2"
    print(f"BGM：{bgm_path.name}")
    video = PROJ / args.video
    TL = load_timeline()
    K, total_f = TL["K"], TL["total"]
    n = int(round(total_f / FPS * SR))
    BUILD.mkdir(parents=True, exist_ok=True)

    # 模拟人声
    narr = np.zeros((n, 2))
    for cid, _g in TL["plan"]:
        x = decode(PROJ / "public" / TL["clips"][cid]["src"])
        s = int(round(TL["at"][cid] / FPS * SR))
        m = min(len(x), n - s)
        narr[s: s + m] += x[:m]
    # 模拟 BGM（逐帧音量，帧内保持）
    bgm, sr = sf.read(str(bgm_path), dtype="float64", always_2d=True)
    assert sr == SR
    vf = ducked(TL["speech"], total_f)
    vol = np.repeat(np.array([vf(f) for f in range(total_f)]), SR // FPS)[:n]
    bgm_mix = bgm[:n] * vol[:, None]

    # 1. 旁白段
    mask = np.zeros(n, dtype=bool)
    for a, b in TL["speech"]:
        mask[int(a / FPS * SR): int(b / FPS * SR)] = True
    l_n, l_b = lufs_of(narr[mask], "_narr_speech.wav"), lufs_of(bgm_mix[mask], "_bgm_speech.wav")
    print(f"旁白段（共 {mask.sum() / SR:.1f} s）：人声 {l_n:.1f} LUFS，BGM {l_b:.1f} LUFS，差 {l_n - l_b:.1f} LU")
    w = int(0.4 * SR)
    diffs = []
    for a, b in TL["speech"]:
        s0, s1 = int(a / FPS * SR), int(b / FPS * SR)
        for i in range(s0, s1 - w, w):
            nn, bb = db(narr[i:i + w]), db(bgm_mix[i:i + w])
            if nn > -45:  # 只算真有人声的窗
                diffs.append(nn - bb)
    diffs = np.array(diffs)
    print(f"  400 ms 窗口（{len(diffs)} 个有声窗）人声 − BGM：中位数 {np.median(diffs):.1f} dB，"
          f"5% 分位 {np.percentile(diffs, 5):.1f} dB，最小 {diffs.min():.1f} dB")
    sos = butter(4, [1000, 4000], btype="bandpass", fs=SR, output="sos")
    nb, bb = sosfiltfilt(sos, narr[mask].mean(axis=1)), sosfiltfilt(sos, bgm_mix[mask].mean(axis=1))
    print(f"  1–4 kHz 频段：人声 {db(nb):.1f} dBFS，BGM {db(bb):.1f} dBFS，差 {db(nb) - db(bb):.1f} dB")
    gaps = ~mask
    print(f"  旁白间隙 / 片头片尾（{gaps.sum() / SR:.1f} s）BGM {lufs_of(bgm_mix[gaps], '_bgm_gaps.wav'):.1f} LUFS")

    # 2. 和视频音轨对位
    if video.exists():
        vid = decode(video)[:n]
        if len(vid) < n:
            vid = np.pad(vid, ((0, n - len(vid)), (0, 0)))
        # 整体滞后：旁白用前 60 s 估，BGM 用最后一句之后（只有 BGM）的尾巴估。两者一起平移的部分是编码器 priming，不是 BGM 的问题
        def xlag(x0: np.ndarray, y0: np.ndarray, ml: int = int(0.2 * SR)) -> int:
            L = 2 * len(x0)
            c = np.fft.irfft(np.fft.rfft(x0, L) * np.conj(np.fft.rfft(y0, L)))
            return int(np.argmax(np.concatenate([c[-ml:], c[: ml + 1]]))) - ml
        seg = slice(0, 60 * SR)
        lag_n = xlag(vid[seg].mean(axis=1), narr[seg].mean(axis=1))
        tail = slice(int((K["lastSpeechEnd"] / FPS + 0.8) * SR), int((total_f / FPS - 0.3) * SR))
        lag_b = xlag(vid[tail].mean(axis=1), bgm_mix[tail].mean(axis=1))
        print(f"对位：{video.name}：旁白相对时间线滞后 {lag_n / SR * 1000:+.1f} ms，BGM 滞后 {lag_b / SR * 1000:+.1f} ms，"
              f"两者相差 {(lag_n - lag_b) / SR * 1000:+.1f} ms（约 {(lag_n - lag_b) / SR * FPS:.2f} 帧）")
        sh = lambda z, g: np.roll(z, g, axis=0)
        res = (vid - sh(narr, lag_n)).mean(axis=1)
        ref = sh(bgm_mix, lag_b).mean(axis=1)
        print("  按这个滞后对齐后：成片音轨 − 模拟人声 = BGM + 音效，与模拟 BGM 逐段比（滞后应为 0、相关接近 1、电平差接近 0）")
        rows = [(s.name, s.t0, s.t1) for s in sections(K)] + [("结尾（最后一句后）", K["lastSpeechEnd"] / FPS + 0.8, total_f / FPS - 0.3)]
        for name, a, b in rows:
            i0, i1 = int(a * SR), int(b * SR)
            x, y = res[i0:i1], ref[i0:i1]
            maxlag = int(0.2 * SR)
            best, lag = -2.0, 0
            spec = np.fft.rfft(x, 2 * len(x)) * np.conj(np.fft.rfft(y, 2 * len(x)))
            cc = np.fft.irfft(spec)
            cc = np.concatenate([cc[-maxlag:], cc[: maxlag + 1]])
            lag = int(np.argmax(cc)) - maxlag
            ys = np.roll(y, lag)
            corr = float(np.corrcoef(x, ys)[0, 1])
            gain = db(x) - db(y)
            print(f"  {name:12s} {a:7.2f}–{b:7.2f}s  滞后 {lag / SR * 1000:+6.1f} ms  相关 {corr:.3f}  电平差 {gain:+.1f} dB")
        # 3. 包络图
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            blk = int(0.1 * SR)
            k = n // blk
            env = lambda z: 20 * np.log10(np.sqrt((z[: k * blk].reshape(k, blk) ** 2).mean(axis=1)) + 1e-9)
            t = np.arange(k) * 0.1
            fig, ax = plt.subplots(figsize=(24, 6))
            ax.plot(t, env(vid.mean(axis=1)), lw=0.8, color="0.6", label="video mix")
            ax.plot(t, env(sh(narr, lag_n).mean(axis=1)), lw=0.8, color="tab:blue", label="narration (sim)")
            ax.plot(t, env(ref), lw=1.0, color="tab:red", label="BGM in mix (sim)")
            ax.plot(t, env(res), lw=0.6, color="tab:orange", alpha=0.6, label="video - narration")
            for key in ("tilt", "toAlgo", "ruleIn", "r1", "r3", "r3set", "newRoute", "r4", "stop", "algoOut", "backIn",
                        "reveal", "land", "topDown"):
                ax.axvline(K[key] / FPS, color="c", lw=0.7)
                ax.text(K[key] / FPS, -8, key, rotation=90, fontsize=7, va="top")
            ax.set_ylim(-80, -5)
            ax.set_xlim(0, total_f / FPS)
            ax.grid(alpha=0.3)
            ax.legend(loc="lower left")
            fig.tight_layout()
            png = BUILD / ("check.png" if not args.bgm else f"check-{bgm_path.stem}.png")
            fig.savefig(str(png), dpi=70)
            print(f"包络图：{png}")
        except ImportError:
            pass
    else:
        print(f"（没有 {video}，跳过对位）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
