const UI = window.UI, LAND = window.LAND;
const { w: W, h: H, tile, scenes } = window.PAINTING;
const $ = id => document.getElementById(id);
const body = document.body, calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const top_ = Math.ceil(Math.log2(Math.max(W, H)));
let current = -1, from = null; // from: the view before the card opened

const view = OpenSeadragon({
  id: "map", prefixUrl: "", showNavigationControl: false, showNavigator: true,
  navigatorPosition: "TOP_RIGHT", navigatorSizeRatio: .13, navigatorDisplayRegionColor: "#f5ead0", navigatorBorderColor: "transparent", navigatorBackground: "#2b2017",
  tileSources: { width: W, height: H, tileSize: tile, tileOverlap: 1, minLevel: 8, maxLevel: top_, getTileUrl: (l, x, y) => `/${LAND}/tiles/${l}/${x}_${y}.webp` },
  crossOriginPolicy: false, drawer: "canvas", maxZoomPixelRatio: 2.5, minZoomImageRatio: innerWidth <= 640 ? .4 : .9, homeFillsViewer: innerWidth <= 640, visibilityRatio: .8, constrainDuringPan: true,
  zoomPerScroll: 1.35, zoomPerClick: 1, animationTime: calm ? 0 : .9, springStiffness: 8, imageLoaderLimit: 10,
  gestureSettingsMouse: { clickToZoom: false, dblClickToZoom: true, flickEnabled: true, flickMinSpeed: 90, flickMomentum: .28 },
  gestureSettingsTouch: { clickToZoom: false, dblClickToZoom: true, pinchToZoom: true, flickEnabled: true },
  gestureSettingsPen: { clickToZoom: false, dblClickToZoom: true }
});
const vp = () => view.viewport;
const fill_ = (t, o) => t.replace(/\{(\w+)\}/g, (_, k) => o[k]);

/* game state: per scene { t: guesses used, s: "y" named | "n" missed } */
const KEY = "proverbs-" + LAND, link = new URLSearchParams(location.search);
let game = { s: {}, over: false };
try { game = { ...game, ...JSON.parse(localStorage.getItem(KEY)) }; } catch {}
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(game)); } catch {} };
const mark = i => game.s[scenes[i].id] || (game.s[scenes[i].id] = { t: 0 });
const solved = i => game.s[scenes[i].id]?.s === "y";
const open_ = i => game.over || !!game.s[scenes[i].id]?.s; // the answer may be shown
const named = () => scenes.filter((_, i) => solved(i)).length;

/* rings */
const tip = Object.assign(document.createElement("div"), { className: "tip", hidden: true });
body.append(tip);
const rings = scenes.map((s, i) => {
  const b = document.createElement("button");
  b.className = "ring"; b.tabIndex = -1;
  b.onpointerenter = e => { if (e.pointerType !== "mouse" || !open_(i)) return; const r = b.getBoundingClientRect(); tip.textContent = s.p; tip.hidden = false; tip.style.left = Math.min(innerWidth - 135, Math.max(135, r.x + r.width / 2)) + "px"; tip.style.top = Math.max(60, r.y - 7) + "px"; };
  b.onpointerleave = () => tip.hidden = true;
  new OpenSeadragon.MouseTracker({ element: b, clickHandler: e => { if (e.quick) { tip.hidden = true; show(i); } }, scrollHandler: e => { vp().zoomBy(e.scroll > 0 ? 1.35 : 1 / 1.35, vp().pointFromPixel(OpenSeadragon.getMousePosition(e.originalEvent).minus(OpenSeadragon.getElementPosition(view.element)))); e.preventDefault = true; } });
  return b;
});
const frame = Object.assign(document.createElement("div"), { className: "frame" });
function paint(i) {
  const c = rings[i].classList; c.toggle("yes", solved(i)); c.toggle("miss", open_(i) && !solved(i));
  rings[i].setAttribute("aria-label", open_(i) ? scenes[i].p : UI.scene.replace("{i}", i + 1).replace("{n}", scenes.length));
}
function tally() {
  const n = named(), t = scenes.length;
  $("score").textContent = fill_(UI.score, { n, t }); $("bar").style.width = 100 * n / t + "%";
  $("give").hidden = game.over; $("results").hidden = !game.over && !n;
}
view.addHandler("open", () => {
  scenes.forEach((s, i) => view.addOverlay({ element: rings[i], location: vp().imageToViewportCoordinates(s.b[0] + s.b[2] / 2, s.b[1] + s.b[3] / 2), placement: OpenSeadragon.Placement.CENTER, checkResize: false }));
  view.addOverlay({ element: frame, location: new OpenSeadragon.Rect(0, 0, 0, 0) }); frame.hidden = true;
  scenes.forEach((_, i) => paint(i)); tally(); start(); zoomState();
});
function zoomState() {
  const z = vp().getZoom() / vp().getHomeZoom();
  body.classList.toggle("far", z < 2); body.classList.toggle("zoomed", z > 1.25);
}
view.addHandler("animation", zoomState);
// a tap on the figures works like a tap on their ring
view.addHandler("canvas-click", e => {
  if (!e.quick || e.originalTarget?.closest?.(".ring")) return;
  const p = vp().viewportToImageCoordinates(vp().pointFromPixel(e.position)), hit = scenes.map((s, i) => [s.b, i]).filter(([b]) => p.x > b[0] && p.x < b[0] + b[2] && p.y > b[1] && p.y < b[1] + b[3]).sort((a, b) => a[0][2] * a[0][3] - b[0][2] * b[0][3])[0];
  if (hit) show(hit[1]);
});
view.addHandler("animation-start", () => tip.hidden = true);

/* scene card */
function show(i, instant) {
  i = (i + scenes.length) % scenes.length;
  const s = scenes[i];
  if (current < 0) { $("card").style.pointerEvents = "none"; setTimeout(() => $("card").style.pointerEvents = "", 350); } // the tap that opens the card must not press it too
  vp().visibilityRatio = .15; // a scene at the edge of the painting must not slide back under the card
  if (current < 0) from = instant ? null : { i, zoom: vp().getZoom(), at: vp().getCenter() };
  rings[current]?.classList.remove("on"); rings[i].classList.add("on"); current = i;
  frame.hidden = false; view.updateOverlay(frame, vp().imageToViewportRectangle(...s.b));
  face(i); say(""); $("g").value = "";
  $("card").hidden = false; $("share").textContent = UI.share; body.classList.add("carded");
  if (innerWidth <= 900) toggleIndex(false);
  history.replaceState(null, "", "#" + s.id);
  fit(instant);
  document.querySelectorAll("#rows button").forEach(b => b.setAttribute("aria-current", +b.dataset.i === i));
  if (!open_(i) && matchMedia("(hover: hover) and (pointer: fine)").matches) $("g").focus({ preventScroll: true });
}
/** Fit the scene in the part of the screen that the card and the keyboard leave free. */
function fit(instant) {
  const s = scenes[current], c = $("card").getBoundingClientRect(), typing = body.classList.contains("typing");
  const phone = innerWidth <= 640, side = !phone && (innerWidth > 900 || innerHeight <= 560), top = typing ? window.visualViewport?.offsetTop || 0 : phone ? 54 : 0;
  const free = side ? { x: c.right, y: top, w: innerWidth - c.right - (innerWidth > 900 ? 0 : 62), h: (typing ? c.bottom : innerHeight) - top } : { x: 0, y: top, w: innerWidth, h: (phone ? c.top : innerHeight) - top };
  const pad = 1.55, k = Math.min(free.w / (s.b[2] * pad), (free.w - (phone ? 124 : 0)) / s.b[2], free.h / (s.b[3] * pad), 1.1); // screen px per painting px
  const vw = innerWidth / k, vh = innerHeight / k;
  const x = s.b[0] + s.b[2] / 2 - (free.x + free.w / 2) / k, y = s.b[1] + s.b[3] / 2 - (free.y + free.h / 2) / k;
  vp().fitBounds(vp().imageToViewportRectangle(x, y, vw, vh), !!instant || calm);
}
/** A phone keyboard lies over the page: set the card on top of it, small, so the scene stays in sight. */
function keyboard() {
  const v = window.visualViewport, up = v ? innerHeight - v.height * v.scale : 0;
  const typing = current >= 0 && document.activeElement === $("g") && matchMedia("(pointer: coarse)").matches && (up > 120 || innerHeight < 430);
  const lift = typing && v ? Math.max(0, Math.round(innerHeight - v.offsetTop - v.height)) : 0, was = body.style.getPropertyValue("--kb");
  if (typing === body.classList.contains("typing") && was === lift + "px") return;
  body.classList.toggle("typing", typing); body.style.setProperty("--kb", lift + "px");
  if (current >= 0) fit();
}
for (const e of ["resize", "scroll"]) window.visualViewport?.addEventListener(e, keyboard);
$("g").addEventListener("focus", keyboard); $("g").addEventListener("blur", () => setTimeout(keyboard, 60));
view.addHandler("canvas-press", () => { if (body.classList.contains("typing")) $("g").blur(); }); // a touch on the painting puts the keyboard away
$("go").onmousedown = e => e.preventDefault(); // keep the keyboard up while the judge thinks
/** The question while the scene is in play, the saying and its meaning after that. */
function face(i) {
  const s = scenes[i], o = open_(i), left = 3 - (game.s[s.id]?.t || 0);
  $("play").hidden = o; $("read").hidden = !o; $("card").classList.toggle("won", solved(i));
  if (o) { $("p").textContent = s.p; $("m").textContent = s.m; $("stamp").textContent = solved(i) ? UI.right : game.s[s.id]?.s === "n" && !game.over ? UI.out : UI.scene.replace("{i}", i + 1).replace("{n}", scenes.length); }
  else { $("left").textContent = UI.left.replace("{n}", left); $("pips").replaceChildren(...[0, 1, 2].map(k => Object.assign(document.createElement("i"), { className: k < left ? "" : "off" }))); }
}
const say = (t, kind = "") => { $("say").textContent = t; $("say").className = kind; };
/** Close the card and go back out to the view from before. After a walk through more scenes: the same zoom, at the last scene. */
function hide(back) {
  const s = scenes[current], far = from?.zoom ?? vp().getHomeZoom();
  vp().visibilityRatio = .8;
  if (s && back && vp().getZoom() > far * 1.05) {
    if (!from) vp().goHome(calm);
    else {
      vp().zoomTo(far, null, calm);
      vp().panTo(from.i === current ? from.at : vp().imageToViewportCoordinates(s.b[0] + s.b[2] / 2, s.b[1] + s.b[3] / 2), calm);
      vp().applyConstraints(calm);
    }
  } else if (s) vp().applyConstraints(calm);
  $("card").hidden = true; frame.hidden = true; body.classList.remove("carded"); rings[current]?.classList.remove("on"); current = -1; history.replaceState(null, "", location.pathname); $("g").blur();
}
const find = id => scenes.findIndex(s => s.id === id);
function fromHash(instant) { const i = find(location.hash.slice(1)); if (i >= 0 && i !== current) show(i, instant); }
function start() {
  if (link.has("by")) { const n = parseInt(link.get("by"), 10) || 0; $("by").textContent = n ? UI.by.replace("{n}", n) : UI.by0; $("by").hidden = false; }
  const i = find(link.get("q")); if (i >= 0) show(i, true); else fromHash(true);
}
addEventListener("hashchange", () => fromHash());
$("next").onclick = $("skip").onclick = () => show(onward());
/** In play: the next scene that has no answer yet. After the game: the next scene. */
function onward() { for (let k = 1; k <= scenes.length; k++) { const i = (current + k) % scenes.length; if (game.over || !open_(i)) return i; } return current + 1; }
$("prev").onclick = () => show(current - 1);
$("close").onclick = () => hide(true);
const copy = async (b, url) => { const t = b.textContent; try { await navigator.clipboard.writeText(url); b.textContent = UI.copied; setTimeout(() => b.textContent = t, 1800); } catch { prompt(UI.share, url); } };
$("share").onclick = () => copy($("share"), `${location.origin}/c/${LAND}/${named()}/${scenes[current].id}`);

/* guessing */
const plain = t => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f’'ʼ`]/g, "").replace(/ł/g, "l").replace(/ß/g, "ss").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
function near(a, b) { // typo distance as a share of the length
  let d = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) { let p = d[0]; d[0] = i; for (let j = 1; j <= b.length; j++) { const q = d[j]; d[j] = Math.min(d[j] + 1, d[j - 1] + 1, p + (a[i - 1] !== b[j - 1])); p = q; } }
  return d[b.length] / Math.max(a.length, b.length, 1);
}
async function judge(i, g) {
  if (near(plain(g), plain(scenes[i].p)) <= .12) return { verdict: "right" }; // no need to ask
  const r = await fetch("/api/judge?" + new URLSearchParams({ c: LAND, q: scenes[i].id, g: plain(g) }));
  if (!r.ok) throw new Error(r.status);
  return r.json();
}
let busy = false;
$("play").onsubmit = async e => {
  e.preventDefault(); const i = current, g = $("g").value.trim(); if (!g || busy || i < 0) return;
  busy = true; $("go").disabled = true; say(UI.think, "wait"); frame.classList.add("look");
  let v; try { v = await judge(i, g); } catch { v = null; }
  busy = false; $("go").disabled = false; frame.classList.remove("look");
  const here = i === current;
  if (!v) { if (here) say(UI.err, "bad"); return; }
  const m = mark(i); m.t++;
  if (v.verdict === "right") m.s = "y"; else if (m.t >= 3) m.s = "n";
  keep(); paint(i); tally(); fill($("q").value);
  if (m.s === "y") burst(i);
  if (!here) return;
  if (m.s) { face(i); restart($("card"), m.s === "y" ? "pop" : "shake"); $("next").focus({ preventScroll: true }); }
  else { face(i); say(`${v.verdict === "close" ? UI.close : UI.wrong} ${v.hint || ""}`, v.verdict); restart($("card"), "shake"); $("g").select(); }
  if (innerWidth <= 640 || body.classList.contains("typing")) fit(); // the card has a new height
  if (scenes.every((_, k) => open_(k))) setTimeout(finish, 1800);
};
function restart(el, c) { el.classList.remove("pop", "shake"); void el.offsetWidth; el.classList.add(c); }
/** Gold leaf flies off the scene and the score. */
function burst(i) {
  rings[i].classList.add("hit"); setTimeout(() => rings[i].classList.remove("hit"), 900);
  if (calm) return;
  const r = frame.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2;
  for (let k = 0; k < 34; k++) {
    const p = document.createElement("i"); p.className = "leaf"; body.append(p);
    const a = Math.random() * 6.283, d = 90 + Math.random() * 230, s = 6 + Math.random() * 11;
    p.style.cssText = `left:${x}px;top:${y}px;width:${s}px;height:${s * .7}px;background:${["#f3c64e", "#ffe08a", "#d99a21", "#a53a22"][k % 4]}`;
    p.animate([{ transform: "translate(-50%,-50%) rotate(0)", opacity: 1 }, { transform: `translate(${Math.cos(a) * d}px,${Math.sin(a) * d - 60}px) rotate(${a * 200}deg)`, opacity: 1, offset: .45 }, { transform: `translate(${Math.cos(a) * d * 1.25}px,${Math.sin(a) * d + 190}px) rotate(${a * 420}deg)`, opacity: 0 }], { duration: 1100 + Math.random() * 700, easing: "cubic-bezier(.15,.7,.4,1)" }).onfinish = () => p.remove();
  }
}

/* sharing: a score card with one scene as the bait */
const card = (n, id, tall) => `/api/card?c=${LAND}&n=${n}${id ? "&q=" + id : ""}${tall ? "&tall=1" : ""}`;
const url_ = (n, id) => `${location.origin}/c/${LAND}/${n}${id ? "/" + id : ""}`;
async function send(text, url, pic) {
  if (navigator.share && matchMedia("(pointer: coarse)").matches) {
    try {
      const file = new File([await pic], "proverbs.png", { type: "image/png" });
      await navigator.share(navigator.canShare?.({ files: [file] }) ? { files: [file], text: `${text} ${url}` } : { text, url }); return true;
    } catch (e) { if (e.name === "AbortError") return true; }
  }
  return false;
}
const png = u => fetch(u).then(r => { if (!r.ok) throw new Error(r.status); return r.blob(); });
let pic; // fetched before the tap: phones allow a share only right after a tap
$("friend").onclick = async () => { const s = scenes[current], u = url_(0, s.id); if (!await send(UI.textq, u, png(`/${LAND}/s/${s.id}.jpg`))) copy($("friend"), u); };
function finish() {
  const n = named(), t = scenes.length, won = scenes.filter((_, i) => solved(i)), from = won.length ? won : scenes, bait = from[Math.floor(Math.random() * from.length)].id;
  const src = card(n, bait, true), u = url_(n, bait), text = fill_(UI.text, { n, t }), e = encodeURIComponent;
  $("save").href = src; $("pic").src = innerWidth <= 640 ? card(n, bait) : src; pic = png(src); pic.catch(() => {});
  $("done").textContent = n === t ? UI.all : fill_(UI.done, { n, t });
  $("rank").textContent = UI.ranks[n === t ? 5 : Math.min(4, Math.floor(6.5 * Math.sqrt(n / t)))];
  $("x").href = `https://x.com/intent/post?text=${e(text)}&url=${e(u)}`; $("wa").href = `https://wa.me/?text=${e(text + " " + u)}`; $("tg").href = `https://t.me/share/url?url=${e(u)}&text=${e(text)}`;
  $("copy").onclick = () => copy($("copy"), u);
  $("dare").onclick = async () => { if (!await send(text, u, pic)) copy($("dare"), `${text} ${u}`); };
  toggleIndex(false); if (!$("end").open) $("end").showModal();
}
$("results").onclick = finish; $("shut").onclick = () => $("end").close();
$("give").onclick = () => $("sure").showModal(); $("no").onclick = () => $("sure").close();
$("yes").onclick = () => { $("sure").close(); game.over = true; keep(); scenes.forEach((_, i) => paint(i)); tally(); fill(); if (current >= 0) face(current); finish(); };
$("again").onclick = () => { game = { s: {}, over: false }; keep(); $("end").close(); hide(); scenes.forEach((_, i) => paint(i)); tally(); fill(); vp().goHome(); };
document.querySelectorAll("dialog").forEach(d => d.onclick = e => e.target === d && d.close());

/* index */
const rows = $("rows");
function fill(q = "") {
  const f = q.trim().toLowerCase(); rows.replaceChildren();
  scenes.map((s, i) => [s, i]).filter(([s, i]) => open_(i) && (!f || (s.p + " " + s.m).toLowerCase().includes(f))).sort((a, b) => a[0].p.localeCompare(b[0].p, document.documentElement.lang)).forEach(([s, i]) => {
    const li = document.createElement("li"), b = document.createElement("button"), m = document.createElement("small");
    b.dataset.i = i; b.append(s.p); m.textContent = s.m; b.append(m); b.onclick = () => show(i); li.append(b); rows.append(li);
  });
  if (!rows.children.length) { const li = document.createElement("li"); li.className = "none"; li.textContent = scenes.some((_, i) => open_(i)) ? UI.none : UI.empty; rows.append(li); }
}
function toggleIndex(on = $("index").hidden) { $("index").hidden = !on; body.classList.toggle("listed", on); $("list").setAttribute("aria-expanded", on); view.navigator.element.style.visibility = on ? "hidden" : ""; if (on && innerWidth > 900) $("q").focus(); }
$("q").oninput = e => fill(e.target.value);
$("list").onclick = () => toggleIndex();
fill();

/* controls */
const zoom = f => { vp().zoomBy(f); vp().applyConstraints(); };
const rings_ = () => { const off = body.classList.toggle("norings"); $("marks").setAttribute("aria-pressed", !off); };
const full = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.();
$("zin").onclick = () => zoom(1.7); $("zout").onclick = () => zoom(1 / 1.7);
$("home").onclick = () => { hide(); vp().goHome(); };
$("marks").onclick = rings_; $("full").onclick = full;
if (!document.documentElement.requestFullscreen) $("full").hidden = true;
view.innerTracker.keyDownHandler = view.innerTracker.keyHandler = null; // one keyboard map, below
addEventListener("keydown", e => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.key === "Escape") return $("index").hidden ? hide(true) : toggleIndex(false);
  if (e.target.matches("input") || document.querySelector("dialog[open]")) return;
  const pan = (x, y) => { vp().panBy(new OpenSeadragon.Point(x, y).divide(vp().getZoom())); vp().applyConstraints(); };
  const k = {
    "+": () => zoom(1.5), "=": () => zoom(1.5), "-": () => zoom(1 / 1.5), "0": () => $("home").click(), h: rings_, f: full, "/": () => toggleIndex(true),
    ArrowLeft: () => current >= 0 ? show(current - 1) : pan(-.15, 0), ArrowRight: () => current >= 0 ? show(onward()) : pan(.15, 0), ArrowUp: () => pan(0, -.12), ArrowDown: () => pan(0, .12)
  }[e.key];
  if (k) { e.preventDefault(); k(); }
});
