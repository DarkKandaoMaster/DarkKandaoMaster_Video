// 误差 li(x) − π(x)（"按规律估算" − "实际个数"）从 x ≤ 100 开始，横轴一路拉远到 10⁸。两处用：
//  - 镜 5（s8，mode "open"）："数再大下去，误差会不会失控？"——没有包络带；纵轴按"到目前为止误差的最大值"缩放，
//    数据只画到横轴的 3/4，右边横轴继续往外伸、渐隐成虚线（更大的 x 还没算），误差线末端一个亮点在闪 —— 悬念，不加问号。
//  - 镜 8（s15，mode "band"）："如果猜想成立……都不会超过 √x · ln x"——包络带 ±√x·ln x 包住误差，纵轴按包络右端缩放
//    （误差和包络同一比例尺），拉远到 10⁸ 误差一直在带子里；说到"不会超过"时带子边缘发亮、标出 ±√x · ln x。
import React from "react";
import { useCurrentFrame } from "remotion";
import { EASE_CAMERA, mix, progress } from "../../base/anim";
import { ERR_ZOOM } from "../numbers.generated";
import { K, SANS, glow, rgba } from "../style";
import { Shell, ap } from "../kit";
import { Tex } from "../Tex";

export const ZOOM_DUR = 120;

const X0 = 170;

const env = (x: number) => Math.sqrt(x) * Math.log(x);

/** 误差绝对值的前缀最大值（open 模式纵轴用） */
const PREFIX_MAX: number[] = (() => {
  const out: number[] = [];
  let m = 0;
  for (const [, e] of ERR_ZOOM) {
    m = Math.max(m, Math.abs(e));
    out.push(m);
  }
  return out;
})();
const maxUpTo = (x: number) => {
  let lo = 0;
  let hi = ERR_ZOOM.length - 1;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (ERR_ZOOM[mid][0] <= x) lo = mid;
    else hi = mid - 1;
  }
  return PREFIX_MAX[lo];
};

const fmt = (v: number) => {
  // 两位有效数字的整数（滚动读数用；终点正好 100000000）
  if (v < 100) return String(Math.round(v));
  const e = Math.floor(Math.log10(v));
  const m = Math.round(v / Math.pow(10, e - 1));
  return String(m * Math.pow(10, e - 1));
};

export const ErrZoom: React.FC<{
  mode: "open" | "band";
  from: number; // 入场（坐标轴）
  zoomAt: number; // 开始拉远
  out: number; // 开始退场
  calmAt?: number; // band：带子边缘发亮 + 标签
}> = ({ mode, from, zoomAt, out, calmAt = 1e9 }) => {
  const f = useCurrentFrame();
  const band = mode === "band";
  // band：上下对称（包络 ±）；open：误差基本都在 0 上方，横轴放低、只用上半，画面更满
  const CY = band ? 505 : 760;
  const H = band ? 330 : 560;
  const X1 = band ? 1730 : 1430; // 数据画到哪
  const inA = progress(f, from, 18, EASE_CAMERA);
  const z = progress(f, zoomAt, ZOOM_DUR, EASE_CAMERA);
  const XM = Math.pow(10, mix(2, 8, z));
  const YR = band ? 1.2 * env(XM) : 1.35 * Math.max(3, maxUpTo(XM));
  const sx = (x: number) => X0 + (x / XM) * (X1 - X0);
  const sy = (v: number) => CY - (v / YR) * H;
  const draw = progress(f, from + 4, 26, EASE_CAMERA); // 入场时误差线从左往右画
  const xEnd = mix(2, XM, draw);
  const bandIn = band ? progress(f, from + 10, 24, EASE_CAMERA) : 0;
  const calm = progress(f, calmAt, 20);

  // 包络
  const up: string[] = [];
  const dn: string[] = [];
  if (band) {
    const xb = mix(2, XM, bandIn);
    const N = 260;
    for (let i = 0; i <= N; i++) {
      const x = 2 + ((xb - 2) * i) / N;
      const e = env(x);
      up.push(`${sx(x).toFixed(1)},${sy(e).toFixed(1)}`);
      dn.unshift(`${sx(x).toFixed(1)},${sy(-e).toFixed(1)}`);
    }
  }
  // 误差：按像素列聚合（每列保留最小、最大），保住锯齿又不至于点太多
  const pts: string[] = [];
  let col = -1;
  let lo = 0;
  let hi = 0;
  let loK = 0;
  let hiK = 0;
  let lastY = CY;
  const flush = () => {
    if (col < 0) return;
    const x = X0 + col;
    if (lo === hi) pts.push(`${x},${sy(lo).toFixed(1)}`);
    else if (loK <= hiK) pts.push(`${x},${sy(lo).toFixed(1)}`, `${x},${sy(hi).toFixed(1)}`);
    else pts.push(`${x},${sy(hi).toFixed(1)}`, `${x},${sy(lo).toFixed(1)}`);
  };
  for (let k = 0; k < ERR_ZOOM.length; k++) {
    const [x, e] = ERR_ZOOM[k];
    if (x > xEnd) break;
    lastY = sy(e);
    const c = Math.round(sx(x) - X0);
    if (c !== col) {
      flush();
      col = c;
      lo = hi = e;
      loK = hiK = k;
      continue;
    }
    if (e < lo) {
      lo = e;
      loK = k;
    }
    if (e > hi) {
      hi = e;
      hiK = k;
    }
  }
  flush();
  const tipX = sx(Math.min(xEnd, XM));

  const edge = 0.6 + 0.4 * calm;
  // 横轴刻度：m·10^k，拉远时从右往左滑、挤到原点 —— 让"数到更大"看得见
  const ticks: Array<{ x: number; major: boolean; k: number }> = [];
  for (let k = 1; k <= 8; k++) {
    for (let m = 1; m <= 9; m++) {
      const v = m * Math.pow(10, k);
      if (v > XM * 1.0001) break;
      const x = sx(v);
      if (x - X0 < 6) continue;
      ticks.push({ x, major: m === 1, k });
    }
  }
  const tail = band ? 0 : progress(f, from + 10, 30, EASE_CAMERA); // open：横轴继续往右伸出去
  const tipPulse = 0.6 + 0.4 * Math.cos(f * 0.16);
  return (
    <Shell from={from} out={out}>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        <defs>
          <linearGradient id="errtail" gradientUnits="userSpaceOnUse" x1={X1} y1={0} x2={1840} y2={0}>
            <stop offset="0" stopColor={K.axis} stopOpacity={1} />
            <stop offset="1" stopColor={K.axis} stopOpacity={0} />
          </linearGradient>
        </defs>
        <line x1={X0} x2={mix(X0, X1 + (band ? 30 : 0), inA)} y1={CY} y2={CY} stroke={K.axis} strokeWidth={2.5} />
        {tail > 0 ? <line x1={X1} x2={mix(X1, 1840, tail)} y1={CY} y2={CY} stroke="url(#errtail)" strokeWidth={2.5} strokeDasharray="8 10" /> : null}
        <line x1={X0} x2={X0} y1={mix(CY, CY - H - 20, inA)} y2={mix(CY, CY + (band ? H + 20 : 24), inA)} stroke={K.axis} strokeWidth={2.5} />
        {ticks.map((t, i) => (
          <line
            key={i}
            x1={t.x}
            x2={t.x}
            y1={CY - (t.major ? 12 : 6)}
            y2={CY + (t.major ? 12 : 6)}
            stroke={K.axis}
            strokeWidth={t.major ? 2.5 : 1.5}
            opacity={inA * Math.min(1, (t.x - X0) / 60)}
          />
        ))}
        {band && bandIn > 0 ? (
          <>
            <polygon points={[...up, ...dn].join(" ")} fill={rgba(K.ink, 0.07 + 0.03 * calm)} />
            <polyline points={up.join(" ")} fill="none" stroke={rgba(K.ink, edge)} strokeWidth={3} style={calm > 0 ? { filter: glow(8 * calm, K.ink, 0.5) } : undefined} />
            <polyline points={dn.join(" ")} fill="none" stroke={rgba(K.ink, edge)} strokeWidth={3} style={calm > 0 ? { filter: glow(8 * calm, K.ink, 0.5) } : undefined} />
          </>
        ) : null}
        {draw > 0 ? <polyline points={pts.join(" ")} fill="none" stroke={K.acc} strokeWidth={3.5} strokeLinejoin="round" style={{ filter: glow(7) }} /> : null}
        {!band && draw >= 1 ? (
          <>
            <circle cx={tipX} cy={lastY} r={16 + 8 * tipPulse} fill={K.acc} opacity={0.12 * tipPulse} />
            <circle cx={tipX} cy={lastY} r={7} fill={K.accHot} style={{ filter: glow(10 * tipPulse) }} />
          </>
        ) : null}
      </svg>
      <div style={{ position: "absolute", right: 1920 - X0 + 16, top: CY - 22, fontFamily: SANS, fontSize: 30, color: K.ink2, opacity: inA }}>0</div>
      <div style={{ position: "absolute", left: X0 + 40, top: CY - H - 14, fontFamily: SANS, fontSize: 40, fontWeight: 500, color: K.acc, opacity: ap(f, from + 14, 12) }}>误差</div>
      {ticks
        .filter((t) => t.major && t.x - X0 > 300)
        .map((t) => (
          <div
            key={`l${t.k}`}
            style={{ position: "absolute", left: t.x - 60, width: 120, top: CY + 18, textAlign: "center", color: K.ink2, opacity: inA * Math.min(1, (t.x - X0 - 300) / 80) }}
          >
            <Tex tex={`10^{${t.k}}`} size={38} />
          </div>
        ))}
      {band ? (
        <div style={{ position: "absolute", left: 1730 - 440, top: CY - H - 52, color: K.ink, opacity: ap(f, calmAt, 14), transform: `translateY(${(1 - ap(f, calmAt, 14)) * 10}px)` }}>
          <Tex tex="\pm\sqrt{x} \cdot \ln x" size={58} />
        </div>
      ) : null}
      <div
        style={{
          position: "absolute",
          right: 1920 - (band ? 1730 : X1) - 30,
          top: band ? CY + H + 22 : CY + 76,
          display: "flex",
          alignItems: "baseline",
          gap: 14,
          color: K.ink2,
          opacity: inA,
        }}
      >
        <Tex tex="x" size={42} />
        <span style={{ fontFamily: SANS, fontSize: 36 }}>≤</span>
        <span style={{ fontFamily: SANS, fontSize: 42, fontWeight: 500, color: z > 0 ? K.ink : K.ink2, fontVariantNumeric: "tabular-nums" }}>{fmt(XM)}</span>
      </div>
    </Shell>
  );
};
