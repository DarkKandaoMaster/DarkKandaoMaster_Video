// 极简数学排版：只认这条视频用得到的那几样 TeX 写法，排成真正的上标 / 分式 / 根号（不用纯文本凑）。
//   变量 x s n（斜体）  数字（正体）  + − = ≈（二元运算两侧留空）  ( ) ,
//   ^{...} / ^c 上标   \frac{a}{b}   \sqrt{...}   \ln   \zeta   \cdots   \cdot   \pm   \approx   \,（细空）
//   \hl{...} 焦点色    \dim{...} 暗色    \op{Re} 正体文字
import React from "react";
import { K, SERIF } from "./style";

type Node =
  | { t: "var"; v: string }
  | { t: "num"; v: string }
  | { t: "bin"; v: string }
  | { t: "pre"; v: string }
  | { t: "punct"; v: string }
  | { t: "fn"; v: string }
  | { t: "space"; w: number }
  | { t: "frac"; n: Node[]; d: Node[] }
  | { t: "sqrt"; c: Node[] }
  | { t: "sup"; base: Node; sup: Node[] }
  | { t: "color"; color: string; c: Node[] };

const CMD: Record<string, Node> = {
  zeta: { t: "var", v: "ζ" },
  cdots: { t: "bin", v: "⋯" },
  cdot: { t: "bin", v: "·" },
  approx: { t: "bin", v: "≈" },
  pm: { t: "pre", v: "±" },
  ln: { t: "fn", v: "ln" },
  infty: { t: "num", v: "∞" },
};

const parse = (src: string): Node[] => {
  let i = 0;
  const group = (): Node[] => {
    // 读 {...}；没有花括号就读一个原子
    if (src[i] === "{") {
      i++;
      const out = seq("}");
      i++; // }
      return out;
    }
    const a = atom();
    return a ? [a] : [];
  };
  const atom = (): Node | null => {
    const ch = src[i];
    if (ch === undefined) return null;
    if (ch === "\\") {
      i++;
      if (src[i] === ",") {
        i++;
        return { t: "space", w: 0.17 };
      }
      let name = "";
      while (i < src.length && /[a-zA-Z]/.test(src[i])) name += src[i++];
      if (name === "frac") {
        const n = group();
        const d = group();
        return { t: "frac", n, d };
      }
      if (name === "sqrt") return { t: "sqrt", c: group() };
      if (name === "hl") return { t: "color", color: K.acc, c: group() };
      if (name === "dim") return { t: "color", color: K.dim, c: group() };
      if (name === "op") {
        const g = group();
        return { t: "fn", v: g.map((x) => ("v" in x ? x.v : "")).join("") };
      }
      if (CMD[name]) return CMD[name];
      throw new Error(`Tex: 不认识 \\${name}`);
    }
    if (ch === "{") return { t: "color", color: "inherit", c: group() };
    i++;
    if (/[0-9.]/.test(ch)) {
      let v = ch;
      while (i < src.length && /[0-9.]/.test(src[i])) v += src[i++];
      return { t: "num", v };
    }
    if (/[a-zA-Zα-ωζ]/.test(ch)) return { t: "var", v: ch };
    if ("+−-=≈".includes(ch)) return { t: "bin", v: ch === "-" ? "−" : ch };
    if (ch === "±") return { t: "pre", v: ch };
    if (ch === " ") return { t: "space", w: 0 };
    return { t: "punct", v: ch };
  };
  const seq = (stop?: string): Node[] => {
    const out: Node[] = [];
    while (i < src.length && src[i] !== stop) {
      if (src[i] === "^") {
        i++;
        const sup = group();
        const base = out.pop() ?? { t: "space", w: 0 };
        out.push({ t: "sup", base, sup });
        continue;
      }
      let a = atom();
      // 开头或运算符 / 左括号后面的减号是负号：不留两侧空
      const prev = out[out.length - 1];
      if (a && a.t === "bin" && a.v === "−" && (!prev || prev.t === "bin" || prev.t === "pre" || (prev.t === "punct" && prev.v === "(")))
        a = { t: "pre", v: "−" };
      if (a && !(a.t === "space" && a.w === 0)) out.push(a);
    }
    return out;
  };
  return seq();
};

const Radical: React.FC<{ size: number }> = ({ size }) => (
  <svg
    viewBox="0 0 60 100"
    preserveAspectRatio="none"
    style={{ position: "absolute", left: 0, top: 0, width: "0.6em", height: "100%", overflow: "visible" }}
  >
    <path
      d="M2 58 L13 51 L29 97 L60 1"
      fill="none"
      stroke="currentColor"
      strokeWidth={Math.max(1.5, size * 0.055)}
      strokeLinejoin="miter"
      strokeLinecap="square"
      vectorEffect="non-scaling-stroke"
    />
  </svg>
);

const R: React.FC<{ nodes: Node[]; size: number; frac: number }> = ({ nodes, size, frac }) => (
  <>
    {nodes.map((n, k) => {
      switch (n.t) {
        case "var":
          return (
            <span key={k} style={{ fontStyle: "italic", paddingRight: "0.04em" }}>
              {n.v}
            </span>
          );
        case "num":
        case "punct":
          return <span key={k}>{n.v}</span>;
        case "fn":
          return (
            <span key={k} style={{ fontStyle: "normal", marginRight: "0.16em" }}>
              {n.v}
            </span>
          );
        case "bin":
          return (
            <span key={k} style={{ margin: "0 0.24em" }}>
              {n.v}
            </span>
          );
        case "pre":
          return (
            <span key={k} style={{ marginRight: "0.06em" }}>
              {n.v}
            </span>
          );
        case "space":
          return <span key={k} style={{ display: "inline-block", width: `${n.w}em` }} />;
        case "color":
          return (
            <span key={k} style={{ color: n.color }}>
              <R nodes={n.c} size={size} frac={frac} />
            </span>
          );
        case "sup":
          return (
            <span key={k}>
              <R nodes={[n.base]} size={size} frac={frac} />
              <span style={{ fontSize: "0.68em", verticalAlign: "0.62em", lineHeight: 0, marginLeft: "0.03em" }}>
                <R nodes={n.sup} size={size * 0.68} frac={frac} />
              </span>
            </span>
          );
        case "frac":
          return (
            <span
              key={k}
              style={{
                display: "inline-flex",
                flexDirection: "column",
                alignItems: "center",
                verticalAlign: "middle",
                fontSize: `${frac}em`,
                lineHeight: 1.12,
                margin: "0 0.1em",
              }}
            >
              <span style={{ padding: "0 0.14em" }}>
                <R nodes={n.n} size={size * frac} frac={frac} />
              </span>
              <span style={{ alignSelf: "stretch", height: Math.max(1.5, size * 0.05), background: "currentColor" }} />
              <span style={{ padding: "0 0.14em" }}>
                <R nodes={n.d} size={size * frac} frac={frac} />
              </span>
            </span>
          );
        case "sqrt":
          return (
            <span key={k} style={{ position: "relative", display: "inline-block", paddingLeft: "0.62em", marginLeft: "0.04em" }}>
              <Radical size={size} />
              <span
                style={{
                  display: "inline-block",
                  borderTop: `${Math.max(1.5, size * 0.055)}px solid currentColor`,
                  paddingTop: "0.06em",
                  paddingRight: "0.06em",
                  lineHeight: 1.08,
                }}
              >
                <R nodes={n.c} size={size} frac={frac} />
              </span>
            </span>
          );
      }
    })}
  </>
);

/** 一段数学式。size = 字号 px；display = 分式用大一点的字（画面里的大式子） */
export const Tex: React.FC<{ tex: string; size: number; color?: string; display?: boolean; fracScale?: number; style?: React.CSSProperties }> = ({
  tex,
  size,
  color,
  display = false,
  fracScale,
  style,
}) => {
  const nodes = React.useMemo(() => parse(tex), [tex]);
  return (
    <span
      style={{
        fontFamily: SERIF,
        fontSize: size,
        color,
        whiteSpace: "nowrap",
        lineHeight: 1.2,
        fontVariantNumeric: "lining-nums",
        ...style,
      }}
    >
      <R nodes={nodes} size={size} frac={fracScale ?? (display ? 0.84 : 0.72)} />
    </span>
  );
};

/** 中文里夹数学：$...$ 之间按 Tex 排，其余按正文字体 */
export const Mixed: React.FC<{ text: string; size: number; mathScale?: number }> = ({ text, size, mathScale = 1.08 }) => {
  const parts = text.split("$");
  return (
    <>
      {parts.map((s, k) =>
        k % 2 === 1 ? (
          <Tex key={k} tex={s} size={size * mathScale} fracScale={0.8} />
        ) : (
          <span key={k}>{s}</span>
        ),
      )}
    </>
  );
};
