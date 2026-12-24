import { ImageResponse } from "@vercel/og";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { ask, origin, fill } from "./_lib.js";
const font = f => readFileSync(join(import.meta.dirname, "_fonts", f));
const fonts = [["Fell", "im-fell-dw-pica-latin-400.woff"], ["Ale", "alegreya-latin-500.woff"], ["AleX", "alegreya-latin-ext-500.woff"], ["AleC", "alegreya-cyrillic-500.woff"]].map(([name, f]) => ({ name, data: font(f), weight: 400, style: "normal" }));
const el = (style, ...children) => ({ type: "div", props: { style: { display: "flex", ...style }, children: children.length > 1 ? children : children[0] } });
const img = (src, style) => ({ type: "img", props: { src, style: { objectFit: "cover", ...style } } });
const data = async url => { const r = await fetch(url); if (!r.ok) throw new Error(url + " " + r.status); return `data:image/jpeg;base64,${Buffer.from(await r.arrayBuffer()).toString("base64")}`; };

/** Score card. tall=1 gives 1080x1350 for phones; the default is the 1200x630 link preview. */
export async function GET(req) {
  const { u, c, land, n, q, total } = ask(req), o = origin(req), g = land.game, tall = u.get("tall") === "1";
  const [W, H] = tall ? [1080, 1350] : [1200, 630], pic = await data(q ? `${o}/${c}/s/${q}.jpg` : `${o}/${c}/og.jpg`);
  const fam = ["pl", "uk"].includes(land.lang) ? "Ale, AleX, AleC" : "Fell, Ale, AleX", host = new URL(o).host;
  const big = (t, s, color) => el({ fontSize: s, lineHeight: 1, color, letterSpacing: "-0.01em" }, t);
  const score = n ? el({ flexDirection: "column" }, el({ alignItems: "baseline" }, big(String(n), tall ? 210 : 190, "#f5ead0"), big(`/${total}`, tall ? 96 : 78, "#d9c08a")), el({ fontSize: tall ? 46 : 36, color: "#d9c08a", lineHeight: 1.15, marginTop: tall ? 26 : 34 }, land.title))
    : el({ flexDirection: "column" }, big(g.stuck, tall ? 92 : 70, "#f5ead0"), el({ fontSize: tall ? 42 : 34, color: "#d9c08a", marginTop: 14 }, land.title));
  const call = el({ background: "#a53a22", color: "#fff6e0", fontSize: tall ? 54 : 40, lineHeight: 1.1, padding: tall ? "20px 30px 24px" : "14px 24px 18px" }, q ? g.cardq : g.beat);
  const text = el({ flexDirection: "column", justifyContent: "space-between", alignItems: "flex-start", padding: tall ? "44px 56px 48px" : "50px 44px 46px 54px", ...(tall ? { height: 590, width: W } : { width: 560, height: H }) },
    score, el({ flexDirection: "column", alignItems: "flex-start" }, call, el({ fontSize: tall ? 32 : 26, color: "#d9c08a", marginTop: 18 }, host)));
  const art = img(pic, tall ? { width: W, height: 760 } : { width: 640, height: H });
  const page = el({ width: W, height: H, background: "#231a12", flexDirection: tall ? "column" : "row", fontFamily: fam }, ...(tall ? [art, text] : [text, art]));
  const lang = { "zh-Hans": "zh-CN", ja: "ja-JP" }[land.lang], tag = e => { if (e?.props) { e.props.lang = lang; [e.props.children].flat().forEach(tag); } };   // the same character has another shape in each language
  if (lang) tag(page);
  return new ImageResponse(page,
    { width: W, height: H, fonts, headers: { "cache-control": "public, max-age=3600, s-maxage=2592000" } });
}
