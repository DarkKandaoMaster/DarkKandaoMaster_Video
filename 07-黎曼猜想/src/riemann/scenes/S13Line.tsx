// 镜 7（s13～s14）：只看上半平面、临界带附近。非平凡零点一个个落下来 → "实部为 1/2" 那个刻度亮起 →
// Re(s) = 1/2 的竖线自下而上画出、发亮，经过每个零点时零点闪一下 → 镜头沿线向上推，更多零点（前 30 个）都压在线上。
import React from "react";
import { Easing, useCurrentFrame } from "remotion";
import { EASE_CAMERA, mix, progress } from "../../base/anim";
import { ZEROS } from "../numbers.generated";
import { K, SANS, glow, rgba } from "../style";
import { EXIT, Shell, ap } from "../kit";
import { Tex } from "../Tex";
import { AT, p, q } from "../timeline";

const BOUNCE = Easing.out(Easing.back(1.6));

const RX = 960; // Re = 1/2
const UX = 300;
const RY = 790; // 实轴（镜头不动时）
const UY = 21;
const X = (re: number) => RX + (re - 0.5) * UX;

export const S4_ZEROS = () => p("s13", "非平凡");
export const S4_HALF = () => q("s13", "二分之一");
export const S4_LINE = () => q("s13", "那条直线");
export const LINE_DUR = 20;
export const S4_PUSH = () => S4_LINE() + 22;
export const PUSH_DUR = 42;
export const S4_OUT = () => AT.s15 - EXIT - 14;
/** "这就是黎曼猜想"：线不再呼吸，稳住 */
export const S4_STILL = () => AT.s14;
const CAM_TO = 68;
const FIRST = ZEROS.filter((t) => t < 34).length; // 一开始就在画面里的零点个数
/** 标签放线的哪一边：和同侧上一个标签挨得太近（< 38 px）就换到另一边，免得数字叠在一起 */
const SIDE: Array<1 | -1> = (() => {
  const out: Array<1 | -1> = [];
  let lastR = -1e9;
  let lastL = -1e9;
  for (const t of ZEROS) {
    if ((t - lastR) * UY >= 38) {
      out.push(1);
      lastR = t;
    } else {
      out.push(-1);
      lastL = t;
    }
  }
  void lastL;
  return out;
})();

/** 零点 i 的出现帧：画面里的那几个按旁白一个个落下；更高的跟着线一起出现（镜头推上去时才进画面） */
export const s4ZeroAt = (i: number) => (i < FIRST ? S4_ZEROS() + 4 + i * 7 : S4_LINE() + LINE_DUR);
/** 竖线经过零点 i 的帧（线从实轴往上匀速画到画面顶） */
export const s4PassAt = (i: number) => S4_LINE() + (ZEROS[i] * UY / (RY + 40)) * LINE_DUR;

export const S13Line: React.FC = () => {
  const f = useCurrentFrame();
  const cam = mix(0, CAM_TO, progress(f, S4_PUSH(), PUSH_DUR, EASE_CAMERA));
  const Y = (im: number) => RY - (im - cam) * UY;
  const axes = progress(f, AT.s13 - 6, 18, EASE_CAMERA);
  const half = progress(f, S4_HALF(), 12);
  const line = progress(f, S4_LINE(), LINE_DUR); // 线性：零点闪光时刻按它算
  const lineTop = mix(Y(0), -40, line);
  const still = progress(f, S4_STILL(), 20);
  const pm = progress(f, S4_PUSH(), PUSH_DUR, EASE_CAMERA);
  const mask = pm > 0 ? `linear-gradient(to bottom, #000 ${mix(100, 76, pm)}%, transparent ${mix(100, 84, pm)}%)` : "none";
  const glowPulse = line > 0 ? mix(0.75 + 0.25 * Math.sin((f - S4_LINE()) * 0.12), 1, still) : 0;

  return (
    <Shell from={AT.s13 - 8} out={S4_OUT()}>
      {/* 镜头上推后零点和标签会滑到字幕区：推镜时下缘渐隐 */}
      <div style={{ position: "absolute", inset: 0, WebkitMaskImage: mask, maskImage: mask }}>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        {/* 临界带 0 < Re < 1（极淡） */}
        <rect x={X(0)} y={-20} width={UX} height={Math.max(0, Y(0) + 20)} fill={rgba(K.ink, 0.035)} opacity={axes} />
        {/* 实轴、虚轴 */}
        <line x1={mix(X(0.5), X(-1.6), axes)} x2={mix(X(0.5), X(2.6), axes)} y1={Y(0)} y2={Y(0)} stroke={K.axis} strokeWidth={2.5} />
        <line x1={X(0)} x2={X(0)} y1={Y(0)} y2={mix(Y(0), -20, axes)} stroke={K.axis} strokeWidth={2.5} />
        <line x1={X(1)} x2={X(1)} y1={Y(0)} y2={mix(Y(0), -20, axes)} stroke={K.faint} strokeWidth={2} strokeDasharray="6 10" />
        {[0, 0.5, 1].map((re) => (
          <line key={re} x1={X(re)} x2={X(re)} y1={Y(0)} y2={Y(0) + 12} stroke={re === 0.5 ? mixC(half) : K.axis} strokeWidth={2.5} opacity={re === 0.5 ? half : axes} />
        ))}
        {/* Re = 1/2 的线 */}
        {line > 0 ? (
          <>
            <line x1={RX} x2={RX} y1={Y(0)} y2={lineTop} stroke={K.acc} strokeWidth={14} opacity={0.12 * glowPulse} />
            <line x1={RX} x2={RX} y1={Y(0)} y2={lineTop} stroke={K.acc} strokeWidth={4} style={{ filter: glow(10 * glowPulse) }} />
          </>
        ) : null}
        {/* 零点 */}
        {ZEROS.map((t, i) => {
          const a0 = s4ZeroAt(i);
          const a = progress(f, a0, 14, BOUNCE);
          if (a <= 0) return null;
          const y = Y(t);
          if (y < -40 || y > 1120) return null;
          const drop = i < FIRST ? (1 - progress(f, a0, 14, EASE_CAMERA)) * 70 : 0;
          const pass = progress(f, s4PassAt(i), 16);
          const on = i < FIRST ? pass : 1;
          return (
            <g key={i}>
              {pass > 0 && pass < 1 && i < FIRST ? (
                <circle cx={RX} cy={y} r={13 + 34 * pass} fill="none" stroke={K.accHot} strokeWidth={2.5} opacity={1 - pass} />
              ) : null}
              <circle
                cx={RX}
                cy={y - drop}
                r={12 * Math.min(1, a)}
                fill={on > 0.5 ? K.acc : rgba(K.acc, 0.85)}
                stroke={on > 0.5 ? K.accHot : K.acc}
                strokeWidth={on > 0.5 ? 2 : 0}
                style={{ filter: glow(8 + 8 * on) }}
              />
            </g>
          );
        })}
      </svg>
      {/* 零点虚部（脚本算的，保留 2 位） */}
      {ZEROS.map((t, i) => {
        const a = ap(f, s4ZeroAt(i) + 6, 12);
        const y = Y(t);
        if (a <= 0 || y < -40 || y > 1120) return null;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              ...(SIDE[i] === 1 ? { left: RX + 34 } : { right: 1920 - RX + 34 }),
              top: y - 22,
              fontFamily: SANS,
              fontSize: 32,
              color: K.ink2,
              opacity: a * 0.9,
              fontVariantNumeric: "tabular-nums",
            }}
          >
            {t.toFixed(2)}
          </div>
        );
      })}
      {/* 刻度标签 */}
      {[
        [0, "0"],
        [1, "1"],
      ].map(([re, s]) => (
        <div
          key={s as string}
          style={{ position: "absolute", left: X(re as number) - 40, width: 80, top: Y(0) + 18, textAlign: "center", color: K.ink2, opacity: axes }}
        >
          <Tex tex={s as string} size={38} />
        </div>
      ))}
      <div style={{ position: "absolute", left: RX - 60, width: 120, top: Y(0) + 16, display: "flex", justifyContent: "center", color: K.acc, opacity: half, transform: `translateY(${(1 - half) * 10}px)` }}>
        <Tex tex="\frac{1}{2}" size={44} display />
      </div>
      <div style={{ position: "absolute", left: X(2.6) + 12, top: Y(0) - 22, fontFamily: SANS, fontSize: 32, color: K.ink2, opacity: axes }}>实部</div>
      <div style={{ position: "absolute", left: X(0) - 92, top: Math.max(24, Y(33.2)), fontFamily: SANS, fontSize: 32, color: K.ink2, opacity: axes * (1 - progress(f, S4_PUSH(), 12)) }}>
        虚部
      </div>
      </div>
    </Shell>
  );
};

const mixC = (t: number) => (t > 0.5 ? K.acc : K.axis);
