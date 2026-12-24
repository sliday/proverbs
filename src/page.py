"""Write index.html and the judge data of every country that has a painting. usage: page.py"""
import json
from nb3 import ROOT
from build import load
ORIGIN = "https://sliday-proverbs.vercel.app"
def main():
    A = [(p.parent.name, json.load(open(p))) for p in ROOT.glob("countries/*/site.json") if (ROOT/"site"/p.parent.name/"scenes.js").exists()]
    A.sort(key=lambda a: a[1]["order"]); games = json.load(open(ROOT/"src/game.json"))
    for c, cfg in A:
        S = ROOT/"site"/c; scenes = json.loads((S/"scenes.js").read_text()[len("window.PAINTING="):-1])["scenes"]; n = str(len(scenes)); game = games[c]
        vis = {s["proverb"]: s["visual"] for r in load(c) for s in r["items"]}
        (ROOT/f"site/api/_data/{c}.json").write_text(json.dumps(dict(lang=cfg["lang"], title=cfg["title"], game=game, scenes={o["id"]: dict(p=o["p"], m=o["m"], v=vis.get(o["p"], "")) for o in scenes}), ensure_ascii=False))
        ui = {**cfg["ui"], **game, "howto": game["howto"].replace("{n}", n)}
        nav = "" if len(A) < 2 else "".join(f'<a href="/{k}/" lang="{j["lang"]}"{" aria-current=page" if k == c else ""}>{j["name"]}</a>' for k, j in A)
        h = (ROOT/"src/page.html").read_text()
        for k, v in {**cfg, **ui, "countries": nav, "count": n, "code": c, "origin": ORIGIN, "ui_json": json.dumps(ui, ensure_ascii=False)}.items():
            if isinstance(v, str): h = h.replace("{{"+k+"}}", v)
        (S/"index.html").write_text(h); print(c, n, "scenes", "UNFILLED" if "{{" in h else "")
if __name__ == "__main__": main()
