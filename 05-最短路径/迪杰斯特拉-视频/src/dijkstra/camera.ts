// 镜头：three.js 相机（3D 地图）和平面层（图、标签）投影用的是同一个函数，所以平面层画的点永远贴在 3D 地图上。
// 世界坐标：地图像素（体育场地分布图坐标）(mx, my) → X = (mx − OX)·U，Z = (my − OY)·U，Y = 高度；北 = −Z。
import * as THREE from "three";
import { Easing } from "remotion";
import { keyframes } from "../base/anim";
import { K } from "./timeline";

export const W = 1920;
export const H = 1080;
export const U = 0.01;
export const OX = 4205;
export const OY = 1620;
export const wx = (mx: number) => (mx - OX) * U;
export const wz = (my: number) => (my - OY) * U;

/** 镜头：看向 (tx, ty, tz)，仰角 el（90 = 正上方往下看，从南往北看），看向点处 1 世界单位 = ppu 像素，看向点落在屏幕 (sx, sy) */
export type Cam = { tx: number; ty: number; tz: number; el: number; ppu: number; fov: number; sx: number; sy: number };

/** 图抬起来的高度（世界单位） */
export const LIFT = 0.9;

export const CAMS = {
  // 导航：正上方，地图铺满
  nav: { tx: wx(4230), ty: 0, tz: wz(1690), el: 90, ppu: 125, fov: 30, sx: 960, sy: 470 },
  // 地图放倒：斜着看
  tilt: { tx: 0, ty: 0, tz: wz(1640), el: 50, ppu: 110, fov: 32, sx: 960, sy: 470 },
  // 算法：正上方，图在左上（2026-11-23 二维表：缩小 96 → 74，图占 x 48–1012、y 24–526），下面整宽放二维表、右边放算式
  algo: { tx: 0, ty: LIFT, tz: 0, el: 90, ppu: 74, fov: 30, sx: 530, sy: 274 },
  // 揭晓：斜着看，图落回地图
  reveal: { tx: 0, ty: 0.35, tz: wz(1660), el: 52, ppu: 100, fov: 32, sx: 960, sy: 450 },
  // 片尾：回到正上方
  end: { tx: wx(4230), ty: 0, tz: wz(1690), el: 90, ppu: 125, fov: 30, sx: 960, sy: 470 },
} satisfies Record<string, Cam>;

const SMOOTH = Easing.bezier(0.45, 0, 0.2, 1);
const CAM_KEYS = [
  { ...CAMS.tilt, fromFrame: K.tilt, toFrame: K.tilt + 66, easing: SMOOTH },
  { ...CAMS.algo, fromFrame: K.toAlgo, toFrame: K.toAlgo + 60, easing: SMOOTH },
  { ...CAMS.reveal, fromFrame: K.reveal2, toFrame: K.reveal2 + 46, easing: SMOOTH },
  { ...CAMS.end, fromFrame: K.topDown, toFrame: K.topDown + 50, easing: SMOOTH },
];
export const camAt = (f: number): Cam => keyframes(f, CAMS.nav as Cam, CAM_KEYS);

/** 把镜头 c 套到相机上（setViewOffset 把看向点平移到 (sx, sy)） */
export const applyCam = (cam: THREE.PerspectiveCamera, c: Cam): void => {
  const dx = c.sx - W / 2;
  const dy = c.sy - H / 2;
  const fullW = W + 2 * Math.abs(dx);
  const fullH = H + 2 * Math.abs(dy);
  const d = fullH / 2 / (Math.tan(((c.fov / 2) * Math.PI) / 180) * c.ppu);
  const el = (c.el * Math.PI) / 180;
  cam.position.set(c.tx, c.ty + d * Math.sin(el), c.tz + d * Math.cos(el));
  cam.up.set(0, 0, -1);
  cam.lookAt(c.tx, c.ty, c.tz);
  cam.fov = c.fov;
  cam.near = 0.1;
  cam.far = 400;
  cam.aspect = fullW / fullH;
  cam.setViewOffset(fullW, fullH, Math.abs(dx) - dx, Math.abs(dy) - dy, W, H);
  cam.updateProjectionMatrix();
  cam.updateMatrixWorld(true);
};

export type Pt = { x: number; y: number; s: number };
export type Projector = (X: number, Y: number, Z: number) => Pt;

const overlayCam = new THREE.PerspectiveCamera();
const tmp = new THREE.Vector3();

/** 世界坐标 → 屏幕像素；s = 该点处 1 世界单位多少像素 ÷ 镜头的 ppu（近大远小的比例，看向点处 = 1） */
export const makeProjector = (c: Cam): Projector => {
  applyCam(overlayCam, c);
  const dy = c.sy - H / 2;
  const fullH = H + 2 * Math.abs(dy);
  const focal = fullH / 2 / Math.tan(((c.fov / 2) * Math.PI) / 180);
  const inv = overlayCam.matrixWorldInverse.clone();
  return (X, Y, Z) => {
    tmp.set(X, Y, Z).applyMatrix4(inv);
    const depth = -tmp.z;
    tmp.set(X, Y, Z).project(overlayCam);
    return { x: ((tmp.x + 1) / 2) * W, y: ((1 - tmp.y) / 2) * H, s: focal / Math.max(1e-6, depth) / c.ppu };
  };
};

/** 地图像素坐标 + 高度 → 屏幕 */
export const projMap = (pr: Projector, mx: number, my: number, h = 0): Pt => pr(wx(mx), h, wz(my));
