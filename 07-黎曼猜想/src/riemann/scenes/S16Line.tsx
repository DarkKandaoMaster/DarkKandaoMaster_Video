// 镜 9（s16）：回到 Re = 1/2 那条线和线上的零点（前 30 个，虚部 14～101），安静地亮着，镜头极慢地往里推。
// "价值在哪呢" 时零点和线的光一起收暗一点，停住——留悬念，不加问号、不加新字。
import React from "react";
import { useCurrentFrame } from "remotion";
import { EASE_CAMERA, mix, progress } from "../../base/anim";
import { ZEROS } from "../numbers.generated";
import { K, glow, rgba } from "../style";
import { EXIT, Shell } from "../kit";
import { AT, p } from "../timeline";

const RX = 960;
const UX = 300; // 和第 4 镜同一比例：临界带 0 < Re < 1 宽 300 px
const Y = (im: number) => 880 - (im - 8) * 8.3; // 虚部 8 → y 880，虚部 101.3 → y 106（推镜后仍在画面里）
const LINE_BOT = 900; // 线的下端在字幕上沿附近淡出，不穿过字幕

export const S8_FROM = () => AT.s16 - 14;
export const S8_QUIET = () => p("s16", "价值");
export const S8_OUT = () => AT.s17 - EXIT - 8;

export const S16Line: React.FC = () => {
  const f = useCurrentFrame();
  const from = S8_FROM();
  const strip = progress(f, from, 20, EASE_CAMERA);
  const line = progress(f, from + 2, 26, EASE_CAMERA);
  const quiet = progress(f, S8_QUIET(), 30, EASE_CAMERA); // 问出"价值在哪呢"：光收一点，停住
  const push = progress(f, from, S8_OUT() + EXIT - from, EASE_CAMERA);
  const scale = mix(1, 1.1, push);
  const lineTop = mix(LINE_BOT, -30, line);
  const lum = mix(1, 0.62, quiet);

  return (
    <Shell from={from} out={S8_OUT()}>
      <div style={{ position: "absolute", inset: 0, transform: `scale(${scale})`, transformOrigin: `${RX}px 470px` }}>
        <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
          {/* 临界带（极淡） */}
          <rect x={RX - UX / 2} y={-40} width={UX} height={1160} fill={rgba(K.ink, 0.03 * strip)} />
          <line x1={RX - UX / 2} x2={RX - UX / 2} y1={-40} y2={1120} stroke={K.faint} strokeWidth={2} opacity={strip} />
          <line x1={RX + UX / 2} x2={RX + UX / 2} y1={-40} y2={1120} stroke={K.faint} strokeWidth={2} strokeDasharray="6 10" opacity={strip} />
          {/* Re = 1/2 的线：自下而上画出，安静地亮着 */}
          {line > 0 ? (
            <>
              <defs>
                <linearGradient id="s8fade" gradientUnits="userSpaceOnUse" x1={0} y1={LINE_BOT} x2={0} y2={LINE_BOT - 100}>
                  <stop offset="0" stopColor={K.acc} stopOpacity={0} />
                  <stop offset="1" stopColor={K.acc} stopOpacity={1} />
                </linearGradient>
              </defs>
              <line x1={RX} x2={RX} y1={LINE_BOT} y2={lineTop} stroke="url(#s8fade)" strokeWidth={14} opacity={0.1 * lum} />
              <line x1={RX} x2={RX} y1={LINE_BOT} y2={lineTop} stroke="url(#s8fade)" strokeWidth={3.5} opacity={0.55 + 0.45 * lum} style={{ filter: glow(9 * lum) }} />
            </>
          ) : null}
          {/* 零点：线画到哪亮到哪 */}
          {ZEROS.map((t, i) => {
            const y = Y(t);
            const reach = from + 2 + 26 * ((LINE_BOT - y) / (LINE_BOT + 30)); // 线经过它的大致时刻（按画线进度近似）
            const a = progress(f, reach, 12);
            if (a <= 0) return null;
            const breathe = 0.9 + 0.1 * Math.sin(f * 0.05 + i * 0.7) * (1 - quiet);
            return (
              <circle
                key={i}
                cx={RX}
                cy={y}
                r={8 * a}
                fill={K.acc}
                stroke={K.accHot}
                strokeWidth={1.5}
                opacity={a * lum * breathe}
                style={{ filter: glow(8 * lum) }}
              />
            );
          })}
        </svg>
      </div>
    </Shell>
  );
};
