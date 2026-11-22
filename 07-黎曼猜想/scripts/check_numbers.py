r"""《黎曼猜想是什么》画面数字的唯一来源：核对字幕里的数，并生成 src/riemann/numbers.generated.ts。

    $env:PYTHONIOENCODING="utf-8"
    & $PY scripts\check_numbers.py          # 在 07-黎曼猜想 工程目录里跑（PY = myenv 的 python.exe）

输出同时存一份到 scripts/cache/check_numbers.txt。

核对内容（任何一项不符就以非 0 退出，不写 ts）：
  1. 100 以内素数 25 个（埃氏筛 + 试除法复核）。
  2. 1 亿附近 100 个连续数 [100000001, 100000100] 里的素数（试除法 + 确定性 Miller–Rabin 两种方法互核）。
  3. ln(10^8) ≈ 18.42（字幕"平均 18 个数才有一个"）。
  4. π(10^8) = 5761455（numpy 分段筛实算）。
  5. li(10^8)（mpmath 对数积分）与离散和 Σ_{n=2}^{10^8} 1/ln n 都 ≈ 5762209，与 π(10^8) 差 754。
  6. √x·ln x 在 10^8 处 ≈ 184207。
  7. ζ 的前 30 个非平凡零点（mpmath.zetazero，实部恰为 1/2，|ζ| 极小，Hardy Z 变号），前 10 个与参考值逐个核对；
     平凡零点 ζ(−2) = ζ(−4) = ζ(−6) = 0。
  9. 第 10 镜的大素数：π 前 40 位往上找的第一个素数（sympy.isprime + 40 底 Miller–Rabin），写成字符串。
  8. 画第 5、7 镜用的真实数据：π(x)、li(x)、误差 li(x) − π(x)，并核对 |误差| ≤ √x·ln x（x ≥ 2，整数 x ≤ 10^6 逐个
     + 每个素数的左极限 + 10^6 以上的对数网格采样点）。
"""
from __future__ import annotations

import io
import math
import sys
from pathlib import Path

import mpmath
import sympy
import numpy as np
from scipy.special import expi

ROOT = Path(__file__).resolve().parents[1]
OUT_TS = ROOT / "src" / "riemann" / "numbers.generated.ts"
OUT_TXT = ROOT / "scripts" / "cache" / "check_numbers.txt"

N = 10**8
SEG = 10**7
WIN = (100_000_001, 100_000_100)   # 1 亿附近的 100 个连续数（含两端）
REF = [14.134725, 21.022040, 25.010858, 30.424876, 32.935062,
       37.586178, 40.918719, 43.327073, 48.005151, 49.773832]
N_ZEROS = 30

_buf = io.StringIO()


def say(*a) -> None:
    s = " ".join(str(x) for x in a)
    print(s)
    _buf.write(s + "\n")


def trial(k: int) -> bool:
    if k < 2:
        return False
    if k % 2 == 0:
        return k == 2
    d = 3
    while d * d <= k:
        if k % d == 0:
            return False
        d += 2
    return True


def miller_rabin(n: int) -> bool:
    """确定性 Miller–Rabin（底 2, 3, 5, 7, 11, 13, 17 对 n < 3.4e14 足够）。"""
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17):
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in (2, 3, 5, 7, 11, 13, 17):
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def mr_base(n: int, a: int) -> bool:
    """以 a 为底的一轮强伪素数测试（大数用，配合 sympy.isprime 互核）。"""
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    x = pow(a, d, n)
    if x in (1, n - 1):
        return True
    for _ in range(r - 1):
        x = x * x % n
        if x == n - 1:
            return True
    return False


def small_sieve(n: int) -> np.ndarray:
    s = np.ones(n + 1, dtype=bool)
    s[:2] = False
    for i in range(2, int(n**0.5) + 1):
        if s[i]:
            s[i * i :: i] = False
    return s


def li(x):
    """对数积分 li(x) = Ei(ln x)（scipy，向量化）；关键点另用 mpmath 复核。"""
    return expi(np.log(np.asarray(x, dtype=float)))


def main() -> int:
    ok = True

    def check(cond: bool, msg: str) -> None:
        nonlocal ok
        say(("  OK  " if cond else "  !!  ") + msg)
        ok &= bool(cond)

    # ── 1. 100 以内 ──────────────────────────────────────────────
    s100 = small_sieve(100)
    p100 = [int(i) for i in np.nonzero(s100)[0]]
    check(p100 == [k for k in range(101) if trial(k)], "100 以内：筛法与试除法一致")
    check(len(p100) == 25, f"100 以内素数 {len(p100)} 个（字幕：每 4 个数就有一个 → 25 个）")
    say("    ", p100)

    # ── 4. 分段筛到 1 亿，顺便记下采样点的 π(x) ─────────────────────
    base = np.nonzero(small_sieve(int(N**0.5) + 1))[0]
    # 采样点：10^6 以内每个整数都要（逐个核对上界），10^6 以上取对数网格
    grid_hi = np.unique(np.round(np.logspace(6, 8, 2400)).astype(np.int64))
    dens_pts = [(int(10 ** (k / 2) * 0.8), min(int(10 ** (k / 2) * 1.2), N)) for k in range(4, 17)]   # 第 2 镜密度区间
    grid_hi = np.unique(np.concatenate([grid_hi, np.array([v for ab in dens_pts for v in ab if v > 10**6], dtype=np.int64)]))
    pi_dense = np.zeros(10**6 + 1, dtype=np.int64)   # π(n)，n ≤ 10^6
    pi_at: dict[int, int] = {}
    win_primes: list[int] = []
    count = 0
    for lo in range(0, N, SEG):          # 段 [lo, lo + SEG)
        hi = lo + SEG
        seg = np.ones(SEG, dtype=bool)
        if lo == 0:
            seg[:2] = False
        for p in base:
            p = int(p)
            if p * p >= hi:
                break
            start = max(p * p, ((lo + p - 1) // p) * p)
            seg[start - lo :: p] = False
        cum = np.cumsum(seg, dtype=np.int64) + count   # cum[i] = π(lo + i)
        if lo == 0:
            pi_dense[:] = cum[: 10**6 + 1]
        sel = grid_hi[(grid_hi >= lo) & (grid_hi < hi)]
        for g in sel:
            pi_at[int(g)] = int(cum[g - lo])
        count = int(cum[-1])
    # 1 亿本身（段只到 10^8 − 1；10^8 是合数，π 不变）
    pi_N = count + (1 if trial(N) else 0)
    pi_at[N] = pi_N
    check(pi_N == 5761455, f"π(10^8) = {pi_N}（字幕 5761455）")
    check(int(pi_dense[100]) == 25 and int(pi_dense[10**6]) == 78498, f"分段筛自检：π(100) = {pi_dense[100]}，π(10^6) = {pi_dense[10**6]}（应为 78498）")

    # ── 2. 1 亿附近 100 个连续数 ───────────────────────────────────
    win_primes = [k for k in range(WIN[0], WIN[1] + 1) if trial(k)]
    check(win_primes == [k for k in range(WIN[0], WIN[1] + 1) if miller_rabin(k)], "窗口素数：试除法与 Miller–Rabin 一致")
    check(WIN[1] - WIN[0] + 1 == 100, f"窗口 [{WIN[0]}, {WIN[1]}] 共 100 个数")
    say(f"    其中素数 {len(win_primes)} 个：{win_primes}")

    # ── 3. ln(10^8) ────────────────────────────────────────────────
    lnN = math.log(N)
    check(round(lnN) == 18, f"ln(10^8) = {lnN:.4f}（字幕：平均 18 个数才有一个）")
    check(round(100 / len(p100)) == 4, f"100 / 25 = {100 / len(p100):g}（字幕：每 4 个数一个）")

    # ── 5. li(10^8) 与离散和 ──────────────────────────────────────
    mpmath.mp.dps = 30
    li_N = mpmath.li(N)
    check(abs(float(li_N) - float(li(N))) < 1e-4, f"li(10^8)：mpmath {mpmath.nstr(li_N, 15)}，scipy {float(li(N)):.6f}")
    parts = []
    for lo in range(2, N + 1, SEG):
        hi = min(N, lo + SEG - 1)
        parts.append(float(np.sum(1.0 / np.log(np.arange(lo, hi + 1, dtype=np.float64)))))
    S_N = math.fsum(parts)
    say(f"    Σ_(n=2..10^8) 1/ln n = {S_N:.4f}")
    check(round(float(li_N)) == 5762209 and round(S_N) == 5762209, "估算 ≈ 5762209（字幕；li 与离散和都四舍五入到它）")
    diff_li = float(li_N) - pi_N
    check(round(diff_li) == 754 and round(S_N - pi_N) == 754 and 5762209 - 5761455 == 754,
          f"差：li − π = {diff_li:.3f}，Σ − π = {S_N - pi_N:.3f}，5762209 − 5761455 = {5762209 - 5761455}（字幕 754）")

    # ── 6. √x·ln x ────────────────────────────────────────────────
    env_N = math.sqrt(N) * lnN
    check(round(env_N) == 184207, f"√(10^8)·ln(10^8) = {env_N:.3f}（≈ 184207）")
    say(f"    754 / 184207 = {754 / env_N:.5f}（误差只占包络半宽的 {754 / env_N * 100:.2f}%）")

    # ── 7. 零点 ───────────────────────────────────────────────────
    mpmath.mp.dps = 40
    zeros = []
    for n in range(1, N_ZEROS + 1):
        z = mpmath.zetazero(n)
        on_line = z.real == mpmath.mpf(1) / 2
        small = abs(mpmath.zeta(z)) < mpmath.mpf("1e-25")
        t = float(z.imag)
        zl, zr = mpmath.siegelz(t - 1e-6), mpmath.siegelz(t + 1e-6)
        good = on_line and small and zl * zr < 0
        if n <= len(REF):
            good = good and abs(t - REF[n - 1]) < 5e-7
        ok &= good
        zeros.append(t)
        ref = f"  参考 {REF[n - 1]:.6f}" if n <= len(REF) else ""
        say(f"  {'OK' if good else '!!'}  ρ{n:<2} = 1/2 + {t:.6f} i{ref}")
    check(all(a < b for a, b in zip(zeros, zeros[1:])), "零点虚部严格递增")
    for k in (2, 4, 6):
        check(abs(mpmath.zeta(-k)) == 0, f"平凡零点 ζ(−{k}) = {mpmath.nstr(mpmath.zeta(-k), 3)}")

    # ── 8. 画图数据 + 上界核对 ─────────────────────────────────────
    n_all = np.arange(2, 10**6 + 1)
    lin = li(n_all)
    pin = pi_dense[2:]
    env = np.sqrt(n_all) * np.log(n_all)
    err_at = lin - pin                                   # 整数点
    isp = small_sieve(10**6)[2:]
    isp[0] = False   # x = 2 的左极限在 x < 2，不在 x ≥ 2 的范围里
    err_left = np.where(isp, lin - (pin - 1), err_at)   # 素数左极限（跳之前）
    worst = max(np.max(np.abs(err_at) / env), np.max(np.abs(err_left) / env))
    gx = np.array(sorted(k for k in pi_at if k > 10**6), dtype=np.int64)
    gpi = np.array([pi_at[int(k)] for k in gx])
    gerr = li(gx) - gpi
    genv = np.sqrt(gx) * np.log(gx)
    worst = max(worst, float(np.max(np.abs(gerr) / genv)))
    check(worst <= 1, f"|li(x) − π(x)| ≤ √x·ln x：整数 x ≤ 10^6 逐个、素数左极限、10^6 以上 {len(gx)} 个采样点，最大比值 {worst:.4f}")
    say(f"    x ≤ 100：误差最大 {max(np.max(err_at[:99]), np.max(err_left[:99])):.3f}，最小 {min(np.min(err_at[:99]), np.min(err_left[:99])):.3f}；"
        f"√100·ln100 = {10 * math.log(100):.3f}")
    say(f"    li(x) − π(x) 在采样里的最小值 {min(float(np.min(err_at)), float(np.min(err_left)), float(np.min(gerr))):.3f}（全为正：估算一直偏多一点）")

    # 第 2 镜：密度散点（真实）与 1/ln x
    dens = []
    pi_of = lambda k: int(pi_dense[k]) if k <= 10**6 else pi_at[k]
    for k, (a, b) in zip(range(4, 17), dens_pts):   # x = 10^2, 10^2.5, ..., 10^8
        x = 10 ** (k / 2)
        d = (pi_of(b) - pi_of(a)) / (b - a)
        dens.append((k / 2, d, 1 / math.log(x)))
    say("  第 2 镜密度散点（x = 10^e，区间 [0.8x, 1.2x]（最后一点 [0.8x, x]）里素数占比 vs 1/ln x）：")
    for e, d, f in dens:
        say(f"    e = {e:<4}  实测 {d:.4f}  1/ln x = {f:.4f}")
    check(all(abs(d - f) / f < 0.2 for e, d, f in dens), "散点都在 1/ln x 的 ±20% 以内")

    # 第 5 镜：x ≤ 100 的精确锯齿（每个整数 + 每个素数的左极限）与 li 曲线
    saw = []
    for n in range(2, 101):
        e = float(li(n)) - int(pi_dense[n])
        if s100[n] and n > 2:
            saw.append([float(n), e + 1])   # 左极限
        saw.append([float(n), e])
    # 中间点让 li 的弯曲画出来
    saw_fine = []
    for i in range(len(saw) - 1):
        saw_fine.append(saw[i])
        x0, x1 = saw[i][0], saw[i + 1][0]
        if x1 - x0 >= 1:
            for t in (0.25, 0.5, 0.75):
                x = x0 + t * (x1 - x0)
                saw_fine.append([x, float(li(x)) - int(pi_dense[int(x)])])
    saw_fine.append(saw[-1])
    li_curve = [[x, float(li(x))] for x in np.arange(2.0, 100.01, 0.5)]

    # 第 7 镜：x ≤ 2000 的锯齿 + 2000 以上对数网格
    zoom = []
    for n in range(2, 2001):
        e = float(err_at[n - 2])
        if isp[n - 2] and n > 2:
            zoom.append([n, float(err_left[n - 2])])
        zoom.append([n, e])
    lg = np.unique(np.round(np.logspace(np.log10(2001), 8, 3200)).astype(np.int64))
    for g in lg:
        g = int(g)
        if g <= 10**6:
            zoom.append([g, float(err_at[g - 2])])
        elif g in pi_at:
            zoom.append([g, float(li(g)) - pi_at[g]])
    hi_pts = sorted(set(int(k) for k in gx))
    have = {int(z[0]) for z in zoom}
    for g in hi_pts:
        if g not in have:
            zoom.append([g, float(li(g)) - pi_at[g]])
    zoom.sort(key=lambda z: (z[0], -z[1]))
    zoom_ok = all(abs(e) <= math.sqrt(x) * math.log(x) for x, e in zoom)
    check(zoom_ok, f"第 7 镜数据 {len(zoom)} 个点全部落在包络 ±√x·ln x 以内")
    say(f"    第 7 镜终点 x = {zoom[-1][0]}，误差 {zoom[-1][1]:.3f}")

    # ── 9. 第 10 镜的"大素数"：从 π 的前 40 位数字往上找的第一个素数 ─────────────
    mpmath.mp.dps = 60
    start = int(mpmath.nstr(mpmath.pi, 40, strip_zeros=False).replace(".", ""))
    big = start
    while not sympy.isprime(big):
        big += 1
    rounds = [p for p in range(2, 200) if trial(p)][:40]
    mr40 = all(mr_base(big, a) for a in rounds)
    no_smaller = all(not sympy.isprime(k) for k in range(start, big))
    check(len(str(big)) == 40 and mr40 and no_smaller and big % 2 == 1,
          f"大素数 {big}（{len(str(big))} 位；sympy.isprime（BPSW）+ 前 40 个素数作底的 Miller–Rabin 都判为素数；"
          f"是 π 前 40 位 {start} 往上的第一个素数，+{big - start}）")

    # ── 10. 第三版台词（2026-11-23 用户重写）逐条对数 ─────────────────────────
    say("  -- 第三版台词逐条 --")
    check(len(p100) == 25 and round(100 / len(p100)) == 4, "第 3 段：100 以内 25 个素数 → 每 4 个数一个")
    check(round(lnN) == 18, f"第 3 段：1 亿附近平均间隔 ln(10^8) = {lnN:.2f} → 每 18 个数一个"
          f"（画面窗口 [{WIN[0]}, {WIN[1]}] 里实际 {len(win_primes)} 个，100/{len(win_primes)} = {100 / len(win_primes):.1f}）")
    check(round(float(li_N)) == 5762209, "第 5 段：按规律（1/ln x 从头加 = li）估算 1 亿以内 ≈ 5762209")
    check(pi_N == 5761455, "第 6 段：实际 π(10^8) = 5761455")
    check(5762209 - 5761455 == 754 and round(float(li_N)) - pi_N == 754, "第 7 段：5762209 − 5761455 = 754")
    h = float(np.sum(1.0 / np.arange(1, 10**6 + 1)))
    check(abs(float(mpmath.zeta(2)) - math.pi**2 / 6) < 1e-12 and h > 14,
          f"第 10 段：s = 2 时 1 + 1/2² + … = π²/6（收敛）；s = 1 时前 10^6 项和已到 {h:.2f} 且无界（发散）→ 原本只在 s > 1 有意义")
    check(all(abs(mpmath.zeta(-k)) == 0 for k in (2, 4, 6, 8, 10)), "第 11 段：ζ(−2) = ζ(−4) = ζ(−6) = ζ(−8) = ζ(−10) = 0（平凡零点）")
    check(len(zeros) == 30 and all(0 < 0.5 < 1 for _ in zeros), "第 12、13 段：前 30 个非平凡零点实部都 = 1/2，在 0 到 1 之间")
    check(worst <= 1 and zoom_ok, f"第 15 段：|实际 − 估算| = |π(x) − li(x)| ≤ √x·ln x 在全部数据范围（2 ≤ x ≤ 10^8）成立，最大比值 {worst:.4f}")

    if not ok:
        say("核对失败：没有写 numbers.generated.ts")
        OUT_TXT.write_text(_buf.getvalue(), encoding="utf-8")
        return 1

    def arr(rows, nd=3):
        return "[" + ",".join("[" + ",".join(f"{v:.{nd}f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v) for v in r) + "]" for r in rows) + "]"

    lines = [
        "// 由 scripts/check_numbers.py 生成，勿手改。所有画面数字以这里为准。",
        f"export const PRIMES_100: number[] = {p100};",
        f"export const WIN_LO = {WIN[0]};",
        f"/** [{WIN[0]}, {WIN[1]}] 里的素数（试除法） */",
        f"export const WIN_PRIMES: number[] = {win_primes};",
        f"export const LN_N = {lnN:.4f};",
        f"export const PI_N = {pi_N};",
        f"export const LI_N = {float(li_N):.4f};",
        f"export const SUM_N = {S_N:.4f};",
        f"export const DIFF_N = {round(diff_li)};",
        f"export const ENV_N = {env_N:.3f};",
        f"/** 非平凡零点虚部（mpmath.zetazero，前 {N_ZEROS} 个，实部均为 1/2） */",
        "export const ZEROS: number[] = [" + ", ".join(f"{z:.6f}" for z in zeros) + "];",
        "/** 第 2 镜：[log10 x, 实测素数占比, 1/ln x] */",
        f"export const DENSITY: number[][] = {arr(dens, 5)};",
        "/** 第 5 镜：li(x)，x = 2..100 */",
        f"export const LI_100: number[][] = {arr(li_curve, 3)};",
        "/** 第 5 镜：误差 li(x) − π(x)，x ≤ 100（含素数处的跳变） */",
        f"export const ERR_100: number[][] = {arr(saw_fine, 3)};",
        "/** 第 7 镜：误差 li(x) − π(x)，x ≤ 2000 每个整数 + 素数左极限，以上对数网格到 10^8 */",
        f"export const ERR_ZOOM: number[][] = {arr(zoom, 2)};",
        "/** 第 10 镜：40 位大素数（π 前 40 位往上的第一个素数；sympy BPSW + 40 底 Miller–Rabin） */",
        f'export const BIG_PRIME = "{big}";',
    ]
    OUT_TS.write_text("\n".join(lines) + "\n", encoding="utf-8")
    say(f"全部核对通过 → {OUT_TS.relative_to(ROOT)}")
    OUT_TXT.parent.mkdir(parents=True, exist_ok=True)
    OUT_TXT.write_text(_buf.getvalue(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
