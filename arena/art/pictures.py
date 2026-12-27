"""Draws faces.webp (16 slots of 128) and art.webp (comic words and clouds). Usage: pictures.py ASSETDIR FONT.ttf"""
import base64
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

OUT, FONT = Path(sys.argv[1]), base64.b64encode(Path(sys.argv[2]).read_bytes()).decode()
CHROME = "/opt/pw-browsers/chromium"


def shot(name, w, h, body, quality=95):
    with tempfile.TemporaryDirectory() as t:
        Path(t, "a.html").write_text(f'<!doctype html><style>@font-face{{font-family:L;src:url(data:font/ttf;base64,{FONT})}}*{{margin:0}}body{{background:transparent;overflow:hidden}}svg{{display:block}}</style><svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>')
        subprocess.run([CHROME, "--headless", "--no-sandbox", "--hide-scrollbars", f"--user-data-dir={t}/p", "--force-device-scale-factor=1", "--default-background-color=00000000",
                        f"--window-size={w},{h + 200}", f"--screenshot={t}/a.png", f"file://{t}/a.html"], check=True, capture_output=True, timeout=60)
        Image.open(f"{t}/a.png").convert("RGBA").crop((0, 0, w, h)).save(OUT / name, quality=quality, method=6, alpha_quality=100)


# a face panel is wider than high, so everything is drawn at 180x126 and squeezed into 128x128
C = "#8ff6ff"
eye = lambda x: f'<rect x="{x - 11}" y="32" width="22" height="38" rx="11" fill="{C}"/><circle cx="{x + 3}" cy="42" r="5" fill="#fff"/>'
arc = lambda x: f'<path d="M{x - 17},58 Q{x},28 {x + 17},58" stroke="{C}" stroke-width="10" fill="none" stroke-linecap="round"/>'
cross = lambda x: f'<path d="M{x - 13},36 L{x + 13},64 M{x + 13},36 L{x - 13},64" stroke="#ffb3c4" stroke-width="10" stroke-linecap="round"/>'
star = lambda x: f'<path d="M{x},24 L{x + 7},42 L{x + 25},43 L{x + 11},55 L{x + 16},73 L{x},63 L{x - 16},73 L{x - 11},55 L{x - 25},43 L{x - 7},42 Z" fill="#ffe25c"/>'
line = lambda x: f'<path d="M{x - 15},53 L{x + 15},53" stroke="{C}" stroke-width="9" stroke-linecap="round"/>'
smile = f'<path d="M66,84 Q90,108 114,84" stroke="{C}" stroke-width="9" fill="none" stroke-linecap="round"/>'
grin = f'<path d="M62,80 L118,80 Q114,112 90,112 Q66,112 62,80 Z" fill="{C}"/><path d="M76,104 Q90,94 104,104 Q98,111 90,112 Q82,111 76,104 Z" fill="#ff8fa8"/>'
oh = f'<ellipse cx="90" cy="96" rx="12" ry="15" fill="{C}"/>'
blush = '<ellipse cx="24" cy="80" rx="12" ry="7" fill="#ff8fb0" opacity=".8"/><ellipse cx="156" cy="80" rx="12" ry="7" fill="#ff8fb0" opacity=".8"/>'
wave = '<path d="M64,98 q9,-14 18,0 t18,0 t18,0" stroke="#ffb3c4" stroke-width="8" fill="none" stroke-linecap="round"/>'
faces = [arc(48) + arc(132) + grin + blush, eye(48) + eye(132) + smile, line(48) + line(132) + smile, eye(48) + eye(132) + oh, cross(48) + cross(132) + wave,
         star(48) + star(132) + grin, eye(48) + arc(132) + smile + blush, eye(48) + eye(132) + grin]
ring = '<circle cx="64" cy="64" r="{}" fill="{}"/>'
tgt = "".join(ring.format(r, c) for r, c in ((63, "#ff4f3a"), (50, "#fffaf2"), (37, "#ff4f3a"), (24, "#ffd84a"))) + '<path d="M64,8 V34 M64,94 V120 M8,64 H34 M94,64 H120" stroke="#1a1430" stroke-width="5" stroke-linecap="round"/><circle cx="64" cy="64" r="9" fill="#fff"/>'
shot("faces.webp", 2048, 128, "".join(f'<g transform="translate({i * 128} 0) scale({128 / 180} {128 / 126})">{f}</g>' for i, f in enumerate(faces)) + f'<g transform="translate(1024 0)">{tgt}</g>')


def burst(cx, cy, r1x, r1y, k, n, c):
    import math
    p = []
    for i in range(2 * n):
        a = math.pi * i / n + .1
        q = 1 if i % 2 == 0 else k
        q *= 1 + .10 * math.sin(i * 2.7)
        p.append(f"{cx + r1x * q * math.cos(a):.1f},{cy + r1y * q * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(p)}" fill="{c}" stroke="#1a1430" stroke-width="9" stroke-linejoin="round"/>'


def word(i, text, c1, c2, back, size=112, bang=True):
    x, y = 256 + 512 * (i % 2), 128 + 256 * (i // 2)
    b = (burst(x, y, 214, 106, .74, 15, back) + burst(x, y, 178, 86, .76, 15, "#fffdf2").replace('stroke-width="9"', 'stroke-width="0"')) if bang else ""
    f = f'font-family="L" font-size="{size}" text-anchor="middle" transform="rotate(-6 {x} {y})" x="{x}" y="{y + size * .30}"'
    return (f'<linearGradient id="g{i}" x1="0" y1="0" x2="0" y2="1"><stop offset=".25" stop-color="{c1}"/><stop offset=".8" stop-color="{c2}"/></linearGradient>{b}'
            f'<text {f} fill="none" stroke="#1a1430" stroke-width="26" stroke-linejoin="round">{text}</text><text {f} fill="url(#g{i})" stroke="#fff" stroke-width="5" paint-order="stroke">{text}</text>')


def cloud(i, seed):
    import random
    r = random.Random(seed)
    x, y = 512 * (i % 2), 1024 + 256 * (i // 2)
    puffs = [(74 + k * 52 + r.uniform(-8, 8), 176 - 74 * (1 - abs(k - 3.5) / 3.9) * r.uniform(.7, 1.15), r.uniform(46, 64)) for k in range(8)]
    c = "".join(f'<circle cx="{x + a:.0f}" cy="{y + b:.0f}" r="{q:.0f}"/>' for a, b, q in puffs) + f'<rect x="{x + 34}" y="{y + 160}" width="444" height="60" rx="30"/><rect x="{x + 110}" y="{y + 120}" width="290" height="60"/>'
    hi = "".join(f'<circle cx="{x + a - 7:.0f}" cy="{y + b - 9:.0f}" r="{q * .86:.0f}"/>' for a, b, q in puffs)
    return (f'<clipPath id="c{i}"><rect x="{x}" y="{y}" width="512" height="222"/></clipPath><mask id="m{i}"><g fill="#fff" clip-path="url(#c{i})">{c}</g></mask>'
            f'<g mask="url(#m{i})"><rect x="{x}" y="{y}" width="512" height="256" fill="#cfd4ee"/><g fill="#ffffff">{hi}</g></g>')


W = [("POW!", "#ffe14a", "#ff8a1f", "#ff4f5e"), ("BOOM!", "#ffd84a", "#ff5a36", "#ffb01f"), ("HIT!", "#8ff6ff", "#2a9bff", "#3557e8"), ("WOW!", "#ff9de0", "#f0429c", "#8a4dff"),
     ("NICE!", "#c8ff6a", "#2fc46b", "#18b6a4"), ("SUPER!", "#fff27a", "#ffab1f", "#f0429c")]
body = "".join(word(i, t, a, b, c, 104 if len(t) < 6 else 88) for i, (t, a, b, c) in enumerate(W))
body += word(6, "+100", "#ffffff", "#ffe27a", "", 128, False) + word(7, "+500", "#fff27a", "#ff9a1f", "", 128, False)
shot("art.webp", 1024, 1536, body + "".join(cloud(i, i + 3) for i in range(4)))
