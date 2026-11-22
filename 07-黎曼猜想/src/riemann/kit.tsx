// 这条视频自己的小件：镜头外壳（退场）、夜色背景、旁白 + 字幕、BGM、音效。
import React from "react";
import { Audio } from "@remotion/media";
import { AbsoluteFill, Easing, Sequence, staticFile, useCurrentFrame } from "remotion";
import { EASE_OUT, progress } from "../base/anim";
import { duckedVolume } from "../components/bgm";
import type { Timeline } from "../base/timeline";
import { K, SANS, rgba } from "./style";
import { Mixed } from "./Tex";

export const EXIT = 13;
const EASE_EXIT = Easing.bezier(0.4, 0, 0.7, 1);

/** 一镜的外壳：[from, out + EXIT) 可见；out 起整镜一起淡出 + 上浮 + 轻微失焦，退干净后下一镜才进 */
export const Shell: React.FC<{ from: number; out: number; children: React.ReactNode }> = ({ from, out, children }) => {
  const f = useCurrentFrame();
  if (f < from || f >= out + EXIT) return null;
  const e = progress(f, out, EXIT, EASE_EXIT);
  return (
    <AbsoluteFill style={{ opacity: 1 - e, transform: `translateY(${-22 * e}px)`, filter: e > 0 ? `blur(${e * 9}px)` : undefined }}>
      {children}
    </AbsoluteFill>
  );
};

/** 入场进度（快进慢出） */
export const ap = (f: number, start: number, dur = 14) => progress(f, start, dur, EASE_OUT);

// ── 背景：近黑，中心一点点亮，极淡的星尘缓慢闪烁 ───────────────────────────
const rand = (seed: number) => {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
};
const DUST = Array.from({ length: 140 }, (_, i) => ({
  x: rand(i + 1) * 1920,
  y: rand(i + 101) * 1080,
  r: 0.6 + rand(i + 201) * 1.3,
  a: 0.05 + rand(i + 301) * 0.16,
  ph: rand(i + 401) * Math.PI * 2,
  sp: 0.015 + rand(i + 501) * 0.03,
}));

export const NightBackground: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: `radial-gradient(ellipse 75% 70% at 50% 46%, ${K.bgGlow} 0%, ${K.bg} 72%)` }}>
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        {DUST.map((d, i) => (
          <circle
            key={i}
            cx={d.x}
            cy={(d.y - f * 0.06 * (0.4 + d.r)) % 1080 < 0 ? ((d.y - f * 0.06 * (0.4 + d.r)) % 1080) + 1080 : (d.y - f * 0.06 * (0.4 + d.r)) % 1080}
            r={d.r}
            fill={K.ink}
            opacity={d.a * (0.55 + 0.45 * Math.sin(d.ph + f * d.sp))}
          />
        ))}
      </svg>
    </AbsoluteFill>
  );
};

// ── 旁白 + 字幕 ─────────────────────────────────────────────────────────
/** 字幕：底部居中，大字、无底条，只靠柔和阴影托住；一条旁白里的几句按分句时刻切换 */
const Caption: React.FC<{ cues: { text: string; t: number }[]; speechFrames: number }> = ({ cues, speechFrames }) => {
  const f = useCurrentFrame();
  const end = speechFrames + 8;
  if (f < 0 || f >= end || cues.length === 0) return null;
  let idx = 0;
  cues.forEach((c, i) => {
    if (f >= Math.round(c.t * 30) - 2) idx = i;
  });
  const start = Math.max(0, Math.round(cues[idx].t * 30) - 2);
  const first = idx === 0;
  const last = idx === cues.length - 1;
  const a = Math.min(first ? progress(f, start, 5) : 1, last ? 1 - progress(f, end - 6, 6) : 1);
  const swap = first ? 1 : progress(f, start, 5);
  return (
    <div
      style={{
        position: "absolute",
        left: 60,
        right: 60,
        bottom: 46,
        height: 110,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        opacity: a,
      }}
    >
      <div
        style={{
          fontFamily: SANS,
          fontSize: 48,
          fontWeight: 500,
          letterSpacing: "0.03em",
          color: K.ink,
          whiteSpace: "nowrap",
          opacity: swap,
          transform: `translateY(${(1 - swap) * 6}px)`,
          textShadow: `0 2px 18px ${rgba("#000000", 0.95)}, 0 0 4px ${rgba("#000000", 0.9)}`,
          fontVariantNumeric: "tabular-nums",
        }}
      >
        <Mixed text={cues[idx].text} size={48} />
      </div>
    </div>
  );
};

export const VoiceAndCaptions: React.FC<{ tl: Timeline }> = ({ tl }) => (
  <>
    {tl.order.map((id) => {
      const c = tl.clips[id];
      return (
        <Sequence key={id} from={tl.at[id]} durationInFrames={c.frames + 12} name={`旁白 ${id}`}>
          <Audio src={staticFile(c.src)} />
          <Caption cues={c.subs} speechFrames={Math.ceil(c.end * 30)} />
        </Sequence>
      );
    })}
  </>
);

// ── BGM（闪避）+ 音效 ────────────────────────────────────────────────────
/** boost：若干 [起, 止, floor]，帧内闪避放浅到 floor（第 4 镜零点落线、第 9 / 10 镜根节点亮起的小高点） */
export const Bgm: React.FC<{ tl: Timeline; src: string; level: number; boost?: Array<[number, number, number]> }> = ({ tl, src, level, boost = [] }) => {
  const first = tl.speech[0][0];
  const last = tl.speech[tl.speech.length - 1][1];
  const vol = duckedVolume(tl.speech, { introUntil: first, outroFrom: last, total: tl.total, duck: 0.28, gap: 0.75, edge: 0.85 });
  const lift = (fr: number) =>
    Math.max(0, ...boost.map(([a, b, floor]) => floor * Math.min(progress(fr, a - 8, 8), 1 - progress(fr, b - 12, 12))));
  return <Audio src={staticFile(src)} volume={(fr) => Math.max(vol(fr), lift(fr)) * level} />;
};

export type Sfx = { at: number; src: string; vol: number };

export const SfxTrack: React.FC<{ list: Sfx[] }> = ({ list }) => (
  <>
    {list.map((s, i) => (
      <Sequence key={`sfx${i}`} from={Math.max(0, Math.round(s.at))} durationInFrames={90} name={`音效 ${s.src}`}>
        <Audio src={staticFile(`sfx/${s.src}.wav`)} volume={s.vol} />
      </Sequence>
    ))}
  </>
);
