// 《黎曼猜想是什么》专用视觉 token：近黑的夜色底、暖白字、只有焦点用一种青色发光。
// （不沿用系列里的方格纸 / 墨蓝 + 琥珀那两套。）
export const K = {
  bg: "#06070A",
  bgGlow: "#10141C", // 中心微亮
  ink: "#ECE9E2", // 主文字 / 估算曲线
  ink2: "#A3A7B2", // 次文字（轴标签）
  dim: "#4A4F5B", // 合数、暗下去的东西
  faint: "#22262E", // 网格、轴的弱线
  axis: "#5A606C",
  acc: "#5FE3CF", // 唯一的焦点色：素数、非平凡零点、1/2 线、误差
  accHot: "#D2FFF7",
} as const;

export const SANS = '"DK Sans", "Noto Sans SC", "Microsoft YaHei", sans-serif';
export const SERIF = '"DK Serif", "Noto Serif", "Times New Roman", serif';

/** CSS 发光（SVG 元素和 HTML 都能用） */
export const glow = (px: number, color: string = K.acc, a = 0.85) =>
  `drop-shadow(0 0 ${px}px ${rgba(color, a)})`;

export const rgba = (hex: string, a: number): string => {
  const n = parseInt(hex.replace("#", ""), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${a})`;
};

/** 0..1 截断 */
export const clamp01 = (t: number) => Math.max(0, Math.min(1, t));
