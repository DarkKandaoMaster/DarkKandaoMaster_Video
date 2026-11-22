// dist / path 二维表（2026-11-23，照教材手算表）：图和右栏的下面，整宽。
// 列 = 除起点 G 外的顶点 A B C D E F H；行 = 第 1–5 轮，每行写"这一轮开始挑之前"还没确定的点的 dist（∞ 也写）。
// 这一轮挑中的那格：橙框 + 淡橙底，数字右边一个小圆写它的前一个点（path）；只有挑中的格子标前一个点。
// 已经确定的点，之后各行那一列留空。上一轮刚改过的值：淡蓝底（一直留到这一行开始比较）；没变的值照抄下来。
// 对齐：每列的表头字母、数字都以列中心 colX(i) 为中线（数字全是三位数或 ∞，居中即竖直对齐）；前一个点的小圆一律在 colX + 64。
import React from "react";
import { useCurrentFrame } from "remotion";
import { EASE_OUT, mix, progress } from "../base/anim";
import { FONT, mixColor } from "../base/theme";
import { win } from "./Graph";
import { COLS, READ_CHAIN, ROUNDS, SETTLE, tableShow, TROWS, UNSETTLED_END } from "./state";
import { COL } from "./style";
import { K } from "./timeline";

// 表头 y 568；第 k 行中心 630 + 58·(k−1)，最后一行下沿 891（字幕区在 y 900 以下）。
export const TB = { x0: 100, labelW: 170, colW: 220, headY: 568, rowY0: 630, rowH: 58 };
export const colX = (i: number) => TB.x0 + TB.labelW + TB.colW * i + TB.colW / 2;
export const rowY = (no: number) => TB.rowY0 + TB.rowH * (no - 1);
const RIGHT = TB.x0 + TB.labelW + TB.colW * COLS.length;
/** 字号（手机看 B 站）：数字 44、前一个点 30、行名 34、表头字母 35 */
const NUM_FS = 44;
const PREV_FS = 30;
const PREV_R = 20;
const PREV_DX = 64;
const LABEL_FS = 34;
/** 格子框的半宽 / 高 */
const BOX_HW = 98;
const BOX_H = TB.rowH - 8;

/** 第 no 行是"当前这一轮"的时段（行名变橙） */
const activeRow = (f: number, no: number): number => {
  const rd = ROUNDS[no - 1];
  const end = no < ROUNDS.length ? ROUNDS[no].k.head : K.algoOut + 10;
  return win(f, rd.k.head, end, 8, 8);
};

export const TableLayer: React.FC = () => {
  const f = useCurrentFrame();
  const show = tableShow(f);
  if (show <= 0.001) return null;
  const out: React.ReactNode[] = [];
  const headIn = progress(f, K.tableIn + 8, 12);

  // ── 线：表头下面一条实线；行与行之间淡线；行名右边一条竖线（随着行开出来往下长） ──
  out.push(<line key="h0" x1={TB.x0} y1={(TB.headY + TB.rowY0) / 2} x2={RIGHT} y2={(TB.headY + TB.rowY0) / 2} stroke={COL.line} strokeWidth={1.5} opacity={headIn} />);
  let lastOpen = 0;
  TROWS.forEach((row) => {
    const a = progress(f, row.open, 12);
    if (a > 0) lastOpen = Math.max(lastOpen, row.no - 1 + a);
    if (row.no > 1 && a > 0) {
      const y = rowY(row.no) - TB.rowH / 2;
      out.push(<line key={`hl${row.no}`} x1={TB.x0} y1={y} x2={RIGHT} y2={y} stroke={COL.faint} strokeWidth={1.5} opacity={a} />);
    }
  });
  const vx = TB.x0 + TB.labelW - 12;
  const vy0 = TB.headY - 28;
  const vy1 = lastOpen > 0 ? rowY(1) - TB.rowH / 2 + TB.rowH * lastOpen : (TB.headY + TB.rowY0) / 2;
  out.push(<line key="v1" x1={vx} y1={vy0} x2={vx} y2={vy1} stroke={COL.faint} strokeWidth={1.5} opacity={headIn} />);

  // ── 行名：第 1 轮 … 第 5 轮（当前这一轮变橙） ──
  TROWS.forEach((row) => {
    const a = progress(f, row.open, 12);
    if (a <= 0) return;
    const hi = activeRow(f, row.no);
    out.push(
      <text key={`rn${row.no}`} x={TB.x0 + 8} y={rowY(row.no) + LABEL_FS * 0.36} fontFamily={FONT.sans} fontWeight={hi > 0.5 ? 700 : 600} fontSize={LABEL_FS} fill={mixColor(COL.ink2, COL.coralDeep, hi)} opacity={a}>
        第 {row.no} 轮
      </text>,
    );
  });

  // ── 每一列 ──
  COLS.forEach((v, i) => {
    const cx = colX(i);
    const dimEnd = UNSETTLED_END.includes(v) ? progress(f, K.r5.stop, 14) : 0;
    const colA = 1 - 0.55 * dimEnd;
    const nodes: React.ReactNode[] = [];

    // 表头：字母圆（定下来以后变橙）
    const set = SETTLE[v] !== undefined ? progress(f, SETTLE[v]!, 8) : 0;
    nodes.push(
      <g key="head" opacity={headIn}>
        <circle cx={cx} cy={TB.headY} r={29} fill={mixColor(COL.white, COL.coral, set)} stroke={mixColor(COL.ink, COL.coralDeep, set)} strokeWidth={3} />
        <text x={cx} y={TB.headY + 12.5} textAnchor="middle" fontFamily={FONT.sans} fontWeight={700} fontSize={35} fill={mixColor(COL.ink, COL.white, set)}>
          {v}
        </text>
      </g>,
    );

    TROWS.forEach((row) => {
      const c = row.cells[i];
      if (c.v !== v) throw new Error("二维表列顺序不对");
      if (c.done) return; // 已确定：留空
      const cy = rowY(row.no);
      const rd = ROUNDS[row.no - 1];
      const isPick = row.pick === v;
      // 底 / 框（从下到上：刚改过的淡蓝底（这一行开始比较时退掉，不和蓝框叠）→ 候选蓝框 → 挑中橙底橙框）
      const fresh = c.fresh ? win(f, c.at, row.freshEnd + 2, 6, 12) * (c.quiet ? 0.5 : 1) : 0;
      const cmp = (rd.cand as readonly string[]).includes(v) ? win(f, rd.k.cmp, rd.k.pick + 10, 8, 8) : 0;
      const pk = isPick ? progress(f, rd.k.pick, 8) : 0;
      // 第 3 轮"比原来的300小"：上一行（第 3 行）C 的 300 蓝框，和下面一行写进来的 280 上下对比
      const vs = row.no === 3 && v === "C" ? win(f, K.r3C.less, K.r3C.set + 44, 8, 10) : 0;
      const box = (key: string, fill: string, stroke: string, sw: number, a: number) => (
        <rect key={key} x={cx - BOX_HW} y={cy - BOX_H / 2} width={BOX_HW * 2} height={BOX_H} rx={11} fill={fill} stroke={stroke} strokeWidth={sw} opacity={a} />
      );
      if (fresh > 0) nodes.push(box(`fr${row.no}`, COL.blueSoft, "none", 0, fresh));
      if (cmp > 0) nodes.push(box(`cm${row.no}`, "none", COL.blue, 3, cmp));
      if (vs > 0) nodes.push(box(`vs${row.no}`, "none", COL.blue, 3.5, vs));
      if (pk > 0) nodes.push(box(`pk${row.no}`, COL.coralSoft, COL.coral, 4, pk));

      // 数字（∞ 灰、细）
      const a = progress(f, c.at, 10);
      if (a > 0) {
        const inf = c.d === null;
        const dy = (1 - progress(f, c.at, 14, EASE_OUT)) * -14;
        nodes.push(
          <text
            key={`n${row.no}`}
            x={cx}
            y={cy + NUM_FS * 0.36 + dy}
            textAnchor="middle"
            fontFamily={FONT.sans}
            fontWeight={inf ? 400 : isPick && pk > 0.5 ? 700 : 600}
            fontSize={NUM_FS}
            fill={inf ? COL.ink3 : mixColor(c.quiet ? COL.ink2 : COL.ink, COL.coralDeep, pk)}
            opacity={a}
            style={{ fontVariantNumeric: "tabular-nums" }}
          >
            {inf ? "∞" : c.d}
          </text>,
        );
      }

      // 挑中的格子：数字右边写它的前一个点（小圆）；第 11 镜往回读时这个小圆变橙
      if (isPick) {
        const pa = progress(f, rd.k.pick + 8, 10);
        if (pa > 0) {
          const step = READ_CHAIN.findIndex((s) => s.no === row.no && s.v === v);
          const readAt = step === 0 ? K.readC : step === 1 ? K.readB : step === 2 ? K.readD : null;
          const rdA = readAt === null ? 0 : win(f, readAt, K.fwd + 16, 8, 10);
          const ring = readAt === null ? 0 : progress(f, readAt, 18);
          const px = cx + PREV_DX;
          const pop = mix(0.6, 1, progress(f, rd.k.pick + 8, 12, EASE_OUT));
          nodes.push(
            <g key={`pv${row.no}`} opacity={pa} transform={`translate(${px} ${cy}) scale(${pop})`}>
              {rdA > 0 && ring < 1 ? <circle r={PREV_R + 4 + 18 * ring} fill="none" stroke={COL.coral} strokeWidth={4} opacity={rdA * (1 - ring)} /> : null}
              <circle r={PREV_R} fill={mixColor(COL.white, COL.coral, rdA)} stroke={mixColor(COL.ink2, COL.coralDeep, rdA)} strokeWidth={2.5} />
              <text y={PREV_FS * 0.36} textAnchor="middle" fontFamily={FONT.sans} fontWeight={700} fontSize={PREV_FS} fill={mixColor(COL.ink2, COL.white, rdA)}>
                {row.prev}
              </text>
            </g>,
          );
        }
      }
    });

    out.push(
      <g key={`c${v}`} opacity={colA}>
        {nodes}
      </g>,
    );
  });

  return (
    <svg width={1920} height={1080} style={{ position: "absolute", left: 0, top: 0, opacity: show }}>
      {out}
    </svg>
  );
};

