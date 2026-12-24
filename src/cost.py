"""Cost per country from Replicate's own prediction list (covers stopped runs too). usage: cost.py <since ISO time>"""
import collections, os, re, sys, requests
from nb3 import PRICE
NAMES = {"England": "tudor england|english village|england", "Poland": "polish|poland", "Ukraine": "ukrain", "United States": "american|united states", "France": "burgund|french|france", "Germany": "german", "Italy": "italian|italy|tuscan",
         "Spain": "spanish|spain|la mancha|castil", "Portugal": "portug", "Netherlands": "dutch|holland|netherlands"}
def country(t):
    """The country named first; the opening words of a prompt describe the place, later ones say what it must not look like."""
    hit = [(m.start(), c) for c, r in NAMES.items() if (m := re.search(r, t))]
    return min(hit)[1] if hit else "Flemish test"
since = sys.argv[1]; H = {"Authorization": f"Bearer {os.environ['REPLICATE_API_TOKEN']}"}
u = "https://api.replicate.com/v1/predictions"; T = collections.defaultdict(lambda: [0, 0.]); st = collections.Counter()
while u:
    d = requests.get(u, headers=H, timeout=60).json(); stop = False
    for p in d["results"]:
        if p["created_at"] < since: stop = True; break
        if p.get("model") != "google/nano-banana-3": continue
        i = p["input"]; st[p["status"]] += 1
        if p["status"] != "succeeded": continue
        res = i.get("resolution", "1K"); k = "stage" if res == "8K" else "scenes"; c = country(i.get("prompt", "").lower()); T[c, k][0] += 1; T[c, k][1] += PRICE[res]
    u = None if stop else d.get("next")
tot = collections.Counter()
for (c, k), (n, usd) in sorted(T.items()): print(f"{c:13} {k:7} {n:4} images  ${usd:.2f}"); tot[c] += usd
for c, v in tot.items(): print(f"{c:13} TOTAL ${v:.2f}")
print("ALL", round(sum(tot.values()), 2), dict(st))
