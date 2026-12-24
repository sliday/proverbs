"""Mend one spot of a finished painting. usage: repair.py <country> <layer> <name> <x> <y> <w> "<what to mend>"   (pixels, 4:3 crop)
Writes the mended painting over gen/<country>/L<layer>.jpg."""
import sys
import cv2
from PIL import Image
from build import merge, save, ROOT
from nb3 import generate
c, layer, name, x, y, w, what = sys.argv[1:8]; x, y, w = int(x), int(y), int(w); h = w*3//4
f = ROOT/"gen"/c/f"L{layer}.jpg"; M = cv2.imread(str(f)); crop = M[y:y+h, x:x+w].copy()
im = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
p = f"This is a part of a big painting with a fault. {what} Keep every person, animal, object, colour, brush stroke and the framing of the rest exactly as it is, at the same place and size. Return the whole picture, mended."
out, info = merge(crop, cv2.imread(str(generate(ROOT/"gen"/c/f"fix_{name}.jpg", p, [im], "2K", "4:3"))))
M[y:y+h, x:x+w] = out; save(f, M); print(name, info)
