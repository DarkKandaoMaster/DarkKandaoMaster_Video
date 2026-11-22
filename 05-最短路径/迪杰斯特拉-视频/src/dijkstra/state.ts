// 画面状态：都是帧号的纯函数。数字一律来自 data.generated.ts（scripts/check_numbers.py 算出并核对过）。
import { EASE_CAMERA, progress } from "../base/anim";
import { LIFT } from "./camera";
import { DATA } from "./data.generated";
import { K, ROUND_K } from "./timeline";

export type Letter = (typeof DATA.letters)[number];
export const LETTERS = DATA.letters as readonly Letter[];

// ───────────────────────── 3D 地图 / 图的高度 ─────────────────────────
/** 地图（贴图 + 楼块）的不透明度：导航、放倒那两镜，和最后揭晓 */
export const mapAlpha = (f: number): number =>
  f < K.reveal2 - 2 ? Math.min(progress(f, K.navIn, 14), 1 - progress(f, K.mapOut, 30)) : progress(f, K.reveal2, 24);

/** 楼块高度（世界单位）：放倒时长起来，图抬起来以后落回去；揭晓时再长一点 */
export const buildingHeight = (f: number): number =>
  f < K.reveal2 - 2
    ? 0.16 * progress(f, K.tilt + 12, 48, EASE_CAMERA) * (1 - progress(f, K.mapOut, 30))
    : 0.12 * progress(f, K.reveal2 + 8, 40, EASE_CAMERA) * (1 - progress(f, K.topDown, 40));

/** 图离地图的高度：放倒那一镜结束时抬起来，揭晓时落回地图 */
export const liftAt = (f: number): number =>
  f < K.reveal2 ? LIFT * progress(f, K.lift, 40, EASE_CAMERA) : LIFT * (1 - progress(f, K.reveal2 + 10, 44, EASE_CAMERA));

/** 图（顶点 / 边）整体可见度：数轴那一镜让开（先退干净，数轴才进来；数轴退干净，图才回来） */
export const graphShow = (f: number): number => (f < K.whyEnd ? 1 - progress(f, K.algoOut, 12) : progress(f, K.backIn, 16));

/** 表 / 右栏的可见度（揭晓时先退干净，地图才淡回来） */
export const tableShow = (f: number): number =>
  f < K.whyEnd
    ? Math.min(progress(f, K.tableIn, 14), 1 - progress(f, K.algoOut, 12))
    : Math.min(progress(f, K.backIn, 16), 1 - progress(f, K.reveal, 10));

// ───────────────────────── 每一轮 ─────────────────────────
export const ROUNDS = DATA.rounds.map((r, i) => ({ ...r, k: ROUND_K[i], no: i + 1 }));

/** 每个点"定下来"的时刻（G 是起点，初始化时就定下来） */
export const SETTLE: Partial<Record<Letter, number>> = { [DATA.src]: K.gSet };
export const CHECK: Partial<Record<Letter, number>> = { [DATA.src]: K.gSet };
for (const r of ROUNDS) {
  SETTLE[r.pick as Letter] = r.k.pick;
  CHECK[r.pick as Letter] = r.k.check;
}

// ───────────────────────── 表格事件（dist / path 改变） ─────────────────────────
export type Upd = {
  round: number; // 0 = 初始化
  from: Letter | null;
  v: Letter;
  focus: number; // 开始讲这次更新（边、点、算式变蓝）
  distAt: number;
  pathAt: number;
  dist: number | null; // null = ∞
  path: Letter | null;
  oldDist: number | null;
  oldPath: Letter | null;
  expr: string | null;
  quiet: boolean; // 字幕没讲的那次（第 3 轮 A：200 + 170 = 370），只轻轻带过
};

const UPD_K: Record<string, { at: number; set: number; path?: number; quiet?: boolean }> = {
  "1C": K.r1C,
  "1E": K.r1E,
  "1H": K.r1H,
  "2B": K.r2B,
  "3A": { ...K.r3A, quiet: true },
  "3C": { at: K.r3C.at, set: K.r3C.set, path: K.r3C.path },
};

export const UPDS: Upd[] = [];
{
  // 初始化：G = 0；G 的邻居 = 边长；其余 ∞（按字母错开一点）
  let k = 0;
  for (const v of LETTERS) {
    const d = DATA.init.dist[v];
    const pth = DATA.init.path[v] as Letter | null;
    let at: number;
    if (v === DATA.src) at = K.gSet;
    else if (d === null) at = K.setInf + 5 * k++;
    else at = v === "D" ? K.setD : v === "F" ? K.setF : (() => { throw new Error(`初始化：没给 ${v} 安排时刻`); })();
    UPDS.push({ round: 0, from: pth, v, focus: at, distAt: at, pathAt: at, dist: d, path: pth, oldDist: null, oldPath: null, expr: null, quiet: false });
  }
  ROUNDS.forEach((r) => {
    for (const u of r.ups) {
      const key = `${r.no}${u.v}`;
      const t = UPD_K[key];
      if (!t) throw new Error(`第 ${r.no} 轮更新 ${u.v} 没有安排时刻`);
      UPDS.push({
        round: r.no,
        from: r.pick as Letter,
        v: u.v as Letter,
        focus: t.at,
        distAt: t.set,
        pathAt: t.path ?? t.set,
        dist: u.new,
        path: u.newPath as Letter,
        oldDist: u.old,
        oldPath: u.oldPath as Letter | null,
        expr: u.expr,
        quiet: !!t.quiet,
      });
    }
  });
  for (const key of Object.keys(UPD_K)) {
    const [no, v] = [Number(key[0]), key.slice(1)];
    if (!UPDS.some((u) => u.round === no && u.v === v)) throw new Error(`安排了 ${key} 但数据里没有这次更新`);
  }
}

/** 某个点在 f 时的 dist 事件（最近一次 distAt ≤ f） */
export const distEv = (v: Letter, f: number): Upd | undefined => {
  let best: Upd | undefined;
  for (const u of UPDS) if (u.v === v && u.distAt <= f && (!best || u.distAt >= best.distAt)) best = u;
  return best;
};
export const pathEv = (v: Letter, f: number): Upd | undefined => {
  let best: Upd | undefined;
  for (const u of UPDS) if (u.v === v && u.pathAt <= f && (!best || u.pathAt >= best.pathAt)) best = u;
  return best;
};

/** f 时的"最短路径树"边：每个点和它当前的 path */
export const treeEdges = (f: number): Array<[Letter, Letter]> => {
  const out: Array<[Letter, Letter]> = [];
  for (const v of LETTERS) {
    const e = pathEv(v, f);
    if (e && e.path) out.push([e.path, v]);
  }
  return out;
};

export const edgeKey = (a: string, b: string) => (a < b ? `${a}${b}` : `${b}${a}`);

// ───────────────────────── 二维表（2026-11-23） ─────────────────────────
// 行 = 第 1–5 轮（这一轮开始挑之前），列 = 除起点外的顶点（DATA.table.cols）。数字、挑中谁、前一个点都来自 DATA.table。
export type TCell = {
  v: Letter;
  d: number | null; // null = ∞
  done: boolean; // 已经确定的点：这一格留空
  at: number; // 写进来的时刻
  fresh: boolean; // 上一轮刚改过的值（淡蓝底突出）
  quiet: boolean; // 字幕没讲的那次（第 3 轮 A 370），突出得轻一点
};
export type TRow = { no: number; open: number; cells: TCell[]; pick: Letter; d: number; prev: Letter; freshEnd: number };
export const COLS = DATA.table.cols as readonly Letter[];
export const TROWS: TRow[] = DATA.table.rows.map((row, i) => {
  const no = i + 1;
  const open = K.rowOpen[i];
  let k = 0;
  const cells: TCell[] = row.cells.map((c) => {
    const v = c.v as Letter;
    if (c.done) return { v, d: null, done: true, at: Infinity, fresh: false, quiet: false };
    let at: number;
    let fresh = false;
    let quiet = false;
    if (no === 1) {
      // 初值：跟着旁白"D是130 / F是120 / 其他点…无穷大"
      const u = UPDS.find((x) => x.round === 0 && x.v === v);
      if (!u || u.dist !== c.d) throw new Error(`二维表第 1 行 ${v} 和初始化事件对不上`);
      at = u.distAt;
    } else {
      const u = UPDS.find((x) => x.round === no - 1 && x.v === v);
      if (u) {
        if (u.dist !== c.d) throw new Error(`二维表第 ${no} 行 ${v}=${c.d} 和第 ${no - 1} 轮的更新 ${u.dist} 对不上`);
        at = u.distAt;
        fresh = true;
        quiet = u.quiet;
      } else at = open + 4 * k++; // 没变的值：开行时照抄下来（按列错开一点）
    }
    return { v, d: c.d, done: false, at, fresh, quiet };
  });
  const freshList = cells.filter((c) => c.fresh).map((c) => c.v).join("");
  if (freshList !== (row.fresh as readonly string[]).join("")) throw new Error(`二维表第 ${no} 行变了的值 ${freshList} ≠ 数据 ${row.fresh.join("")}`);
  if (row.pick !== ROUNDS[i].pick) throw new Error(`二维表第 ${no} 行挑中的点和 rounds 对不上`);
  return { no, open, cells, pick: row.pick as Letter, d: row.d, prev: row.prev as Letter, freshEnd: ROUND_K[i].cmp };
});

/** 往回读（第 11 镜）：从终点那格开始，顺着"前一个点"找到它被挑中的那一行，直到起点。每一步 = [行号, 列] */
export const READ_CHAIN: Array<{ no: number; v: Letter; prev: Letter }> = [];
{
  let v = DATA.dst as Letter;
  while (v !== DATA.src) {
    const r = TROWS.find((x) => x.pick === v);
    if (!r) throw new Error(`往回读：${v} 没有被挑中过`);
    READ_CHAIN.push({ no: r.no, v, prev: r.prev });
    v = r.prev;
  }
}

/** 最后没有定下来的点（终点定下来就停，这几个不用再看） */
export const UNSETTLED_END = LETTERS.filter((v) => !(DATA.final.settled as readonly string[]).includes(v));
