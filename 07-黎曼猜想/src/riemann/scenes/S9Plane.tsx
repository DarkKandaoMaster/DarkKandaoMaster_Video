// 镜 6（s9～s12），一镜到底：
//  s9  "误差有多大"：上方一小段误差锯齿（真实数据）；"泽塔 s"：中间只出一个记号 ζ(s)（不出任何级数），一根细箭头指向误差。
//  s10 ζ(s) 收到左上角，实轴画出；"s 大于一"：实轴上 s > 1 那段（从 1 往右）亮起 —— 原本有意义的范围；
//      "推广到了整个复平面"：平面从"侧面看是一条线"转成正面（网格 + 虚轴），一层极淡的青色铺满整个平面。
//  s11 −2、−4、−6 依次在实轴上标出（白圈），"等等"：更左边 −8 淡淡地接着出现，再往左一个 ⋯。
//  s12 "非平凡零点"：条带里出现几团模糊的光（位置说不准）；"实部零到一之间"：0 < Re < 1 的竖条带亮起把它们框住；
//      "位置很难算"：光团轻轻晃动。
import React from "react";
import { Easing, useCurrentFrame } from "remotion";
import { EASE_CAMERA, mix, progress } from "../../base/anim";
import { ERR_ZOOM, ZEROS } from "../numbers.generated";
import { K, SANS, glow, rgba } from "../style";
import { EXIT, Shell, ap } from "../kit";
import { Tex } from "../Tex";
import { AT, p, q } from "../timeline";

const BACK = Easing.out(Easing.back(2));

export const S9_FROM = () => AT.s9 - 8;
export const S9_ERR = () => AT.s9 + 2;
export const S9_ZETA = () => q("s9", "泽塔");
export const S9_MOVE = () => AT.s10;
export const S9_RAY = () => q("s10", "大于一");
export const S9_LIFT = () => p("s10", "而黎曼把") + 6;
export const S9_TRIV = () => [q("s11", "负二"), q("s11", "负四"), q("s11", "负六"), q("s11", "等等")];
export const S9_NON = () => q("s12", "非平凡零点");
export const S9_STRIP = () => p("s12", "都在实部");
export const S9_HARD = () => p("s12", "位置很难算");
export const S9_OUT = () => AT.s13 - EXIT - 16;

// 复平面坐标
const OX = 1150;
const OY = 545;
const UX = 112;
const UY = 12.5;
const X = (re: number) => OX + re * UX;
const Y = (im: number) => OY - im * UY;
const NON = ZEROS.slice(0, 3).flatMap((t) => [t, -t]);
const XL = -9.6;
const XR = 5.4;

// 误差小样（x ≤ 100）：上方居中
const SN_X0 = 610;
const SN_W = 700;
const SN_Y = 300;
const SNIP = ERR_ZOOM.filter(([x]) => x <= 100);
const SN_MAX = Math.max(...SNIP.map(([, e]) => Math.abs(e)));

export const S9Plane: React.FC = () => {
  const f = useCurrentFrame();
  // s9
  const errA = progress(f, S9_ERR(), 24, EASE_CAMERA);
  const zIn = ap(f, S9_ZETA(), 16);
  const arrow = progress(f, S9_ZETA() + 12, 16, EASE_CAMERA);
  // s10
  const move = progress(f, S9_MOVE(), 26, EASE_CAMERA);
  const snipOut = 1 - progress(f, S9_MOVE(), 12);
  const axisIn = progress(f, S9_MOVE() + 10, 22, EASE_CAMERA);
  const ray = progress(f, S9_RAY(), 22, EASE_CAMERA);
  const lift = progress(f, S9_LIFT(), 40, EASE_CAMERA);
  const wash = progress(f, S9_LIFT() + 20, 36);
  // s11
  const triv = S9_TRIV();
  // s12
  const non = (i: number) => progress(f, S9_NON() + i * 4, 18);
  const strip = progress(f, S9_STRIP(), 20, EASE_CAMERA);
  const hard = progress(f, S9_HARD(), 12);
  const dimTriv = progress(f, S9_NON(), 16);

  const zx = mix(960, 175, move);
  const zy = mix(560, 112, move);
  const zs = mix(1, 0.42, move);

  const snPts = SNIP.slice(0, Math.max(2, Math.round(SNIP.length * errA)))
    .map(([x, e]) => `${(SN_X0 + (x / 100) * SN_W).toFixed(1)},${(SN_Y - (e / SN_MAX) * 70).toFixed(1)}`)
    .join(" ");

  return (
    <Shell from={S9_FROM()} out={S9_OUT()}>
      {/* s9：误差小样 + 箭头 */}
      {snipOut > 0 ? (
        <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, opacity: snipOut }}>
          <line x1={SN_X0} x2={SN_X0 + SN_W * errA} y1={SN_Y} y2={SN_Y} stroke={K.axis} strokeWidth={2} />
          {errA > 0 ? <polyline points={snPts} fill="none" stroke={K.acc} strokeWidth={3.5} strokeLinejoin="round" style={{ filter: glow(7) }} /> : null}
          {arrow > 0 ? (
            <>
              <line x1={960} x2={960} y1={470} y2={mix(470, 392, arrow)} stroke={K.ink2} strokeWidth={2.5} />
              <path d={`M 950 ${mix(470, 392, arrow) + 12} L 960 ${mix(470, 392, arrow)} L 970 ${mix(470, 392, arrow) + 12}`} fill="none" stroke={K.ink2} strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" opacity={arrow > 0.8 ? 1 : 0} />
            </>
          ) : null}
        </svg>
      ) : null}
      {snipOut > 0 ? (
        <div style={{ position: "absolute", left: SN_X0 + SN_W + 24, top: SN_Y - 30, fontFamily: SANS, fontSize: 40, fontWeight: 500, color: K.acc, opacity: errA * snipOut }}>误差</div>
      ) : null}

      {/* s10：平面（网格 + 虚轴）从侧面看是一条线，转到正面；再铺一层极淡的青色 */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          transformOrigin: `${OX}px ${OY}px`,
          transform: `perspective(1600px) rotateX(${(1 - lift) * 89}deg)`,
          opacity: lift > 0 ? Math.min(1, lift * 3) : 0,
        }}
      >
        <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
          <rect x={X(XL)} y={Y(27)} width={X(XR) - X(XL)} height={Y(-27) - Y(27)} fill={rgba(K.acc, 0.045 * wash)} />
          {Array.from({ length: 15 }, (_, i) => i - 9).map((re) => (
            <line key={`v${re}`} x1={X(re)} x2={X(re)} y1={Y(27)} y2={Y(-27)} stroke={K.faint} strokeWidth={1.5} />
          ))}
          {[-25, -20, -15, -10, -5, 5, 10, 15, 20, 25].map((im) => (
            <line key={`h${im}`} x1={X(XL)} x2={X(XR)} y1={Y(im)} y2={Y(im)} stroke={K.faint} strokeWidth={1.5} />
          ))}
          <line x1={X(0)} x2={X(0)} y1={Y(-27)} y2={Y(27.5)} stroke={K.axis} strokeWidth={2.5} />
        </svg>
        <div style={{ position: "absolute", left: X(0) - 92, top: Y(27.5) - 20, fontFamily: SANS, fontSize: 32, color: K.ink2 }}>虚部</div>
      </div>

      {/* s12：0 < Re < 1 的条带 */}
      {strip > 0 ? (
        <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
          <rect x={X(0)} y={mix(OY, Y(27), strip)} width={UX} height={mix(0, Y(-27) - Y(27), strip)} fill={rgba(K.acc, 0.13)} />
          <line x1={X(0)} x2={X(0)} y1={mix(OY, Y(27), strip)} y2={mix(OY, Y(-27), strip)} stroke={K.acc} strokeWidth={2.5} opacity={0.8} />
          <line x1={X(1)} x2={X(1)} y1={mix(OY, Y(27), strip)} y2={mix(OY, Y(-27), strip)} stroke={K.acc} strokeWidth={2.5} opacity={0.8} />
        </svg>
      ) : null}

      {/* 实轴 */}
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0 }}>
        <line x1={mix(OX, X(XL), axisIn)} x2={mix(OX, X(XR), axisIn)} y1={OY} y2={OY} stroke={K.axis} strokeWidth={2.5} />
        {[-8, -6, -4, -2, 0, 1, 2, 4].map((re) => (
          <line key={re} x1={X(re)} x2={X(re)} y1={OY} y2={OY + 12} stroke={K.axis} strokeWidth={2.5} opacity={axisIn} />
        ))}
        {/* s > 1 那一段 */}
        {ray > 0 ? (
          <>
            <line x1={X(1)} x2={mix(X(1), X(XR), ray)} y1={OY} y2={OY} stroke={K.acc} strokeWidth={8} strokeLinecap="round" opacity={mix(1, 0.55, lift)} style={{ filter: glow(10 * (1 - 0.6 * lift)) }} />
            <circle cx={X(1)} cy={OY} r={9} fill={K.bg} stroke={K.acc} strokeWidth={3.5} opacity={mix(1, 0.6, lift)} />
          </>
        ) : null}
        {/* 平凡零点 −2 −4 −6，再往左 −8 −10 淡出 */}
        {[-2, -4, -6, -8].map((re, i) => {
          const at = i < 3 ? triv[i] : triv[3] + (i - 3) * 8;
          const a = progress(f, at, 12, BACK);
          if (a <= 0) return null;
          const fade = i < 3 ? 1 : 0.45;
          const col = i < 3 ? (dimTriv > 0.5 ? K.ink2 : K.ink) : K.ink2;
          return <circle key={re} cx={X(re)} cy={OY} r={13 * Math.min(1, a)} fill={K.bg} stroke={col} strokeWidth={4} opacity={fade * (1 - 0.35 * dimTriv)} />;
        })}
        {/* 非平凡零点：模糊的光团（位置说不准） */}
        {NON.map((im, i) => {
          const a = non(i);
          if (a <= 0) return null;
          const wob = hard * (0.5 + 0.5 * Math.sin(f * 0.11 + i * 1.7));
          return (
            <ellipse
              key={im}
              cx={X(0.5) + hard * 10 * Math.sin(f * 0.07 + i * 2.3)}
              cy={Y(im)}
              rx={UX * (0.3 + 0.08 * wob) * a}
              ry={11 * a}
              fill={K.acc}
              opacity={0.55 * a}
              style={{ filter: `blur(${6 + 3 * wob}px)` }}
            />
          );
        })}
      </svg>
      {/* 实轴刻度数字 */}
      {[-6, -4, -2, 0, 1, 2, 4].map((re) => (
        <div
          key={re}
          style={{
            position: "absolute",
            left: X(re) - 50,
            width: 100,
            top: OY + 18,
            textAlign: "center",
            color: re === 1 && ray > 0 ? K.acc : K.ink2,
            opacity: axisIn,
          }}
        >
          <Tex tex={re < 0 ? `-${-re}` : `${re}`} size={38} />
        </div>
      ))}
      {[-8].map((re) => (
        <div key={re} style={{ position: "absolute", left: X(re) - 50, width: 100, top: OY + 18, textAlign: "center", color: K.ink2, opacity: axisIn * 0.55 }}>
          <Tex tex="-8" size={38} />
        </div>
      ))}
      <div style={{ position: "absolute", left: X(-9.45) - 12, top: OY - 32, color: K.ink2, opacity: ap(f, triv[3] + 16, 12) * 0.7 }}>
        <Tex tex="\cdots" size={46} />
      </div>
      <div style={{ position: "absolute", left: X(XR) + 14, top: OY - 22, fontFamily: SANS, fontSize: 32, color: K.ink2, opacity: axisIn }}>实部</div>

      {/* ζ(s) 记号 */}
      <div style={{ position: "absolute", left: zx, top: zy, transform: `translate(-50%, -50%) scale(${zs})`, transformOrigin: "50% 50%", opacity: zIn, color: K.ink }}>
        <div style={{ transform: `translateY(${(1 - zIn) * 16}px)` }}>
          <Tex tex="\zeta(s)" size={170} display />
        </div>
      </div>
    </Shell>
  );
};
