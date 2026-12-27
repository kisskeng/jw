"""Turns the renders into the textures of the app.

Usage: pictures.py FRIENDDIR PROPDIR PLACEDIR ASSETDIR [GIRL.npy GIRL.pkl] -- friends | props | crest | 0..4 ...
  FRIENDDIR/NAME-POSE/{open,shut,joy}.png (friends.py)   PROPDIR/*.png (props.py)   PLACEDIR/P_LAYER_PASS.png (places.py)
  GIRL: a private painted figure with her eye patches; left out when not given
"""
import math
import pickle
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

cutat = sys.argv.index("--")
args, jobs = sys.argv[1:cutat], sys.argv[cutat + 1:]
F, P, R, A = (Path(p) for p in args[:4])
GIRL = args[4:6]
A.mkdir(parents=True, exist_ok=True)
NAMES = ("plumi", "berry", "nimbus", "minty", "maple")
POSES = ("wave", "cheer", "sit", "dance")
YAW = dict(wave=-13, cheer=0, sit=14, dance=10, ride=-27)
UNIT, HEAD = 640 / 4.18, 2.088                                 # pixels of one unit, middle of the head (see chibi() in friends.py)
NEAR = 1080 - 330


def load(f):
    return np.asarray(Image.open(f).convert("RGBA")).astype("f") / 255


def save(name, a, q):
    Image.fromarray((a.clip(0, 1) * 255).round().astype("u1")).save(A / name, quality=q, method=6, alpha_quality=95)
    print(name, a.shape, (A / name).stat().st_size // 1024, "KB", flush=True)


def small(a, w, h):
    """scales with premultiplied colour, so that no dark edge appears"""
    p = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]])
    p = cv2.resize(p, (w, h), interpolation=cv2.INTER_AREA)
    return np.dstack([p[..., :3] / np.maximum(p[..., 3:], 1e-4), p[..., 3]]).clip(0, 1)


def over(a, b, x, y):
    """puts b on a"""
    h, w = b.shape[:2]
    t = a[y:y + h, x:x + w]
    al = b[..., 3:] + t[..., 3:] * (1 - b[..., 3:])
    t[..., :3] = (b[..., :3] * b[..., 3:] + t[..., :3] * t[..., 3:] * (1 - b[..., 3:])) / np.maximum(al, 1e-5)
    t[..., 3:] = al


def feather(h, w, r=.10):
    x, y = np.linspace(-1, 1, w)[None], np.linspace(-1, 1, h)[:, None]
    k = np.clip((1 - np.maximum(np.abs(x), np.abs(y))) / r, 0, 1)
    return (k * k * (3 - 2 * k)).astype("f")


def friends():
    lines, sheet, cur = [], np.zeros((2048, 1024, 4), "f"), [0, 0, 0]

    def place(pat):
        h, w = pat.shape[:2]
        if cur[0] + w + 2 > 1024:
            cur[:] = [0, cur[1] + cur[2] + 2, 0]
        x, y = cur[0], cur[1]
        sheet[y:y + h, x:x + w] = pat
        cur[0], cur[2] = x + w + 2, max(cur[2], h)
        return x, y

    def face(who, pose, k=1.0, ox=0.0, oy=0.0):
        """one face line; the picture was scaled by k and moved by ox, oy"""
        a = math.radians(YAW[pose])
        cx, cy = 2.0 * UNIT - .95 * UNIT * math.sin(a), (4.02 - HEAD) * UNIT
        x0, x1, y0, y1 = int(cx - 1.22 * UNIT), int(cx + 1.22 * UNIT), int(cy - .22 * UNIT), int(cy + .72 * UNIT)
        at = []
        for e in ("shut", "joy"):
            im = load(F / f"{who}-{pose}" / f"{e}.png")[y0:y1, x0:x1].copy()
            im[..., 3] *= feather(y1 - y0, x1 - x0)
            at.append(place(small(im, round((x1 - x0) * .62), round((y1 - y0) * .62))))
        w, h = round((x1 - x0) * .62), round((y1 - y0) * .62)
        mid = cx + .55 * UNIT * math.sin(a)
        return (f"face {who} {ox + mid * k:.1f} {oy + cy * k:.1f} {1.5 * UNIT * k:.1f} {ox + x0 * k:.1f} {oy + y0 * k:.1f} {(x1 - x0) * k:.1f} {(y1 - y0) * k:.1f}"
                f" {at[0][0]} {at[0][1]} {at[1][0]} {at[1][1]} {w} {h}")
    for pose in POSES + ("ride",):
        for who in NAMES:
            a = load(F / f"{who}-{pose}" / "open.png")
            k = 1 if pose != "ride" else .62
            if k != 1:
                a = small(a, round(a.shape[1] * k), round(a.shape[0] * k))
            save(f"{who}_{pose}.webp", a, 92)
            lines += [f"sprite {who}_{pose} {a.shape[1]} {a.shape[0]}", face(who, pose, k)]
    # everybody on the cloud, looking down the hill to the left
    k, sled = .60, load(P / "sled.png")[:, ::-1]
    big = np.zeros((560, sled.shape[1], 4), "f")
    faces = []
    for i, who in enumerate(("maple", "nimbus", "plumi", "minty", "berry")):
        a = load(F / f"{who}-sit" / "open.png")
        a = small(a, round(a.shape[1] * k), round(a.shape[0] * k))
        x, y = 20 + i * 208, 560 - 62 - a.shape[0] + (8 if i % 2 else 0)
        over(big, a, x, y)
        faces.append(face(who, "sit", k, x, y))
    over(big, sled, 0, 560 - sled.shape[0])
    save("sled.webp", big, 92)
    lines += [f"sprite sled {big.shape[1]} 560"] + faces
    if GIRL:
        a = np.load(GIRL[0]).astype("f")
        f = next(f for f in pickle.load(open(GIRL[1], "rb")) if f["who"] == "girl")
        x0, y0 = 40, 300
        a = a[y0:, x0:380].copy()
        c, yy, xx = a[..., :3], *np.mgrid[0:a.shape[0], 0:a.shape[1]]
        red = (c[..., 0] > .42) & (c[..., 1] < .33)
        glove = (c.max(-1) < .30) & (xx < 303) & (yy > 60)
        other = (xx > 236) & (yy < 140) & ~red & ~glove               # her mother's sleeve and hair in the photo
        m = ((a[..., 3] > .5) & ~other).astype("u1")
        n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), "u1")))
        big1 = (lab == 1 + st[1:, 4].argmax()).astype("f")
        a[..., 3] *= np.clip(cv2.GaussianBlur(cv2.dilate(big1, np.ones((3, 3))), (0, 0), .8) * 1.4 - .2, 0, 1)
        r = np.where(a[..., 3].max(1) > .1)[0]
        a = a[:r.max() + 4]
        a = a[r.min():]
        y0 += r.min()
        pats = [np.asarray(p, "f") for p in f["pat"]]
        h, w = pats[0].shape[:2]
        at = [place(p) for p in pats]
        row = f"{f['x']} {f['y']}"

        def line(ox, oy):
            return f"face girl {f['cx'] - ox:.1f} {f['cy'] - oy:.1f} {f['fh']:.1f} {f['x'] - ox} {f['y'] - oy} {w} {h} {at[0][0]} {at[0][1]} {at[1][0]} {at[1][1]} {w} {h}"
        save("girl.webp", a, 93)
        lines += [f"sprite girl {a.shape[1]} {a.shape[0]}", line(x0, y0)]
        half = a[:330]                                                  # the part of her that is seen in the car
        save("girl_ride.webp", half, 93)
        lines += [f"sprite girl_ride {half.shape[1]} 330", line(x0, y0)]
    top = (cur[1] + cur[2] + 15) // 16 * 16
    save("eyes.webp", sheet[:top], 94)
    (A / "friends.txt").write_text("\n".join(lines + [f"eyes 1024 {top}"]) + "\n")


def edge(w, part=.10):
    e = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * part), 0, 1)
    return (e * e * (3 - 2 * e)).astype("f")


def place(p):
    for layer in ("far", "mid", "near"):
        im = load(R / f"{p}_{layer}_day.png")
        if layer == "mid":
            c = im[..., :3]
            g = c.mean(-1, keepdims=True)
            im[..., :3] = np.clip(g + (c - g) * 1.16, 0, 1) ** 1.06          # a little richer
        if layer == "far":
            w = im.shape[1]
            im[..., 3] *= np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * .16), 0, 1)[None] ** 1.5
            im = small(im, 1600, 720)
        if layer == "near":                                                    # the same icing at both ends of every place, so that no seam is seen
            im = small(im[NEAR:], 1600, 330)
            v = np.linspace(0, 1, 330)[:, None, None]
            base = np.array([.995, .855, .905]) * (1 - v) + np.array([.985, .765, .85]) * v
            foot = np.clip((v - .72) / .24, 0, 1)                              # plain at the bottom: portrait screens go on from there
            k = edge(1600)[None, :, None] * (1 - foot * foot * (3 - 2 * foot))
            c = im[..., :3]
            soft = cv2.GaussianBlur(c, (0, 0), 45)
            im[..., :3] = base + np.clip((c - soft) * 1.1, -.30, .06) * k + np.clip(soft.mean(-1, keepdims=True) - soft.mean(), -.08, .02) * k
        save(f"{layer}_{p}.webp", im, 90 if layer == "mid" else 86)
    for layer in ("mid", "near"):
        im = load(R / f"{p}_{layer}_glow.png")
        c = im[..., :3] * im[..., 3:]
        if layer == "mid":
            c = cv2.GaussianBlur(c, (0, 0), .8)
            bloom = cv2.GaussianBlur(np.clip(c - .55, 0, 1), (0, 0), 14) * .55 + cv2.GaussianBlur(np.clip(c - .6, 0, 1), (0, 0), 40) * .35
            g = c.mean(-1, keepdims=True)
            c = np.clip(g + (c - g) * 1.3, 0, 1) + bloom * (.25 if p in (1, 3) else 1)          # the rainbows keep their colours
        else:
            c = cv2.GaussianBlur(c, (0, 0), 4)[int(NEAR * .25):]
            c = c * edge(c.shape[1])[None, :, None] * np.clip((1 - np.linspace(0, 1, c.shape[0])) * 2.6, 0, 1)[:, None, None]
        save(f"{layer}_glow_{p}.webp", c, 82)


def crest():
    """height of the icing in front, 65 points for each place, as rows of the 1080 px picture"""
    out = []
    for p in range(5):
        a = np.asarray(Image.open(A / f"near_{p}.webp"))[..., 3]
        top = cv2.GaussianBlur(NEAR + (a > 127).argmax(0).astype("f")[None] * 330 / a.shape[0], (0, 0), 9)[0]
        out.append(" ".join(f"{v:.0f}" for v in top[np.linspace(0, a.shape[1] - 1, 65).round().astype(int)]))
    (A / "crest.txt").write_text("\n".join(out) + "\n")


def bits():
    """1024x512: balloon, train; heart, petal, sparkle, soft dot, puff; note, strawberry, star, bell, leaf"""
    pf = "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in ((0, 0, 34), (-28, 10, 24), (28, 10, 24), (-12, -20, 22), (16, -18, 20)))
    st = " ".join(f"{(56 if i % 2 == 0 else 27) * math.sin(math.pi * i / 5):.1f},{-(56 if i % 2 == 0 else 27) * math.cos(math.pi * i / 5):.1f}" for i in range(10))
    seeds = "".join(f'<ellipse cx="{x}" cy="{y}" rx="3.4" ry="5" fill="#ffe08a"/>' for x, y in ((-20, -8), (0, -4), (20, -8), (-12, 12), (12, 12), (0, 28)))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 512" width="1024" height="512"><defs>
    <radialGradient id="d"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="#fff" stop-opacity=".62"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
    <radialGradient id="r" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#ff9db4"/><stop offset="1" stop-color="#ff4f7c"/></radialGradient>
    <radialGradient id="b" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#ff7d8c"/><stop offset="1" stop-color="#ee2747"/></radialGradient>
    <radialGradient id="g" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#ffe9a0"/><stop offset="1" stop-color="#f7a928"/></radialGradient>
    <linearGradient id="p" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#ffb7d0"/></linearGradient>
    <filter id="f" x="-.3" y="-.3" width="1.6" height="1.6"><feGaussianBlur stdDeviation="6"/></filter></defs>
    <g transform="translate(330 170)"><path d="M0 44 C-70 -4 -44 -52 -16 -46 Q-4 -44 0 -28 Q4 -44 16 -46 C44 -52 70 -4 0 44 Z" fill="url(#r)" stroke="#fff" stroke-width="6"/><path d="M-30 -18 q4 -14 16 -14" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" opacity=".85"/></g>
    <g transform="translate(460 170)"><path d="M0 50 C-46 18 -40 -40 -10 -50 L0 -38 L10 -50 C40 -40 46 18 0 50 Z" fill="url(#p)"/><path d="M0 40 V-24" stroke="#ff9cbf" stroke-width="3" opacity=".6"/></g>
    <g transform="translate(590 170)"><path d="M0 -58 Q5 -5 58 0 Q5 5 0 58 Q-5 5 -58 0 Q-5 -5 0 -58 Z" fill="#fff"/></g>
    <circle cx="720" cy="170" r="60" fill="url(#d)"/>
    <g transform="translate(850 175)" fill="#fff" filter="url(#f)">{pf}</g>
    <g transform="translate(330 310)"><path d="M-16 34 V-40 L34 -50 V22" fill="none" stroke="#fff" stroke-width="17" stroke-linejoin="round"/><ellipse cx="-28" cy="34" rx="22" ry="17" fill="#fff"/><ellipse cx="22" cy="22" rx="22" ry="17" fill="#fff"/><path d="M-16 34 V-40 L34 -50 V22" fill="none" stroke="#a07bf0" stroke-width="9" stroke-linejoin="round"/><ellipse cx="-28" cy="34" rx="16" ry="11" fill="#a07bf0"/><ellipse cx="22" cy="22" rx="16" ry="11" fill="#a07bf0"/></g>
    <g transform="translate(470 310)"><path d="M0 52 C-34 40 -50 2 -40 -18 C-30 -34 30 -34 40 -18 C50 2 34 40 0 52 Z" fill="url(#b)" stroke="#fff" stroke-width="5"/>{seeds}<path d="M0 -30 L-32 -36 L-16 -24 L-22 -8 L0 -20 L22 -8 L16 -24 L32 -36 Z M0 -26 V-50" fill="#4cc274" stroke="#4cc274" stroke-width="6" stroke-linejoin="round"/></g>
    <g transform="translate(610 312)"><polygon points="{st}" fill="#fff" stroke="#fff" stroke-width="10" stroke-linejoin="round" transform="scale(.88)"/></g>
    <g transform="translate(750 310)"><circle r="42" fill="url(#g)" stroke="#fff" stroke-width="5"/><path d="M-40 -2 Q0 12 40 -2" stroke="#d98a18" stroke-width="6" fill="none"/><circle cy="18" r="7" fill="#7a4410"/><path d="M0 24 V38" stroke="#7a4410" stroke-width="6"/><path d="M-12 -44 a12 12 0 0 1 24 0" fill="none" stroke="#f7a928" stroke-width="7"/></g>
    <g transform="translate(890 310)"><path d="M0 52 C-8 30 -52 26 -46 -4 L-30 -2 C-34 -26 -20 -40 0 -54 C20 -40 34 -26 30 -2 L46 -4 C52 26 8 30 0 52 Z" fill="#ffa63d" stroke="#fff" stroke-width="5"/><path d="M0 46 V-30 M0 10 L-24 0 M0 10 L24 0" stroke="#e0761b" stroke-width="4" fill="none"/></g></svg>'''
    (P / "bits.html").write_text(f'<body style="margin:0;background:transparent">{svg}')
    js = f"const{{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:1024,height:512}}}});await p.goto('file://{P.resolve()}/bits.html');await p.screenshot({{path:'{P.resolve()}/symbols.png',omitBackground:true}});await b.close()}})()"
    subprocess.run(["node", "-e", js], check=True)
    a = load(P / "symbols.png")
    over(a, load(P / "balloon.png"), 0, 0)
    over(a, load(P / "train.png"), 270, 2)
    save("bits.webp", a, 95)


def clouds():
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
            n = np.where(hit > 0, n * (1 - hit) + np.clip(.62 - ((yy - cy) * .8 + (xx - cx) * .25) / r * .5, 0, 1) * hit, n)
            d = np.maximum(d, hit)
        d = cv2.GaussianBlur(d / (1 + np.exp((yy - h * .76) / 5)), (0, 0), 2.2)
        n = cv2.GaussianBlur(n, (0, 0), 2.5)[..., None]
        save(f"cloud_{i}.webp", np.dstack([np.array([.90, .78, .94]) * (1 - n) + n, d * .96]), 86)


def props():
    bits()
    clouds()
    for n in ("car", "back", "wheel"):
        save(f"{n}.webp", load(P / f"{n}.png"), 93)


for j in jobs:
    dict(friends=friends, props=props, crest=crest).get(j, lambda: place(int(j)))()
