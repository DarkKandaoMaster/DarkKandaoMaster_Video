// 字体从 public/fonts 加载（文件从 C:\Windows\Fonts 复制，不入库）。
// loadFont 内部会 delayRender，字体没载完不会截帧，不会出现回退字体。
// 这条视频：中文 = Noto Sans SC；数学式 = Noto Serif（正体数字 / 运算符）+ Noto Serif Italic（变量 x、s、ζ）。
import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";

let loaded: Promise<unknown> | null = null;

export const loadVideoFonts = (): Promise<unknown> => {
  if (!loaded) {
    loaded = Promise.all([
      loadFont({ family: "DK Sans", url: staticFile("fonts/NotoSansSC-VF.ttf"), weight: "100 900", format: "truetype" }),
      loadFont({ family: "DK Serif", url: staticFile("fonts/NotoSerif-Regular.ttf"), weight: "400", style: "normal", format: "truetype" }),
      loadFont({ family: "DK Serif", url: staticFile("fonts/NotoSerif-Italic.ttf"), weight: "400", style: "italic", format: "truetype" }),
    ]);
  }
  return loaded;
};

loadVideoFonts();
