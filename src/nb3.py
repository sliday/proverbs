"""Nano Banana 3 on Replicate: one call, saved to disk, cached, max 3 attempts."""
import base64, io, json, os, threading, time
from pathlib import Path
import requests
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
API = "https://api.replicate.com/v1"
PRICE = {"1K": .0336, "2K": .0504, "4K": .1134, "8K": .3402}
_lock = threading.Lock()

def _hdr():
    return {"Authorization": f"Bearer {os.environ['REPLICATE_API_TOKEN']}"}

def _upload(img):
    if isinstance(img, (str, Path)):
        img = Image.open(img)
    b = io.BytesIO(); img.convert("RGB").save(b, "JPEG", quality=94, subsampling=0)
    r = requests.post(f"{API}/files", headers=_hdr(), files={"content": ("in.jpg", b.getvalue(), "image/jpeg")}, timeout=180)
    r.raise_for_status()
    return r.json()["urls"]["get"]

def generate(out, prompt, images=(), resolution="4K", aspect="match_input_image", transparent=False, thinking="high"):
    out = Path(out)
    for e in (".jpg", ".png"):
        if out.with_suffix(e).exists():
            return out.with_suffix(e)
    inp = dict(prompt=prompt, resolution=resolution, aspect_ratio=aspect, thinking_level=thinking,
               output_format="png", transparent_background=transparent)
    if images:
        inp["image_input"] = [_upload(i) for i in images]
    err = None
    for attempt in range(3):
        try:
            r = requests.post(f"{API}/models/google/nano-banana-3/predictions", headers=_hdr(), json={"input": inp}, timeout=60)
            if r.status_code == 429:
                time.sleep(12 * (attempt + 1)); err = r.text; continue
            r.raise_for_status(); p = r.json(); t0 = time.time()
            while p["status"] not in ("succeeded", "failed", "canceled"):
                if time.time() - t0 > 540: raise TimeoutError(p["id"])
                time.sleep(3); p = requests.get(p["urls"]["get"], headers=_hdr(), timeout=60).json()
            if p["status"] == "succeeded":
                o = p["output"]; o = o[0] if isinstance(o, list) else o
                data = requests.get(o, headers=_hdr(), timeout=300).content
                out.parent.mkdir(parents=True, exist_ok=True); 
                if out.suffix == ".jpg": Image.open(io.BytesIO(data)).convert("RGB").save(out, "JPEG", quality=95, subsampling=0)
                else: out.write_bytes(data)
                with _lock, open(ROOT / "gen/log.jsonl", "a") as f:
                    f.write(json.dumps(dict(out=out.name, id=p["id"], res=resolution, usd=PRICE[resolution], s=round(time.time()-t0), prompt=prompt)) + "\n")
                return out
            err = p.get("error")
        except (requests.RequestException, TimeoutError) as e:
            err = e
    raise RuntimeError(f"{out.name}: {err}")
