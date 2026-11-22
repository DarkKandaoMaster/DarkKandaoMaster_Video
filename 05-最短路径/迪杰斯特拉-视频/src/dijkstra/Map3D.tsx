// 3D 层：导航风格底图（贴图平面）+ 楼块（从底图的楼轮廓挤出来）。只画几何，不放任何文字和数字（都在平面层）。
import React, { useEffect, useMemo, useState } from "react";
import { useThree } from "@react-three/fiber";
import { ThreeCanvas } from "@remotion/three";
import * as THREE from "three";
import { cancelRender, continueRender, delayRender, staticFile, useCurrentFrame } from "remotion";
import { applyCam, camAt, wx, wz } from "./camera";
import { BUILDINGS, MAP_VIEWBOX } from "./data.generated";
import { buildingHeight, mapAlpha } from "./state";
import { COL } from "./style";

let cachedTex: THREE.Texture | null = null;
let loading: Promise<THREE.Texture> | null = null;
const loadBasemap = (): Promise<THREE.Texture> => {
  if (!loading)
    loading = new Promise((resolve, reject) =>
      new THREE.TextureLoader().load(
        staticFile("dijkstra/basemap.png"),
        (t) => {
          t.colorSpace = THREE.SRGBColorSpace;
          t.anisotropy = 8;
          t.generateMipmaps = true;
          t.minFilter = THREE.LinearMipmapLinearFilter;
          cachedTex = t;
          resolve(t);
        },
        undefined,
        reject,
      ),
    );
  return loading;
};

/** 在 ThreeCanvas 外面先把贴图载好，再挂载画布：R3F 每帧只画一次，贴图晚到就画不上 */
const useBasemap = (): THREE.Texture | null => {
  const [tex, setTex] = useState<THREE.Texture | null>(cachedTex);
  const [handle] = useState(() => (cachedTex ? null : delayRender("底图贴图")));
  useEffect(() => {
    if (cachedTex) return;
    loadBasemap().then(setTex, (e) => cancelRender(e));
  }, []);
  useEffect(() => {
    if (tex && handle !== null) continueRender(handle);
  }, [tex, handle]);
  return tex;
};

const CameraRig: React.FC = () => {
  const f = useCurrentFrame();
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  applyCam(camera, camAt(f));
  return null;
};

const [VX, VY, VW, VH] = MAP_VIEWBOX;

const Buildings: React.FC<{ height: number; opacity: number }> = ({ height, opacity }) => {
  const geos = useMemo(
    () =>
      BUILDINGS.map((b) => {
        const shape = new THREE.Shape(b.outer.map(([x, y]) => new THREE.Vector2(wx(x), -wz(y))));
        for (const h of b.holes) shape.holes.push(new THREE.Path(h.map(([x, y]) => new THREE.Vector2(wx(x), -wz(y)))));
        return new THREE.ExtrudeGeometry(shape, { depth: 1, bevelEnabled: false });
      }),
    [],
  );
  useEffect(() => () => geos.forEach((g) => g.dispose()), [geos]);
  if (height <= 0.002 || opacity <= 0.01) return null;
  return (
    <group rotation={[-Math.PI / 2, 0, 0]} scale={[1, 1, height]}>
      {geos.map((g, i) => (
        <mesh key={i} geometry={g}>
          {/* 2026-11-23：transparent 一直开着。原来写 transparent={opacity < 1}：材质在不透明时建好，之后改 transparent 不会重编着色器
              （three.js 把"不透明"编进着色器），连续渲染时楼块的 opacity 不生效，地图淡出了楼块还留着（第 3 镜结尾）。 */}
          <meshLambertMaterial color={COL.bld} transparent opacity={opacity} />
        </mesh>
      ))}
    </group>
  );
};

const Scene: React.FC<{ tex: THREE.Texture }> = ({ tex }) => {
  const f = useCurrentFrame();
  const a = mapAlpha(f);
  const bh = buildingHeight(f);
  return (
    <>
      <CameraRig />
      <color attach="background" args={[COL.bg]} />
      <hemisphereLight args={["#FFFFFF", "#CFC7BA", 2.2]} />
      <directionalLight position={[-4, 10, 6]} intensity={1.1} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[wx(VX + VW / 2), 0, wz(VY + VH / 2)]}>
        <planeGeometry args={[VW * 0.01, VH * 0.01]} />
        <meshBasicMaterial map={tex} transparent opacity={a} toneMapped={false} />
      </mesh>
      <Buildings height={bh} opacity={a} />
    </>
  );
};

/** 只在地图看得见的那几段挂载 WebGL（其余帧不渲染 3D，省时间） */
export const Map3D: React.FC = () => {
  const f = useCurrentFrame();
  if (mapAlpha(f) <= 0.001) return null;
  return <Map3DInner />;
};

const Map3DInner: React.FC = () => {
  const tex = useBasemap();
  if (!tex) return null;
  return (
    <ThreeCanvas width={1920} height={1080} flat gl={{ antialias: true }} style={{ position: "absolute", left: 0, top: 0 }}>
      <Scene tex={tex} />
    </ThreeCanvas>
  );
};
