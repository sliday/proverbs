"""Paint proverb groups into overlapping crops of the master, in dependency order.
usage: build.py <country> <layer>. Reads the layer below, writes gen/<country>/L<n>.jpg. Model outputs are cached."""
import json, re, sys, threading
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from PIL import Image, ImageDraw
from nb3 import generate, ROOT
MW, MH = 14016, 10512
EDGE = .6; DRY = False      # DRY: only merge what is cached

def load(country, layer=None):
    """Regions of one layer, or of all layers in order."""
    d = ROOT/"countries"/country; R = []
    for f in ([d/f"layer{layer}.txt"] if layer else sorted(d.glob("layer[0-9].txt"))):
        for ln in open(f):
            ln = ln.strip()
            if not ln or ln[0] == "#": continue
            c = [a.strip() for a in ln.lstrip("@").split("|")]
            if ln[0] == "@":
                x, y, s = map(float, c[1].split()); s = min(s, 1-x, 1-y)
                R.append(dict(name=c[0], box=(round(MW*x), round(MH*y), round(MW*s/8)*8, round(MH*s/8)*8), pct=int(c[2]), where=c[3], items=[]))
            else: R[-1]["items"].append(dict(proverb=c[0], visual=c[1]))
    return R

def order(R):
    """Greedy colouring: crops of one colour do not overlap, so they paint in parallel."""
    col = {}
    for r in sorted(R, key=lambda r: -sum(overlap(r, q) for q in R)):
        used = {col[q["name"]] for q in R if q["name"] in col and overlap(q, r)}
        col[r["name"]] = next(i for i in range(99) if i not in used)
    return sorted(R, key=lambda r: col[r["name"]])

def overlap(a, b):
    ax, ay, aw, ah = a["box"]; bx, by, bw, bh = b["box"]
    return ax < bx+bw and bx < ax+aw and ay < by+bh and by < ay+ah

def persp(country):
    """Flat ground seen from above: height in the picture = k * (feet - horizon), all in shares of the painting height."""
    f = ROOT/"countries"/country/"perspective.json"; p = json.loads(f.read_text()) if f.exists() else {}
    hz, k = p.get("horizon", .13), p.get("k", .113)
    return lambda y: max(.017, k*(y-hz))

def scale_guide(im, box, adult):
    """The crop, pale, with grey dummies of the true size at that depth."""
    W, H = im.size; g = Image.blend(im, Image.new("RGB", im.size, "white"), .55); d = ImageDraw.Draw(g); y0, h = box[1]/MH, box[3]/MH
    for r, fy in enumerate((.22, .42, .62, .82, .98)):
        a = adult(y0+fy*h)/h*H; b = fy*H
        for c in range(4):
            x = W*(.14+.24*c+(.12 if r % 2 else 0)); x = min(x, W*.95); q = a/8
            d.ellipse((x-q*.5, b-a, x+q*.5, b-a+q*1.05), fill="#555"); d.rounded_rectangle((x-q*.95, b-a+q*1.15, x+q*.95, b-a*.48), q*.4, fill="#555")
            d.rectangle((x-q*.8, b-a*.5, x-q*.1, b), fill="#555"); d.rectangle((x+q*.1, b-a*.5, x+q*.8, b), fill="#555")
    return g

def style_ref(country):
    own = ROOT/"countries"/country/"ref.jpg"
    if own.exists(): return Image.open(own).convert("RGB")
    if country != "en": return None               # the stage itself carries the style
    r = Image.open(ROOT/"ref/bruegel.jpg"); W, H = r.size
    return r.crop((int(W*.28), int(H*.62), int(W*.58), int(H*.92)))

def merge(base, new, protect_edge=.015):
    """Align, match colour, then keep only changed areas; blend them over a Laplacian pyramid."""
    h, w = base.shape[:2]
    new = cv2.resize(new, (w, h), interpolation=cv2.INTER_AREA if new.shape[1] > w else cv2.INTER_LANCZOS4)
    # 1. register on edges at small size (affine, robust to the added figures)
    k = 900/w; sm = lambda a: cv2.GaussianBlur(cv2.cvtColor(cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY), (0,0), 1)
    b, n = sm(base), sm(new)
    sift = cv2.SIFT_create(4000); kb, db = sift.detectAndCompute(b, None); kn, dn = sift.detectAndCompute(n, None)
    m = [v[0] for v in (cv2.BFMatcher().knnMatch(dn, db, k=2) if dn is not None and db is not None else []) if len(v) == 2 and v[0].distance < .75*v[1].distance]   # plain sky has no points
    info = dict(matches=len(m), shift=0.)
    if len(m) > 30:
        src = np.float32([kn[p.queryIdx].pt for p in m])/k; dst = np.float32([kb[p.trainIdx].pt for p in m])/k
        A, inl = cv2.estimateAffine2D(src, dst, ransacReprojThreshold=4/k, maxIters=5000)
        if A is not None and inl.sum() > 25 and abs(np.linalg.det(A[:, :2])-1) < .12:
            c = np.float32([[0,0],[w,0],[0,h],[w,h]]); info["shift"] = float(np.abs(c@A[:, :2].T+A[:, 2]-c).max()); info["inl"] = int(inl.sum())
            new = cv2.warpAffine(new, A, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    # 2. colour match on the pixels that did not change
    B, N = [cv2.cvtColor(a.astype(np.float32)/255, cv2.COLOR_BGR2LAB) for a in (base, new)]
    f = 1/8; bs, ns = [cv2.GaussianBlur(cv2.resize(a, None, fx=f, fy=f, interpolation=cv2.INTER_AREA), (0,0), 2.5) for a in (B, N)]
    d = np.linalg.norm(bs-ns, axis=2); same = d < np.percentile(d, 45)
    off = cv2.GaussianBlur((bs-ns)*same[..., None], (0,0), 60)/(cv2.GaussianBlur(same.astype(np.float32), (0,0), 60)[..., None]+1e-3)
    N += cv2.resize(off, (w, h)); ns = ns+off
    # 3. changed-area mask
    d = np.linalg.norm(bs-ns, axis=2); t = float(np.clip(np.percentile(d, 25)*3, 7, 11))
    # leaves and fine texture vanish in the blurred difference, so also compare local detail
    lb, ln = [cv2.resize(a[..., 0], (d.shape[1], d.shape[0]), interpolation=cv2.INTER_AREA) for a in (B, N)]
    fine = cv2.GaussianBlur(np.abs(lb-ln), (0,0), 1.2); d = np.maximum(d, fine*.8)
    ell = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
    strong = cv2.morphologyEx((d > t).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3,3), np.uint8))
    nl, lab, st, _ = cv2.connectedComponentsWithStats(strong)
    for i in range(1, nl):
        if st[i, 4] < 90: strong[lab == i] = 0
    weak = ((d > t*.45) & (cv2.dilate(strong, ell(41)) > 0)).astype(np.uint8)   # weak change counts close to strong change
    M = cv2.morphologyEx(np.pad(strong | weak, 70), cv2.MORPH_CLOSE, ell(61))[70:-70, 70:-70].copy()
    M = cv2.morphologyEx(M, cv2.MORPH_OPEN, ell(5))
    cs, _ = cv2.findContours(M, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(M, cs, -1, 1, -1)
    M = cv2.dilate(M, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9,9))).astype(np.float32)
    b = int(.07*M.shape[0]); band = np.ones_like(M); band[b:-b, b:-b] = 0; info["edge"] = round(float(M[band > 0].mean()), 3)   # high = the model repainted the whole crop
    e = max(2, int(protect_edge*M.shape[0])); M[:e] = M[-e:] = 0; M[:, :e] = M[:, -e:] = 0
    q = np.minimum(np.minimum(np.arange(M.shape[0]), np.arange(M.shape[0])[::-1])[:, None], np.minimum(np.arange(M.shape[1]), np.arange(M.shape[1])[::-1])[None])
    ramp = ((q-e)/(.055*M.shape[0])).clip(0, 1); M *= ramp*ramp*(3-2*ramp)          # soft edge where a change runs out of the crop
    info["changed"] = round(float(M.mean()), 3)
    M = cv2.resize(cv2.GaussianBlur(M, (0,0), 1.6), (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    # 4. multiband blend
    N = cv2.cvtColor(N, cv2.COLOR_LAB2BGR).clip(0, 1); B = base.astype(np.float32)/255
    L = 5; gb, gn, gm = [B], [N], [M]
    for _ in range(L): gb.append(cv2.pyrDown(gb[-1])); gn.append(cv2.pyrDown(gn[-1])); gm.append(cv2.pyrDown(gm[-1]))
    out = gb[-1]*(1-gm[-1][..., None])+gn[-1]*gm[-1][..., None]
    for i in range(L-1, -1, -1):
        sz = gb[i].shape[1::-1]; up = lambda a: cv2.pyrUp(a, dstsize=sz)
        lb, ln = gb[i]-up(gb[i+1]), gn[i]-up(gn[i+1])
        out = up(out)+lb*(1-gm[i][..., None])+ln*gm[i][..., None]
    # outside the mask stay bit-exact
    g = cv2.dilate((M > .002).astype(np.uint8), np.ones((3,3))); g = cv2.GaussianBlur(g.astype(np.float32), (0,0), 6)[..., None]
    return ((out*g+B*(1-g)).clip(0, 1)*255+.5).astype(np.uint8), info

def save(p, img):
    t = p.with_name("tmp_"+p.name); cv2.imwrite(str(t), img, [cv2.IMWRITE_JPEG_QUALITY, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); t.replace(p)

def pick(p): return next(q for q in (p.with_suffix(".png"), p.with_suffix(".jpg")) if q.exists())

def main(country, layer):
    G = ROOT/"gen"/country; R = order(load(country, layer))
    src = pick(G/f"L{int(layer)-1}" if int(layer) > 1 else G/"stage")
    master = cv2.imread(str(src))
    if master.shape[1] != MW: master = cv2.resize(master, (MW, MH), interpolation=cv2.INTER_LANCZOS4)
    ref = style_ref(country); adult = persp(country); done = {r["name"]: threading.Event() for r in R}; lock = threading.Lock(); bad = []
    P = (ROOT/"countries"/country/"prompt.txt").read_text()
    def work(i):
        r = R[i]
        try:
            for q in R[:i]:
                if overlap(q, r): done[q["name"]].wait()
            x, y, w, h = r["box"]
            with lock: crop = master[y:y+h, x:x+w].copy()
            k = min(1, 3000/w); im = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)).resize((int(w*k), int(h*k)), Image.LANCZOS)
            pc = lambda f: round(100*adult((y+f*h)/MH)*MH/h)
            p = P.format(where=r["where"], n=len(r["items"]), pct=pc(.6), items="\n".join(f"{j+1}. {s['visual']}." for j, s in enumerate(r["items"])))
            p += (f"\nImage 2 is a SCALE GUIDE: the same crop, pale, with grey dummies that show the exact height of a standing adult at each depth. Every person you paint must be as tall as the dummies at the same height in the picture: "
                  f"feet near the top edge {pc(.15)}% of the image height, in the middle {pc(.5)}%, near the bottom edge {pc(.95)}%. Never paint the grey dummies and never copy the pale colours.")
            if ref: p = p.replace("Image 2 shows only how", "Image 3 shows only how")
            else: p = re.sub(r" Image 2 shows only how[^.]*\.", " Paint in the same style as Image 1.", p)
            for a in range(3):
                f = generate(G/f"r{layer}_{r['name']}.jpg", p, [im, scale_guide(im, r["box"], adult)]+([ref] if ref else []), "4K", "4:3")
                out, info = merge(crop, cv2.imread(str(f)))
                if DRY or info["edge"] < EDGE and ("inl" in info or r["where"] == "the sky"): break   # no "inl": the crop could not be lined up
                print("REDO", r["name"], info, flush=True)
                if a < 2: f.replace(f.with_name("bad_"+f.name))
            with lock: master[y:y+h, x:x+w] = out
            print(r["name"], len(r["items"]), info, flush=True)
        except Exception as e: bad.append(r["name"]); print("ERR", r["name"], repr(e), flush=True)
        finally: done[r["name"]].set()
    with ThreadPoolExecutor(len(R)) as ex: list(ex.map(work, range(len(R))))
    save(G/f"L{layer}.jpg", master); print("DONE layer", layer, "failed:", bad, flush=True)
if __name__ == "__main__": DRY = "dry" in sys.argv; main(sys.argv[1], sys.argv[2])
