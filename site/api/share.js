import { ask, origin, fill } from "./_lib.js";
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
/** The page behind a shared link: a preview card for the social network, then on to the painting. */
export function GET(req) {
  const { c, land, n, q, total } = ask(req), o = origin(req), g = land.game;
  const title = n ? `${fill(g.mine, { n, t: total })}${/[\u3040-\u9fff]/.test(g.mine) ? "。" : ". "}${g.beat}` : g.ask, desc = fill(g.howto, { n: total });
  const to = `/${c}/?by=${n}${q ? `&q=${q}` : ""}`, img = `${o}/api/card?c=${c}&n=${n}${q ? `&q=${q}` : ""}`;
  return new Response(`<!DOCTYPE html><html lang="${esc(land.lang)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>${esc(title)}</title>
<meta name="description" content="${esc(desc)}"><meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(desc)}"><meta property="og:type" content="website">
<meta property="og:image" content="${esc(img)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image"><meta name="robots" content="noindex">
<style>body{background:#231a12;color:#f5ead0;font:20px Georgia,serif;padding:2em}a{color:inherit}</style></head><body><a href="${esc(to)}">${esc(title)}</a><script>location.replace(${JSON.stringify(to)})</script></body></html>`,
    { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "public, s-maxage=86400" } });
}
