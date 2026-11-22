import "./base/fonts";
import React from "react";
import { Composition } from "remotion";
import { VIDEO } from "./base/theme";
import { Riemann, TOTAL } from "./riemann/Riemann";

const V = { fps: VIDEO.fps, width: VIDEO.width, height: VIDEO.height };

// 一个工程只注册这一条视频的 Composition
export const RemotionRoot: React.FC = () => <Composition id="Riemann" component={Riemann} durationInFrames={TOTAL} {...V} />;
