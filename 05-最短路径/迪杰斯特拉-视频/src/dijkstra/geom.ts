// 折线小工具（屏幕像素坐标）。
export type XY = { x: number; y: number };

export const polyLen = (pts: XY[]): number => {
  let s = 0;
  for (let i = 1; i < pts.length; i++) s += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
  return s;
};

/** 折线上弧长 t（像素）处的点和方向 */
export const pointAt = (pts: XY[], t: number): { x: number; y: number; ang: number } => {
  let acc = 0;
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1];
    const b = pts[i];
    const l = Math.hypot(b.x - a.x, b.y - a.y);
    if (acc + l >= t || i === pts.length - 1) {
      const k = l > 0 ? Math.max(0, Math.min(1, (t - acc) / l)) : 0;
      return { x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, ang: Math.atan2(b.y - a.y, b.x - a.x) };
    }
    acc += l;
  }
  return { x: pts[0].x, y: pts[0].y, ang: 0 };
};

/** 截取折线 [t0, t1] 段 */
export const subPoly = (pts: XY[], t0: number, t1: number): XY[] => {
  const out: XY[] = [];
  const total = polyLen(pts);
  t0 = Math.max(0, t0);
  t1 = Math.min(total, t1);
  if (t1 <= t0) return out;
  out.push(pointAt(pts, t0));
  let acc = 0;
  for (let i = 1; i < pts.length; i++) {
    acc += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
    if (acc > t0 && acc < t1) out.push(pts[i]);
  }
  out.push(pointAt(pts, t1));
  return out;
};

export const pathD = (pts: XY[]): string => (pts.length ? "M " + pts.map((p) => `${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(" L ") : "");

/** 箭头头部（在 tip 处，方向 ang） */
export const arrowHead = (tip: XY, ang: number, len: number, spread = 0.5): string =>
  `M ${tip.x - len * Math.cos(ang - spread)} ${tip.y - len * Math.sin(ang - spread)} L ${tip.x} ${tip.y} L ${tip.x - len * Math.cos(ang + spread)} ${tip.y - len * Math.sin(ang + spread)}`;
