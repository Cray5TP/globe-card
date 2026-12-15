"""Builds assets/before-after.png: the flat world map you start from vs. the frame globe_card.py renders for the same place.
Before: data/bm_world.jpg (NASA Blue Marble, in the repo) with Reykjavik marked. After: assets/src/reykjavik_final.jpg, the last frame of the
Reykjavik clip rendered by `python globe_card.py` (the render needs the satellite plates, which are downloaded on first run).
Run: python analysis/before_after.py"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
LAT, LON = 64.1466, -21.9426

def compose(before, after, cap_b, cap_a, out, W=1600, pad=30):
    """Two labelled panels (Before / After) with a wrapped caption under each, dark background."""
    pw = (W - 3 * pad) // 2
    f = lambda s: ImageFont.load_default(s)
    def wrap(t, font):
        lines, cur = [], ""
        for w in t.split():
            if font.getlength((cur + " " + w).strip()) > pw: lines.append(cur); cur = w
            else: cur = (cur + " " + w).strip()
        return "\n".join(lines + [cur])
    ims = []
    for im in (before, after):
        im = im.convert("RGB"); ims.append(im.resize((pw, round(im.height * pw / im.width)), Image.Resampling.LANCZOS))
    ph = max(i.height for i in ims)
    caps = [wrap(c, f(22)) for c in (cap_b, cap_a)]
    ch = max(c.count("\n") + 1 for c in caps) * 30
    can = Image.new("RGB", (W, pad + 56 + ph + 18 + ch + pad), (28, 30, 34)); d = ImageDraw.Draw(can)
    for i, (im, label, cap) in enumerate(zip(ims, ("Before", "After"), caps)):
        x = pad + i * (pw + pad)
        d.text((x, pad), label, font=f(34), fill=(240, 240, 240))
        can.paste(im, (x, pad + 56))
        d.multiline_text((x, pad + 56 + ph + 18), cap, font=f(22), fill=(175, 180, 190), spacing=6)
    can.save(out)


world = Image.open(ROOT / "data" / "bm_world.jpg").convert("RGB")
w, h = world.size
x, y = (LON + 180) / 360 * w, (90 - LAT) / 180 * h                    # equirectangular
d = ImageDraw.Draw(world)
r = w // 100
d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 60, 60), outline=(255, 255, 255), width=max(2, r // 4))
compose(world, Image.open(ROOT / "assets" / "src" / "reykjavik_final.jpg"),
        "Without the tool: a flat Blue Marble world map with the place marked by a dot.",
        "With globe_card.py: the camera has dropped from space to 65 km above Reykjavik, a pin stands on the spot and the name is on screen.",
        ROOT / "assets" / "before-after.png")
