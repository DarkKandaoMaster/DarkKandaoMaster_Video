// 第 10 镜：为什么定下来的点，dist 不会再变小？——用"离 G 的距离"数轴讲。
// 例子取第 3 轮挑 B 之前的状态（数字来自 data.generated.ts 的 why）：
// 已确定 G 0、F 120、D 130；没确定 B 200、E 250、C 300、H 330、A ∞。B 最小。
// "别的路要绕过来"：先走到另一个没确定的点（举例 E，250），已经 ≥ 200；后面再加边长只会往右走。
// "边长不能是负数"：负的边长才可能往回（往左）走 → 打叉。
import React from "react";
import { useCurrentFrame } from "remotion";
import { EASE_OUT, progress } from "../base/anim";
import { FONT, mixColor } from "../base/theme";
import { DATA } from "./data.generated";
import { win } from "./Graph";
import { Dot, Txt } from "./Panels";
import { COL } from "./style";
import { K } from "./timeline";

const AX_Y = 650;
const PT_Y = 560;
const ax = (d: number | null) => (d === null ? 1730 : 220 + d * 3.9);
/** 和别的点挨得太近的，往上放一层 */
const ROW_Y: Record<string, number> = { D: 440 };

export const Why: React.FC = () => {
  const f = useCurrentFrame();
  const a = win(f, K.whyIn, K.whyEnd, 16, 12); // 前面图和表退干净才进来；退干净了图和表才回来
  if (a <= 0) return null;
  const pts = [...DATA.why.settled.map((p) => ({ ...p, settled: true })), ...DATA.why.open.map((p) => ({ ...p, settled: false }))];
  const pick = DATA.why.pick;
  const pickD = DATA.why.open.find((p) => p.v === pick)!.d as number;
  const land = DATA.why.open[1]; // 绕路先走到的另一个没确定的点（举例：第二近的那个）
  const landD = land.d as number;
  const xE = ax(landD);
  const out: React.ReactNode[] = [];

  // 轴
  const axIn = progress(f, K.whyIn + 6, 20, EASE_OUT);
  out.push(<line key="axis" x1={180} y1={AX_Y} x2={180 + (1640 - 180) * axIn} y2={AX_Y} stroke={COL.ink2} strokeWidth={3} strokeLinecap="round" />);
  if (axIn > 0.95) out.push(<path key="axh" d={`M 1630 ${AX_Y - 10} L 1646 ${AX_Y} L 1630 ${AX_Y + 10}`} fill="none" stroke={COL.ink2} strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" />);
  out.push(
    <text key="dots" x={1684} y={AX_Y + 8} textAnchor="middle" fontFamily={FONT.sans} fontSize={38} fill={COL.ink3} opacity={axIn}>
      …
    </text>,
    <text key="axl" x={180} y={AX_Y + 56} fontFamily={FONT.sans} fontSize={34} fill={COL.ink2} opacity={axIn}>
      离 G 的距离
    </text>,
  );

  // B 那条线 + "没确定的点都 ≥ 200" 的区域
  const minA = progress(f, K.whyMin, 14);
  if (minA > 0) {
    const x0 = ax(pickD);
    out.push(
      <rect key="zone" x={x0} y={262} width={1790 - x0} height={AX_Y - 262 + 4} fill={COL.blueSoft} opacity={0.55 * minA} rx={6} />,
      // 竖线在 B 的数字标签处断开，免得穿过 "200"
      <line key="lmin" x1={x0} y1={252} x2={x0} y2={PT_Y - 80} stroke={COL.coral} strokeWidth={3} strokeDasharray="8 7" opacity={minA} />,
      <line key="lmin2" x1={x0} y1={PT_Y + 32} x2={x0} y2={AX_Y + 18} stroke={COL.coral} strokeWidth={3} strokeDasharray="8 7" opacity={minA} />,
      <text key="zt" x={1790} y={300} textAnchor="end" fontFamily={FONT.sans} fontSize={38} fontWeight={600} fill={COL.blue} opacity={minA}>
        没确定的点：都 ≥ {pickD}
      </text>,
    );
  }

  // 别的路：G → 另一个没确定的点（虚线弧）
  const arcD = progress(f, K.whyArc, Math.max(10, K.whyLand - K.whyArc + 6), EASE_OUT);
  const arcFade = 1 - progress(f, K.whyNeg - 14, 10); // 红色"负数"箭头出来之前，弧线先退干净
  if (arcD > 0 && arcFade > 0) {
    const x1 = ax(0);
    const d = `M ${x1 + 24} ${PT_Y - 24} C ${x1 + 140} 240 ${xE - 150} 240 ${xE - 26} ${PT_Y - 24}`;
    out.push(
      <defs key="defs">
        <clipPath id="arcClip">
          <rect x={0} y={0} width={x1 + (xE - x1 + 24) * arcD} height={1080} />
        </clipPath>
      </defs>,
      <path key="arc" d={d} fill="none" stroke={COL.blue} strokeWidth={4} strokeDasharray="12 9" clipPath="url(#arcClip)" opacity={arcFade} />,
      <text key="arct" x={(x1 + xE) / 2} y={262} textAnchor="middle" fontFamily={FONT.sans} fontSize={38} fontWeight={600} fill={COL.blue} opacity={progress(f, K.whyArc + 6, 12) * arcFade}>
        别的路
      </text>,
    );
  }
  // 走到那个点就已经 ≥ 200
  const landA = progress(f, K.whyLand + 16, 12);
  if (landA > 0) {
    out.push(
      <text key="ge" x={xE + 40} y={404} fontFamily={FONT.sans} fontSize={38} fontWeight={700} fill={COL.blue} opacity={landA}>
        已经 ≥ {pickD}
      </text>,
    );
  }
  // 后面再加边长：往右
  const moreD = progress(f, K.whyMore, 26, EASE_OUT);
  if (moreD > 0) {
    const x1 = xE + 38;
    const x2 = x1 + 170 * moreD;
    const y = 448;
    out.push(
      <g key="more">
        <line x1={x1} y1={y} x2={x2} y2={y} stroke={COL.blue} strokeWidth={5} strokeLinecap="round" />
        <path d={`M ${x2 - 15} ${y - 12} L ${x2} ${y} L ${x2 - 15} ${y + 12}`} fill="none" stroke={COL.blue} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" />
        <text x={x1 + 188} y={y + 13} fontFamily={FONT.sans} fontSize={36} fontWeight={600} fill={COL.blue} opacity={progress(f, K.whyMore + 10, 10)}>
          + 边长
        </text>
      </g>,
    );
  }
  // 边长是负数才会往回走 → 打叉
  const negD = progress(f, K.whyNeg, 22, EASE_OUT);
  if (negD > 0) {
    const x1 = xE - 34;
    const x2 = x1 - 300 * negD;
    const y = 338;
    const xA = progress(f, K.whyNeg + 26, 10);
    out.push(
      <g key="neg">
        <line x1={x1} y1={y} x2={x2} y2={y} stroke={COL.red} strokeWidth={5} strokeDasharray="12 9" strokeLinecap="round" />
        <path d={`M ${x2 + 15} ${y - 12} L ${x2} ${y} L ${x2 + 15} ${y + 12}`} fill="none" stroke={COL.red} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" />
        <text x={x1 - 20} y={y - 26} textAnchor="middle" fontFamily={FONT.sans} fontSize={38} fontWeight={600} fill={COL.red} opacity={progress(f, K.whyNeg + 6, 10)}>
          边长是负数？
        </text>
        <g opacity={xA} transform={`translate(${x2 - 32} ${y})`}>
          <path d="M -14 -14 L 14 14 M 14 -14 L -14 14" stroke={COL.red} strokeWidth={6} strokeLinecap="round" />
        </g>
      </g>,
    );
  }

  // 点
  pts.forEach((p, i) => {
    const pa = progress(f, K.whyIn + 14 + i * 4, 12);
    if (pa <= 0) return;
    const x = ax(p.d);
    const y = ROW_Y[p.v] ?? PT_Y;
    const isPick = p.v === pick;
    const pk = isPick ? progress(f, K.whyPick, 10) : 0;
    const lr = p.v === land.v ? win(f, K.whyLand, K.whyEnd, 10, 10) : 0;
    const fill = p.settled ? COL.coral : mixColor(COL.white, COL.coral, pk);
    const stroke = p.settled ? COL.coralDeep : mixColor(COL.ink, COL.coralDeep, pk);
    out.push(
      <g key={`pt${p.v}`} opacity={pa}>
        <line x1={x} y1={y + 36} x2={x} y2={AX_Y} stroke={COL.ink3} strokeWidth={2} strokeDasharray="4 5" />
        <circle cx={x} cy={AX_Y} r={5} fill={COL.ink2} />
        {lr > 0 ? <circle cx={x} cy={y} r={46} fill="none" stroke={COL.blue} strokeWidth={4} opacity={lr} /> : null}
        {pk > 0 ? <circle cx={x} cy={y} r={36 + 24 * progress(f, K.whyPick, 20)} fill="none" stroke={COL.coral} strokeWidth={4} opacity={1 - progress(f, K.whyPick, 20)} /> : null}
        <circle cx={x} cy={y} r={36} fill={fill} stroke={stroke} strokeWidth={3.5} />
        <text x={x} y={y + 14} textAnchor="middle" fontFamily={FONT.sans} fontWeight={700} fontSize={39} fill={p.settled || pk > 0.5 ? COL.white : COL.ink}>
          {p.v}
        </text>
        <text x={x} y={y - 52} textAnchor="middle" fontFamily={FONT.sans} fontWeight={600} fontSize={38} fill={COL.ink2} style={{ fontVariantNumeric: "tabular-nums" }}>
          {p.d === null ? "∞" : p.d}
        </text>
      </g>,
    );
  });

  // 下方括号：已确定 / 还没确定
  const brIn = progress(f, K.whyIn + 30, 14);
  const BY = AX_Y + 104;
  const bracket = (x1: number, x2: number, label: string, color: string, key: string) => (
    <g key={key} opacity={brIn}>
      <path d={`M ${x1} ${BY - 12} L ${x1} ${BY} L ${x2} ${BY} L ${x2} ${BY - 12}`} fill="none" stroke={color} strokeWidth={2.5} />
      <text x={(x1 + x2) / 2} y={BY + 46} textAnchor="middle" fontFamily={FONT.sans} fontSize={38} fontWeight={600} fill={color}>
        {label}
      </text>
    </g>
  );
  const settledMax = Math.max(...DATA.why.settled.map((p) => p.d));
  out.push(bracket(ax(0) - 34, ax(settledMax) + 34, "已确定", COL.coralDeep, "b1"));
  out.push(bracket(ax(pickD) - 34, ax(null) + 34, "还没确定", COL.ink2, "b2"));

  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: 1920, height: 1080, opacity: a }}>
      <Txt x={180} y={120} from={K.whyIn + 4} to={K.whyEnd} size={44} color={COL.ink2} weight={600}>
        以第 3 轮为例：挑
        <Dot v={pick} fill={COL.white} size={52} />
        之前
      </Txt>
      <svg width={1920} height={1080} style={{ position: "absolute", left: 0, top: 0 }}>
        {out}
      </svg>
      <Txt x={960} y={872} from={K.whyRule} to={K.whyEnd} size={74} weight={700} align="center" color={COL.coralDeep}>
        边长 ≥ 0
      </Txt>
    </div>
  );
};
