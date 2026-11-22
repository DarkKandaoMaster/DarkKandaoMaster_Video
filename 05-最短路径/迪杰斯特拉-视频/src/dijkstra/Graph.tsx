// 平面层的图：顶点、边、边长、名字。位置都是 3D 世界坐标经 camera.ts 同一个相机投影来的，
// 所以放倒、抬起、落回地图时贴得住 3D 地图；字永远正对观众、不被透视压扁。
import React from "react";
import { useCurrentFrame } from "remotion";
import { EASE_IN, EASE_OUT, mix, progress } from "../base/anim";
import { FONT, mixColor } from "../base/theme";
import { camAt, makeProjector, projMap, type Pt } from "./camera";
import { DATA } from "./data.generated";
import { arrowHead, pathD, pointAt, polyLen, type XY } from "./geom";
import { edgeKey, graphShow, liftAt, LETTERS, mapAlpha, ROUNDS, SETTLE, UNSETTLED_END, UPDS, type Letter } from "./state";
import { COL } from "./style";
import { K } from "./timeline";

const VX = DATA.verts;
const EDGES = DATA.edges;
const ROUTE = DATA.route as readonly string[];
const ROUTE_KEYS = new Set(ROUTE.slice(1).map((v, i) => edgeKey(ROUTE[i], v)));
const ALT = DATA.alt as readonly string[];

export const win = (f: number, from: number, to: number, inDur = 10, outDur = 10) =>
  Math.min(progress(f, from, inDur), 1 - progress(f, to - outDur, outDur, EASE_IN));

/** 字母什么时候出现：G、C 跟着旁白点名，其余一起（按字母错开） */
const LETTER_AT: Record<string, number> = {};
{
  let k = 0;
  for (const v of LETTERS) LETTER_AT[v] = v === "G" ? K.nameG : v === "C" ? K.nameC : K.letters + 4 * k++;
}
/** 名字标签：G 在下面，C 在上面（屏幕偏移，像素） */
const NAME_OFF: Record<string, [number, number]> = { G: [98, 0], C: [0, -64] };
/** 2026-11-20 放大（手机上看得清）：顶点半径 / 字母 / 边长签 / 名字 */
const VR = 34;
const VFS = 38;
const CHIP_FS = 36;
const NAME_FS = 34;

/** 边的弧长中点（地图坐标），边长签放在这里；个别挪一点躲开别的东西 */
const CHIP_NUDGE: Record<string, [number, number]> = { CF: [0, -2], AC: [0, 0] };
const mid = (pts: ReadonlyArray<readonly number[]>): [number, number] => {
  const p = pts.map(([x, y]) => ({ x, y }));
  const m = pointAt(p, polyLen(p) / 2);
  return [m.x, m.y];
};
const EDGE_MID = EDGES.map((e) => mid(e.pts));

/** 某条边作为"path 边"（最短路径树）的可见度 */
const treeAlpha = (a: string, b: string, f: number): number => {
  let best = 0;
  for (const u of UPDS) {
    if (!u.path || edgeKey(u.path, u.v) !== edgeKey(a, b)) continue;
    const next = UPDS.filter((w) => w.v === u.v && w.pathAt > u.pathAt).map((w) => w.pathAt);
    const end = next.length ? Math.min(...next) : Infinity;
    best = Math.max(best, Math.min(progress(f, u.pathAt, 10), end === Infinity ? 1 : 1 - progress(f, end, 10)));
  }
  return best;
};

/** 某条边正在被"用来更新"的强调（蓝） */
const relaxAlpha = (a: string, b: string, f: number): number => {
  let best = 0;
  // 初始化：G 的两条边
  if (a === DATA.src || b === DATA.src) best = win(f, K.gEdges, K.setF + 26, 10, 12);
  for (const u of UPDS) {
    if (u.round === 0 || !u.from || edgeKey(u.from, u.v) !== edgeKey(a, b)) continue;
    const end = Math.max(u.distAt, u.pathAt) + (u.quiet ? 12 : 24);
    best = Math.max(best, win(f, u.focus, end, 8, 10) * (u.quiet ? 0.5 : 1));
  }
  return best;
};

const projPts = (pr: ReturnType<typeof makeProjector>, pts: ReadonlyArray<readonly number[]>, h: number): Pt[] =>
  pts.map(([x, y]) => projMap(pr, x, y, h));

/** 一条路线（几段边）的投影折线 */
const routePoly = (pr: ReturnType<typeof makeProjector>, seq: readonly string[], h: number): XY[] => {
  const out: XY[] = [];
  seq.slice(1).forEach((v, i) => {
    const a = seq[i];
    const e = EDGES.find((x) => edgeKey(x.u, x.v) === edgeKey(a, v))!;
    const pts = e.u === a ? e.pts : [...e.pts].reverse();
    const pp = projPts(pr, pts, h);
    out.push(...(out.length ? pp.slice(1) : pp));
  });
  return out;
};

export const GraphLayer: React.FC = () => {
  const f = useCurrentFrame();
  if (f < K.verts - 2) return null;
  const show = graphShow(f);
  if (show <= 0.001) return null;
  const cam = camAt(f);
  const pr = makeProjector(cam);
  const h = liftAt(f);
  const mapA = mapAlpha(f);
  const P: Record<string, Pt> = {};
  for (const v of LETTERS) P[v] = projMap(pr, VX[v].x, VX[v].y, h);

  // 揭晓：不在路线上的东西变淡
  const revealDim = progress(f, K.reveal2, 20);
  const endDim = progress(f, K.r5.stop, 14) * (1 - progress(f, K.algoOut, 4)) + (f >= K.backIn ? 1 : 0);

  const out: React.ReactNode[] = [];

  // ── 影子和垂线（图离开地图时） ──
  if (h > 0.01 && mapA > 0.01) {
    EDGES.forEach((e, i) => {
      const d = pathD(projPts(pr, e.pts, 0));
      out.push(<path key={`sh${i}`} d={d} fill="none" stroke="#3A3226" strokeOpacity={0.16 * mapA} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" />);
    });
    for (const v of LETTERS) {
      const g = projMap(pr, VX[v].x, VX[v].y, 0);
      out.push(<line key={`dl${v}`} x1={g.x} y1={g.y} x2={P[v].x} y2={P[v].y} stroke={COL.ink2} strokeOpacity={0.55 * mapA * Math.min(1, h / 0.2)} strokeWidth={2} strokeDasharray="5 6" />);
      out.push(<circle key={`dg${v}`} cx={g.x} cy={g.y} r={5} fill={COL.ink2} fillOpacity={0.45 * mapA * Math.min(1, h / 0.2)} />);
    }
  }

  // ── 边 ──
  EDGES.forEach((e, i) => {
    const key = edgeKey(e.u, e.v);
    const pts = projPts(pr, e.pts, h);
    const draw = progress(f, K.edges + i * 3, 22);
    if (draw <= 0) return;
    const sc = projMap(pr, EDGE_MID[i][0], EDGE_MID[i][1], h).s;
    const tree = treeAlpha(e.u, e.v, f) * (1 - progress(f, K.fwd, 20));
    const relax = relaxAlpha(e.u, e.v, f);
    let color = mixColor(mixColor(COL.edge, "#5E5850", mapA), COL.tree, tree);
    let width = mix(mix(6, 7, mapA), 8, tree) * sc;
    color = mixColor(color, COL.blue, relax);
    width = mix(width, 9 * sc, relax);
    const len = polyLen(pts);
    const toUnsettled = UNSETTLED_END.includes(e.u as Letter) || UNSETTLED_END.includes(e.v as Letter);
    const dim = (ROUTE_KEYS.has(key) ? 1 : 1 - 0.65 * revealDim) * (toUnsettled ? 1 - 0.5 * Math.min(1, endDim) : 1);
    out.push(
      <path
        key={`e${i}`}
        d={pathD(pts)}
        fill="none"
        stroke={color}
        strokeWidth={width}
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray={len}
        strokeDashoffset={len * (1 - draw)}
        opacity={dim}
      />,
    );
  });

  // ── 第 1 轮"沿明达路的那条"、第 3 轮新旧两条路（叠在边上） ──
  const altA = win(f, K.r1Alt, K.r1E.at + 6, 10, 12);
  if (altA > 0) {
    const pp = routePoly(pr, ALT, h);
    out.push(<path key="alt1" d={pathD(pp)} fill="none" stroke={COL.blue} strokeOpacity={0.28 * altA} strokeWidth={22} strokeLinecap="round" strokeLinejoin="round" />);
  }
  const oldA = win(f, K.oldRoute, K.r4.head, 10, 12);
  const newA = win(f, K.newRoute, K.r4.head, 10, 12);
  if (oldA > 0) {
    const pp = routePoly(pr, ALT, h);
    out.push(<path key="old" d={pathD(pp)} fill="none" stroke={COL.ink3} strokeOpacity={0.9 * oldA} strokeWidth={9} strokeDasharray="14 12" strokeLinecap="round" strokeLinejoin="round" />);
  }
  if (newA > 0) {
    const pp = routePoly(pr, ROUTE, h);
    const len = polyLen(pp);
    const d = progress(f, K.newRoute, 24);
    out.push(<path key="new" d={pathD(pp)} fill="none" stroke={COL.blue} strokeOpacity={0.85 * newA} strokeWidth={12} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={len} strokeDashoffset={len * (1 - d)} />);
  }

  // ── "前一个点"的弯箭头（2026-11-23）：图缩小以后边很短、边长签把沿边画的箭头挡住了，改成从 v 弯向它的前一个点 u、
  //    往 C–B–D–G–F 围成的圈里面鼓出去的弧（不压边长签）。第 3 轮"path改成B"用蓝色画 C→B；第 11 镜往回读用橙色画 C→B→D→G。
  //    画在边长签之后、顶点之前（见下面 arcs） ──
  const arcs: React.ReactNode[] = [];
  const LOOP = ["C", "B", "D", "G", "F"];
  const IN = { x: LOOP.reduce((t, v) => t + P[v].x, 0) / LOOP.length, y: LOOP.reduce((t, v) => t + P[v].y, 0) / LOOP.length };
  const bow = (key: string, v: string, u: string, d: number, color: string, a: number) => {
    const A = P[v];
    const B = P[u];
    const mx = (A.x + B.x) / 2;
    const my = (A.y + B.y) / 2;
    const L = Math.hypot(B.x - A.x, B.y - A.y);
    let nx = -(B.y - A.y) / L;
    let ny = (B.x - A.x) / L;
    if ((IN.x - mx) * nx + (IN.y - my) * ny < 0) {
      nx = -nx;
      ny = -ny;
    }
    const c = { x: mx + nx * 110, y: my + ny * 110 }; // 二次贝塞尔控制点：弧顶离边约 55 px
    const unit = (from: XY, to: XY) => {
      const l = Math.hypot(to.x - from.x, to.y - from.y);
      return { x: (to.x - from.x) / l, y: (to.y - from.y) / l };
    };
    const ua = unit(A, c);
    const ub = unit(B, c);
    const s0 = { x: A.x + ua.x * (VR * A.s + 7), y: A.y + ua.y * (VR * A.s + 7) };
    const e0 = { x: B.x + ub.x * (VR * B.s + 9), y: B.y + ub.y * (VR * B.s + 9) };
    // 画到 t = d：de Casteljau 截出 [0, d] 这一段
    const t = Math.max(0.001, d);
    const c1 = { x: s0.x + (c.x - s0.x) * t, y: s0.y + (c.y - s0.y) * t };
    const c2 = { x: c.x + (e0.x - c.x) * t, y: c.y + (e0.y - c.y) * t };
    const tip = { x: c1.x + (c2.x - c1.x) * t, y: c1.y + (c2.y - c1.y) * t };
    const ang = Math.atan2(c2.y - c1.y, c2.x - c1.x);
    arcs.push(
      <g key={key} opacity={a}>
        <path d={`M ${s0.x} ${s0.y} Q ${c1.x} ${c1.y} ${tip.x} ${tip.y}`} fill="none" stroke={color} strokeWidth={6} strokeLinecap="round" />
        <path d={arrowHead(tip, ang, 20)} fill="none" stroke={color} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" />
      </g>,
    );
  };
  const back: Array<[string, number]> = [["C", K.readC], ["B", K.readB], ["D", K.readD]];
  for (const [v, at] of back) {
    const a = win(f, at, K.fwd + 16, 8, 12);
    if (a <= 0) continue;
    bow(`bk${v}`, v, DATA.final.path[v as Letter] as string, progress(f, at, 16, EASE_OUT), COL.coral, a);
  }
  {
    const a = win(f, K.r3C.path, K.oldRoute + 6, 8, 10);
    if (a > 0) bow("pathCB", "C", "B", progress(f, K.r3C.path, 16, EASE_OUT), COL.blue, a);
  }
  const fwdA = progress(f, K.fwd, 8);
  if (fwdA > 0) {
    const pp = routePoly(pr, ROUTE, h);
    const len = polyLen(pp);
    const d = progress(f, K.fwd, 42, EASE_OUT);
    out.push(<path key="fwd" d={pathD(pp)} fill="none" stroke={COL.coral} strokeWidth={12 * mix(1, 0.75, revealDim)} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={len} strokeDashoffset={len * (1 - d)} opacity={fwdA} />);
  }

  // ── 边长签 ──
  EDGES.forEach((e, i) => {
    const a = progress(f, K.weights + i * 3, 10);
    if (a <= 0) return;
    const key = edgeKey(e.u, e.v);
    const nud = CHIP_NUDGE[key] ?? [0, 0];
    const m = projMap(pr, EDGE_MID[i][0], EDGE_MID[i][1], h);
    const fs = CHIP_FS * Math.min(1.15, Math.max(0.95, m.s));
    const txt = String(e.w);
    const w = txt.length * fs * 0.6 + 18;
    const hh = fs + 10;
    const relax = relaxAlpha(e.u, e.v, f);
    const dim = ROUTE_KEYS.has(key) ? 1 : 1 - 0.65 * revealDim;
    const pop = mix(0.6, 1, progress(f, K.weights + i * 3, 12, EASE_OUT));
    out.push(
      <g key={`w${i}`} transform={`translate(${m.x + nud[0]} ${m.y + nud[1]}) scale(${pop})`} opacity={a * dim}>
        <rect x={-w / 2} y={-hh / 2} width={w} height={hh} rx={8} fill={COL.white} stroke={mixColor(COL.line, COL.blue, relax)} strokeWidth={mix(1.5, 2.5, relax)} />
        <text x={0} y={fs * 0.36} textAnchor="middle" fontFamily={FONT.mono} fontWeight={700} fontSize={fs} fill={mixColor(COL.ink, COL.blue, relax)}>
          {txt}
        </text>
      </g>,
    );
  });

  out.push(...arcs);

  // ── 新旧路线的总长签（第 3 轮） ──
  if (oldA > 0) {
    // 旧路 300：F–C 边上方（圈外）
    const fp = P["F"];
    const cp = P["C"];
    out.push(<LenTag key="t300" x={(fp.x + cp.x) / 2 + 30} y={(fp.y + cp.y) / 2 - 70} text={String(DATA.altTotal)} color={COL.ink2} a={oldA} strike={progress(f, K.newRoute + 18, 10)} />);
  }
  if (newA > 0) {
    // 新路 280：放在 C–B–D–G–F 围成的圈里面，挨着新路（不往下压到表）
    const bp = P["B"];
    const dp = P["D"];
    const cp = P["C"];
    const fp = P["F"];
    out.push(<LenTag key="t280" x={(bp.x + dp.x + cp.x + fp.x) / 4 + 10} y={(bp.y + dp.y) / 2 - 70} text={String(DATA.routeTotal)} color={COL.blue} a={newA * progress(f, K.newRoute + 14, 10)} />);
  }
  // 第 1 轮"沿明达路"的路名
  if (altA > 0) {
    const fp = P["F"];
    const cp = P["C"];
    out.push(
      <text key="mingda" x={(fp.x + cp.x) / 2 + 10} y={(fp.y + cp.y) / 2 - 48} textAnchor="middle" fontFamily={FONT.sans} fontWeight={700} fontSize={38} fill={COL.blue} opacity={altA} stroke={COL.bg} strokeWidth={6} paintOrder="stroke">
        明达路
      </text>,
    );
  }

  // ── 顶点 ──
  LETTERS.forEach((v, i) => {
    const a = progress(f, K.verts + i * 2, 12);
    if (a <= 0) return;
    const p = P[v];
    const sc = Math.min(1.22, Math.max(0.92, p.s));
    const r = VR * sc * mix(0.5, 1, progress(f, K.verts + i * 2, 14, EASE_OUT));
    const set = SETTLE[v as Letter] !== undefined ? progress(f, SETTLE[v as Letter]!, 8) : 0;
    const onRoute = ROUTE.includes(v);
    const dimEnd = UNSETTLED_END.includes(v as Letter) ? endDim : 0;
    const dim = (1 - 0.6 * dimEnd) * (onRoute ? 1 : 1 - 0.6 * revealDim);
    // 候选（蓝圈）、挑出（橙色扩散圈）、被更新（蓝圈）
    let ring = 0;
    for (const rd of ROUNDS) if ((rd.cand as readonly string[]).includes(v)) ring = Math.max(ring, win(f, rd.k.cmp, rd.k.pick + 6, 8, 8));
    for (const u of UPDS) if (u.round > 0 && u.v === v) ring = Math.max(ring, win(f, u.focus, Math.max(u.distAt, u.pathAt) + (u.quiet ? 12 : 24), 8, 10) * (u.quiet ? 0.5 : 1));
    const pick = ROUNDS.find((rd) => rd.pick === v);
    const pulse = pick ? progress(f, pick.k.pick, 20) : 0;
    const pulseA = pick ? (f >= pick.k.pick ? 1 - pulse : 0) : 0;
    const fill = mixColor(COL.white, COL.coral, set);
    const stroke = mixColor(COL.ink, COL.coralDeep, set);
    const la = progress(f, LETTER_AT[v], 10);
    if (dim < 0.999) out.push(<circle key={`u${v}`} cx={p.x} cy={p.y} r={r + 1.5} fill={COL.bg} opacity={a} />);
    out.push(
      <g key={`v${v}`} opacity={a * dim}>
        {ring > 0 ? <circle cx={p.x} cy={p.y} r={r + 9} fill="none" stroke={COL.blue} strokeWidth={5} opacity={ring} /> : null}
        {pulseA > 0 ? <circle cx={p.x} cy={p.y} r={r + 4 + 24 * pulse} fill="none" stroke={COL.coral} strokeWidth={5} opacity={pulseA} /> : null}
        <circle cx={p.x} cy={p.y} r={r} fill={fill} stroke={stroke} strokeWidth={3.5} />
        {la > 0 ? (
          <text x={p.x} y={p.y + VFS * sc * 0.36} textAnchor="middle" fontFamily={FONT.sans} fontWeight={700} fontSize={VFS * sc} fill={mixColor(COL.ink, COL.white, set)} opacity={la}>
            {v}
          </text>
        ) : null}
      </g>,
    );
    const nm = NAME_OFF[v];
    if (nm && VX[v].name) {
      // 片尾：地图上的楼名（生命科学学院 / 32号教学楼）进来之前，这两个名字先退干净
      const na = progress(f, LETTER_AT[v], 12) * dim * (1 - progress(f, K.endCard - 14, 12, EASE_IN));
      out.push(
        <text key={`n${v}`} x={p.x + nm[0]} y={p.y + nm[1] + 12} textAnchor="middle" fontFamily={FONT.sans} fontWeight={600} fontSize={NAME_FS} fill={COL.ink2} opacity={na} stroke={COL.bg} strokeWidth={7} paintOrder="stroke">
          {VX[v].name}
        </text>,
      );
    }
  });

  // ── "单位：米"：2026-11-23 只在第 3 镜说"单位是米"前后出现，图抬起来之前退干净，之后不再出现 ──
  const ua = f < K.lift + 12 ? progress(f, K.unit, 12) * (1 - progress(f, K.unitOut, 10, EASE_IN)) : 0;
  if (ua > 0) {
    const q = projMap(pr, 3640, 1430, h);
    out.push(
      <text key="unit" x={q.x} y={q.y} textAnchor="start" fontFamily={FONT.sans} fontWeight={600} fontSize={34} fill={COL.ink2} opacity={ua} stroke={COL.bg} strokeWidth={7} paintOrder="stroke">
        单位：米
      </text>,
    );
  }

  return (
    <svg width={1920} height={1080} style={{ position: "absolute", left: 0, top: 0, opacity: show }}>
      {out}
    </svg>
  );
};

const LenTag: React.FC<{ x: number; y: number; text: string; color: string; a: number; strike?: number }> = ({ x, y, text, color, a, strike = 0 }) => {
  const fs = 42;
  const w = text.length * fs * 0.6 + 26;
  return (
    <g transform={`translate(${x} ${y})`} opacity={a}>
      <rect x={-w / 2} y={-fs / 2 - 8} width={w} height={fs + 16} rx={10} fill={COL.bg} stroke={color} strokeWidth={2.5} />
      <text x={0} y={fs * 0.36} textAnchor="middle" fontFamily={FONT.mono} fontWeight={700} fontSize={fs} fill={color}>
        {text}
      </text>
      {strike > 0 ? <line x1={-w / 2 + 6} y1={0} x2={-w / 2 + 6 + (w - 12) * strike} y2={0} stroke={COL.red} strokeWidth={3.5} strokeLinecap="round" /> : null}
    </g>
  );
};
