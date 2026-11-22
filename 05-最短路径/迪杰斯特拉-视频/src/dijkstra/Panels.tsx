// 平面层的其余部分：片头、手绘图、导航（图钉 / 路线 / 卡片 / 地名）、右栏文字和算式、"为什么"数轴、底部字幕区。
import React from "react";
import { Img, staticFile, useCurrentFrame } from "remotion";
import { EASE_OUT, mix, progress } from "../base/anim";
import { FONT } from "../base/theme";
import { camAt, makeProjector, projMap } from "./camera";
import { DATA, HAND, MAP_LABELS } from "./data.generated";
import { pathD, polyLen } from "./geom";
import { win } from "./Graph";
import { mapAlpha, ROUNDS, UPDS } from "./state";
import { COL } from "./style";
import { K } from "./timeline";

// ───────────────────────── 通用：一段文字 ─────────────────────────
export const Txt: React.FC<{
  x: number;
  y: number;
  from: number;
  to: number;
  size: number;
  color?: string;
  align?: "left" | "center" | "right";
  weight?: number;
  font?: string;
  children: React.ReactNode;
}> = ({ x, y, from, to, size, color = COL.ink, align = "left", weight = 500, font = FONT.sans, children }) => {
  const f = useCurrentFrame();
  const a = win(f, from, to, 12, 10);
  if (a <= 0) return null;
  const dy = (1 - progress(f, from, 16)) * 12;
  const tx = align === "center" ? "-50%" : align === "right" ? "-100%" : "0";
  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        transform: `translate(${tx}, -50%) translateY(${dy}px)`,
        opacity: a,
        fontSize: size,
        color,
        fontWeight: weight,
        fontFamily: font,
        whiteSpace: "nowrap",
        display: "flex",
        alignItems: "center",
        lineHeight: 1.2,
        fontVariantNumeric: "tabular-nums",
      }}
    >
      {children}
    </div>
  );
};

export const Mono: React.FC<{ children: React.ReactNode; color?: string; weight?: number }> = ({ children, color, weight = 700 }) => (
  <span style={{ fontFamily: FONT.mono, fontWeight: weight, color }}>{children}</span>
);
/** 顶点字母小圆（右栏里用） */
export const Dot: React.FC<{ v: string; fill?: string; size?: number }> = ({ v, fill = COL.coral, size = 44 }) => (
  <span
    style={{
      display: "inline-flex",
      alignItems: "center",
      justifyContent: "center",
      width: size,
      height: size,
      borderRadius: "50%",
      background: fill,
      color: fill === COL.white ? COL.ink : COL.white,
      border: fill === COL.white ? `2.5px solid ${COL.ink}` : "none",
      boxSizing: "border-box",
      fontSize: size * 0.62,
      fontWeight: 700,
      fontFamily: FONT.sans,
      margin: "0 0.18em",
    }}
  >
    {v}
  </span>
);

// ───────────────────────── 1 片头 ─────────────────────────
export const Title: React.FC = () => (
  <>
    <Txt x={960} y={410} from={K.titleIn} to={K.titleOut} size={116} weight={700} align="center">
      迪杰斯特拉算法
    </Txt>
    <Txt x={960} y={530} from={K.titleIn + 8} to={K.titleOut} size={42} weight={400} color={COL.ink3} align="center">
      Dijkstra&apos;s algorithm
    </Txt>
    <Txt x={960} y={640} from={K.titleSub} to={K.titleOut} size={60} weight={600} color={COL.coral} align="center">
      求最短路径
    </Txt>
  </>
);

// ───────────────────────── 2 手绘图 ─────────────────────────
const HM = { x: 170, y: 26, w: 1580 };
const hs = HM.w / HAND.w;
export const HandMap: React.FC = () => {
  const f = useCurrentFrame();
  // 先完全退场，导航底图才进来（K.handOut 时 opacity = 0，K.navIn 才开始淡入）
  const a = win(f, K.handIn, K.handOut, 16, 10);
  if (a <= 0) return null;
  const zoom = mix(1, 1.04, progress(f, K.handIn, K.handOut - K.handIn, (t) => t));
  const ring = (xy: readonly number[], at: number, color: string, label: string) => {
    const r = progress(f, at, 14, EASE_OUT);
    if (r <= 0) return null;
    const cx = HM.x + xy[0] * hs;
    const cy = HM.y + xy[1] * hs;
    return (
      <g opacity={r}>
        <circle cx={cx} cy={cy} r={mix(90, 62, r)} fill="none" stroke={color} strokeWidth={7} />
        <Pin x={cx} y={cy - 62} color={color} label={label} />
      </g>
    );
  };
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: 1920, height: 1080, opacity: a }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: 1920, height: 1080, transform: `scale(${zoom})`, transformOrigin: "1200px 400px" }}>
        <Img src={staticFile("dijkstra/hand.jpg")} style={{ position: "absolute", left: HM.x, top: HM.y, width: HM.w, borderRadius: 14 }} />
        <svg width={1920} height={1080} style={{ position: "absolute", left: 0, top: 0 }}>
          {ring(HAND.src, K.circSrc, COL.green, "起")}
          {ring(HAND.dst, K.circDst, COL.red, "终")}
        </svg>
      </div>
      <div style={{ position: "absolute", right: 170, top: 862, fontFamily: FONT.sans, fontSize: 28, color: COL.ink2 }}>手绘地图：湖师青年1958（微信公众号）</div>
    </div>
  );
};

/** 图钉：尖端在 (x, y) */
const Pin: React.FC<{ x: number; y: number; color: string; label: string; s?: number }> = ({ x, y, color, label, s = 1 }) => (
  <g transform={`translate(${x} ${y}) scale(${s * 1.3})`}>
    <path d="M 0 0 C -6 -14 -24 -26 -24 -44 A 24 24 0 1 1 24 -44 C 24 -26 6 -14 0 0 Z" fill={color} stroke={COL.white} strokeWidth={3} />
    <text x={0} y={-35} textAnchor="middle" fontFamily={FONT.sans} fontWeight={700} fontSize={24} fill={COL.white}>
      {label}
    </text>
  </g>
);

// ───────────────────────── 2 导航（叠在 3D 地图上） ─────────────────────────
const HIDE_LABELS: string[] = ["创新创业中心", "郑凝路"];
const navWin = (f: number) => win(f, K.navIn, K.navEnd, 14, 12);
export const NavLayer: React.FC = () => {
  const f = useCurrentFrame();
  const early = navWin(f);
  const late = f >= K.reveal2 - 2 ? 1 : 0;
  if (early <= 0 && !late) return null;
  const pr = makeProjector(camAt(f));
  const P = (x: number, y: number) => projMap(pr, x, y, 0);
  const out: React.ReactNode[] = [];

  // 地名（导航那一镜；片尾只留起终点两栋楼）
  const labA = early;
  const endA = progress(f, K.endCard, 16) * late;
  MAP_LABELS.forEach((L, i) => {
    if (HIDE_LABELS.includes(L.text)) return; // 被卡片 / 蓝线挡住的两个
    const isEnd = L.text === "生命科学学院" || L.text === "32号教学楼";
    // 梁希路：被灰色虚线压住，虚线出来时让开；明达路（2026-11-23）：虚线出来时旁边有"明达路？"，地图上的路名同时让开，免得两个"明达路"
    const hideAlt = L.text === "梁希路" || L.text === "明达路" ? 1 - progress(f, K.alt, 10) : 1;
    const a = Math.max(labA * progress(f, K.navIn + 6, 14) * hideAlt, isEnd ? endA : 0);
    if (a <= 0) return;
    const q = P(L.x, L.y);
    if (L.kind === "road") {
      const a0 = P(L.a![0], L.a![1]);
      const b0 = P(L.b![0], L.b![1]);
      let ang = (Math.atan2(b0.y - a0.y, b0.x - a0.x) * 180) / Math.PI;
      if (ang > 90) ang -= 180;
      if (ang < -90) ang += 180;
      out.push(
        <text key={`L${i}`} x={q.x} y={q.y} transform={`rotate(${ang} ${q.x} ${q.y})`} textAnchor="middle" dominantBaseline="middle" fontFamily={FONT.sans} fontWeight={600} fontSize={28} fill="#8A6A22" opacity={a} stroke={COL.white} strokeWidth={6} paintOrder="stroke">
          {L.text}
        </text>,
      );
      return;
    }
    const style =
      L.kind === "bld"
        ? { fs: 34, w: 700, c: COL.ink }
        : L.kind === "water"
          ? { fs: 34, w: 700, c: "#3E7CB8" }
          : { fs: 28, w: 500, c: "#6E6B65" };
    out.push(
      <text key={`L${i}`} x={q.x} y={q.y} textAnchor="middle" dominantBaseline="middle" fontFamily={FONT.sans} fontWeight={style.w} fontSize={style.fs} fill={style.c} opacity={a} stroke={COL.white} strokeWidth={7} paintOrder="stroke">
        {L.text}
      </text>,
    );
  });

  // 明达路（看起来更顺的那条）：灰色虚线 + 路名
  const altA = Math.min(progress(f, K.alt, 14), early);
  if (altA > 0) {
    const pts = DATA.altRoute.map(([x, y]) => P(x, y));
    out.push(<path key="alt" d={pathD(pts)} fill="none" stroke="#7E8594" strokeWidth={8} strokeDasharray="16 12" strokeLinecap="round" strokeLinejoin="round" opacity={altA} />);
    const m = P(4100, 1700);
    out.push(
      <text key="mdl" x={m.x} y={m.y} textAnchor="middle" fontFamily={FONT.sans} fontWeight={700} fontSize={42} fill="#6F7686" opacity={altA} stroke={COL.white} strokeWidth={8} paintOrder="stroke">
        明达路？
      </text>,
    );
  }

  // 导航路线（蓝）
  const routeA = Math.max(early * progress(f, K.route, 6), late * progress(f, K.reveal2 + 4, 14));
  if (routeA > 0) {
    const pts = DATA.navRoute.map(([x, y]) => P(x, y));
    const len = polyLen(pts);
    const d = late ? progress(f, K.reveal2 + 4, 30, EASE_OUT) : progress(f, K.route, 54, EASE_OUT);
    const w = late ? mix(1, 1.15, progress(f, K.land, 20)) : 1;
    out.push(
      <g key="route" opacity={routeA}>
        <path d={pathD(pts)} fill="none" stroke={COL.navCase} strokeWidth={22 * w} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={len} strokeDashoffset={len * (1 - d)} />
        <path d={pathD(pts)} fill="none" stroke={COL.nav} strokeWidth={14 * w} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={len} strokeDashoffset={len * (1 - d)} />
      </g>,
    );
  }

  const cardA = Math.max(early * progress(f, K.card, 14), endA);
  return (
    <>
      <svg width={1920} height={1080} style={{ position: "absolute", left: 0, top: 0 }}>
        {out}
      </svg>
      {cardA > 0 ? <NavCard a={cardA} f={f} at={late ? K.endCard : K.card} /> : null}
    </>
  );
};

/** 起 / 终图钉（画在图的上面；片尾图落回地图后，图钉尖落在顶点圆的上沿） */
export const NavPins: React.FC = () => {
  const f = useCurrentFrame();
  const early = navWin(f);
  const late = f >= K.reveal2 - 2 ? 1 : 0;
  const endA = progress(f, K.endCard, 16) * late;
  const pinA = Math.max(early * progress(f, K.pins, 12), endA);
  if (pinA <= 0) return null;
  const pr = makeProjector(camAt(f));
  const g = projMap(pr, DATA.verts.G.x, DATA.verts.G.y, 0);
  const c = projMap(pr, DATA.verts.C.x, DATA.verts.C.y, 0);
  const lift = late ? 26 : 0;
  const s1 = mix(0.4, 1, progress(f, late ? K.endCard : K.pins, 14, EASE_OUT));
  const s2 = mix(0.4, 1, progress(f, late ? K.endCard + 6 : K.pins + 8, 14, EASE_OUT));
  return (
    <svg width={1920} height={1080} style={{ position: "absolute", left: 0, top: 0, opacity: pinA }}>
      <Pin x={g.x} y={g.y - lift} color={COL.green} label="起" s={s1} />
      <Pin x={c.x} y={c.y - lift} color={COL.red} label="终" s={s2} />
    </svg>
  );
};

const NavCard: React.FC<{ a: number; f: number; at: number }> = ({ a, f, at }) => (
  <div
    style={{
      position: "absolute",
      left: 40,
      top: 30,
      padding: "18px 34px 20px",
      borderRadius: 24,
      background: COL.white,
      boxShadow: "0 8px 28px rgba(40,40,60,0.16)",
      opacity: a,
      transform: `translateY(${(1 - progress(f, at, 16, EASE_OUT)) * -16}px)`,
      fontFamily: FONT.sans,
    }}
  >
    <div style={{ fontSize: 34, color: COL.ink2, fontWeight: 600, display: "flex", alignItems: "center", gap: 12 }}>
      <span style={{ width: 18, height: 18, borderRadius: 9, background: COL.green, display: "inline-block" }} />
      生命科学学院
      <span style={{ color: COL.ink3, margin: "0 6px" }}>→</span>
      <span style={{ width: 18, height: 18, borderRadius: 9, background: COL.red, display: "inline-block" }} />
      32号教学楼
    </div>
    <div style={{ fontSize: 66, fontWeight: 700, color: COL.ink, marginTop: 2, fontVariantNumeric: "tabular-nums" }}>
      全程 <span style={{ color: COL.nav }}>{DATA.routeTotal}</span> 米
    </div>
  </div>
);

/** 地图出现时，底部字幕区铺一条底色渐变，字幕不压在地图上 */
export const BottomBand: React.FC = () => {
  const f = useCurrentFrame();
  // 手绘图 → 导航底图之间那几帧空白不让底色闪一下
  const a = f < K.reveal2 - 2 ? Math.min(progress(f, K.handIn, 16), 1 - progress(f, K.mapOut, 30)) : mapAlpha(f);
  if (a <= 0) return null;
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        top: 912,
        bottom: 0,
        opacity: a,
        background: `linear-gradient(to bottom, rgba(250,247,240,0) 0px, ${COL.bg} 36px)`,
      }}
    />
  );
};

// ───────────────────────── 4–11 右栏 ─────────────────────────
// 2026-11-20 放大：右栏最宽一行（C 200 + 80 = 280 < 300）约 510 px。
// 2026-11-23 二维表：表整宽放在下面（表头 y 568 起），图缩到左上（x ≤ 1012），右栏挪到 x 1090、只用 y ≤ 470。
const RX = 1090;
/** 每一轮的算式行：第 k 行的 y */
const EXPR_Y = (k: number) => 250 + k * 84;

const fmtExpr = (expr: string) => {
  const [lhs, rhs] = expr.split(" = ");
  return { lhs, rhs };
};

export const RightColumn: React.FC = () => {
  const f = useCurrentFrame();
  const out: React.ReactNode[] = [];
  // 4 dist / path 是什么（第 5 镜的规则进来之前完全退场）
  out.push(
    <Txt key="ld" x={RX} y={100} from={K.distRow} to={K.ruleIn - 2} size={54}>
      <Mono color={COL.coralDeep}>dist</Mono>
    </Txt>,
    <Txt key="ld2" x={RX} y={172} from={K.distRow + 6} to={K.ruleIn - 2} size={38} color={COL.ink2}>
      目前找到的、离起点的最短距离
    </Txt>,
    <Txt key="lp" x={RX} y={300} from={K.pathRow} to={K.ruleIn - 2} size={54}>
      <Mono color={COL.coralDeep}>path</Mono>
    </Txt>,
    <Txt key="lp2" x={RX} y={372} from={K.pathRow + 6} to={K.ruleIn - 2} size={38} color={COL.ink2}>
      这条路上的前一个点
    </Txt>,
  );
  // 5 每一轮做什么
  out.push(
    <Txt key="r0" x={RX} y={70} from={K.ruleIn} to={K.ruleOut} size={42} color={COL.ink2} weight={600}>
      一直重复：
    </Txt>,
    <Txt key="r1a" x={RX} y={160} from={K.rule1} to={K.ruleOut} size={38} color={COL.ink2}>
      在还没确定的点里
    </Txt>,
    <Txt key="r1" x={RX} y={236} from={K.rulePick} to={K.ruleOut} size={50}>
      ① 挑 <Mono>&nbsp;dist&nbsp;</Mono> 最小的
    </Txt>,
    <Txt key="r1b" x={RX + 58} y={312} from={K.ruleFix} to={K.ruleOut} size={42} color={COL.coralDeep} weight={600}>
      它就定下来了 ✓
    </Txt>,
    <Txt key="r2" x={RX} y={400} from={K.rule2} to={K.ruleOut} size={50}>
      ② 用它更新邻居
    </Txt>,
  );

  // 6–9 每一轮（下一轮开始之前，上一轮的字全部退完）
  // 2026-11-23：去掉右栏的"第 n 轮"标题（二维表左边的行名已经写了第几轮，当前这一轮的行名变橙）
  ROUNDS.forEach((rd, i) => {
    const end = i + 1 < ROUNDS.length ? ROUNDS[i + 1].k.head - 2 : K.algoOut + 10;
    out.push(
      <Txt key={`p${i}`} x={RX} y={80} from={rd.k.pick} to={end} size={50} color={COL.ink2}>
        挑出
        <Dot v={rd.pick} size={54} />
        <span style={{ color: COL.ink, fontWeight: 600 }}>{rd.d}</span>
        <span style={{ color: COL.coral, fontWeight: 700, marginLeft: 18, opacity: progress(f, rd.k.check, 10) }}>✓</span>
      </Txt>,
    );
    const ups = UPDS.filter((u) => u.round === rd.no);
    if (ups.length) {
      out.push(
        <Txt key={`u${i}`} x={RX} y={170} from={Math.min(...ups.map((u) => u.focus))} to={end} size={36} color={COL.ink2}>
          更新邻居
        </Txt>,
      );
    }
    ups.forEach((u, k) => {
      const { lhs, rhs } = fmtExpr(u.expr!);
      const y = EXPR_Y(k);
      const lessOld = u.oldDist !== null && rd.no === 3 && u.v === "C";
      const lessA = lessOld ? progress(f, K.r3C.less, 10) : 0;
      const sumA = lessOld ? progress(f, K.r3C.sum, 8) : 1;
      out.push(
        <Txt key={`x${i}${k}`} x={RX} y={y} from={u.focus} to={end} size={u.quiet ? 38 : 46} color={u.quiet ? COL.ink3 : COL.ink}>
          <Dot v={u.v} fill={COL.white} size={u.quiet ? 42 : 50} />
          <span style={{ marginLeft: 10 }}>{lhs.replace(/\+/g, " + ").replace(/\s+/g, " ")}</span>
          <span style={{ opacity: sumA, display: "inline-flex", alignItems: "center" }}>
            <span style={{ margin: "0 0.3em" }}>=</span>
            <span style={{ color: u.quiet ? COL.ink3 : COL.blue, fontWeight: 700 }}>{rhs}</span>
          </span>
          {lessOld ? (
            <span style={{ opacity: lessA, marginLeft: "0.3em", color: COL.ink2 }}>
              &lt; <span style={{ fontWeight: 600 }}>{u.oldDist}</span>
            </span>
          ) : null}
        </Txt>,
      );
    });
  });
  // 第 3 轮"这就是更新"：C 那行算式下面盖一个橙色"更新"
  out.push(
    <Txt key="updTag" x={RX + 4} y={EXPR_Y(1) + 86} from={K.upd} to={ROUNDS[3].k.head - 2} size={38} weight={700} color={COL.white}>
      <span
        style={{
          padding: "5px 20px 7px",
          borderRadius: 12,
          background: COL.coral,
          display: "inline-block",
          transform: `scale(${mix(1.3, 1, progress(f, K.upd, 12, EASE_OUT))})`,
          transformOrigin: "left center",
        }}
      >
        更新：发现更近的就改掉
      </span>
    </Txt>,
  );
  // 第 4 轮：250 < 280
  const r4 = ROUNDS[3];
  const cDist = UPDS.filter((u) => u.v === "C" && u.distAt <= K.r4.head).pop()!.dist;
  out.push(
    <Txt key="cmp4" x={RX} y={215} from={K.r4.less} to={K.r5.head - 2} size={58}>
      <span style={{ display: "inline-flex", flexDirection: "column", alignItems: "center" }}>
        <span style={{ fontSize: 36, color: COL.coral, fontWeight: 700 }}>{r4.pick}</span>
        <span style={{ fontWeight: 600 }}>{r4.d}</span>
      </span>
      <span style={{ margin: "40px 0.4em 0" }}>&lt;</span>
      <span style={{ display: "inline-flex", flexDirection: "column", alignItems: "center" }}>
        <span style={{ fontSize: 36, color: COL.ink2, fontWeight: 700 }}>C</span>
        <span style={{ fontWeight: 600 }}>{cDist}</span>
      </span>
    </Txt>,
  );
  // 第 5 轮：终点确定，停
  out.push(
    <Txt key="stop" x={RX} y={190} from={K.r5.stop} to={K.algoOut + 10} size={50} color={COL.coralDeep} weight={700}>
      终点确定 → 停
    </Txt>,
  );

  // 11 正向路线 + 总长（揭晓前和表一起退干净：K.reveal 开始，K.reveal2 退完）
  const legs = DATA.routeLegs;
  out.push(
    <Txt key="fwd" x={RX} y={110} from={K.fwd} to={K.reveal2} size={62} weight={700}>
      {DATA.route.map((v, i) => (
        <React.Fragment key={v}>
          {i > 0 ? <span style={{ color: COL.ink3, margin: "0 0.2em", fontWeight: 400 }}>→</span> : null}
          <span style={{ color: COL.coral }}>{v}</span>
        </React.Fragment>
      ))}
    </Txt>,
    <Txt key="tot" x={RX} y={220} from={K.total} to={K.reveal2} size={50}>
      {legs.join(" + ")}
      <span style={{ margin: "0 0.3em" }}>=</span>
      <span style={{ color: COL.coral, fontWeight: 700 }}>{DATA.routeTotal}</span>
      <span style={{ marginLeft: "0.25em", fontSize: 40, color: COL.ink2 }}>米</span>
    </Txt>,
  );
  return <>{out}</>;
};
