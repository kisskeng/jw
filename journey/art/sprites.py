"""Draws the family car, balloon, train and small effects as SVG and renders them with Chromium.

Usage: sprites.py WORKDIR     needs WORKDIR/p_a.npy .. p_e.npy (people.py); writes car.png, wheel.png, bits.png
"""
import base64
import io
import math
import pickle
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

W = Path(sys.argv[1])


def uri(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def head(k, who, up=1.05, down=1.0, side=.95):
    """head and shoulders of one person"""
    a = (np.load(W / f"p_{k}.npy") * 255).round().astype("u1")
    f = next(f for f in pickle.load(open(W / f"p_{k}.pkl", "rb")) if f["who"] == who)
    r = f["fh"]
    y0, y1, x0, x1 = f["cy"] - r * up, f["cy"] + r * down, f["cx"] - r * side, f["cx"] + r * side
    im = Image.fromarray(a, "RGBA").crop([int(v) for v in (x0, y0, x1, y1)])
    return uri(im), im.width / r, im.height / r


def face(k, who, x, y, h, tilt=0, clip="", **kw):
    u, w, hh = head(k, who, **kw)
    return f'<g clip-path="url(#{clip})"><image href="{u}" x="{x - w * h / 2:.1f}" y="{y - hh * h / 2:.1f}" width="{w * h:.1f}" height="{hh * h:.1f}" transform="rotate({tilt} {x} {y})"/></g>'


INK = "#16232e"
# a generic compact family SUV, seen from the side, driving to the right
BODY = "M70 395 C64 350 74 318 100 300 L128 282 C150 250 205 168 262 138 C300 118 360 108 450 107 C560 106 640 112 690 134 C742 158 800 214 838 252 L960 272 C1030 284 1068 306 1076 344 L1082 398 C1084 420 1070 432 1046 434 L112 434 C84 432 72 420 70 395 Z"
GLASS = "M196 262 C214 226 250 180 282 162 C318 144 380 138 450 137 C545 136 620 140 668 158 C704 174 752 218 784 254 Z"
WIN = {"w1": "M206 256 C222 226 256 184 288 167 C312 156 340 151 362 149 L362 258 Z",
       "w2": "M382 148 C430 144 480 143 536 145 L548 258 L382 258 Z",
       "w3": "M556 146 C600 147 636 150 662 163 C696 179 738 218 768 256 L570 258 Z"}


def car():
    d = "".join(f'<clipPath id="{k}"><path d="{p}"/></clipPath>' for k, p in WIN.items())
    f = face("e", "girl", 303, 212, 76, -4, "w1", up=.95, down=.8) + face("e", "boy", 452, 208, 84, 3, "w2", up=.9, down=.9) \
        + face("a", "mum", 600, 212, 74, -4, "w3", up=.9, down=.95) + face("a", "dad", 688, 222, 70, 3, "w3", up=.9, down=.95)
    bags = f'''<g stroke="{INK}" stroke-width="5" stroke-linejoin="round">
    <path d="M300 108 L640 110" stroke-width="9"/><path d="M330 108 v-14 M600 110 v-14" stroke-width="8"/>
    <rect x="300" y="40" width="150" height="56" rx="12" fill="#d98a3d"/><path d="M340 40 v56 M410 40 v56" stroke-width="7" stroke="#8a4d1c"/><rect x="360" y="26" width="34" height="14" rx="5" fill="none"/>
    <rect x="460" y="54" width="110" height="42" rx="10" fill="#d8344a"/><path d="M515 54 v42 M460 74 h110" stroke="#ffe39a" stroke-width="8"/><path d="M515 52 c-26 -26 -40 2 0 2 c40 0 26 -28 0 -2" fill="#ffe39a" stroke-width="4"/>
    </g>
    <path d="M298 42 q14 -18 34 -12 q18 -14 40 -6 q24 -10 40 4 q20 -4 34 12 z M458 56 q12 -14 28 -8 q22 -10 40 0 q24 -6 44 8 z" fill="#fff"/>'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -20 1150 540" width="1150" height="540"><defs>{d}
    <linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fe3e6"/><stop offset=".42" stop-color="#2fb3c4"/><stop offset=".62" stop-color="#1b8ea6"/><stop offset="1" stop-color="#0f5f7a"/></linearGradient>
    <linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe7bd"/><stop offset="1" stop-color="#ffc27a"/></linearGradient>
    <linearGradient id="l" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#ffe9a8"/></linearGradient></defs>
    {bags}
    <path d="{BODY}" fill="url(#b)" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>
    <path d="M118 300 C300 280 700 276 955 288 C1010 294 1046 306 1060 330 C900 306 400 306 96 330 Z" fill="#fff" opacity=".28"/>
    <path d="M84 352 H1074" stroke="#0c4d63" stroke-width="4" opacity=".55"/>
    <path d="M74 396 H1082 L1080 412 C1078 428 1066 433 1046 434 L112 434 C86 432 74 420 74 396 Z" fill="#20303c"/>
    <path d="{GLASS}" fill="{INK}"/>
    {"".join(f'<path d="{p}" fill="url(#g)"/>' for p in WIN.values())}{f}
    {"".join(f'<path d="{p}" fill="none" stroke="{INK}" stroke-width="5"/>' for p in WIN.values())}
    <g clip-path="url(#w2)"><path d="M400 140 L440 140 L392 262 L352 262 Z" fill="#fff" opacity=".22"/></g><g clip-path="url(#w3)"><path d="M700 160 L724 160 L690 262 L664 262 Z" fill="#fff" opacity=".22"/></g><g clip-path="url(#w1)"><path d="M240 160 L262 150 L226 262 L204 262 Z" fill="#fff" opacity=".2"/></g>
    <path d="M372 266 C368 320 372 372 384 396 M556 266 C566 320 566 366 556 396 M790 262 C808 300 806 340 792 396" fill="none" stroke="{INK}" stroke-width="4" opacity=".7"/>
    <rect x="398" y="292" width="52" height="11" rx="5.5" fill="#e9fbff" stroke="{INK}" stroke-width="3"/><rect x="584" y="292" width="52" height="11" rx="5.5" fill="#e9fbff" stroke="{INK}" stroke-width="3"/>
    <path d="M792 252 q30 -16 40 2 l-4 18 h-34 z" fill="#2fb3c4" stroke="{INK}" stroke-width="4"/>
    <path d="M968 300 C1012 302 1048 314 1066 342 L1010 334 C988 330 972 318 968 300 Z" fill="url(#l)" stroke="{INK}" stroke-width="4.5"/>
    <path d="M74 322 L128 318 C132 334 122 346 104 348 L72 350 Z" fill="#ff4b55" stroke="{INK}" stroke-width="4.5"/>
    <path d="M1000 372 h70" stroke="#dff7ff" stroke-width="7" stroke-linecap="round" opacity=".8"/>
    <g fill="{INK}"><path d="M150 436 a98 98 0 0 1 196 0 Z"/><path d="M806 436 a98 98 0 0 1 196 0 Z"/></g>
    <path d="M250 142 C330 104 560 98 700 138 C640 116 560 121 450 120 C360 120 300 122 250 142 Z M842 252 C880 246 950 260 1000 280 C940 276 880 270 842 252 Z M96 300 q18 -16 40 -14 q6 8 -8 14 z" fill="#fff"/></svg>'''


def wheel():
    sp = "".join(f'<path d="M0 -12 L-15 -52 Q0 -60 15 -52 Z" fill="#dfeaf0" stroke="{INK}" stroke-width="3" transform="rotate({a})"/>' for a in range(0, 360, 72))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-90 -90 180 180" width="180" height="180"><circle r="84" fill="#1b2229" stroke="#0c1116" stroke-width="5"/><circle r="84" fill="none" stroke="#39454f" stroke-width="7" stroke-dasharray="13 9"/><circle r="60" fill="#5c6c78" stroke="{INK}" stroke-width="4"/>{sp}<circle r="13" fill="#eef6fa" stroke="{INK}" stroke-width="3"/></svg>'


def balloon():
    n, cols, p = 9, ("#e8364a", "#ffd166", "#f4f7fb"), ""
    for i in range(n):
        a, b = math.pi * i / n, math.pi * (i + 1) / n
        xa, xb = -math.cos(a) * 112, -math.cos(b) * 112
        p += f'<path d="M0 6 C{xa * 1.02:.0f} 8 {xa * 1.1:.0f} 150 {xa * .20:.0f} 262 L{xb * .20:.0f} 262 C{xb * 1.1:.0f} 150 {xb * 1.02:.0f} 8 0 6 Z" fill="{cols[i % 3]}"/>'
    return f'''<g transform="translate(128 6)"><defs><radialGradient id="s" cx=".32" cy=".25" r=".95"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset=".45" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#2a1050" stop-opacity=".45"/></radialGradient></defs>
    {p}<path d="M0 6 C-114 8 -123 150 -22 262 L22 262 C123 150 114 8 0 6 Z" fill="url(#s)" stroke="{INK}" stroke-width="5"/>
    <path d="M-20 264 L-16 304 M20 264 L16 304" stroke="{INK}" stroke-width="3"/><path d="M-22 304 h44 l-5 36 h-34 z" fill="#b9773a" stroke="{INK}" stroke-width="4"/><path d="M-20 316 h40" stroke="#7d4a1d" stroke-width="3"/></g>'''


def train():
    cars = ""
    for i in range(4):
        x = 8 + i * 122
        win = "".join(f'<rect x="{x + 12 + j * 25}" y="22" width="18" height="20" rx="3" fill="#ffdf8c" stroke="{INK}" stroke-width="2"/>' for j in range(4))
        cars += f'<rect x="{x}" y="10" width="114" height="52" rx="8" fill="{"#c8323f" if i < 4 else ""}" stroke="{INK}" stroke-width="3.5"/><path d="M{x + 2} 48 h110" stroke="#ffe9c2" stroke-width="5"/>{win}<path d="M{x + 2} 12 q12 -10 30 -7 q24 -6 46 0 q22 -4 34 7 z" fill="#fff"/><circle cx="{x + 24}" cy="66" r="9" fill="{INK}"/><circle cx="{x + 90}" cy="66" r="9" fill="{INK}"/>'
    e = f'<path d="M500 62 V22 H556 V34 H618 Q640 36 642 62 Z" fill="#23415c" stroke="{INK}" stroke-width="3.5"/><rect x="510" y="26" width="30" height="18" rx="3" fill="#ffdf8c" stroke="{INK}" stroke-width="2"/><rect x="594" y="8" width="17" height="28" rx="3" fill="{INK}"/><rect x="590" y="4" width="25" height="8" rx="3" fill="#c8323f"/><path d="M498 22 q14 -12 30 -7 q20 -5 30 7 z" fill="#fff"/><circle cx="640" cy="48" r="6" fill="#fff3b0" stroke="{INK}" stroke-width="2"/>' + "".join(f'<circle cx="{c}" cy="64" r="11" fill="#c8323f" stroke="{INK}" stroke-width="3"/>' for c in (520, 552, 584, 616))
    return cars + e


def bits():
    """1024x512 sheet: balloon, train, heart, snowflake, sparkle, soft dot, puff, note"""
    fl = "".join(f'<g transform="rotate({a})"><path d="M0 0 V-52 M0 -22 L-13 -35 M0 -22 L13 -35 M0 -38 L-9 -47 M0 -38 L9 -47"/></g>' for a in range(0, 360, 60))
    pf = "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in ((0, 0, 34), (-28, 10, 24), (28, 10, 24), (-12, -20, 22), (16, -18, 20)))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 512" width="1024" height="512"><defs>
    <radialGradient id="d"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="#fff" stop-opacity=".62"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
    <filter id="f" x="-.3" y="-.3" width="1.6" height="1.6"><feGaussianBlur stdDeviation="6"/></filter></defs>
    {balloon()}<g transform="translate(270 4)">{train()}</g>
    <g transform="translate(330 170)"><path d="M0 44 C-70 -4 -44 -52 -16 -46 Q-4 -44 0 -28 Q4 -44 16 -46 C44 -52 70 -4 0 44 Z" fill="#ff5d7a" stroke="#fff" stroke-width="7"/><path d="M-30 -18 q4 -14 16 -14" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" opacity=".85"/></g>
    <g transform="translate(460 170)" stroke="#fff" stroke-width="6" stroke-linecap="round" fill="none">{fl}</g>
    <g transform="translate(590 170)"><path d="M0 -58 Q5 -5 58 0 Q5 5 0 58 Q-5 5 -58 0 Q-5 -5 0 -58 Z" fill="#fff"/></g>
    <circle cx="720" cy="170" r="60" fill="url(#d)"/>
    <g transform="translate(850 175)" fill="#fff" filter="url(#f)">{pf}</g>
    <g transform="translate(330 310)"><path d="M-16 34 V-40 L34 -50 V22" fill="none" stroke="#fff" stroke-width="17" stroke-linejoin="round"/><ellipse cx="-28" cy="34" rx="22" ry="17" fill="#fff"/><ellipse cx="22" cy="22" rx="22" ry="17" fill="#fff"/><path d="M-16 34 V-40 L34 -50 V22" fill="none" stroke="#ffb02e" stroke-width="9" stroke-linejoin="round"/><ellipse cx="-28" cy="34" rx="16" ry="11" fill="#ffb02e"/><ellipse cx="22" cy="22" rx="16" ry="11" fill="#ffb02e"/></g>
    </svg>'''


for name, svg, w, h in (("car", car(), 1150, 540), ("wheel", wheel(), 180, 180), ("bits", bits(), 1024, 512)):
    (W / f"{name}.html").write_text(f'<body style="margin:0;background:transparent">{svg}')
    js = f"const{{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage({{viewport:{{width:{w},height:{h}}}}});await p.goto('file://{W}/{name}.html');await p.screenshot({{path:'{W}/{name}.png',omitBackground:true}});await b.close()}})()"
    subprocess.run(["node", "-e", js], check=True)
    print(name)
