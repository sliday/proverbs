"""Empty stage for one country, from countries/<c>/stage.txt and ref/<c>/*.jpg. usage: stage.py <country> [count=2]"""
import sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from nb3 import generate, ROOT
c, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2
P = (ROOT/"countries"/c/"stage.txt").read_text()
R = [Image.open(p).convert("RGB") for p in sorted((ROOT/"ref"/c).glob("*.jpg"))[:3]]
for r in R: r.thumbnail((2400, 2400))
with ThreadPoolExecutor(n) as ex:
    for i, f in enumerate([ex.submit(generate, ROOT/f"gen/{c}/stage_{i}.png", P, R, "8K", "4:3") for i in range(n)]):
        try:
            p = f.result(); im = Image.open(p).convert("RGB"); im.thumbnail((1500, 1500)); im.save(p.with_suffix(".jpg")); print(p.with_suffix(".jpg"))
        except Exception as e: print("ERR", e)
