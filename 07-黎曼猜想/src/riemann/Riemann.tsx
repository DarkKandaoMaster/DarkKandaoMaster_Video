// 《黎曼猜想是什么》第三版：18 条旁白 11 镜（见 脚本.md）。每镜的时刻都挂在旁白分句上（timeline.ts 的 p / q），
// 画面数字全部来自 scripts/check_numbers.py 生成的 numbers.generated.ts。没有音效，只有配音 + BGM。
import React from "react";
import { AbsoluteFill } from "remotion";
import { Bgm, NightBackground, VoiceAndCaptions } from "./kit";
import { AT, END, TL, p, q } from "./timeline";
import { S1Primes } from "./scenes/S1Primes";
import { S2Sparse } from "./scenes/S2Sparse";
import { S5Count } from "./scenes/S5Count";
import { ErrZoom } from "./scenes/ErrZoom";
import { S9Plane } from "./scenes/S9Plane";
import { S13Line, S4_LINE } from "./scenes/S13Line";
import { S16Line } from "./scenes/S16Line";
import { S17Theorems, S9_LIGHT } from "./scenes/S17Theorems";
import { S18Crypto } from "./scenes/S18Crypto";
import { EXIT } from "./kit";

export const TOTAL = TL.total;

/** 镜 5（s8）：误差往大 x 拉远，留悬念 */
export const S8_FROM = () => AT.s8 - 12;
export const S8_ZOOM = () => AT.s8 + 8;
export const S8_OUT = () => AT.s9 - EXIT - 10;
/** 镜 8（s15）：误差 + 包络带，拉远仍在带内 */
export const S15_FROM = () => AT.s15 - 12;
export const S15_ZOOM = () => p("s15", "不管");
export const S15_CALM = () => q("s15", "根号");
export const S15_OUT = () => AT.s16 - EXIT - 16;

export const Riemann: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#06070A" }}>
    <NightBackground />
    <S1Primes />
    <S2Sparse />
    <S5Count />
    <ErrZoom mode="open" from={S8_FROM()} zoomAt={S8_ZOOM()} out={S8_OUT()} />
    <S9Plane />
    <S13Line />
    <ErrZoom mode="band" from={S15_FROM()} zoomAt={S15_ZOOM()} out={S15_OUT()} calmAt={S15_CALM()} />
    <S16Line />
    <S17Theorems />
    <S18Crypto />
    <VoiceAndCaptions tl={TL} />
    <Bgm
      tl={TL}
      src="bgm/riemann-mystery.wav"
      level={0.6}
      boost={[
        [S4_LINE() - 4, END.s13 + 30, 0.55],
        [S9_LIGHT(), AT.s18 - 10, 0.7],
      ]}
    />
  </AbsoluteFill>
);
