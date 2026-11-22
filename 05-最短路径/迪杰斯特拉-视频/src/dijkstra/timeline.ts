// 时间线（帧，30 fps）。旁白按 TTS 实测时长排，空档写在 PLAN 里。
// 画面动画一律挂在 p(旁白 id, 分句开头文字) 上：重新配音后时长变了，动画跟着走，不用改帧号。
// 注意：p() 里的文字要用 speak 的写法（"三十二号楼"，不是"32号楼"）。
import { buildTimeline, type Plan } from "../base/timeline";
import { CLIPS } from "./narration.generated";

/** [旁白 id, 与上一条之间的空档帧数]；第一条的空档 = 片头留白 */
export const PLAN: Plan = [
  ["s1", 30],
  ["s2a", 26], // 换到手绘图
  ["s2b", 20], // 换到导航底图
  ["s2c", 12],
  ["s3a", 24],
  ["s3b", 15],
  ["s4a", 60], // 图从地图上抬起来、地图淡出、镜头转回正上方、图移到左上
  ["s4b", 15],
  ["s5", 24],
  ["s6a", 30],
  ["s6b", 12],
  ["s7", 30],
  ["s8a", 30],
  ["s8b", 18],
  ["s9a", 30],
  ["s9b", 18],
  ["s10a", 40], // 换到数轴
  ["s10b", 18],
  ["s10c", 12],
  ["s11a", 40], // 换回图和表
  ["s11b", 15],
];

/** 第三个参数 = 最后一条旁白之后的片尾帧数（揭晓：图落回地图、和导航路线重合） */
export const TL = buildTimeline(CLIPS, PLAN, 135);
export const AT = TL.at;
export const END = TL.end;
export const p = TL.p;

// ───────────────────────── 关键时刻（全部由旁白推出来） ─────────────────────────
export const K = {
  // 换场规矩（2026-11-20）：上一批元素先完全退场（opacity 到 0），下一批才开始进场；退场淡出 10–12 帧。
  // 1 片头
  titleIn: 6,
  titleSub: p("s1", "它是") + 4,
  titleOut: END.s1 + 12, // 片头字到这一帧完全消失
  // 2 手绘图 → 导航底图
  handIn: END.s1 + 14, // 片头字退干净以后，手绘图才进来
  circSrc: p("s2a", "上完") + 8,
  circDst: p("s2a", "上完") + 48,
  handOut: END.s2a + 12, // 手绘图到这一帧完全消失
  navIn: END.s2a + 14, // 手绘图退干净以后，导航底图才进来
  pins: END.s2a + 24,
  route: p("s2b") + 16,
  card: p("s2b", "280米") - 4,
  alt: p("s2b", "没有走") + 16,
  // 3 地图放倒变成图（3D）
  navEnd: AT.s3a + 4, // 导航叠层（地名 / 路线 / 卡片 / 图钉）到这一帧完全消失，然后镜头才转
  tilt: AT.s3a + 6,
  verts: p("s3a", "路口是") + 2,
  edges: p("s3a", "路段是") + 2,
  weights: p("s3a", "边上标") + 2,
  unit: p("s3a", "单位是"),
  unitOut: END.s3b, // 2026-11-23："单位：米"只在第 3 镜说到时出现，图抬起来之前退干净（之后不再出现）
  nameG: p("s3b") + 4,
  nameC: p("s3b", "三十二号楼") + 4,
  letters: p("s3b", "其他路口") + 4,
  lift: END.s3b + 6,
  mapOut: END.s3b + 28,
  toAlgo: END.s3b + 34,
  // 4 dist / path，初始化
  tableIn: p("s4a") + 4,
  distRow: p("s4a", "dist是"),
  pathRow: p("s4a", "path是"),
  rowsOff: END.s4a + 8,
  gSet: p("s4b") + 6,
  gEdges: p("s4b") + 34,
  setD: p("s4b", "D是"),
  setF: p("s4b", "F是"),
  setInf: p("s4b", "其他点") + 6,
  // 5 每一轮做什么
  ruleIn: p("s5"),
  rule1: p("s5", "在还没"),
  rulePick: p("s5", "挑dist"),
  ruleFix: p("s5", "它的最短"),
  rule2: p("s5", "再用它"),
  ruleOut: AT.s6a - 8,
  // 6–9 五轮（每轮：标题 / 候选 / 挑出 / 打勾 / 各次更新）
  r1: { head: AT.s6a - 4, cmp: p("s6a") + 4, pick: p("s6a", "120") - 8, check: p("s6a", "F就") + 6 },
  r1C: { at: p("s6b", "到三十二号楼"), set: p("s6b", "等于300") },
  r1Alt: p("s6b", "就是沿"),
  r1E: { at: p("s6b", "到北门"), set: p("s6b", "到北门") + 30 },
  r1H: { at: p("s6b", "到和润楼"), set: p("s6b", "到和润楼") + 30 },
  r2: { head: AT.s7 - 6, cmp: p("s7") + 2, pick: p("s7", "130") - 8, check: p("s7", "130") + 6 },
  r2B: { at: p("s7", "从D到B"), set: p("s7", "B记") },
  r3: { head: AT.s8a - 6, cmp: p("s8a") + 2, pick: p("s8a", "200") - 8, check: p("s8a", "200") + 4 },
  r3A: { at: p("s8a", "200") + 10, set: p("s8a", "200") + 22 },
  r3C: { at: p("s8a", "从B到"), sum: p("s8a", "等于280"), less: p("s8a", "比原来"), set: p("s8a", "所以dist"), path: p("s8a", "path改成") },
  oldRoute: p("s8b") + 4,
  newRoute: p("s8b", "后面发现"),
  upd: p("s8b", "这就是"),
  r4: { head: AT.s9a - 6, cmp: p("s9a") + 2, pick: p("s9a") + 52, less: p("s9a", "因为"), check: p("s9a", "要先") },
  r5: { head: AT.s9b - 6, cmp: p("s9b") + 2, pick: p("s9b") + 44, check: p("s9b", "280") + 4, stop: p("s9b", "终点") },
  // 2026-11-23 二维表：第 2–5 行"开出来"（行名 + 没变的值照抄下来）的时刻；变了的值在各次更新的 set 时刻写进去
  // 第 k 轮用挑出的点更新邻居时，把第 k+1 行开出来；第 4 轮没有更新，第 5 行在第 5 轮开头开出来。
  rowOpen: [p("s4b") + 6, AT.s6b + 2, p("s7", "从D到B"), p("s8a", "200") + 10, AT.s9b - 6] as readonly number[],
  algoOut: END.s9b + 6, // 图 / 表 / 右栏从这一帧开始退场，12 帧退完
  // 10 为什么定下来的点不会再变小（数轴）
  whyIn: END.s9b + 20, // 图和表退干净以后，数轴才进来
  whyPick: p("s10a", "dist不会"),
  whyMin: p("s10b") + 4,
  whyArc: p("s10b", "别的路"),
  whyLand: p("s10b", "光走到"),
  whyMore: p("s10b", "后面再"),
  whyNeg: p("s10c") + 4,
  whyRule: p("s10c") + 40,
  whyEnd: END.s10c + 14, // 数轴到这一帧完全消失
  // 11 读出路径 → 揭晓
  backIn: END.s10c + 16, // 数轴退干净以后，图和表才回来
  readRow: p("s11a") + 4,
  readC: p("s11a", "C的"),
  readB: p("s11a", "B的"),
  readD: p("s11a", "D的"),
  fwd: p("s11b") + 4,
  total: p("s11b", "一共"),
  reveal: p("s11b", "正好"), // 表和右栏从这一帧开始退场，10 帧退完
  reveal2: p("s11b", "正好") + 10, // 表和右栏退干净以后：镜头斜过去、地图淡回来
  land: p("s11b", "正好") + 36,
  topDown: p("s11b", "正好") + 88,
  endCard: p("s11b", "正好") + 106,
};

/** 第 i 轮（1 起）的各个时刻 */
export const ROUND_K = [K.r1, K.r2, K.r3, K.r4, K.r5];
