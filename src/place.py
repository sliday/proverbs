"""Pick crops for the next layer from the free space that is left. usage: place.py <country> <pool> <located.json> <layer>
A coarse terrain map says what fits where; located boxes say what is taken."""
import json, sys
import cv2, numpy as np
from build import MW, MH, ROOT, persp
C, pool, loc, layer = sys.argv[1:5]; F = float(sys.argv[5]) if len(sys.argv) > 5 else 1.   # crop size factor
D = ROOT/"countries"/C; N = 200                       # occupancy map: 200 x 200 cells of the painting
terrain = json.load(open(D/"terrain.json"))            # kind -> polygons in fractions; later kinds paint over earlier ones
T = np.zeros((N, N), "U1"); T[:] = "g"
for kind, polys in terrain:
    for p in polys:
        m = np.zeros((N, N), np.uint8); cv2.fillPoly(m, [np.int32(np.array(p)*N)], 1); T[m > 0] = kind
occ = np.zeros((N, N), np.float32)
for i in json.load(open(loc))["items"]:
    if i["found"] and i["box"]:
        x, y, w, h = i["box"]; occ[int(y/MH*N):int((y+h)/MH*N)+1, int(x/MW*N):int((x+w)/MW*N)+1] = 1
items = {}
for l in open(D/pool):
    if l[0] == "#": continue
    k, p, v = [a.strip() for a in l.split("|")][:3]; items.setdefault(k, []).append((p, v))
size = lambda y, k: {"k": .15, "f": .13, "r": .15}.get(k, .115+.085*y)   # smaller crops further away
adult = persp(C)                                            # adult height as a share of the painting
where = dict(g="open ground between the scenes that are already there", r="roofs and upper walls", w="water and its banks", k="the sky", f="fields and hills in the distance")
out = []
for k in "rwkfg":
    todo = items.get(k, []); fails = 0
    while todo and fails < 1:
        free = ((T == k) & (occ < .5)).astype(np.float32); I = cv2.integral(free); best = (0,)
        for yi in range(2, N-20, 2):
            s = size(yi/N, k)*F; n = int(s*N)
            if yi+n > N-1: continue
            S = I[yi+n, n:]-I[yi, n:]-I[yi+n, :-n]+I[yi, :-n]; x = int(S.argmax()); v = float(S[x])/n**2
            if v > best[0]: best = (v, x, yi, s, n)
        if best[0] < .4: fails += 1; continue
        v, x, y, s, n = best; cy = y/N+s/2
        a = adult(cy) if k != "k" else .04
        cap = max(1, min(6, round(v*s*s/(a*a*1.25)))); take, todo = todo[:cap], todo[cap:]
        out.append((f"{k}{len(out)}", x/N, y/N, s, round(100*a/s), where[k], take)); m = int(n*.08); occ[y+m:y+n-m, x+m:x+n-m] = np.maximum(occ[y+m:y+n-m, x+m:x+n-m], .8)
    if todo: print("no space left for", k, len(todo), [t[0] for t in todo])
with open(D/f"layer{layer}.txt", "w") as f:
    for nme, x, y, s, a, w, it in out:
        f.write(f"@ {nme} | {x:.3f} {y:.3f} {s:.3f} | {a} | {w}\n"+"".join(f"{p} | {v}\n" for p, v in it)); print(nme, f"{x:.2f} {y:.2f} {s:.2f}", a, len(it))
print("placed", sum(len(o[6]) for o in out))
