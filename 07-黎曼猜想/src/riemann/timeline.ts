// 时间线（帧，30 fps）。旁白按 TTS 实测时长排，空档写在 PLAN 里；画面动画挂在 p() / q() 上，不写死绝对帧号。
import { buildTimeline, type Plan } from "../base/timeline";
import { CLIPS } from "./narration.generated";

/** [旁白 id, 与上一条之间的空档帧数]；第一条的空档 = 片头（数轴先开始长）；空档里做转场（上一镜先退干净） */
export const PLAN: Plan = [
  ["s1", 24], // 片头：数轴先开始长
  ["s2", 8],
  ["s3", 30], // 数轴退场 → 两个窗口
  ["s4", 44], // 窗口停一下、退场 → 密度图
  ["s5", 54], // 公式停一下、退场 → 计数
  ["s6", 14],
  ["s7", 16],
  ["s8", 52], // 754 停一下、退场 → 误差图
  ["s9", 76], // 误差往大 x 拉远、停住（悬念），退场 → ζ(s)
  ["s10", 12],
  ["s11", 12],
  ["s12", 12],
  ["s13", 44], // 复平面停一下、退场 → 1/2 线那一镜
  ["s14", 34], // 线画出后镜头上推
  ["s15", 52], // "这就是黎曼猜想" 稳住，退场 → 误差带
  ["s16", 58], // 包络标签停一下、退场 → 回到 1/2 线
  ["s17", 54], // "价值在哪呢" 之后留悬念停顿，再退场
  ["s18", 77], // 根节点亮起、光传到每张卡片，停一下再退场
];

/** 第三个参数 = 最后一条旁白之后的片尾帧数（锁合上、发光落定后定格约 1 秒） */
export const TL = buildTimeline(CLIPS, PLAN, 42);
export const AT = TL.at;
export const END = TL.end;
export const p = TL.p;

const PUNCT = new Set("，。！？、；：“”‘’（）《》〈〉【】…—·,.!?;:'\"()[]<>-~ \t\r\n　".split(""));
const chars = (s: string) => [...s].filter((ch) => !PUNCT.has(ch)).length;

/**
 * 旁白 id 里 substr 这几个字大约在第几帧开始说：先找它所在的分句（tts.py 测出的分句起点），
 * 再按分句内的字数比例插值到下一分句起点（最后一个分句插到语音结束）。用于分句中间的词。
 */
export const q = (id: string, substr: string): number => {
  const c = TL.clips[id];
  const pos = c.speak.indexOf(substr);
  if (pos < 0) throw new Error(`旁白 ${id} 里没有 ${substr}`);
  let acc = 0;
  for (let k = 0; k < c.segs.length; k++) {
    const s = c.segs[k];
    if (pos < acc + s.text.length) {
      const t0 = s.t;
      const t1 = k + 1 < c.segs.length ? c.segs[k + 1].t : c.end;
      // 分句末尾的停顿不算：按字数占比落在 [t0, t1 − 0.15]
      const frac = chars(s.text.slice(0, pos - acc)) / Math.max(1, chars(s.text));
      return AT[id] + Math.round((t0 + frac * Math.max(0.1, t1 - t0 - 0.15)) * 30);
    }
    acc += s.text.length;
  }
  return p(id);
};
