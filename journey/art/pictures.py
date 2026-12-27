"""Turns the renders and the painted family into the textures of the app.

Usage: pictures.py WORKDIR RENDERDIR ASSETDIR [family | crest | 0..4 [far | mid | near]]
WORKDIR: p_*.npy, p_*.pkl (people.py), car.png wheel.png bits.png (sprites.py), paprika.onnx (conv.py)
"""
import pickle
import sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

W, R, A = (Path(p) for p in sys.argv[1:4])
what = sys.argv[4] if len(sys.argv) > 4 else ""
A.mkdir(parents=True, exist_ok=True)
NEAR = 1080 - 330                                             # first row of the near layer that is kept


def lab(x):
    return cv2.cvtColor(x.astype("f"), cv2.COLOR_RGB2LAB)


def rgb(x):
    return cv2.cvtColor(x.astype("f"), cv2.COLOR_LAB2RGB).clip(0, 1)


def paint(im, net):
    """anime background look: shapes and light of the render, brush work of the network"""
    h, w = im.shape[:2]
    x = np.pad(im * 2 - 1, ((0, -h % 4), (0, -w % 4), (0, 0)), "edge").astype("f")
    y = (net.run(None, {"x": x.transpose(2, 0, 1)[None]})[0][0].transpose(1, 2, 0)[:h, :w].clip(-1, 1) + 1) / 2
    a, b = lab(im), lab(y)
    L = a[..., 0] * .5 + b[..., 0] * .5
    L = 50 + (L - 50) * 1.06 + 1.5
    ab = a[..., 1:] * .92 + b[..., 1:] * .22
    return rgb(np.dstack([L, ab]))


def save(name, a, q):
    Image.fromarray((a.clip(0, 1) * 255).round().astype("u1")).save(A / name, quality=q, method=6, alpha_quality=92)
    print(name, a.shape, (A / name).stat().st_size // 1024, "KB", flush=True)


def edge(w, part=.14):
    """0 at the left and right end, 1 inside"""
    e = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * part), 0, 1)
    return (e * e * (3 - 2 * e)).astype("f")


def near_colour(y, p):
    """bright snow with a soft blue foot; the same at both ends of every place, so that no seam is seen"""
    h, w = y.shape[:2]
    v = np.linspace(0, 1, h)[:, None, None]
    snow = np.array([.965, .975, 1.0]) * (1 - v) + np.array([.80, .87, .97]) * v
    L = cv2.cvtColor(y.astype("f"), cv2.COLOR_RGB2GRAY)
    soft = cv2.GaussianBlur(L, (0, 0), 60)
    detail = np.clip((L - soft) * 1.5, -.12, .08)[..., None]
    foot = np.clip((v - .72) / .24, 0, 1)                      # plain at the bottom: portrait screens go on from there
    k = edge(w)[None, :, None] * (1 - foot * foot * (3 - 2 * foot))
    return np.clip(snow + detail * k + (np.clip(soft[..., None] - soft.mean(), -.08, .08) * k), 0, 1).astype("f")


def places(numbers):
    o = ort.SessionOptions()
    o.intra_op_num_threads = 4
    o.enable_cpu_mem_arena = False
    net = ort.InferenceSession(str(W / "paprika.onnx"), o)
    for p in numbers:
        for layer in sys.argv[5:] or ("far", "mid", "near"):
            f = R / f"{p}_{layer}_day.png"
            im = np.asarray(Image.open(f)).astype("f") / 255
            c, al = im[..., :3], im[..., 3:]
            if layer == "far":                                # the ground under the middle layer lies in its shadow
                dark = np.zeros(c.shape[:2], bool)
                dark[660:] = c[660:].mean(-1) < .72
                c = np.where(dark[..., None], np.array([.86, .90, .97], "f"), c)
            back = np.array([.70, .83, .97], "f")
            y = paint(c * al + back * (1 - al), net)
            if layer == "far":
                w = im.shape[1]
                e = np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * .16)
                al = al * np.clip(e, 0, 1)[None, :, None] ** 1.5
                y, al = (cv2.resize(v, (1600, 720), interpolation=cv2.INTER_AREA) for v in (y, al[..., 0]))
                al = al[..., None]
            if layer == "near":
                y, al = y[NEAR:], al[NEAR:]
                y, al = (cv2.resize(v, (1600, 330), interpolation=cv2.INTER_AREA) for v in (y, al[..., 0]))
                al = al[..., None]
                y = near_colour(y, p)
            save(f"{layer}_{p}.webp", np.dstack([y, al]), 88 if layer == "mid" else 84)
        for layer in ("mid", "near"):
            f = R / f"{p}_{layer}_glow.png"
            if not f.exists():
                continue
            im = np.asarray(Image.open(f)).astype("f") / 255
            c = im[..., :3] * im[..., 3:]
            c = cv2.GaussianBlur(c, (0, 0), .8) if layer == "mid" else cv2.GaussianBlur(c, (0, 0), 4)
            bloom = cv2.GaussianBlur(np.clip(c - .55, 0, 1), (0, 0), 14) * .55 + cv2.GaussianBlur(np.clip(c - .6, 0, 1), (0, 0), 40) * .35 if layer == "mid" else 0
            c = np.clip(c + bloom, 0, 1)
            if layer == "near":
                c = c[int(NEAR * .25):]
                c = c * edge(c.shape[1])[None, :, None] * np.clip((1 - np.linspace(0, 1, c.shape[0])) * 2.6, 0, 1)[:, None, None]
            save(f"mid_glow_{p}.webp" if layer == "mid" else f"near_glow_{p}.webp", c, 82)


def crest():
    """height of the snow in front, 65 points for each place, as rows of the 1080 px picture"""
    out = []
    for p in range(5):
        a = np.asarray(Image.open(A / f"near_{p}.webp"))[..., 3]
        top = cv2.GaussianBlur(NEAR + (a > 127).argmax(0).astype("f")[None] * 330 / a.shape[0], (0, 0), 9)[0]
        out.append(" ".join(f"{v:.0f}" for v in top[np.linspace(0, a.shape[1] - 1, 65).round().astype(int)]))
    (A / "crest.txt").write_text("\n".join(out) + "\n")


def family():
    lines, x, y, row = [], 0, 0, 0
    sheet = np.zeros((1024, 1024, 4), "f")

    def sprite(place, name, a, faces, x0=0):
        nonlocal x, y, row
        save(f"{name}.webp", a, 93)
        lines.append(f"sprite {place} {name} {a.shape[1]} {a.shape[0]}")
        for f in faces:
            px, py = f["x"] - x0, f["y"]
            for i, pat in enumerate(f["pat"]):
                h, w = pat.shape[:2]
                if x + w + 2 > 1024:
                    x, y, row = 0, y + row + 2, 0
                sheet[y:y + h, x:x + w] = pat
                if i == 0:
                    first = (x, y)
                else:
                    lines.append(f"face {f['who']} {f['cx'] - x0:.1f} {f['cy']:.1f} {f['fh']:.1f} {px} {py} {w} {h} {first[0]} {first[1]} {x} {y}")
                x, row = x + w + 2, max(row, h)
    for place, k in enumerate("abcde"):
        a = np.load(W / f"p_{k}.npy")
        F = pickle.load(open(W / f"p_{k}.pkl", "rb"))
        if k == "b":                                          # two pairs, one on each side
            cut = int(np.argmin(a[..., 3].sum(0)[350:650]) + 350)
            col = np.where(a[..., 3].max(0) > .02)[0]
            l0, l1, r0 = col.min(), col[col < cut].max() + 1, col[col > cut].min()
            sprite(place, "family_1a", a[:, l0:l1], [f for f in F if f["cx"] < cut], l0)
            e = a[:, col.max() - 40:col.max() + 1, 3]                      # the photo ends at her glove: round it off
            r = np.where(e[:450, -4] > .5)[0]
            yy, xx = np.mgrid[0:e.shape[0], 0:41].astype("f")
            rx, ry, cy = 24, (r.max() - r.min()) / 2 + 3, (r.max() + r.min()) / 2
            out = np.where(np.abs(yy - cy) < 60, np.hypot(np.maximum(xx - (40 - rx), 0) / rx, (yy - cy) / ry), 0)
            e *= np.where(xx > 40 - rx, np.clip((1 - out) * ry / 1.5 + .5, 0, 1), 1)
            print("glove", r.min(), r.max())
            a = a[:, :col.max() + 1]
            sprite(place, "family_1b", a[:, r0:], [f for f in F if f["cx"] > cut], r0)
        else:
            sprite(place, f"family_{place}", a, F)
    save("eyes.webp", sheet[:(y + row + 15) // 16 * 16], 95)
    lines.append(f"eyes 1024 {(y + row + 15) // 16 * 16}")
    (A / "family.txt").write_text("\n".join(lines) + "\n")
    for n in ("car", "wheel", "bits"):
        im = Image.open(W / f"{n}.png").convert("RGBA")
        im.save(A / f"{n}.webp", quality=93, method=6)
    # two soft painted clouds
    rng = np.random.default_rng(4)
    for i in range(2):
        h, w = 260, 720
        yy, xx = np.mgrid[0:h, 0:w].astype("f")
        d, n = np.zeros((h, w), "f"), np.zeros((h, w), "f")
        for _ in range(46):
            q = rng.normal(0, .23)
            r = max(18, 78 * np.exp(-(q / .26) ** 2) * rng.uniform(.6, 1.1))
            cx, cy = w * (.5 + np.clip(q, -.40, .40)), h * .78 - r * rng.uniform(.4, 1.25) * np.exp(-(q / .3) ** 2)
            t = 1 - ((xx - cx) ** 2 + (yy - cy) ** 2) / r ** 2
            hit = np.clip(t * 3, 0, 1)
            shade = np.clip(.62 - ((yy - cy) * .8 + (xx - cx) * .25) / r * .5, 0, 1)
            n = np.where(hit > 0, n * (1 - hit) + shade * hit, n)
            d = np.maximum(d, hit)
        base = 1 / (1 + np.exp((yy - h * .76) / 5))
        d = cv2.GaussianBlur(d * base, (0, 0), 2.2)
        n = cv2.GaussianBlur(n, (0, 0), 2.5)
        c = np.array([.74, .80, .93]) * (1 - n[..., None]) + np.array([1, 1, 1]) * n[..., None]
        save(f"cloud_{i}.webp", np.dstack([c, d * .96]), 86)


if what != "family" and what != "crest":
    places([int(what)] if what else range(5))
if what in ("", "crest"):
    crest()
if what in ("", "family"):
    family()
