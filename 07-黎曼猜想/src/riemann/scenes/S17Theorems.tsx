// 镜 10（s17）："一" 出现 → 根节点"黎曼猜想"（虚线框）→ 一大片小卡片（300 张，代表上千条定理；卡片上只有抽象的横线，
// 不写定理名）从根往外一圈圈出现，每张都用一根细虚线挂在根上 → 旁白说完，根节点亮起，光沿每根线往下走，
// 走到哪张卡片哪张就由虚变实（离根近的先亮，一波波往外）。
import React from "react";
import { useCurrentFrame } from "remotion";
import { progress } from "../../base/anim";
import { K, glow, rgba } from "../style";
import { EXIT, Shell } from "../kit";
import { AT, END, q } from "../timeline";
import { LitPath, Mark, RootNode, drawP } from "./Hang";

const ROOT_X = 960;
const ROOT_Y = 205;
const COLS = 30;
const ROWS = 10;
const CW = 34;
const CH = 22;
const PX = 48;
const PY = 40;
const X0 = ROOT_X - ((COLS - 1) * PX) / 2;
const Y0 = 468;

const rand = (seed: number) => {
  const x = Math.sin(seed * 91.345 + 17.17) * 24634.6345;
  return x - Math.floor(x);
};

type Card = { x: number; y: number; d: string; len: number; rank: number; tilt: number };

const CARDS: Card[] = (() => {
  const out: Omit<Card, "rank">[] = [];
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      const k = r * COLS + c;
      const x = X0 + c * PX + (rand(k + 1) - 0.5) * 10;
      const y = Y0 + r * PY + (rand(k + 501) - 0.5) * 8;
      const sx = ROOT_X;
      const sy = ROOT_Y + 36;
      const ty = y - CH / 2;
      const c1y = sy + 120;
      const c2y = ty - 110 - r * 4;
      const d = `M ${sx} ${sy} C ${sx} ${c1y}, ${x.toFixed(1)} ${c2y.toFixed(1)}, ${x.toFixed(1)} ${ty.toFixed(1)}`;
      // 曲线长度：采样近似
      let len = 0;
      let px = sx;
      let py = sy;
      for (let i = 1; i <= 24; i++) {
        const t = i / 24;
        const u = 1 - t;
        const bx = u * u * u * sx + 3 * u * u * t * sx + 3 * u * t * t * x + t * t * t * x;
        const by = u * u * u * sy + 3 * u * u * t * c1y + 3 * u * t * t * c2y + t * t * t * ty;
        len += Math.hypot(bx - px, by - py);
        px = bx;
        py = by;
      }
      out.push({ x, y, d, len, tilt: (rand(k + 901) - 0.5) * 4 });
    }
  }
  const order = out.map((c, i) => [c.len + rand(i + 1301) * 60, i] as const).sort((a, b) => a[0] - b[0]);
  const rank: number[] = new Array(out.length);
  order.forEach(([, i], j) => (rank[i] = j));
  return out.map((c, i) => ({ ...c, rank: rank[i] }));
})();
const MAXLEN = Math.max(...CARDS.map((c) => c.len));

export const S9_FROM = () => AT.s17 - 6;
export const S9_ROOT = () => AT.s17 + 16;
export const S9_CARDS = () => q("s17", "上千条");
const CARDS_DUR = 40;
/** 旁白说完 → 根节点亮 */
export const S9_LIGHT = () => END.s17 - 2;
const TRAVEL = 34; // 光走到最远那张卡片用的帧数
/** 卡片 i 被光照到的帧 */
const arrive = (c: Card) => S9_LIGHT() + 5 + (c.len / MAXLEN) * TRAVEL;
/** 每一波卡片变实的大致时刻（给音效用：近、中、远三波） */
export const S9_WAVES = () => [0.45, 0.72, 1].map((r) => S9_LIGHT() + 5 + r * TRAVEL);
export const S9_OUT = () => AT.s18 - EXIT - 7;

export const S17Theorems: React.FC = () => {
  const f = useCurrentFrame();
  const rootA = progress(f, S9_ROOT(), 14);
  const rootLit = progress(f, S9_LIGHT(), 10);
  const start = S9_CARDS();
  const light0 = S9_LIGHT() + 5;

  return (
    <Shell from={S9_FROM()} out={S9_OUT()}>
      <Mark f={f} at={AT.s17} ch="一" />
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        {/* 挂线 */}
        {CARDS.map((c, i) => {
          const a0 = start + (c.rank / CARDS.length) * CARDS_DUR;
          const draw = drawP(f, a0 - 4, 12);
          const lt = f < light0 ? 0 : Math.min(1, (f - light0) / Math.max(1, arrive(c) - light0));
          return <LitPath key={i} d={c.d} draw={draw} light={lt} width={1.1} dimA={0.24} litA={0.3} dash="3 5" headA={0.35} />;
        })}
      </svg>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, filter: rootLit > 0 ? glow(6, K.acc, 0.6) : undefined }}>
        {/* 卡片 */}
        {CARDS.map((c, i) => {
          const a0 = start + (c.rank / CARDS.length) * CARDS_DUR;
          const a = progress(f, a0, 10);
          if (a <= 0) return null;
          const solid = progress(f, arrive(c), 8);
          const flash = solid > 0 && solid < 1 ? 1 - progress(f, arrive(c), 12) : 0;
          const x = c.x - CW / 2;
          const y = c.y - CH / 2 + (1 - a) * 8;
          return (
            <g key={i} opacity={a} transform={`rotate(${c.tilt * (1 - solid)} ${c.x} ${c.y})`}>
              <rect
                x={x}
                y={y}
                width={CW}
                height={CH}
                rx={3}
                fill={rgba(K.acc, 0.17 * solid)}
                stroke={solid > 0.4 ? K.acc : K.ink2}
                strokeOpacity={solid > 0.4 ? 0.55 + 0.45 * solid : 0.42}
                strokeWidth={solid > 0.4 ? 1.6 : 1.2}
                strokeDasharray={solid > 0.4 ? undefined : "3 3"}
              />
              <line x1={x + 6} x2={x + CW - 7} y1={y + 8} y2={y + 8} stroke={solid > 0.4 ? K.accHot : K.ink2} strokeWidth={1.4} opacity={0.3 + 0.45 * solid} />
              <line x1={x + 6} x2={x + CW - 14} y1={y + 14} y2={y + 14} stroke={solid > 0.4 ? K.accHot : K.ink2} strokeWidth={1.4} opacity={0.3 + 0.45 * solid} />
              {flash > 0 ? (
                <rect x={x - 4 * (1 - flash)} y={y - 4 * (1 - flash)} width={CW + 8 * (1 - flash)} height={CH + 8 * (1 - flash)} rx={4} fill="none" stroke={K.accHot} strokeWidth={1.5} opacity={flash} />
              ) : null}
            </g>
          );
        })}
      </svg>
      <RootNode cx={ROOT_X} cy={ROOT_Y} appear={rootA} lit={rootLit} />
    </Shell>
  );
};
