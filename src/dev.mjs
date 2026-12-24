// Local server: static files plus the Vercel functions. usage: node src/dev.mjs [port]
import http from "node:http"; import { readFile } from "node:fs/promises"; import { join, extname, resolve } from "node:path";
const root = resolve(import.meta.dirname, "../site"), port = +process.argv[2] || 4180;
const type = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".jpg": "image/jpeg", ".webp": "image/webp", ".woff2": "font/woff2" };
http.createServer(async (q, r) => {
  const u = new URL(q.url, `http://localhost:${port}`), m = u.pathname.match(/^\/c\/(\w+)\/(\d+)(?:\/(\w+))?$/);
  if (m) { u.pathname = "/api/share"; u.search = `?c=${m[1]}&n=${m[2]}${m[3] ? "&q=" + m[3] : ""}`; }
  try {
    if (u.pathname.startsWith("/api/")) {
      const f = await import(join(root, "api", u.pathname.slice(5).replace(/\W/g, "") + ".js")), a = await f.GET(new Request(u, { headers: q.headers }));
      r.writeHead(a.status, Object.fromEntries(a.headers)); return r.end(Buffer.from(await a.arrayBuffer()));
    }
    const p = resolve(root, "." + decodeURIComponent(u.pathname) + (u.pathname.endsWith("/") ? "index.html" : "")); if (!p.startsWith(root + "/")) throw 0;
    const b = await readFile(p); r.writeHead(200, { "content-type": type[extname(p)] || "application/octet-stream" }); r.end(b);
  } catch (e) { if (e?.code !== "ENOENT") console.error(u.pathname, e); r.writeHead(404); r.end(); }
}).listen(port, () => console.log("http://localhost:" + port));
