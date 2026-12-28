"""Draws all pictures of the app into ../android/assets and ../android/res/drawable-nodpi. Needs Chrome and Pillow.
   python -X utf8 build_art.py [places, e.g. 026]"""
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw

import kit
import people
import places
import sprites

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "android", "assets")
RES = os.path.join(HERE, "..", "android", "res", "drawable-nodpi")
SHOW = os.path.join(HERE, "..", "..", "dist", "malaysia")
STAND, SIZE, FOOT = (850, 1095, 1335, 1555), (.86, .84, .75, .70), 925     # the same numbers as in Scene.java
TMP = tempfile.mkdtemp()


def cloud(k):
    e = ((90, 150, 60), (180, 110, 84), (300, 86, 82), (410, 120, 80), (520, 152, 58)) if k == 0 else ((110, 150, 62), (230, 120, 90), (360, 104, 74), (480, 150, 60))
    c = "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in e) + '<rect x="60" y="140" width="510" height="70" rx="35"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 230" width="640" height="230"><defs><linearGradient id="c" x1="0" y1="0" x2="0" y2="230" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff"/><stop offset=".6" stop-color="#fff"/><stop offset="1" stop-color="#f3dcee"/></linearGradient></defs><g fill="url(#c)">{c}</g></svg>', 640, 230


def make(job):
    name, (svg, w, h), size = job
    png = os.path.join(TMP, name + ".png")
    kit.render(svg, png, w, h)
    im = Image.open(png).convert("RGBA")
    if size:
        im = im.resize(size, Image.LANCZOS)
    im.save(os.path.join(OUT, name + ".webp"), quality=90, method=4)


def pic(name):
    return Image.open(os.path.join(OUT, name + ".webp")).convert("RGBA")


def paste(im, src, x, y, w=None, h=None):
    if w:
        src = src.resize((max(1, int(w)), max(1, int(h))), Image.LANCZOS)
    layer = Image.new("RGBA", im.size)
    layer.paste(src, (int(x), int(y)))
    im.alpha_composite(layer)


def scene(p, family=True):
    im = Image.new("RGBA", (2400, 1080))
    d = ImageDraw.Draw(im)
    for y in range(1080):
        t = min(1, y / 780)
        d.line((0, y, 2400, y), fill=(int(70 + 125 * t), int(160 + 74 * t), int(240 + 14 * t), 255))
    im.alpha_composite(pic(f"far_{p}"))
    im.alpha_composite(pic(f"mid_{p}"))
    if p == 4:
        paste(im, pic("ferris"), 1960 - 230, 590 - 230, 460, 460)
    if family:
        a = pic(f"family_{p}")
        C = people.CELL
        for i, (x, s) in enumerate(zip(STAND, SIZE)):
            n = people.NECK[people.WHO[i]]
            mood = 1 + (p + i) % 2
            for box, px, py, tx, ty in (((i * C, 0, i * C + C, C), 170, 330, x, FOOT), ((i * C, mood * C, i * C + C, mood * C + C), 170, 276, x, FOOT - (n - 6) * s),
                                        ((i * C, 4 * C, i * C + C, 4 * C + people.ARM), 170, 200, x + 38 * s, FOOT - (n - 24) * s)):
                c = a.crop(box)
                paste(im, c, tx - px * s, ty - py * s, c.width * s, c.height * s)
    paste(im, pic(f"near_{p}"), 0, 750)
    for x in (0, 1200):
        paste(im, pic("road"), x, 940)
    return im


def main():
    ids = [int(c) for c in sys.argv[1]] if len(sys.argv) > 1 else range(7)
    for d in (OUT, RES, SHOW):
        os.makedirs(d, exist_ok=True)
    jobs = []
    for p in ids:
        far, mid = places.picture(p, "far"), places.picture(p, "mid")
        jobs += [(f"far_{p}", (far.svg("day"), 2400, 1080), None), (f"mid_{p}", (mid.svg("day"), 2400, 1080), None), (f"glow_{p}", (mid.svg("lamp"), 2400, 1080), (1600, 720)),
                 (f"near_{p}", (places.near(p).svg("day", 2400, 330, 750), 2400, 330), None), (f"family_{p}", people.sheet(p, kit.COMMON), None)]
        if p in (4, 6):                                                       # the far picture has windows too
            jobs.append((f"farglow_{p}", (far.svg("lamp"), 2400, 1080), (1200, 540)))
    jobs += [(k, f(), None) for k, f in sprites.ALL.items()] + [("cloud_0", cloud(0), None), ("cloud_1", cloud(1), None), ("road", (places.road().svg("day", 1200, 170), 1200, 170), None)]
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(make, jobs))
    small = []
    for p in range(7):
        im = scene(p)
        im.crop((240, 0, 2160, 1080)).convert("RGB").save(os.path.join(OUT, f"still_{p}.webp"), quality=86)
        small.append(im.crop((240, 0, 2160, 1080)).convert("RGB").resize((960, 540), Image.LANCZOS))
    sheet = Image.new("RGB", (1920, 2160))
    for k, i in enumerate(small):
        sheet.paste(i, (k % 2 * 960, k // 2 * 540))
    icon = scene(6, False)
    car = pic("car")
    paste(icon, pic("wheel"), 1200 + (248 - 575) * .62 - 56, 940 - (540 - 456) * .62 - 56, 112, 112)
    paste(icon, car, 1200 - 575 * .62, 940 - 540 * .62, 1150 * .62, 540 * .62)
    for x in (248, 904):
        paste(icon, pic("wheel"), 1200 + (x - 575) * .62 - 56, 940 - (540 - 456) * .62 - 56, 112, 112)
    icon = icon.crop((770, 140, 1630, 1000)).resize((432, 432), Image.LANCZOS)
    mask = Image.new("L", (1728, 1728))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 1727, 1727), 380, fill=255)
    icon.putalpha(mask.resize((432, 432), Image.LANCZOS))
    icon.save(os.path.join(RES, "icon.png"))
    small[6].resize((480, 270), Image.LANCZOS).save(os.path.join(RES, "thumb.jpg"), quality=88)
    icon = icon.convert("RGBA")
    sheet.paste(icon, (1000, 1650), icon)
    sheet.save(os.path.join(SHOW, "places.jpg"), quality=88)


if __name__ == "__main__":
    main()
