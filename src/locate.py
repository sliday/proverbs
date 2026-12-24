"""Find every proverb in a master image and score it. usage: locate.py <country> <master.png> <out.json> [region ...]"""
import base64, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import cv2, requests
from build import load, ROOT
MODEL = "gemini-3.8-flash"
Q = """This is a crop of a Bruegel-style painting. Each numbered item below should be painted in it as a small literal scene. For EVERY item look closely and report:
- found: true only if this scene is really there
- box_2d: tight box [ymin,xmin,ymax,xmax], 0-1000, round the whole scene (null if not found)
- ok: true if a person who knows the saying can recognise it from the scene. Another number of people or animals, another pose or a missing small prop does not matter. false if the key idea is missing, wrong, or cut off
- issue: short note on anything missing, wrong, cut off, ghosted, duplicated or anatomically broken; "" if fine
Be strict. Items:
{items}
Also give "artifacts": a list of {{"box_2d":..,"note":..}} for visible paste seams, ghost figures, half-erased figures, or readable modern text in the crop.
Return JSON {{"items":[{{"n":1,"found":..,"box_2d":..,"ok":..,"issue":..}}],"artifacts":[]}}"""
def ask(img, text):
    ok, b = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 92]); err = None
    for a in range(3):
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent", headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=120,
                json={"contents": [{"parts": [{"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(b).decode()}}, {"text": text}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0}})
            r.raise_for_status(); return json.loads(r.json()["candidates"][0]["content"]["parts"][-1]["text"])
        except Exception as e: err = e; time.sleep(5*(a+1))
    raise RuntimeError(str(err)[:300].split("key=")[0])
def run(country, master, out, names=()):
    M = cv2.imread(str(master))
    def one(r):
        x, y, w, h = r["box"]; k = min(1, 2600/w)
        d = ask(cv2.resize(M[y:y+h, x:x+w], None, fx=k, fy=k, interpolation=cv2.INTER_AREA), Q.format(items="\n".join(f"{i+1}. {s['proverb']}: {s['visual']}" for i, s in enumerate(r["items"]))))
        g = lambda b: [round(x+b[1]*w/1000), round(y+b[0]*h/1000), round((b[3]-b[1])*w/1000), round((b[2]-b[0])*h/1000)] if b else None
        res = [dict(region=r["name"], proverb=r["items"][t["n"]-1]["proverb"], found=bool(t.get("found")), ok=bool(t.get("ok")), issue=t.get("issue", ""), box=g(t.get("box_2d"))) for t in d["items"]]
        return res, [dict(region=r["name"], box=g(a.get("box_2d")), note=a.get("note")) for a in d.get("artifacts", [])]
    rs = [r for r in load(country) if not names or r["name"] in names]
    with ThreadPoolExecutor(10) as ex: got = list(ex.map(one, rs))
    best = {}                                     # a saying retried in a later layer counts once
    for i in (i for g in got for i in g[0]):
        o = best.get(i["proverb"])
        if not o or (i["found"], i["ok"]) >= (o["found"], o["ok"]): best[i["proverb"]] = i
    d = dict(items=list(best.values()), artifacts=[a for g in got for a in g[1]])
    json.dump(d, open(out, "w"), indent=1, ensure_ascii=False); return d
if __name__ == "__main__":
    d = run(*sys.argv[1:4], sys.argv[4:]); I = d["items"]
    print(len(I), "found", sum(i["found"] for i in I), "ok", sum(i["found"] and i["ok"] for i in I))
    for i in I:
        if not (i["found"] and i["ok"]): print(" MISS", i["region"], "|", i["proverb"], "|", i["issue"])
    for a in d["artifacts"]: print(" ART", a["region"], a["box"], a["note"])
