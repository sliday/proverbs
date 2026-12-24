import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
const dir = join(import.meta.dirname, "_data");
export const lands = Object.fromEntries(readdirSync(dir).filter(f => f.endsWith(".json")).map(f => [f.slice(0, 2), JSON.parse(readFileSync(join(dir, f), "utf8"))]));
export const origin = req => { const h = new URL(req.url); return `${h.hostname === "localhost" ? "http" : "https"}://${h.host}`; };
/** Country, score and scene from the query; anything unknown falls back to a safe value. */
export function ask(req) {
  const u = new URL(req.url).searchParams, c = Object.hasOwn(lands, u.get("c")) ? u.get("c") : "en", land = lands[c], ids = Object.keys(land.scenes);
  const n = Math.min(ids.length, Math.max(0, parseInt(u.get("n"), 10) || 0)), q = Object.hasOwn(land.scenes, u.get("q")) ? u.get("q") : null;
  return { u, c, land, n, q, total: ids.length };
}
export const fill = (s, o) => s.replace(/\{(\w+)\}/g, (_, k) => o[k]);
