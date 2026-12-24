"""Cost per country at list price. usage: cost.py <since ISO time>
The local log knows prompt and size. Replicate's own list adds runs that were stopped before they were logged, but it forgets the prompt after an hour: those count as 4K, "not logged"."""
import collections, json, os, re, sys, requests
from nb3 import PRICE, ROOT
NAMES = {"England": "tudor england|english village|england", "Poland": "polish|poland", "Ukraine": "ukrain", "United States": "american|united states", "France": "burgund|french|france", "Germany": "german", "Italy": "italian|italy|tuscan",
         "Spain": "spanish|spain|la mancha|castil", "Portugal": "portug", "Netherlands": "dutch|holland|netherlands", "China": "chinese|china", "Japan": "japan|edo-period"}
def country(t):
    """The country named first; the opening words of a prompt describe the place, later ones say what it must not look like."""
    hit = [(m.start(), c) for c, r in NAMES.items() if (m := re.search(r, t))]
    return min(hit)[1] if hit else "Flemish test"
since = sys.argv[1]; H = {"Authorization": f"Bearer {os.environ['REPLICATE_API_TOKEN']}"}
u = "https://api.replicate.com/v1/predictions"; T = collections.defaultdict(lambda: [0, 0.]); st = collections.Counter()
def add(c, res): k = "stage" if res == "8K" else "scenes"; T[c, k][0] += 1; T[c, k][1] += PRICE[res]
LOG = {l["id"]: l for l in map(json.loads, open(ROOT/"gen/log.jsonl"))}
for l in LOG.values(): add(country(l["prompt"].lower()), l["res"])
while u:
    d = requests.get(u, headers=H, timeout=60).json(); stop = False
    for p in d["results"]:
        if p["created_at"] < since: stop = True; break
        if p.get("model") != "google/nano-banana-3": continue
        st[p["status"]] += 1
        if p["status"] == "succeeded" and p["id"] not in LOG:
            i = p.get("input") or {}; add(country(i["prompt"].lower()) if i.get("prompt") else "Not logged", i.get("resolution", "4K"))
    u = None if stop else d.get("next")
tot = collections.Counter()
for (c, k), (n, usd) in sorted(T.items()): print(f"{c:13} {k:7} {n:4} images  ${usd:.2f}"); tot[c] += usd
for c, v in tot.items(): print(f"{c:13} TOTAL ${v:.2f}")
print("ALL", round(sum(tot.values()), 2), dict(st))
