// 镜 11（s18 + 片尾）："二" 出现 → 说到"加密"出一把开着的锁 → "大素数上"左边出一个真实的 40 位素数（脚本算的）→
// "一些算法"中间出算法节点，大素数 → 算法 → 锁连成一条链（算法 → 锁这一段是虚线：可靠性没保证）→
// "假设黎曼猜想成立"：上方出根节点，一根虚线挂到算法上 → "真的成立"：根节点亮，光顺着虚线到算法、再一路走到锁，
// 锁合上、发光 → 定格约 1 秒收尾。
import React from "react";
import { Easing, useCurrentFrame } from "remotion";
import { EASE_CAMERA, mix, progress } from "../../base/anim";
import { BIG_PRIME } from "../numbers.generated";
import { K, SANS, glow, rgba } from "../style";
import { ap } from "../kit";
import { AT, p, q } from "../timeline";
import { LitPath, Mark, RootNode, drawP } from "./Hang";

const CY = 615;
const PRIME_X = 430;
const PRIME_W = 430;
const PRIME_H = 132;
const ALG_X = 960;
const ALG_W = 184;
const ALG_H = 150;
const LOCK_X = 1490;
const ROOT_Y = 268;

const DIGITS = [BIG_PRIME.slice(0, 20), BIG_PRIME.slice(20)];

export const S10_FROM = () => AT.s18 - 5;
export const S10_LOCK = () => q("s18", "加密");
export const S10_PRIME = () => q("s18", "大素数上");
export const S10_ALG = () => q("s18", "一些算法") - 2;
export const S10_ROOT = () => q("s18", "假设黎曼猜想");
export const S10_LIGHT = () => q("s18", "真的成立");
const DOWN = 16; // 根 → 算法
const ACROSS = 18; // 算法 → 锁
export const S10_ALG_LIT = () => S10_LIGHT() + 4 + DOWN;
/** 光到锁、锁合上的帧（不早于说"这些加密"） */
export const S10_CLOSE = () => Math.max(S10_ALG_LIT() + ACROSS, p("s18", "这些加密") + 2);

const BACK = Easing.out(Easing.back(1.4));

/** 锁的图形：open 0 = 合上，1 = 打开；lit 发光 */
const Lock: React.FC<{ cx: number; cy: number; open: number; lit: number; a: number }> = ({ cx, cy, open, lit, a }) => {
  const bw = 132;
  const bh = 104;
  const top = cy - bh / 2 + 22;
  const sw = 40;
  const lift = 30 * open;
  return (
    <g opacity={a} style={lit > 0 ? { filter: glow(16 * lit) } : undefined}>
      <path
        d={`M ${cx - sw} ${top + 4} L ${cx - sw} ${top - 34} A ${sw} ${sw} 0 0 1 ${cx + sw} ${top - 34} L ${cx + sw} ${top + 4}`}
        transform={`translate(0 ${-lift})`}
        fill="none"
        stroke={lit > 0.5 ? K.acc : K.ink2}
        strokeWidth={11}
        strokeLinecap="round"
        opacity={0.85 + 0.15 * lit}
      />
      <rect
        x={cx - bw / 2}
        y={top}
        width={bw}
        height={bh}
        rx={16}
        fill={lit > 0 ? rgba(K.acc, 0.22 * lit) : rgba(K.ink, 0.05)}
        stroke={lit > 0.5 ? K.acc : K.ink2}
        strokeWidth={3}
      />
      <circle cx={cx} cy={top + 42} r={11} fill={lit > 0.5 ? K.accHot : K.ink2} opacity={0.9} />
      <rect x={cx - 4.5} y={top + 46} width={9} height={30} rx={4} fill={lit > 0.5 ? K.accHot : K.ink2} opacity={0.9} />
    </g>
  );
};

/** 齿轮小图标（算法节点里） */
const Gear: React.FC<{ cx: number; cy: number; r: number; rot: number; color: string }> = ({ cx, cy, r, rot, color }) => {
  const teeth = 8;
  const pts: string[] = [];
  for (let i = 0; i < teeth * 2; i++) {
    const ang = (i / (teeth * 2)) * Math.PI * 2 + rot;
    const rr = i % 2 === 0 ? r : r * 0.78;
    const a0 = ang - Math.PI / (teeth * 2) * 0.55;
    const a1 = ang + Math.PI / (teeth * 2) * 0.55;
    pts.push(`${(cx + rr * Math.cos(a0)).toFixed(1)},${(cy + rr * Math.sin(a0)).toFixed(1)}`);
    pts.push(`${(cx + rr * Math.cos(a1)).toFixed(1)},${(cy + rr * Math.sin(a1)).toFixed(1)}`);
  }
  return (
    <g>
      <polygon points={pts.join(" ")} fill="none" stroke={color} strokeWidth={3} strokeLinejoin="round" />
      <circle cx={cx} cy={cy} r={r * 0.32} fill="none" stroke={color} strokeWidth={3} />
    </g>
  );
};

const Arrow: React.FC<{ x1: number; x2: number; y: number; draw: number; color: string; dashed?: boolean; light?: number }> = ({
  x1,
  x2,
  y,
  draw,
  color,
  dashed,
  light = 0,
}) => {
  if (draw <= 0) return null;
  const xe = mix(x1, x2, draw);
  const d = `M ${x1} ${y} L ${x2} ${y}`;
  return (
    <>
      {dashed ? (
        <LitPath d={`M ${x1} ${y} L ${xe} ${y}`} draw={1} light={0} width={3} dimA={0.6} dash="9 9" />
      ) : (
        <line x1={x1} x2={xe} y1={y} y2={y} stroke={color} strokeWidth={3} opacity={0.7} />
      )}
      {light > 0 ? <LitPath d={d} draw={1} light={light} width={3.4} dimA={0} litA={1} /> : null}
      <path
        d={`M ${xe - 14} ${y - 9} L ${xe} ${y} L ${xe - 14} ${y + 9}`}
        fill="none"
        stroke={light >= 1 ? K.acc : color}
        strokeWidth={3}
        strokeLinecap="round"
        strokeLinejoin="round"
        opacity={draw > 0.9 ? 0.85 : 0}
      />
    </>
  );
};

export const S18Crypto: React.FC = () => {
  const f = useCurrentFrame();
  const lockA = ap(f, S10_LOCK(), 16);
  const primeA = ap(f, S10_PRIME(), 14);
  const typed = Math.floor(mix(0, 40, progress(f, S10_PRIME() + 4, 26, (t) => t)));
  const algA = progress(f, S10_ALG(), 16, BACK);
  const pa = drawP(f, S10_ALG() - 6, 16); // 大素数 → 算法
  const al = drawP(f, S10_ALG() + 8, 16); // 算法 → 锁（虚线）
  const rootA = progress(f, S10_ROOT(), 14);
  const hang = drawP(f, S10_ROOT() + 6, 16); // 根 → 算法（虚线）
  const rootLit = progress(f, S10_LIGHT(), 10);
  const down = progress(f, S10_LIGHT() + 4, DOWN, EASE_CAMERA);
  const algLit = progress(f, S10_ALG_LIT(), 10);
  const across = progress(f, S10_ALG_LIT(), S10_CLOSE() - S10_ALG_LIT(), EASE_CAMERA);
  const close = progress(f, S10_CLOSE(), 10, BACK);
  const lockLit = progress(f, S10_CLOSE() + 2, 14);
  const ring = progress(f, S10_CLOSE() + 4, 26);
  const gearRot = (Math.min(f, S10_ALG_LIT()) - S10_ALG()) * 0.012; // 算法亮起后就停转（片尾定格）

  const algColor = algLit > 0.5 ? K.acc : K.ink2;

  return (
    <SceneShell>
      <Mark f={f} at={AT.s18} ch="二" />
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        {/* 根 → 算法 */}
        <LitPath d={`M ${ALG_X} ${ROOT_Y + 36} L ${ALG_X} ${mix(ROOT_Y + 36, CY - ALG_H / 2 - 4, hang)}`} draw={hang > 0 ? 1 : 0} light={0} width={2.4} dimA={0.6} dash="8 8" />
        {down > 0 ? <LitPath d={`M ${ALG_X} ${ROOT_Y + 36} L ${ALG_X} ${CY - ALG_H / 2 - 4}`} draw={1} light={down} width={3} dimA={0} litA={1} /> : null}
        {/* 大素数 → 算法 → 锁 */}
        <Arrow x1={PRIME_X + PRIME_W / 2 + 14} x2={ALG_X - ALG_W / 2 - 14} y={CY} draw={pa} color={K.ink2} />
        <Arrow x1={ALG_X + ALG_W / 2 + 14} x2={LOCK_X - 92} y={CY} draw={al} color={K.ink2} dashed light={across} />
        {/* 大素数的框 */}
        <rect
          x={PRIME_X - PRIME_W / 2}
          y={CY - PRIME_H / 2 + (1 - primeA) * 10}
          width={PRIME_W}
          height={PRIME_H}
          rx={14}
          fill={rgba(K.ink, 0.04)}
          stroke={K.ink2}
          strokeWidth={2}
          opacity={primeA * 0.8}
        />
        {/* 算法节点 */}
        {algA > 0 ? (
          <g transform={`translate(${ALG_X} ${CY}) scale(${0.85 + 0.15 * algA}) translate(${-ALG_X} ${-CY})`} opacity={Math.min(1, algA)}>
            <rect
              x={ALG_X - ALG_W / 2}
              y={CY - ALG_H / 2}
              width={ALG_W}
              height={ALG_H}
              rx={18}
              fill={rgba(K.acc, 0.16 * algLit)}
              stroke={algColor}
              strokeWidth={algLit > 0.5 ? 3 : 2}
              style={algLit > 0 ? { filter: glow(12 * algLit) } : undefined}
            />
            <Gear cx={ALG_X} cy={CY - 22} r={30} rot={gearRot} color={algColor} />
          </g>
        ) : null}
        {/* 锁 */}
        <Lock cx={LOCK_X} cy={CY} open={1 - close} lit={lockLit} a={lockA} />
        {ring > 0 && ring < 1 ? (
          <circle cx={LOCK_X} cy={CY + 20} r={80 + 90 * ring} fill="none" stroke={K.accHot} strokeWidth={2.5} opacity={(1 - ring) * 0.8} />
        ) : null}
      </svg>
      {/* 40 位大素数（两行各 20 位，逐位打出来） */}
      <div
        style={{
          position: "absolute",
          left: PRIME_X - PRIME_W / 2,
          width: PRIME_W,
          top: CY - PRIME_H / 2 + (1 - primeA) * 10,
          height: PRIME_H,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 4,
          fontFamily: SANS,
          fontSize: 32,
          letterSpacing: "0.04em",
          color: K.ink,
          opacity: primeA,
          fontVariantNumeric: "tabular-nums",
        }}
      >
        {DIGITS.map((row, r) => {
          const shown = Math.max(0, Math.min(20, typed - r * 20));
          return (
            <div key={r} style={{ whiteSpace: "pre" }}>
              {row.slice(0, shown)}
              <span style={{ opacity: 0 }}>{row.slice(shown)}</span>
            </div>
          );
        })}
      </div>
      {/* 算法节点的字 */}
      <div
        style={{
          position: "absolute",
          left: ALG_X - ALG_W / 2,
          width: ALG_W,
          top: CY + 18,
          textAlign: "center",
          fontFamily: SANS,
          fontSize: 32,
          fontWeight: 500,
          color: algLit > 0.5 ? K.accHot : K.ink,
          opacity: Math.min(1, algA),
        }}
      >
        算法
      </div>
      <RootNode cx={ALG_X} cy={ROOT_Y} appear={rootA} lit={rootLit} />
    </SceneShell>
  );
};

/** 最后一镜：不退场，一直留到片尾定格 */
const SceneShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const f = useCurrentFrame();
  if (f < S10_FROM()) return null;
  return <div style={{ position: "absolute", inset: 0 }}>{children}</div>;
};
