// 第 9、10 镜共用的小件：段落序号（一 / 二）、根节点"黎曼猜想"（未亮 = 虚线框，亮 = 青色实框发光）、
// 会被"光"走过的连线（底下一条暗虚线，上面一条按 pathLength 推进的亮实线 + 一小段更亮的光头）。
import React from "react";
import { EASE_CAMERA, progress } from "../../base/anim";
import { K, SANS, glow, rgba } from "../style";
import { ap } from "../kit";

/** 左上角的段落序号：细圆圈里一个"一 / 二"（单独一横容易看成破折号，套圈才像序号）；淡入 + 圆圈画出 */
export const Mark: React.FC<{ f: number; at: number; ch: string }> = ({ f, at, ch }) => {
  const a = ap(f, at, 16);
  const ring = drawP(f, at, 18);
  const cx = 196;
  const cy = 132;
  const r = 46;
  return (
    <>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        <circle
          cx={cx}
          cy={cy}
          r={r}
          fill={rgba(K.acc, 0.06 * a)}
          stroke={K.acc}
          strokeWidth={2.5}
          pathLength={1}
          strokeDasharray={`${ring} 2`}
          transform={`rotate(-90 ${cx} ${cy})`}
          opacity={0.9}
          style={{ filter: glow(6 * a, K.acc, 0.5) }}
        />
      </svg>
      <div
        style={{
          position: "absolute",
          left: cx - r,
          width: 2 * r,
          top: cy - r,
          height: 2 * r,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontFamily: SANS,
          fontSize: 50,
          fontWeight: 500,
          lineHeight: 1,
          color: K.acc,
          opacity: a,
          transform: `scale(${0.9 + 0.1 * a})`,
          textShadow: `0 0 14px ${rgba(K.acc, 0.45)}`,
        }}
      >
        {ch}
      </div>
    </>
  );
};

/** 根节点：中心 (cx, cy)；appear 出现进度，lit 亮起进度 */
export const RootNode: React.FC<{ cx: number; cy: number; appear: number; lit: number; w?: number; h?: number }> = ({
  cx,
  cy,
  appear,
  lit,
  w = 236,
  h = 70,
}) => {
  if (appear <= 0) return null;
  return (
    <>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
        {lit > 0 ? (
          <rect
            x={cx - w / 2 - 14 * lit}
            y={cy - h / 2 - 14 * lit}
            width={w + 28 * lit}
            height={h + 28 * lit}
            rx={h / 2 + 14 * lit}
            fill={rgba(K.acc, 0.07 * lit)}
          />
        ) : null}
        <rect
          x={cx - w / 2}
          y={cy - h / 2}
          width={w}
          height={h}
          rx={h / 2}
          fill={rgba(K.acc, 0.2 * lit)}
          stroke={lit > 0.5 ? K.acc : K.ink2}
          strokeWidth={lit > 0.5 ? 3 : 2}
          strokeDasharray={lit > 0.5 ? undefined : "7 7"}
          opacity={appear * (0.75 + 0.25 * lit)}
          style={lit > 0 ? { filter: glow(14 * lit) } : undefined}
        />
      </svg>
      <div
        style={{
          position: "absolute",
          left: cx - w / 2,
          width: w,
          top: cy - h / 2,
          height: h,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontFamily: SANS,
          fontSize: 34,
          fontWeight: 500,
          letterSpacing: "0.06em",
          color: lit > 0.5 ? K.accHot : K.ink,
          opacity: appear * (0.82 + 0.18 * lit),
          transform: `translateY(${(1 - appear) * 10}px)`,
          textShadow: lit > 0 ? `0 0 ${12 * lit}px ${rgba(K.acc, 0.8)}` : undefined,
        }}
      >
        黎曼猜想
      </div>
    </>
  );
};

/**
 * 一条"挂线"：d 是 SVG path；draw 画出进度（暗虚线），light 光走过的比例（0..1），done 光到头之后的余辉 0..1。
 * 画在调用方的 <svg> 里。
 */
export const LitPath: React.FC<{
  d: string;
  draw: number;
  light: number;
  width?: number;
  dimA?: number;
  litA?: number;
  dash?: string;
  headA?: number;
}> = ({ d, draw, light, width = 1.4, dimA = 0.3, litA = 0.55, dash = "5 6", headA = 0.95 }) => {
  if (draw <= 0) return null;
  const head = 0.08;
  return (
    <>
      <path d={d} fill="none" stroke={K.ink2} strokeWidth={width} strokeDasharray={dash} opacity={dimA * draw * (1 - 0.6 * light)} />
      {light > 0 ? (
        <>
          <path d={d} fill="none" pathLength={1} stroke={K.acc} strokeWidth={width} strokeDasharray={`${light} 2`} opacity={litA} />
          {light < 1 ? (
            <path
              d={d}
              fill="none"
              pathLength={1}
              stroke={K.accHot}
              strokeWidth={width * 2.2}
              strokeLinecap="round"
              strokeDasharray={`0 ${Math.max(0, light - head)} ${Math.min(light, head)} 3`}
              opacity={headA}
            />
          ) : null}
        </>
      ) : null}
    </>
  );
};

/** 画线用的缓动进度（两头缓） */
export const drawP = (f: number, start: number, dur: number) => progress(f, start, dur, EASE_CAMERA);
