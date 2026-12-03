"""Make responsive web images from assets/ into img/ (run before build.py).

For every source image it writes each width in AVIF and WebP, never upscaling.
  assets/p/<ASIN>-<n>.jpg   -> img/p/<ASIN>-<n>-<w>.{avif,webp}   widths 320, 640, 1000
  assets/brand/*, assets/oa/* -> img/<group>/<name>-<w>.{avif,webp} widths 480, 960, 1600
Writes img/manifest.json: {"p/B0..-0": {"w": [..], "ratio": h/w, "lqip": "data:..."}}
Skips work when the output is newer than the source.
"""
import json, base64, io
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "assets", ROOT / "img"
SETS = {"p": [320, 640, 1000], "brand": [480, 960, 1600], "oa": [480, 960, 1600], "blog": [480, 960, 1600]}

def lqip(im):
    t = im.copy(); t.thumbnail((24, 24))
    b = io.BytesIO(); t.save(b, "WEBP", quality=40)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()

def main():
    # keep entries whose sources are not in this checkout (large originals live on Drive; their web sizes are in img/)
    mf = OUT / "manifest.json"
    man = json.loads(mf.read_text(encoding="utf-8")) if mf.exists() else {}
    for group, widths in SETS.items():
        for f in sorted((SRC / group).glob("*")):
            if f.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
                continue
            key = f"{group}/{f.stem}"
            im = Image.open(f)
            alpha = im.mode in ("RGBA", "LA") or "transparency" in im.info
            im = im.convert("RGBA" if alpha else "RGB")
            done = []
            for w in widths:
                if w > im.width and done:
                    continue
                ww = min(w, im.width)
                for ext, opts in (("avif", {"quality": 52}), ("webp", {"quality": 78, "method": 6})):
                    dst = OUT / group / f"{f.stem}-{ww}.{ext}"
                    if not dst.exists() or dst.stat().st_mtime < f.stat().st_mtime:
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        r = im.resize((ww, round(im.height * ww / im.width)), Image.LANCZOS) if ww != im.width else im
                        r.save(dst, ext.upper(), **opts)
                done.append(ww)
            man[key] = {"w": done, "ratio": round(im.height / im.width, 4), "lqip": lqip(im.convert("RGB"))}
    (OUT / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    print(f"{len(man)} images")

if __name__ == "__main__":
    main()
