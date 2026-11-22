// 镜 1（片头 + s1 + s2）：数轴上整数一个个冒出来，素数亮起；"没有规律"时相邻素数之间连弧，弧高 = 间隔，忽高忽低；s2 说完整条退场。
import React from "react";
import { Easing, useCurrentFrame } from "remotion";
import { EASE_CAMERA, mix, progress } from "../../base/anim";
import { PRIMES_100 } from "../numbers.generated";
import { K, SANS, glow, rgba } from "../style";
import { Shell, ap } from "../kit";
import { END, p } from "../timeline";

const N1 = 60;
const X0 = 128;
const DX = 28.5;
const LY = 600;
const isP = new Set(PRIMES_100);
const PR = PRIMES_100.filter((n) => n <= N1);
const xOf = (k: number) => X0 + (k - 1) * DX;
const BACK = Easing.out(Easing.back(2.4));

/** 整数 k 出现的帧 */
export const S1_APPEAR = (k: number) => 4 + (k - 1) * 1.85;
export const S1_ARCS = () => p("s2") + 2;
export const S1_OUT = () => END.s2 + 6;

export const S1Primes: React.FC = () => {
  const f = useCurrentFrame();
  const out = S1_OUT();
  const head = Math.max(0, Math.min(N1, Math.floor((f - 4) / 1.85) + 1));
  const lineEnd = head === 0 ? X0 - 30 : mix(xOf(Math.max(1, head - 1)), xOf(head), progress(f, S1_APPEAR(head), 4)) + 22;
  const tail = progress(f, S1_APPEAR(N1), 24);
  const cam = mix(1, 1.045, progress(f, 0, out, EASE_CAMERA));
  const arcs0 = S1_ARCS();
  return (
    <Shell from={0} out={out}>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, transform: `scale(${cam})`, transformOrigin: "960px 560px" }}>
        <defs>
          <linearGradient id="s1tail" x1="0" x2="1">
            <stop offset="0" stopColor={K.axis} stopOpacity={1} />
            <stop offset="1" stopColor={K.axis} stopOpacity={0} />
          </linearGradient>
        </defs>
        {/* 数轴 */}
        <line x1={X0 - 30} x2={lineEnd} y1={LY} y2={LY} stroke={K.axis} strokeWidth={2.5} opacity={ap(f, 0, 8)} />
        <rect x={xOf(N1) + 20} y={LY - 1.25} width={150 * tail} height={2.5} fill="url(#s1tail)" />
        {/* 素数间隔弧 */}
        {PR.slice(1).map((b, i) => {
          const a = PR[i];
          const t = progress(f, arcs0 + i * 1.8, 12);
          if (t <= 0) return null;
          const x1 = xOf(a);
          const x2 = xOf(b);
          const h = 16 + (b - a) * 15;
          const y = LY - 74;
          const mx = (x1 + x2) / 2;
          const len = (x2 - x1) * 1.6 + h;
          return (
            <path
              key={b}
              d={`M ${x1} ${y} Q ${mx} ${y - h * 2} ${x2} ${y}`}
              fill="none"
              stroke={K.acc}
              strokeWidth={2.4}
              strokeLinecap="round"
              opacity={0.75}
              strokeDasharray={len}
              strokeDashoffset={len * (1 - t)}
            />
          );
        })}
        {/* 整数 */}
        {Array.from({ length: N1 }, (_, i) => i + 1).map((k) => {
          const t0 = S1_APPEAR(k);
          const a = progress(f, t0, 6);
          if (a <= 0) return null;
          const x = xOf(k);
          if (!isP.has(k)) {
            return (
              <g key={k} opacity={a}>
                <circle cx={x} cy={LY} r={4.2} fill={k === 1 ? K.ink2 : K.dim} />
                {k % 10 === 0 ? (
                  <text x={x} y={LY + 54} textAnchor="middle" fontFamily={SANS} fontSize={30} fill={K.dim} style={{ fontVariantNumeric: "tabular-nums" }}>
                    {k}
                  </text>
                ) : null}
              </g>
            );
          }
          const pop = progress(f, t0, 12, BACK);
          const lit = progress(f, t0, 18);
          return (
            <g key={k}>
              <circle cx={x} cy={LY} r={22 * lit} fill={K.acc} opacity={0.22 * (1 - lit)} />
              <circle cx={x} cy={LY} r={9.5 * pop} fill={K.acc} style={{ filter: glow(10) }} />
              <text
                x={x}
                y={LY - 28 - 10 * (1 - pop)}
                textAnchor="middle"
                fontFamily={SANS}
                fontWeight={600}
                fontSize={32}
                fill={K.acc}
                opacity={a}
                style={{ fontVariantNumeric: "tabular-nums" }}
              >
                {k}
              </text>
            </g>
          );
        })}
        {/* 1 也画出来（既不是素数也不是合数，同合数一样暗） */}
        <text x={xOf(1)} y={LY + 54} textAnchor="middle" fontFamily={SANS} fontSize={30} fill={rgba(K.ink2, 0.8)} opacity={progress(f, S1_APPEAR(1), 6)}>
          1
        </text>
      </svg>
    </Shell>
  );
};
