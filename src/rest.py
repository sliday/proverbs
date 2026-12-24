"""Write the sayings that are not yet well painted to pool_rest.txt. usage: rest.py <country> <pool> <located.json>"""
import json, sys
from nb3 import ROOT
c, pool, loc = sys.argv[1:4]; have = {i["proverb"] for i in json.load(open(loc))["items"] if i["found"] and i["ok"]}; D = ROOT/"countries"/c
L = [l for l in open(D/pool) if l[0] != "#" and l.count("|") > 1 and l.split("|")[1].strip() not in have]
(D/"pool_rest.txt").write_text("".join(L)); print(len(L), "left")
