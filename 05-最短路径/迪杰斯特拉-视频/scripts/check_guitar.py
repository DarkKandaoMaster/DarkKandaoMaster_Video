"""真吉他（2026-11-23）的吉他轨测量：GM vs 真实采样，和参考分轨 guitar 比频谱包络。

    $PY = D:\\Programs\\DevEnvironments\\Anaconda\\anaconda3\\envs\\myenv\\python.exe
    & $PY -I -X utf8 scripts\\check_guitar.py                      # 默认比 C 版的 gm / freepats / karoryfer
    & $PY -I -X utf8 scripts\\check_guitar.py --guitar gm freepats

前提：先跑过 compose_bgm_v2.py --version c --guitar <...>（会在 out\\bgm-build-v2\\ 留下吉他三轨合起来的 guitars-02c[-音源].wav
和每轨干声 c[-音源]-gtr.dry.wav）。测这几样：
1. 吉他三轨（效果后、混响前）的频段占比、频谱重心、1/3 倍频程包络（相对总功率），和参考分轨 guitar.mp3 并排；
2. 主吉他干声的起音形状：按 MIDI 起音时刻对齐，2 ms 窗 RMS 的中位包络 → 到峰值的时间、10–90% 上升时间、+100 / +300 ms 相对峰值；
3. 随机抽 5 个主吉他音（种子固定）+ 1 个小句音，单独渲染、按住 4 s，测基频（YIN）和 MIDI 音名比，
   看按住期间有没有 10 ms 内掉 > 12 dB 的"断崖"（采样被截断），松开后 1.5 s 内是否衰减到 −60 dB 以下；
4. 主吉他干声里的波形不连续点（咔哒）：二阶差分超过局部（±100 ms）中位数 30 倍、且高于干声峰值 −50 dB 的点数。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pretty_midi as pm
import soundfile as sf
from scipy.signal import welch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compose_bgm_v2 as C  # noqa: E402

SR = C.SR
BUILD = C.BUILD
REF_GTR = next((C.REF / "分轨").rglob("guitar.mp3"), None)
THIRD = [63, 125, 250, 500, 1000, 2000, 4000, 8000]


def mono(x: np.ndarray) -> np.ndarray:
    return x.mean(axis=1) if x.ndim == 2 else x


def spectrum_row(name: str, x: np.ndarray) -> tuple[str, np.ndarray]:
    m = mono(x)
    f, p = welch(m, fs=SR, nperseg=8192)
    sel = (f >= 20) & (f <= 20000)
    tot = p[sel].sum()
    cen = float((f[sel] * p[sel]).sum() / tot)
    b = C.band_share(x, SR)
    env = []
    for c in THIRD:   # 倍频程带（c/√2 – c·√2）相对总功率，dB
        s = (f >= c / 2 ** 0.5) & (f < c * 2 ** 0.5)
        env.append(10 * np.log10(p[s].sum() / tot + 1e-20))
    row = (f"| {name} | {cen:.0f} | {b['<80']:.1f} / {b['80-250']:.1f} / {b['250-1k']:.1f} / {b['1-4k']:.1f} / {b['>4k']:.1f} | "
           + " | ".join(f"{e:.1f}" for e in env) + " |")
    return row, np.array(env)


def env_db(m: np.ndarray, win: float = 0.002, hop: float = 0.001) -> np.ndarray:
    w, h = int(win * SR), int(hop * SR)
    k = (len(m) - w) // h
    idx = np.arange(k)[:, None] * h + np.arange(w)[None, :]
    return 20 * np.log10(np.sqrt((m[idx] ** 2).mean(axis=1)) + 1e-12)


def attack_shape(dry: np.ndarray, onsets: list[float]) -> str:
    m = mono(dry).astype(np.float64)
    pre, post = 0.02, 0.35
    curves = []
    for t in onsets:
        a = int(round((t - pre) * SR))
        b = a + int(round((pre + post) * SR))
        if a < 0 or b > len(m):
            continue
        seg = m[a:b]
        e = env_db(seg)
        curves.append(e - e[int(pre * 1000):int((pre + 0.08) * 1000)].max())
    e = np.median(np.array(curves), axis=0)
    t0 = int(pre * 1000)
    ipk = t0 + int(np.argmax(e[t0:t0 + 80]))
    lin = 10 ** (e / 20)
    base = lin[:t0 - 2].mean()
    pk = lin[ipk]
    r10 = next(i for i in range(t0 - 5, ipk + 1) if lin[i] >= base + 0.1 * (pk - base))
    r90 = next(i for i in range(t0 - 5, ipk + 1) if lin[i] >= base + 0.9 * (pk - base))
    r50 = next(i for i in range(t0 - 5, ipk + 1) if lin[i] >= base + 0.5 * (pk - base))
    at = lambda ms: e[min(len(e) - 1, t0 + ms)] - e[ipk]
    each = []   # 每个音自己的"升到一半"时刻（相对 MIDI 起音），看节奏齐不齐
    for c in curves:
        li = 10 ** (c / 20)
        b_ = li[:t0 - 2].mean()
        hit = np.where(li[t0 - 15:t0 + 80] >= b_ + 0.5 * (1 - b_))[0]
        if len(hit):
            each.append(int(hit[0]) - 15)
    p10, p50, p90 = np.percentile(each, [10, 50, 90])
    return (f"起音（升到一半）{r50 - t0:+3d} ms，到峰值 {ipk - t0:3d} ms，10–90% 上升 {r90 - r10:3d} ms，+100 ms {at(100):6.1f} dB，+300 ms {at(300):6.1f} dB"
            f"（{len(curves)} 个音的中位包络）；逐音起音时刻 p10 / 中位 / p90 = {p10:+.0f} / {p50:+.0f} / {p90:+.0f} ms")


def yin_f0(m: np.ndarray) -> float:
    seg = m[int(0.15 * SR): int(0.55 * SR)].astype(np.float64)
    seg = seg - seg.mean()
    n = len(seg) // 2
    taus = np.arange(int(SR / 1500), int(SR / 60))
    d = np.array([np.sum((seg[:n] - seg[t:t + n]) ** 2) for t in taus])
    cm = d * np.arange(1, len(d) + 1) / np.maximum(np.cumsum(d), 1e-12)
    cand = np.where(cm < 0.12)[0]
    i = int(cand[0]) if len(cand) else int(np.argmin(cm))
    while i + 1 < len(cm) and cm[i + 1] < cm[i]:
        i += 1
    off = 0.0
    if 0 < i < len(cm) - 1:
        a, b, c = cm[i - 1], cm[i], cm[i + 1]
        den = a - 2 * b + c
        off = 0.5 * (a - c) / den if den else 0.0
    return SR / (taus[i] + off)


def isolated(g: str, tr: str, pitch: int, vel: int, hold: float = 4.0) -> np.ndarray:
    inst = pm.Instrument(program=C.TRACKS[tr][0], name=tr)
    inst.notes = [pm.Note(velocity=vel, pitch=pitch, start=0.1, end=0.1 + hold)]
    if g == "gm":
        return C.render_stem(f"_iso-gm-{tr}", inst, hold + 2.0)
    return C.render_stem_sfz(f"_iso-{g}-{tr}", inst, hold + 2.0, g, tr)


def note_check(g: str, picks: list[tuple[str, pm.Note]]) -> list[str]:
    out = []
    for tr, n_ in picks:
        x = isolated(g, tr, n_.pitch, n_.velocity)
        m = mono(x).astype(np.float64)
        f0 = yin_f0(m[int(0.1 * SR):])
        midi = 69 + 12 * np.log2(f0 / 440)
        e = env_db(m, 0.01, 0.005)          # 10 ms 窗，5 ms 步
        on, off = int(0.1 / 0.005), int(4.1 / 0.005)
        pk = e[on:on + 40].max()
        held = e[on + 20:off]
        drop = float(np.max(held[:-2] - held[2:])) if len(held) > 3 else 0.0   # 10 ms 内掉多少 dB（取最大）
        at_off = e[off] - pk
        after = e[off + int(1.5 / 0.005)] - pk if off + int(1.5 / 0.005) < len(e) else float("nan")
        name = pm.note_number_to_name(n_.pitch)
        out.append(f"| {tr} {n_.start:6.2f}s | {name}（{n_.pitch}） | {f0:7.1f} Hz | {midi:6.2f} | {(midi - n_.pitch) * 100:+4.0f} 音分 | "
                   f"{'对' if abs(midi - n_.pitch) < 0.3 else '不对'} | {drop:4.1f} dB | {at_off:6.1f} dB | {after:6.1f} dB |")
    return out


def clicks(dry: np.ndarray) -> tuple[int, list[float]]:
    m = mono(dry).astype(np.float64)
    d2 = np.abs(np.diff(m, 2))
    blk = int(0.2 * SR)
    k = len(d2) // blk
    med = np.median(d2[:k * blk].reshape(k, blk), axis=1)
    ref = np.repeat(med, blk)
    ref = np.concatenate([ref, np.full(len(d2) - len(ref), med[-1] if k else 0)])
    thr = np.maximum(30 * ref, np.abs(m).max() * 10 ** (-50 / 20))
    hit = np.where(d2 > thr)[0]
    times = []
    for i in hit:
        if not times or i / SR - times[-1] > 0.05:
            times.append(i / SR)
    return times


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="c", choices=list(C.VERSIONS))
    ap.add_argument("--guitar", nargs="*", default=["gm", "freepats", "karoryfer"], choices=list(C.GUITARS))
    a = ap.parse_args()
    v = a.version
    sfx = lambda g: "" if g == "gm" else f"-{g}"

    print("════ 1. 吉他三轨（效果后、混响前）频谱 ════")
    print("| | 重心 Hz | 占比 % <80 / 80–250 / 250–1k / 1–4k / >4k | " + " | ".join(f"{c} Hz" for c in THIRD) + " |")
    print("|---|---|---|" + "---|" * len(THIRD))
    envs = {}
    for g in a.guitar:
        p = BUILD / f"guitars-02{v}{sfx(g)}.wav"
        x, _ = sf.read(str(p), always_2d=True)
        row, envs[g] = spectrum_row(f"02{v}{sfx(g)}", x)
        print(row)
    if REF_GTR is not None:
        row, envs["ref"] = spectrum_row("参考分轨 guitar", C.decode(REF_GTR))
        print(row)
        print("倍频程包络和参考 guitar 的差（dB，正 = 比参考多；只是参考）：")
        for g in a.guitar:
            d = envs[g] - envs["ref"]
            print(f"  02{v}{sfx(g)}: " + "  ".join(f"{c}:{x_:+.1f}" for c, x_ in zip(THIRD, d))
                  + f"   平均绝对差 {np.abs(d).mean():.1f} dB")

    TL = C.load_timeline()
    ins = C.compose(v, TL)[0]
    gtr_on = [n_.start for n_ in ins["gtr"].notes if 5 < n_.start < 150]
    print("\n════ 2. 主吉他干声起音形状 ════")
    for g in a.guitar:
        dry, _ = sf.read(str(BUILD / f"{v}{sfx(g)}-gtr.dry.wav"), always_2d=True)
        print(f"  02{v}{sfx(g)}: {attack_shape(dry, gtr_on)}")

    rng = np.random.default_rng(20261123)
    notes = sorted(ins["gtr"].notes, key=lambda n_: n_.start)
    picks = [("gtr", notes[i]) for i in sorted(rng.choice(len(notes), 5, replace=False))]
    picks.append(("lead", sorted(ins["lead"].notes, key=lambda n_: n_.start)[-1]))
    print("\n════ 3. 抽查 6 个音（单独渲染，按住 4 s） ════")
    print("| 轨 / 原时刻 | 音名 | 基频 | 测得 MIDI | 偏差 | 音名对否 | 按住时 10 ms 最大跌落 | 松开时相对峰值 | 松开后 1.5 s |")
    print("|---|---|---|---|---|---|---|---|---|")
    for g in a.guitar:
        print(f"| **{g}** | | | | | | | | |")
        for row in note_check(g, [(tr, pm.Note(velocity=n_.velocity, pitch=n_.pitch, start=n_.start, end=n_.end)) for tr, n_ in picks]):
            print(row)

    print("\n════ 4. 主吉他干声的波形不连续点（咔哒） ════")
    print("  （拨弦本身也是陡的瞬态，所以按离最近的 MIDI 起音 / 松开多远分开：≤ 30 ms 算拨弦 / 放音，> 30 ms 才可疑）")
    marks = np.array(sorted([n_.start for n_ in ins["gtr"].notes] + [n_.end for n_ in ins["gtr"].notes]))
    for g in a.guitar:
        dry, _ = sf.read(str(BUILD / f"{v}{sfx(g)}-gtr.dry.wav"), always_2d=True)
        ts = clicks(dry)
        far = [t for t in ts if np.abs(marks - t).min() > 0.03]
        print(f"  02{v}{sfx(g)}: 共 {len(ts)} 处，在拨弦 / 放音 30 ms 内 {len(ts) - len(far)} 处，可疑 {len(far)} 处"
              + (f"：{', '.join(f'{t:.2f}s' for t in far[:8])}" if far else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
