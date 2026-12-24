"""Build one country's page: Deep Zoom tiles (webp), scenes.js, index.html. usage: tiles.py <country> <master.png> <located.json>"""
import json, math, shutil, sys, zlib
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from nb3 import ROOT
from build import load
T = 512
C = sys.argv[1]
M = Image.open(sys.argv[2]).convert("RGB"); W, H = M.size
S = ROOT/"site"/C; S.mkdir(parents=True, exist_ok=True); D = S/"tiles"
if D.exists(): shutil.rmtree(D)
top = math.ceil(math.log2(max(W, H))); jobs = []
img = M
for lv in range(top, 7, -1):
    w, h = math.ceil(W/2**(top-lv)), math.ceil(H/2**(top-lv))
    if img.size != (w, h): img = img.resize((w, h), Image.LANCZOS)
    (D/str(lv)).mkdir(parents=True)
    for x in range(math.ceil(w/T)):
        for y in range(math.ceil(h/T)):
            jobs.append((img, (max(0, x*T-1), max(0, y*T-1), min(w, x*T+T+1), min(h, y*T+T+1)), D/str(lv)/f"{x}_{y}.webp"))
def cut(j): j[0].crop(j[1]).save(j[2], "WEBP", quality=84, method=4)
with ThreadPoolExecutor(12) as ex: list(ex.map(cut, jobs))
mean = dict([s.strip() for s in l.split(" | ", 1)] for l in open(ROOT/"countries"/C/"meanings.txt") if l.strip())
items = [i for i in json.load(open(sys.argv[3]))["items"] if i["found"] and i["ok"] and i["box"]]
vis = {s["proverb"]: s["visual"] for r in load(C) for s in r["items"]}
out = [dict(id=f"{zlib.crc32(i['proverb'].encode()):08x}", p=i["proverb"], m=mean[i["proverb"]], b=[round(v) for v in i["box"]]) for i in items]
# walking order: nearest neighbour from the tavern, so Next does not jump across the panel
c = lambda o: (o["b"][0]+o["b"][2]/2, o["b"][1]+o["b"][3]/2)
path = [min(out, key=lambda o: c(o)[0]+abs(c(o)[1]-H*.6))]; rest = [o for o in out if o is not path[0]]
while rest:
    n = min(rest, key=lambda o: math.dist(c(o), c(path[-1]))); rest.remove(n); path.append(n)
(S/"scenes.js").write_text(f"window.PAINTING={json.dumps(dict(w=W, h=H, tile=T, scenes=path), ensure_ascii=False)};")
# one small picture per scene: the judge looks at it, and it goes on the share card
P = S/"s"
if P.exists(): shutil.rmtree(P)
P.mkdir()
def thumb(o):
    x, y, w, h = o["b"]; w2 = max(w*1.25, 420); h2 = max(h*1.25, 420); w2, h2 = max(w2, h2*.95), max(h2, w2*.8)
    X = min(max(0, x+w/2-w2/2), W-w2); Y = min(max(0, y+h/2-h2/2), H-h2); im = M.crop([round(v) for v in (X, Y, X+w2, Y+h2)]); im.thumbnail((900, 900), Image.LANCZOS); im.save(P/f"{o['id']}.jpg", quality=80)
with ThreadPoolExecutor(12) as ex: list(ex.map(thumb, path))
o = M.copy(); o.thumbnail((2400, 1800), Image.LANCZOS); o.save(S/"painting.jpg", quality=88)
M.resize((1200, 900), Image.LANCZOS).crop((0, 170, 1200, 800)).save(S/"og.jpg", quality=88)
import page; page.main()
print(len(jobs), "tiles", round(sum(f.stat().st_size for f in D.rglob("*.webp"))/1e6, 1), "MB", len(path), "scenes")
