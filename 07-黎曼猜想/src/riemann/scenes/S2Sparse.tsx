// 镜 2（s3）：两个"100 个连续数"的窗口对比（1～100 亮 25 个；100000001～100000100 亮 6 个）。
// 镜 3（s4）：窗口退干净后出密度图：实测素数占比的散点一个个出来，"在 x 附近"画 1/ln x 穿过它们，
// "大约每 ln x 个数"时上方出规律的公式卡片"x 附近：平均每 ln x 个数有 1 个素数"。
import React from "react";
import { useCurrentFrame } from "remotion";
import { EASE_CAMERA, mix, progress } from "../../base/anim";
import { DENSITY, PRIMES_100, WIN_LO, WIN_PRIMES } from "../numbers.generated";
import { K, SANS, glow, rgba } from "../style";
import { Shell, ap, EXIT } from "../kit";
import { Mixed, Tex } from "../Tex";
import { AT, END, p, q } from "../timeline";

const CELL = 40;
const PITCH = 47;
const GRID = PITCH * 9 + CELL; // 463
const TOP = 250;

export const S2_A_IN = () => AT.s3 - 10;
export const S2_A_LIGHT = () => q("s3", "每四个数");
export const S2_B_IN = () => p("s3", "一亿附近");
export const S2_B_LIGHT = () => q("s3", "十八个数");
export const S2_WIN_OUT = () => END.s3 + 16;
export const S2_PLOT_IN = () => AT.s4 - 14;
export const S2_CURVE = () => p("s4", "在 x 附近");
export const S2_LAW = () => p("s4", "大约每");
export const S2_OUT = () => AT.s5 - EXIT - 14;

const A_PRIMES = new Set(PRIMES_100.map((n) => n - 1));
const B_PRIMES = new Set(WIN_PRIMES.map((n) => n - WIN_LO));
const A_ORDER = PRIMES_100.map((n) => n - 1);
const B_ORDER = WIN_PRIMES.map((n) => n - WIN_LO);

const Window: React.FC<{ cx: number; label: string; inAt: number; lightAt: number; lit: Set<number>; order: number[]; step: number }> = ({
  cx,
  label,
  inAt,
  lightAt,
  lit,
  order,
  step,
}) => {
  const f = useCurrentFrame();
  const x0 = cx - GRID / 2;
  const count = order.filter((_, i) => f >= lightAt + i * step).length;
  const countIn = ap(f, lightAt, 10);
  return (
    <>
      <div
        style={{
          position: "absolute",
          left: cx - 400,
          width: 800,
          top: TOP - 82,
          textAlign: "center",
          fontFamily: SANS,
          fontSize: 38,
          fontWeight: 500,
          color: K.ink2,
          letterSpacing: "0.02em",
          fontVariantNumeric: "tabular-nums",
          opacity: ap(f, inAt + 4, 12),
        }}
      >
        {label}
      </div>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        {Array.from({ length: 100 }, (_, i) => {
          const r = Math.floor(i / 10);
          const c = i % 10;
          const a = progress(f, inAt + (r + c) * 0.9, 10);
          const k = order.indexOf(i);
          const on = lit.has(i) ? progress(f, lightAt + k * step, 8) : 0;
          return (
            <rect
              key={i}
              x={x0 + c * PITCH}
              y={TOP + r * PITCH}
              width={CELL}
              height={CELL}
              rx={6}
              fill={on > 0 ? rgba(K.acc, on) : "none"}
              stroke={on > 0.5 ? K.acc : K.faint}
              strokeWidth={2}
              opacity={a}
              style={on > 0 ? { filter: glow(8 * on) } : undefined}
            />
          );
        })}
      </svg>
      <div
        style={{
          position: "absolute",
          left: cx - 300,
          width: 600,
          top: TOP + GRID + 28,
          textAlign: "center",
          fontFamily: SANS,
          color: K.acc,
          opacity: countIn,
          fontVariantNumeric: "tabular-nums",
        }}
      >
        <span style={{ fontSize: 64, fontWeight: 700 }}>{count}</span>
        <span style={{ fontSize: 36, color: K.ink2, marginLeft: 12 }}>个素数</span>
      </div>
    </>
  );
};

// 密度图坐标：横轴 log10 x ∈ [1.5, 8.4]，纵轴 0 ～ 0.3
const PX0 = 330;
const PX1 = 1700;
const PY0 = 790;
const PY1 = 262;
const LX0 = 1.5;
const LX1 = 8.4;
const YMAX = 0.3;
const px = (lx: number) => PX0 + ((lx - LX0) / (LX1 - LX0)) * (PX1 - PX0);
const py = (d: number) => PY0 - (d / YMAX) * (PY0 - PY1);

const Plot: React.FC = () => {
  const f = useCurrentFrame();
  const t0 = S2_PLOT_IN();
  const axis = progress(f, t0, 16);
  const c0 = S2_CURVE();
  const curve = progress(f, c0 + 4, 40, EASE_CAMERA);
  const pts: string[] = [];
  const LXS = 1.62;
  const LXE = 8.35;
  const lxEnd = mix(LXS, LXE, curve);
  for (let lx = LXS; lx <= lxEnd + 1e-9; lx += 0.02) pts.push(`${px(lx).toFixed(1)},${py(1 / (lx * Math.LN10)).toFixed(1)}`);
  const ticks = [2, 4, 6, 8];
  const guides: Array<[number, string]> = [
    [1 / 4, "\\frac{1}{4}"],
    [1 / 18, "\\frac{1}{18}"],
  ];
  const lbl = ap(f, S2_CURVE() + 30, 14);
  const law = ap(f, S2_LAW(), 16);
  return (
    <>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        {/* 轴 */}
        <line x1={PX0} y1={PY0} x2={PX0 + (PX1 - PX0 + 40) * axis} y2={PY0} stroke={K.axis} strokeWidth={2.5} />
        <line x1={PX0} y1={PY0} x2={PX0} y2={PY0 - (PY0 - PY1 + 30) * axis} stroke={K.axis} strokeWidth={2.5} />
        {guides.map(([v], i) => (
          <line
            key={i}
            x1={PX0}
            x2={PX1}
            y1={py(v)}
            y2={py(v)}
            stroke={K.faint}
            strokeWidth={2}
            strokeDasharray="6 10"
            opacity={ap(f, t0 + 8 + i * 4, 12)}
          />
        ))}
        {ticks.map((e, i) => (
          <line key={e} x1={px(e)} x2={px(e)} y1={PY0} y2={PY0 + 12} stroke={K.axis} strokeWidth={2.5} opacity={ap(f, t0 + 6 + i * 3, 10)} />
        ))}
        {/* 实测散点 */}
        {DENSITY.map(([lx, d], i) => {
          const t = progress(f, t0 + 18 + i * 3.6, 10);
          return t <= 0 ? null : (
            <circle key={i} cx={px(lx)} cy={py(d)} r={9 * t} fill={K.acc} opacity={0.95} style={{ filter: glow(7) }} />
          );
        })}
        {/* 1/ln x */}
        {curve > 0 ? <polyline points={pts.join(" ")} fill="none" stroke={K.ink} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" /> : null}
      </svg>
      {ticks.map((e, i) => (
        <div
          key={e}
          style={{ position: "absolute", left: px(e) - 60, width: 120, top: PY0 + 22, textAlign: "center", color: K.ink2, opacity: ap(f, t0 + 6 + i * 3, 10) }}
        >
          <Tex tex={`10^{${e}}`} size={46} />
        </div>
      ))}
      <div style={{ position: "absolute", left: PX1 + 50, top: PY0 - 30, color: K.ink2, opacity: axis }}>
        <Tex tex="x" size={44} />
      </div>
      {guides.map(([v, tex], i) => (
        <div
          key={i}
          style={{
            position: "absolute",
            right: 1920 - PX0 + 22,
            top: py(v) - 56,
            height: 112,
            display: "flex",
            alignItems: "center",
            color: K.ink2,
            opacity: ap(f, t0 + 8 + i * 4, 12),
          }}
        >
          <Tex tex={tex} size={50} />
        </div>
      ))}
      <div style={{ position: "absolute", left: px(3.15), top: py(1 / (3.15 * Math.LN10)) - 150, color: K.ink, opacity: lbl, transform: `translateY(${(1 - lbl) * 10}px)` }}>
        <Tex tex="\frac{1}{\ln x}" size={56} display />
      </div>
      {/* 规律的公式卡片 */}
      <div style={{ position: "absolute", left: 0, right: 0, top: 58, display: "flex", justifyContent: "center", opacity: law, transform: `translateY(${(1 - law) * 12}px)` }}>
        <div
          style={{
            padding: "14px 40px 18px",
            borderRadius: 18,
            border: `2px solid ${rgba(K.acc, 0.55)}`,
            background: rgba(K.acc, 0.07),
            boxShadow: `0 0 28px ${rgba(K.acc, 0.18)}`,
            fontFamily: SANS,
            fontSize: 54,
            fontWeight: 500,
            color: K.ink,
            whiteSpace: "nowrap",
            letterSpacing: "0.02em",
          }}
        >
          <Mixed text="$x$ 附近：平均每 $\hl{\ln x}$ 个数有 1 个素数" size={54} />
        </div>
      </div>
    </>
  );
};

export const S2Sparse: React.FC = () => {
  const f = useCurrentFrame();
  const winOut = S2_WIN_OUT();
  return (
    <>
      <Shell from={S2_A_IN()} out={winOut}>
        <Window cx={560} label="1 ～ 100" inAt={S2_A_IN()} lightAt={S2_A_LIGHT()} lit={A_PRIMES} order={A_ORDER} step={1.6} />
        {f >= S2_B_IN() ? (
          <Window
            cx={1360}
            label={`${WIN_LO} ～ ${WIN_LO + 99}`}
            inAt={S2_B_IN()}
            lightAt={S2_B_LIGHT()}
            lit={B_PRIMES}
            order={B_ORDER}
            step={5}
          />
        ) : null}
      </Shell>
      <Shell from={S2_PLOT_IN()} out={S2_OUT()}>
        <Plot />
      </Shell>
    </>
  );
};
