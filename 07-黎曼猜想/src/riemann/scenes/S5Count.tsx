// 镜 4（s5～s7）："按照这个规律"——"估算"计数器从 1 往上滚，落在 5762209 → "而实际"——"实际"计数器滚到 5761455 →
// 下方把减法排出来：5762209 − 5761455 = 754（754 用焦点色突出）→ "这个误差很小"：两行数前三位 576 变暗，只差在后四位。
// 不出任何求和式 / 级数。
import React from "react";
import { useCurrentFrame } from "remotion";
import { EASE_CAMERA, progress } from "../../base/anim";
import { DIFF_N, LI_N, PI_N } from "../numbers.generated";
import { K, SANS, glow } from "../style";
import { EXIT, Shell, ap } from "../kit";
import { AT, p, q } from "../timeline";

const EST = Math.round(LI_N); // 5762209（li(10^8) 与 Σ 1/ln n 都四舍五入到它，见 check_numbers）

export const S5_FROM = () => AT.s5 - 10;
export const S5_EST_LAND = () => q("s5", "五百七十六万") + 22;
export const S5_ACT = () => AT.s6;
export const S5_ACT_LAND = () => q("s6", "五百七十六万") + 22;
export const S5_EQ = () => [AT.s7, q("s7", "减"), q("s7", "等于")];
export const S5_SMALL = () => p("s7", "这个误差很小");
export const S5_OUT = () => AT.s8 - EXIT - 14;

/** li(x) = Ei(ln x)，级数 γ + ln u + Σ u^k / (k·k!)：只给滚动中的计数器用（落点用脚本给的数） */
const li = (x: number) => {
  const u = Math.log(x);
  let term = 1;
  let sum = 0.5772156649015329 + Math.log(u);
  for (let k = 1; k < 90; k++) {
    term *= u / k;
    sum += term / k;
  }
  return sum;
};

const NUM_X = 760; // 数字左缘
const ROW_A = 300; // 估算
const ROW_B = 470; // 实际
const FS = 120;
const DIGITS = String(PI_N).length;

const Num: React.FC<{ value: number; color: string; dimPrefix: number }> = ({ value, color, dimPrefix }) => {
  const s = String(value).padStart(DIGITS, " ");
  return (
    <span style={{ fontFamily: SANS, fontSize: FS, fontWeight: 600, letterSpacing: "0.02em", fontVariantNumeric: "tabular-nums", whiteSpace: "pre" }}>
      <span style={{ color, opacity: 1 - 0.7 * dimPrefix }}>{s.slice(0, 3)}</span>
      <span style={{ color }}>{s.slice(3)}</span>
    </span>
  );
};

const Label: React.FC<{ text: string; y: number; color: string; a: number }> = ({ text, y, color, a }) => (
  <div style={{ position: "absolute", right: 1920 - NUM_X + 44, top: y - 32, fontFamily: SANS, fontSize: 46, fontWeight: 500, color, opacity: a }}>{text}</div>
);

export const S5Count: React.FC = () => {
  const f = useCurrentFrame();
  const estA = ap(f, S5_FROM() + 4, 12);
  const run = progress(f, AT.s5 + 4, S5_EST_LAND() - AT.s5 - 4, EASE_CAMERA);
  const est = run >= 1 ? EST : Math.max(1, Math.round(li(2 * Math.pow(5e7, run))));
  const actA = ap(f, S5_ACT(), 12);
  const actRun = progress(f, S5_ACT() + 4, S5_ACT_LAND() - S5_ACT() - 4, EASE_CAMERA);
  const act = actRun >= 1 ? PI_N : Math.round(PI_N * actRun);
  const [e0, e1, e2] = S5_EQ();
  const eqA = ap(f, e0, 12);
  const eqB = ap(f, e1, 12);
  const eqC = ap(f, e2, 14);
  const small = progress(f, S5_SMALL(), 16);
  const hot = eqC > 0 ? 0.75 + 0.25 * Math.cos(Math.max(0, f - e2) * 0.12) * (1 - small) : 0;

  const EQ_FS = 84;
  const part = (a: number): React.CSSProperties => ({ opacity: a, transform: `translateY(${(1 - a) * 14}px)`, display: "inline-block" });

  return (
    <Shell from={S5_FROM()} out={S5_OUT()}>
      <Label text="估算" y={ROW_A} color={K.ink} a={estA} />
      <div style={{ position: "absolute", left: NUM_X, top: ROW_A - FS * 0.72, opacity: estA }}>
        <Num value={est} color={K.ink} dimPrefix={small} />
      </div>
      <Label text="实际" y={ROW_B} color={K.acc} a={actA} />
      <div style={{ position: "absolute", left: NUM_X, top: ROW_B - FS * 0.72, opacity: actA, filter: glow(12 * (1 - small * 0.5)) }}>
        <Num value={act} color={K.acc} dimPrefix={small} />
      </div>
      {/* 减法 */}
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: 640,
          display: "flex",
          justifyContent: "center",
          alignItems: "baseline",
          gap: 30,
          fontFamily: SANS,
          fontSize: EQ_FS,
          fontWeight: 500,
          color: K.ink,
          fontVariantNumeric: "tabular-nums",
          whiteSpace: "nowrap",
        }}
      >
        <span style={part(eqA)}>{EST}</span>
        <span style={{ ...part(eqB), color: K.ink2 }}>−</span>
        <span style={{ ...part(eqB), color: K.acc }}>{PI_N}</span>
        <span style={{ ...part(eqC), color: K.ink2 }}>=</span>
        <span style={{ ...part(eqC), color: K.acc, fontSize: 124, fontWeight: 700, filter: glow(10 + 10 * hot), marginLeft: 6 }}>{DIFF_N}</span>
      </div>
    </Shell>
  );
};
