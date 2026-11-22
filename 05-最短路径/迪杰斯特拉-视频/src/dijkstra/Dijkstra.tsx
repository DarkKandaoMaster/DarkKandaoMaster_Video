// 迪杰斯特拉算法 · B 站配音版（旁白 = 字幕-v2.md，约 2 分 37 秒）。
// 图层（从下到上）：3D 地图（导航、放倒、揭晓三段才挂载）→ 手绘图 → 导航叠层 → 图 → 表 → 右栏 → 数轴 → 片头 → 底部字幕区 → 字幕。
import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { EASE_IN, progress } from "../base/anim";
import { FONT } from "../base/theme";
import { BgmTrack, NarrationTrack, SfxTrack, type Sfx } from "../components/Narration";
import { GraphLayer } from "./Graph";
import { Map3D } from "./Map3D";
import { BottomBand, HandMap, NavLayer, NavPins, RightColumn, Title } from "./Panels";
import { ROUNDS, UPDS } from "./state";
import { COL, SUB_PALETTE } from "./style";
import { TableLayer } from "./Table";
import { K, TL } from "./timeline";
import { Why } from "./Why";

export const TOTAL = TL.total;

// ───────────────────────── BGM 选择（2026-11-22 加） ─────────────────────────
// REMOTION_BGM：不设 = 主版本（11-22 时是 dijkstra-01，11-23 起是下面的 dijkstra-02c-freepats）；试做三版 dijkstra-02a / 02b / 02c 经 bgm-02a.env / bgm-02b.env / bgm-02c.env
// （pnpm render:bgm02a / render:bgm02b / render:bgm02c）设。只换 BGM 文件，闪避参数、电平（level 0.6）都不变。
// 2026-11-23：C 版吉他换真实采样的两版 dijkstra-02c-freepats / 02c-karoryfer（bgm-02c-freepats.env / bgm-02c-karoryfer.env）。
// 2026-11-23：用户选定 freepats 版，不设 REMOTION_BGM 时默认就是 dijkstra-02c-freepats（主成片）；其余几版仍可经 env 文件选。
declare const process: { env: Record<string, string | undefined> };
const BGM = process.env.REMOTION_BGM ?? "dijkstra-02c-freepats";
if (!["dijkstra-01", "dijkstra-02a", "dijkstra-02b", "dijkstra-02c", "dijkstra-02c-freepats", "dijkstra-02c-karoryfer"].includes(BGM)) throw new Error(`未知的 REMOTION_BGM=${BGM}`);

// ───────────────────────── 音效（少而轻，只在动作上） ─────────────────────────
const SFX: Sfx[] = [
  { at: K.titleIn + 2, src: "pop", vol: 0.06 },
  { at: K.circSrc, src: "pop", vol: 0.07 },
  { at: K.circDst, src: "pop", vol: 0.07 },
  { at: K.route, src: "whoosh", vol: 0.05 },
  { at: K.card, src: "ding", vol: 0.07 },
  { at: K.tilt, src: "whoosh", vol: 0.07 },
  { at: K.verts, src: "pop", vol: 0.05 },
  { at: K.lift, src: "whoosh", vol: 0.06 },
  { at: K.tableIn, src: "pop", vol: 0.05 },
  { at: K.gSet, src: "snap", vol: 0.05 },
  ...ROUNDS.map((r) => ({ at: r.k.pick, src: "ding_hi", vol: 0.09 })),
  ...UPDS.filter((u) => u.round > 0 && !u.quiet).map((u) => ({ at: u.distAt, src: "pop", vol: 0.05 })),
  { at: K.r3C.set, src: "snap", vol: 0.07 },
  { at: K.whyIn, src: "whoosh", vol: 0.05 },
  { at: K.whyNeg + 26, src: "snap", vol: 0.06 },
  { at: K.backIn, src: "whoosh", vol: 0.05 },
  { at: K.fwd, src: "whoosh", vol: 0.05 },
  { at: K.reveal2, src: "whoosh", vol: 0.06 },
  { at: K.land, src: "ding_hi", vol: 0.1 },
];

const Stage: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const f = useCurrentFrame();
  const out = 1 - progress(f, TOTAL - 26, 24, EASE_IN);
  return <AbsoluteFill style={{ opacity: out }}>{children}</AbsoluteFill>;
};

export const Dijkstra: React.FC = () => (
  <AbsoluteFill style={{ background: COL.bg, overflow: "hidden", fontFamily: FONT.sans, fontVariantNumeric: "tabular-nums" }}>
    <Stage>
      <Map3D />
      <HandMap />
      <NavLayer />
      <GraphLayer />
      <NavPins />
      <TableLayer />
      <RightColumn />
      <Why />
      <Title />
      <BottomBand />
    </Stage>
    {/* 这条视频专属 BGM（scripts\compose_bgm.py / compose_bgm_v2.py 按本时间线编，片长 4710 帧）；选哪首见文件末尾 BGM */}
    <BgmTrack tl={TL} src={`bgm/${BGM}.wav`} level={0.6} />
    <SfxTrack list={SFX} />
    <NarrationTrack tl={TL} subtitlePalette={SUB_PALETTE} />
  </AbsoluteFill>
);
