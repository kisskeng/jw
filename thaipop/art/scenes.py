"""Draws the four invented Thai scenes as layered paper cut-outs (SVG, rendered with Chromium).

Usage: scenes.py ASSETDIR      writes <scene>_<layer>_<land|port>.webp, garland.webp, cloud.webp, band.webp, lamps.txt
No real place is shown.
"""
import math
import random
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(sys.argv[1])
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium")
GOLD, GOLD2, CREAM, RED, TILE, LEAF = "#e9b949", "#c98f2b", "#fff3dc", "#b5433a", "#e2793f", "#2f7d6b"
lamps = []                                      # "scene layer orientation x y size"

DEFS = """<defs>
<filter id="s" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="5" stdDeviation="6" flood-color="#10233a" flood-opacity=".30"/></filter>
<filter id="t" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="2" stdDeviation="2" flood-color="#10233a" flood-opacity=".28"/></filter>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffdf8a"/><stop offset="1" stop-color="#cf952f"/></linearGradient>
<linearGradient id="tile" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ef9150"/><stop offset="1" stop-color="#cf5f34"/></linearGradient>
<linearGradient id="pink" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f58fb0"/><stop offset="1" stop-color="#ffe6ea"/></linearGradient>
<linearGradient id="white" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#ffeec4"/></linearGradient>
<linearGradient id="wood" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b97a4b"/><stop offset="1" stop-color="#8a5231"/></linearGradient>
</defs>"""


def g(x, y, s, body, extra=""):
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.4f}) {extra}">{body}</g>'


def p(d, fill, extra=""):
    return f'<path d="{d}" fill="{fill}" {extra}/>'


def ridge(w, h, y, amp, seed, fill, waves=(1.3, 2.9, 5.3), rough=0.0, extra='filter="url(#s)"'):
    """A smooth hill line that fills down to the bottom."""
    r = random.Random(seed)
    ph = [r.random() * 6.28 for _ in waves]
    pts = []
    for i in range(121):
        t = i / 120
        v = sum(math.sin(t * k * 6.28 + a) / (j + 1) for j, (k, a) in enumerate(zip(waves, ph)))
        pts.append((-.06 * w + t * 1.12 * w, y - amp * v * .55 - rough * r.random()))
    d = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts) + f" L{1.1 * w},{1.1 * h} L{-.1 * w},{1.1 * h} Z"
    return p(d, fill, extra)


def mountain(w, h, x, y, hw, top, fill, fill2, seed):
    """One soft peak with a lighter sunny side."""
    r = random.Random(seed)
    k = r.uniform(-.15, .15) * hw
    d = f"M{x - hw},{y} C{x - hw * .55},{y - top * .25} {x - hw * .35 + k},{y - top} {x + k},{y - top} C{x + hw * .30 + k},{y - top} {x + hw * .5},{y - top * .30} {x + hw},{y} Z"
    d2 = f"M{x + k},{y - top} C{x + hw * .30 + k},{y - top} {x + hw * .5},{y - top * .30} {x + hw},{y} L{x + hw * .2},{y} C{x + hw * .28},{y - top * .4} {x + k + hw * .02},{y - top * .6} {x + k},{y - top} Z"
    return f'<g filter="url(#s)">{p(d, fill)}{p(d2, fill2, "opacity=\".55\"")}</g>'


def gable(hw, base, apex, fill, sw=5):
    rise = base - apex
    d = f"M{-hw},{base} C{-hw * .62},{base - rise * .22} {-hw * .20},{base - rise * .55} 0,{apex} C{hw * .20},{base - rise * .55} {hw * .62},{base - rise * .22} {hw},{base} Z"
    return p(d, fill, f'stroke="url(#gold)" stroke-width="{sw}" stroke-linejoin="round"')


def finial(x, y, s=1.0, flip=1):
    """Chofa: the slim horn on a Thai roof."""
    return g(x, y, s, p("M-5,4 C-12,-16 6,-26 -3,-52 C-6,-62 -2,-72 6,-80 C4,-66 12,-56 11,-42 C10,-24 10,-10 6,4 Z", "url(#gold)"), f"scale({flip} 1)")


def eave(x, y, flip):
    return g(x, y, 1, p("M-8,4 C6,6 20,-2 22,-26 C32,-6 24,16 4,16 Z", "url(#gold)"), f"scale({flip} 1)")


def sala(x, y, s):
    b = '<g filter="url(#s)">'
    for i, (hw, top) in enumerate(((215, 0), (190, -18), (168, -36))):
        b += f'<rect x="{-hw}" y="{top - 18}" width="{2 * hw}" height="19" rx="3" fill="{CREAM if i % 2 == 0 else "#f3dcb4"}"/><rect x="{-hw}" y="{top - 18}" width="{2 * hw}" height="4" fill="url(#gold)"/>'
    b += f'<rect x="-140" y="-210" width="280" height="156" fill="#7a3a2c" opacity=".88"/><rect x="-46" y="-176" width="92" height="122" fill="#ffd98a" opacity=".9"/><path d="M-46,-176 Q0,-232 46,-176 Z" fill="#ffd98a" opacity=".9"/>'
    for cx in (-150, -84, 84, 150):
        b += f'<rect x="{cx - 9}" y="-216" width="18" height="162" fill="{RED}"/><rect x="{cx - 9}" y="-216" width="6" height="162" fill="#d9665a"/><rect x="{cx - 13}" y="-66" width="26" height="12" fill="url(#gold)"/><path d="M{cx - 15},-214 L{cx + 15},-214 L{cx + 9},-196 L{cx - 9},-196 Z" fill="url(#gold)"/>'
    for x0, x1 in ((-141, -93), (93, 141)):
        b += f'<rect x="{x0}" y="-92" width="{x1 - x0}" height="6" fill="url(#gold)"/>' + "".join(f'<rect x="{x0 + 4 + i * 10}" y="-88" width="4" height="34" fill="{GOLD}"/>' for i in range(5))
    b += '</g><g filter="url(#s)">'
    b += p("M-232,-202 C-178,-216 -140,-248 -118,-300 L118,-300 C140,-248 178,-216 232,-202 Z", "url(#tile)", 'stroke="url(#gold)" stroke-width="5"')
    for i in range(1, 5):
        yy = -300 + i * 20
        hw = 118 + (i / 5) ** 1.7 * 100
        b += f'<path d="M{-hw},{yy} L{hw},{yy}" stroke="#a9472a" stroke-width="2" opacity=".45"/>'
    b += p("M-232,-202 C-222,-205 -214,-208 -206,-212 L206,-212 C214,-208 222,-205 232,-202 Z", LEAF)
    b += eave(232, -204, 1) + eave(-232, -204, -1) + "</g>"
    for i, (hw, base, apex) in enumerate(((172, -276, -436), (130, -298, -458), (90, -318, -476))):
        b += f'<g filter="url(#t)">{gable(hw, base, apex, (LEAF, "url(#tile)", RED)[i])}{eave(hw, base - 2, 1)}{eave(-hw, base - 2, -1)}{finial(0, apex, .82)}</g>'
    b += p("M0,-446 C10,-420 34,-392 30,-366 C24,-350 10,-346 0,-330 C-10,-346 -24,-350 -30,-366 C-34,-392 -10,-420 0,-446 Z", "url(#gold)")
    b += p("M0,-416 C6,-398 18,-384 14,-370 C10,-362 4,-360 0,-352 C-4,-360 -10,-362 -14,-370 C-18,-384 -6,-398 0,-416 Z", RED)
    for f in (1, -1):
        b += g(0, 0, 1, p("M34,-330 C44,-350 60,-338 54,-326 C66,-332 74,-326 78,-322 L34,-322 Z", "url(#gold)"), f"scale({f} 1)")
    return g(x, y, s, b)


def house(x, y, s):
    """Raised wooden house with the curved Thai roof."""
    b = '<g filter="url(#s)">'
    for cx in (-120, -62, 0, 62, 120):
        b += f'<rect x="{cx - 5}" y="-84" width="10" height="88" fill="#6d4128"/>'
    b += '<rect x="-150" y="-92" width="330" height="12" rx="2" fill="#9a603a"/><rect x="-128" y="-176" width="256" height="86" fill="url(#wood)"/>'
    for i in range(9):
        b += f'<rect x="{-124 + i * 28}" y="-172" width="24" height="78" fill="none" stroke="#6d4128" stroke-width="2.4" opacity=".7"/>'
    b += '<rect x="-84" y="-156" width="44" height="46" fill="#ffd98a" stroke="#5e3722" stroke-width="4"/><rect x="28" y="-162" width="42" height="72" fill="#5e3722"/><rect x="34" y="-156" width="30" height="66" fill="#ffd98a" opacity=".85"/>'
    b += p("M130,-80 L186,4 L198,4 L142,-80 Z", "#9a603a") + "".join(f'<rect x="{138 + i * 11}" y="{-68 + i * 16.5}" width="22" height="4" fill="#6d4128"/>' for i in range(5))
    b += '</g><g filter="url(#s)">'
    b += p("M-176,-160 C-140,-190 -122,-240 -112,-292 L112,-292 C122,-240 140,-190 176,-160 Z", "#a8563b", 'stroke="#7c3b29" stroke-width="3"')
    for i in range(1, 7):
        hw = 113 + (i / 7) ** 1.8 * 58
        b += f'<path d="M{-hw},{-292 + i * 18.5} L{hw},{-292 + i * 18.5}" stroke="#7c3b29" stroke-width="2" opacity=".5"/>'
    for f in (1, -1):
        b += g(0, 0, 1, p("M104,-290 C114,-236 134,-186 174,-160 C186,-156 196,-164 198,-176 C194,-168 184,-172 178,-178 C146,-204 130,-246 122,-300 C120,-312 114,-318 106,-324 C108,-312 102,-302 104,-290 Z", "#e6c08c"), f"scale({f} 1)")
    return g(x, y, s, b + "</g>")


def chedi(x, y, s, white=False):
    c1, c2 = ("#fffaf0", "#ead9ba") if white else ("url(#gold)", "#b97f26")
    b = '<g filter="url(#s)">'
    for i, hw in enumerate((130, 112, 96, 82)):
        b += f'<rect x="{-hw}" y="{-22 * (i + 1)}" width="{2 * hw}" height="23" rx="3" fill="{c1}"/><rect x="{-hw}" y="{-22 * (i + 1) + 17}" width="{2 * hw}" height="5" fill="{c2}" opacity=".6"/>'
    b += p("M-74,-88 C-70,-112 -58,-122 -54,-150 C-52,-196 -30,-216 -20,-222 L20,-222 C30,-216 52,-196 54,-150 C58,-122 70,-112 74,-88 Z", c1)
    b += p("M20,-222 C30,-216 52,-196 54,-150 C58,-122 70,-112 74,-88 L34,-88 C32,-130 28,-190 8,-222 Z", c2, 'opacity=".35"')
    b += f'<rect x="-58" y="-150" width="116" height="7" fill="{c2}" opacity=".55"/><rect x="-24" y="-240" width="48" height="19" fill="{c1}"/>'
    yy, hw = -240, 21
    while hw > 4:
        b += f'<ellipse cx="0" cy="{yy - 4:.1f}" rx="{hw:.1f}" ry="6" fill="{c1}" stroke="{c2}" stroke-width="1.5"/>'
        yy -= 9.5
        hw -= 1.75
    b += p(f"M-5,{yy} L0,{yy - 92} L5,{yy} Z", c1) + f'<circle cx="0" cy="{yy - 94}" r="5" fill="#fff6cf"/>'
    return g(x, y, s, b + "</g>")


def frond(length, droop, col, col2, n=17):
    """A palm frond that grows to the right."""
    out = ""
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((length * t * (1 - .12 * t), -length * .34 * math.sin(t * 2.0) + droop * t * t * length))
    for i in range(1, n + 1):
        (x, y), (x0, y0) = pts[i], pts[i - 1]
        a = math.atan2(y - y0, x - x0)
        ln = length * .33 * math.sin(math.pi * (.16 + .80 * i / n))
        for side, c in ((1.0, col), (-.75, col2)):
            b = a + side * 1.05
            ex, ey = x + ln * math.cos(b), y + ln * math.sin(b) + ln * .18
            nx, ny = -math.sin(b) * length * .018, math.cos(b) * length * .018
            out += p(f"M{x - nx:.1f},{y - ny:.1f} L{ex:.1f},{ey:.1f} L{x + nx:.1f},{y + ny:.1f} Z", c)
    d = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    return out + f'<path d="{d}" fill="none" stroke="{col2}" stroke-width="{length * .022:.1f}" stroke-linecap="round"/>'


def coconut(x, y, s, lean=60, c=("#3f9c74", "#2b7a5c")):
    b = '<g filter="url(#s)">' + p(f"M-13,0 C-6,-130 {lean * .3},-250 {lean - 7},-370 L{lean + 8},-370 C{lean * .3 + 22},-250 14,-130 16,0 Z", "#a97b52")
    for i in range(1, 15):
        t = i / 15
        cx = 1.5 + lean * t ** 1.9
        b += f'<path d="M{cx - 12 + 5 * t:.1f},{-370 * t:.1f} q{12 - 5 * t:.1f},6 {24 - 10 * t:.1f},0" stroke="#7d5636" stroke-width="2.4" fill="none" opacity=".6"/>'
    b += "</g>"
    for i, (ang, dr) in enumerate(((-172, .5), (-10, .5), (-150, .35), (-32, .35), (-122, .25), (-60, .25), (-92, .2), (165, .1), (14, .1))):
        fl = -1 if 90 < abs(ang) else 1
        a = 180 - ang if fl < 0 else ang
        b += f'<g filter="url(#t)" transform="translate({lean} -370) scale({fl} 1) rotate({a if fl > 0 else a % 360 - 0})">{frond(170, dr, c[0] if i % 2 else c[1], c[1])}</g>'
    for a, bb in ((-10, 10), (10, 12), (0, 20)):
        b += f'<circle cx="{lean + a}" cy="{-368 + bb}" r="11" fill="#d99a4e"/>'
    return g(x, y, s, b)


def palmyra(x, y, s):
    """Sugar palm: straight trunk, round crown of fans."""
    b = '<g filter="url(#s)">' + p("M-9,0 L-6,-330 L6,-330 L10,0 Z", "#8d6a4c")
    b += "".join(f'<rect x="-8" y="{-20 - i * 22}" width="16" height="3" fill="#6b4d35" opacity=".5"/>' for i in range(14)) + "</g>"
    r = random.Random(int(x))
    for k in range(17):
        a = math.radians(-205 + k * 14.4 + r.uniform(-4, 4))
        rad = 62 + r.uniform(-6, 8)
        cx, cy = rad * math.cos(a), -340 + rad * .86 * math.sin(a)
        fan = ""
        for j in range(-6, 7):
            b2 = a + j * .20
            ex, ey = cx + 46 * math.cos(b2), cy + 46 * math.sin(b2)
            fan += p(f"M{cx - 4 * math.sin(b2):.1f},{cy + 4 * math.cos(b2):.1f} L{ex:.1f},{ey:.1f} L{cx + 4 * math.sin(b2):.1f},{cy - 4 * math.cos(b2):.1f} Z", ("#4f9b68", "#35794f")[k % 2])
        b += f'<g filter="url(#t)"><path d="M0,-334 L{cx:.1f},{cy:.1f}" stroke="#35794f" stroke-width="4"/>{fan}</g>'
    return g(x, y, s, b)


def bush(x, y, s, c, seed=1):
    r = random.Random(seed)
    b = "".join(f'<circle cx="{r.uniform(-90, 90):.0f}" cy="{r.uniform(-62, 0):.0f}" r="{r.uniform(34, 58):.0f}" fill="{c[i % len(c)]}"/>' for i in range(11))
    return g(x, y, s, f'<g filter="url(#s)">{b}<ellipse cx="0" cy="4" rx="128" ry="26" fill="{c[0]}"/></g>')


def lotus(x, y, s, white=False, stem=0):
    f = "url(#white)" if white else "url(#pink)"
    edge = "#e9cf94" if white else "#e3688f"
    petal = lambda a, ln, wd: f'<path d="M0,0 C{-wd},{-ln * .35} {-wd * .8},{-ln * .8} 0,{-ln} C{wd * .8},{-ln * .8} {wd},{-ln * .35} 0,0 Z" transform="rotate({a})" fill="{f}" stroke="{edge}" stroke-width="1.6"/>'
    b = f'<path d="M0,0 C6,{stem * .4} -6,{stem * .7} 0,{stem}" stroke="#3b8a63" stroke-width="7" fill="none"/>' if stem else ""
    b += '<g filter="url(#t)">' + "".join(petal(a, 62, 17) for a in (-74, 74, -52, 52)) + "".join(petal(a, 74, 20) for a in (-32, 32, -12, 12)) + "</g>"
    b += '<g filter="url(#t)">' + "".join(petal(a, 56, 19) for a in (-46, 46, -22, 22, 0)) + '</g><ellipse cx="0" cy="2" rx="24" ry="7" fill="#7cb87a"/>'
    return g(x, y, s, b)


def pad(x, y, rx, ry, c=("#5bb389", "#3f9571"), rot=0):
    b = f'<ellipse cx="0" cy="{ry * .16}" rx="{rx}" ry="{ry}" fill="{c[1]}"/><ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="{c[0]}"/>'
    for i in range(12):
        a = i * math.pi / 6 + .2
        b += f'<path d="M0,0 L{rx * .92 * math.cos(a):.1f},{ry * .92 * math.sin(a):.1f}" stroke="{c[1]}" stroke-width="2.4" opacity=".7"/>'
    return f'<g filter="url(#t)" transform="translate({x:.1f} {y:.1f}) rotate({rot})">{b}</g>'


def blossom(x, y, s, rot=0):
    """Frangipani flower."""
    b = "".join(f'<path d="M0,0 C-20,-12 -20,-42 2,-48 C20,-42 18,-14 0,0 Z" transform="rotate({72 * i})" fill="#fffdf6" stroke="#f0dcae" stroke-width="1.4"/><path d="M0,0 C-10,-8 -9,-22 1,-26 C9,-22 8,-8 0,0 Z" transform="rotate({72 * i})" fill="#ffd257" opacity=".85"/>' for i in range(5))
    return g(x, y, s, f'<g filter="url(#t)" transform="rotate({rot})">{b}</g>')


def leaf(x, y, ln, rot, c="#3f9571"):
    return f'<g filter="url(#t)" transform="translate({x:.1f} {y:.1f}) rotate({rot:.1f})"><path d="M0,0 C{ln * .25},{-ln * .24} {ln * .75},{-ln * .2} {ln},0 C{ln * .75},{ln * .2} {ln * .25},{ln * .24} 0,0 Z" fill="{c}"/><path d="M0,0 L{ln * .92},0" stroke="#ffffff" stroke-width="2" opacity=".28"/></g>'


def lantern(x, y, s, drop, col="#ffcf6b", rim="#c94f43"):
    """Hanging paper lantern."""
    b = f'<path d="M0,{-drop} L0,-46" stroke="#5e3722" stroke-width="3"/><g filter="url(#t)">'
    b += p("M-24,-46 L24,-46 L46,0 L24,46 L-24,46 L-46,0 Z", col, f'stroke="{rim}" stroke-width="5" stroke-linejoin="round"')
    b += f'<path d="M-24,-46 L0,0 L-24,46 M24,-46 L0,0 L24,46 M-46,0 L46,0" stroke="{rim}" stroke-width="2.6" fill="none" opacity=".7"/>'
    b += "".join(f'<path d="M{i * 11},46 L{i * 11},{88 - abs(i) * 7}" stroke="{(rim, GOLD)[i % 2]}" stroke-width="5" stroke-linecap="round"/>' for i in range(-2, 3))
    return g(x, y, s, b + "</g>")


def boat(x, y, s):
    b = '<g filter="url(#s)">' + p("M-230,-30 C-120,4 110,6 196,-40 C222,-58 236,-92 240,-140 C254,-96 250,-44 214,-8 C170,28 -150,34 -214,6 Z", "url(#wood)")
    b += p("M-230,-30 C-120,4 110,6 196,-40 C204,-46 210,-52 215,-60 L220,-46 C150,18 -130,22 -226,-14 Z", "#e9c18a")
    b += "".join(f'<rect x="{cx}" y="-112" width="6" height="104" fill="#6d4128"/>' for cx in (-130, -50, 40))
    b += p("M-160,-108 C-90,-140 20,-140 76,-108 L76,-98 L-160,-98 Z", "#2f8f8a") + p("M-160,-108 L76,-108 L76,-98 L-160,-98 Z", CREAM)
    for i, c in enumerate(("#f06a8a", "#ffd257", "#5cc3b0")):
        b += p(f"M{229 + i * 2},{-104 + i * 13} C{246 + i * 3},{-92 + i * 12} {238 + i * 6},{-60 + i * 10} {254 + i * 7},{-40 + i * 8} L{262 + i * 7},{-44 + i * 8} C{250 + i * 6},{-66 + i * 10} {258 + i * 3},{-94 + i * 12} {238 + i * 2},{-110 + i * 13} Z", c)
    return g(x, y, s, b + "</g>")


def water(w, h, y, c1, c2, line, seed=3):
    r = random.Random(seed)
    b = f'<linearGradient id="wa" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient><rect x="{-.1 * w}" y="{y}" width="{1.2 * w}" height="{1.1 * h - y}" fill="url(#wa)"/>'
    for i in range(46):
        t = r.random() ** 1.5
        yy, ln = y + 8 + t * (h * 1.02 - y), (30 + 130 * t) * r.uniform(.6, 1.3)
        xx = r.uniform(-.05, 1.0) * w
        b += f'<path d="M{xx:.0f},{yy:.0f} q{ln / 4:.0f},{-3 - 4 * t:.1f} {ln / 2:.0f},0 t{ln / 2:.0f},0" stroke="{line}" stroke-width="{1.5 + 2.5 * t:.1f}" fill="none" stroke-linecap="round" opacity="{.25 + .3 * t:.2f}"/>'
    return b


def tuft(x, y, s, col, col2, seed, ears=True):
    """Rice plant."""
    r = random.Random(seed)
    b = ""
    for i in range(11):
        a, ln = r.uniform(-.75, .75), r.uniform(90, 165)
        ex, ey = ln * math.sin(a) * 1.15, -ln * math.cos(a)
        b += p(f"M-5,0 Q{ex * .25:.1f},{ey * .75:.1f} {ex:.1f},{ey:.1f} Q{ex * .25 + 9:.1f},{ey * .6:.1f} 6,0 Z", (col, col2)[i % 2])
        if ears and i % 3 == 0:
            for k in range(7):
                b += f'<ellipse cx="{ex * (1 + k * .05):.1f}" cy="{ey + k * 8 - 4:.1f}" rx="4" ry="6.5" fill="{GOLD}" transform="rotate({20 * (1 if ex > 0 else -1)} {ex:.1f} {ey:.1f})"/>'
    return g(x, y, s, f'<g filter="url(#t)">{b}</g>')


def deck(w, h, x, y, hw, dep):
    """Low round stage with a Thai border: where the children stand."""
    b = f'<g filter="url(#s)"><path d="M{x - hw},{y} v{dep} a{hw},{hw * .17} 0 0 0 {2 * hw},0 v{-dep} Z" fill="#c98f5a"/><path d="M{x - hw},{y + dep * .30} v{dep * .40} a{hw},{hw * .17} 0 0 0 {2 * hw},0 v{-dep * .40} a{hw},{hw * .17} 0 0 1 {-2 * hw},0 Z" fill="url(#gold)"/><ellipse cx="{x}" cy="{y}" rx="{hw}" ry="{hw * .17}" fill="#f6dfb8"/><ellipse cx="{x}" cy="{y}" rx="{hw * .93}" ry="{hw * .15}" fill="none" stroke="{GOLD2}" stroke-width="3" opacity=".7"/></g>'
    n = 25
    for i in range(n):
        a = math.pi * (i + .5) / n
        px, py = x + hw * math.cos(a), y + dep * .50 + hw * .17 * math.sin(a)
        sc = max(.12, math.sin(a))
        z = dep * .17
        b += f'<path d="M{px:.1f},{py - z:.1f} L{px + z * sc:.1f},{py:.1f} L{px:.1f},{py + z:.1f} L{px - z * sc:.1f},{py:.1f} Z" fill="{RED}"/>'
    return b


def lamp(scene, layer, o, w, h, x, y, size):
    lamps.append(f"{scene} {layer} {o} {x / w:.4f} {y / h:.4f} {size:.2f}")


def scene_layers(name, o):
    w, h = (1920, 1080) if o == "land" else (1080, 1920)
    land = o == "land"
    hz = h * (.60 if land else .56)                               # horizon
    feet = h * (.875 if land else .80)
    hw = 350 if land else 400
    L = {}
    stage = deck(w, h, w / 2, feet - 8, hw, 46)
    if name == "lotus":
        far = "".join(mountain(w, h, x * w, hz + 20, r * w, t * h, a, b, i) for i, (x, r, t, a, b) in enumerate((
            (.12, .26, .27, "#9cc8cf", "#c2e2df"), (.88, .30, .31, "#94c1cc", "#bfe0de"), (.50, .30, .20, "#aed4d6", "#cfe9e4"), (.30, .20, .15, "#86b8bf", "#b2d8d5"), (.70, .20, .13, "#86b8bf", "#b2d8d5"))))
        L["far"] = far
        m = "".join(bush(x * w, hz + 24, s, ("#4f9f86", "#62b096", "#3f8c76"), i) for i, (x, s) in enumerate(((-.01, 1.1), (.08, .8), (.40, .6), (.50, .55), (.60, .62), (.92, .85), (1.01, 1.15))))
        m += water(w, h, hz + 12, "#a9dcd8", "#4fa3a6", "#ffffff")
        sx, sy, ss = (w * .225, hz + 78, 1.02) if land else (w * .24, hz + 64, .92)
        m += f'<ellipse cx="{sx}" cy="{sy + 12}" rx="{300 * ss}" ry="26" fill="#2f7f86" opacity=".35"/>' + sala(sx, sy, ss)
        lamp(name, "mid", o, w, h, sx, sy - 118 * ss, 2.6)
        for dx in (-117, 117):
            lamp(name, "mid", o, w, h, sx + dx * ss, sy - 180 * ss, 1.0)
        m += coconut(w * (.84 if land else .90), hz + 70, 1.12 if land else 1.0, -50) + coconut(w * (.93 if land else 1.0), hz + 84, .92, 40)
        L["mid"] = m
        r = random.Random(5)
        b = ""
        for i in range(26 if land else 22):
            yy = hz + 100 + (h * .98 - hz - 100) * (i / 25) ** 1.1
            k = .4 + .8 * (yy - hz) / (h - hz)
            b += pad(r.uniform(0, 1) * w, yy, 92 * k, 27 * k, rot=r.uniform(-4, 4))
        for x, y, s, wh in ((.07, .80, .85, 0), (.17, .87, 1.0, 1), (.29, .79, .62, 0), (.73, .80, .7, 0), (.84, .86, 1.0, 1), (.93, .79, .8, 0)):
            b += lotus(x * w, y * h, s, wh, 40)
        L["near"] = b + stage
        L["front"] = "".join(pad(x * w, h * y, 170 * s, 46 * s, ("#4aa37c", "#2f7f60")) for x, y, s in ((.02, 1.0, 1.1), (.15, 1.02, .9), (.86, 1.02, .95), (.99, .99, 1.15))) \
            + lotus(w * .055, h * .945, 1.5, False, 80) + lotus(w * .135, h * .975, 1.05, True, 60) + lotus(w * .95, h * .945, 1.45, False, 80) + lotus(w * .875, h * .98, 1.0, True, 60)
    elif name == "rice":
        L["far"] = "".join(mountain(w, h, x * w, hz + 30, r * w, t * h, a, b, i + 9) for i, (x, r, t, a, b) in enumerate((
            (.20, .34, .33, "#a7cdb9", "#cfe6cf"), (.78, .36, .29, "#9fc8b6", "#c8e3cb"), (.50, .28, .20, "#8dbda6", "#badcc0"), (.02, .24, .20, "#7fb298", "#b0d6b4"), (1.0, .24, .23, "#7fb298", "#b0d6b4"))))
        m = ridge(w, h, hz + 2, 26, 2, "#6fb07a") + "".join(bush(x * w, hz + 12, s, ("#4f9a66", "#64ad75", "#3f8757"), i + 3) for i, (x, s) in enumerate(((.0, .8), (.33, .45), (.45, .4), (.66, .5), (1.0, .8))))
        m += palmyra(w * (.62 if land else .60), hz + 30, .82) + palmyra(w * (.88 if land else .93), hz + 40, 1.06) + palmyra(w * (.945 if land else .80), hz + 36, .8)
        m += ridge(w, h, hz + 44, 18, 8, "#8cc676")
        hx, hy, hs = (w * .215, hz + 74, 1.12) if land else (w * .25, hz + 70, 1.0)
        m += house(hx, hy, hs)
        lamp(name, "mid", o, w, h, hx - 62 * hs, hy - 133 * hs, 1.5)
        lamp(name, "mid", o, w, h, hx + 49 * hs, hy - 124 * hs, 1.5)
        L["mid"] = m
        b = ""
        cols = ("#a9d678", "#8cc866", "#bfdf82", "#7dbb5e", "#a5d070", "#6fae55")
        for i, c in enumerate(cols):
            yy = hz + 92 + (h - hz - 92) * (i / 6) ** 1.15
            b += ridge(w, h, yy, 20 + i * 3, 20 + i, c, (.8, 1.9, 3.1))
            r = random.Random(i)
            for k in range(70):
                x, y2 = r.uniform(-.04, 1.04) * w, yy + r.uniform(22, 34 + i * 12)
                q = 7 + i * 3
                b += f'<path d="M{x:.0f},{y2:.0f} l{-q * .5:.1f},{-q} M{x:.0f},{y2:.0f} l{q * .5:.1f},{-q} M{x:.0f},{y2:.0f} l0,{-q * 1.25:.1f}" stroke="#4d8f45" stroke-width="{1.4 + i * .35:.1f}" opacity=".5" stroke-linecap="round"/>'
        L["near"] = b + stage
        r = random.Random(4)
        L["front"] = "".join(tuft(x * w, h * 1.03, s, "#5fa84e", "#7fc060", i) for i, (x, s) in enumerate(((-.01, 1.7), (.04, 1.35), (.09, 1.5), (.14, 1.1), (.19, .9), (.81, .9), (.86, 1.15), (.91, 1.45), (.96, 1.3), (1.01, 1.7))))
    elif name == "sea":
        f = water(w, h, hz, "#bfe9e6", "#45b1b5", "#ffffff", 6)
        for i, (x, r, t, a, b) in enumerate(((.13, .10, .22, "#7fb9a6", "#a8d6bb"), (.24, .07, .13, "#90c6b2", "#b6dfc6"), (.80, .09, .19, "#84bdaa", "#abd8be"), (.90, .12, .26, "#74b09c", "#9dcfb3"), (.58, .06, .08, "#a4d2c4", "#c3e5d4"))):
            f = f + mountain(w, h, x * w, hz + 6, r * w * (1 if land else 1.5), t * h * (1 if land else .62), a, b, i + 30)
        L["far"] = f
        m = f'<g>{water(w, h, hz + 60, "#7fd3cf", "#3aa6ad", "#ffffff", 9)}</g>'
        m = m.replace('id="wa"', 'id="wb"').replace("url(#wa)", "url(#wb)")
        m += boat(w * (.235 if land else .30), hz + 128, 1.12 if land else 1.0)
        lamp(name, "mid", o, w, h, w * (.235 if land else .30) - 40, hz + 128 - 84, 1.5)
        L["mid"] = m
        b = ridge(w, h, h * (.79 if land else .755), 12, 41, "#e8fbf7", (.7, 1.6, 3.3)) + ridge(w, h, h * (.805 if land else .767), 14, 41, "#f7dfae", (.7, 1.6, 3.3)) + ridge(w, h, h * (.90 if land else .87), 16, 45, "#f1d199", (.6, 1.4, 2.7))
        b += coconut(w * (.90 if land else .95), h * (.90 if land else .82), 1.75 if land else 1.6, -110) + coconut(w * (.985 if land else 1.04), h * (.93 if land else .86), 1.4, -40)
        r = random.Random(8)
        for i in range(60):
            b += f'<circle cx="{r.uniform(0, 1) * w:.0f}" cy="{r.uniform(.84, 1.03) * h:.0f}" r="{r.uniform(1.5, 4):.1f}" fill="#d9b374" opacity=".6"/>'
        L["near"] = b + stage
        L["front"] = "".join(leaf(-.02 * w, h * (1.02 - i * .012), 330 - i * 12, -64 + i * 13, ("#2f8f72", "#49a986")[i % 2]) for i in range(6)) + "".join(leaf(1.02 * w, h * (1.02 - i * .012), 300 - i * 10, 244 - i * 13, ("#2f8f72", "#49a986")[i % 2]) for i in range(6)) \
            + "".join(blossom(x * w, h * y, s, i * 25) for i, (x, y, s) in enumerate(((.035, .93, 1.1), (.085, .975, .85), (.96, .93, 1.05), (.915, .98, .8))))
    else:                                                         # garden
        L["far"] = "".join(mountain(w, h, x * w, hz + 30, r * w, t * h, a, b, i + 50) for i, (x, r, t, a, b) in enumerate((
            (.10, .28, .18, "#b3cfd0", "#d3e6df"), (.90, .28, .20, "#b3cfd0", "#d3e6df")))) + chedi(w * (.385 if land else .36), hz + 40, .62, True) + chedi(w * .615 if land else w * .60, hz + 40, .62, True) \
            + "".join(bush(x * w, hz + 46, s, ("#7fb79f", "#92c5ad", "#6fa990"), i + 11) for i, (x, s) in enumerate(((.02, 1.0), (.14, .8), (.30, .6), (.44, .5), (.56, .5), (.70, .6), (.86, .8), (.98, 1.0))))
        m = ridge(w, h, hz + 56, 10, 60, "#8fc795")
        cx, cy, cs = (w * .245, hz + 98, 1.12) if land else (w * .20, hz + 84, 1.05)
        m += chedi(cx, cy, cs) + sala(w * (.775 if land else .80), hz + 98, .98 if land else .88)
        lamp(name, "mid", o, w, h, w * (.775 if land else .80), hz + 98 - 118 * .95, 2.6)
        lamp(name, "mid", o, w, h, cx, cy - 60 * cs, 3.2)
        m += "".join(bush(x * w, hz + 112, s, ("#4c9c73", "#5fae84", "#3d8862"), i + 21) for i, (x, s) in enumerate(((.03, .7), (.345, .55), (.65, .5), (.98, .75))))
        L["mid"] = m
        b = ridge(w, h, hz + 128, 10, 71, "#9fd08c", (.6, 1.5, 2.6)) + p(f"M{w * .47},{hz + 122} L{w * .53},{hz + 122} C{w * .60},{h * .85} {w * .80},{h} {w * .86},{h * 1.1} L{w * .14},{h * 1.1} C{w * .20},{h} {w * .40},{h * .85} {w * .47},{hz + 122} Z", "#f5e3c0", 'filter="url(#t)"')
        r = random.Random(12)
        for i in range(60):
            x = r.uniform(0, 1)
            if .22 < x < .78:
                continue
            y2 = r.uniform((hz + 150) / h, 1.0)
            b += blossom(x * w, y2 * h, .14 + .32 * (y2 - .6), r.uniform(0, 72))
        L["near"] = b + stage
        L["front"] = "".join(leaf(-.02 * w, h * (1.03 - i * .012), 300 - i * 12, -60 + i * 12, ("#2f8566", "#46a07c")[i % 2]) for i in range(6)) + "".join(leaf(1.02 * w, h * (1.03 - i * .012), 300 - i * 12, 240 - i * 12, ("#2f8566", "#46a07c")[i % 2]) for i in range(6)) \
            + "".join(blossom(x * w, h * y, s, i * 31) for i, (x, y, s) in enumerate(((.03, .92, 1.3), (.085, .965, 1.0), (.13, 1.0, .8), (.965, .92, 1.25), (.91, .965, 1.0), (.87, 1.0, .8))))
        # a flowering branch with lanterns across the top corners
        for f in (1, -1):
            br = p("M-20,60 C120,70 240,40 380,96 C300,72 200,86 120,96 C60,102 20,104 -20,104 Z", "#8a6247", 'filter="url(#t)"')
            rr = random.Random(30 + f)
            for i in range(11):
                br += leaf(20 + i * 34, 84 + rr.uniform(-10, 10), rr.uniform(80, 120), rr.uniform(-70, 80), ("#3d8f6c", "#55a882")[i % 2])
            for i in range(8):
                br += blossom(30 + i * 46, 74 + rr.uniform(-22, 34), rr.uniform(.55, .85), rr.uniform(0, 72))
            k = 1.0 if land else .8
            L["front"] += g(0 if f > 0 else w, 0, k, br, f"scale({f} 1)")
            for lx, ly in ((70, 262), (172, 208), (268, 300)) if land else ((90, 270), (230, 220)):
                X = lx * k if f > 0 else w - lx * k
                L["front"] += lantern(X, ly * k, k, ly - 90, ("#ffd98a", "#ffc3a0", "#fff0c2")[lx % 3], ("#c94f43", "#2f8f8a", "#c98f2b")[lx % 3])
                lamp(name, "front", o, w, h, X, ly * k, 1.7 * k)
    return w, h, L


def garland():
    """Jasmine garland with rose tassels, as hung on a car mirror. Hangs from the top centre."""
    b = f'<path d="M150,0 L150,96" stroke="{GOLD2}" stroke-width="5"/>'
    b += p("M150,60 C168,76 168,92 150,104 C132,92 132,76 150,60 Z", "url(#gold)", 'filter="url(#t)"')
    b += "".join(f'<g filter="url(#t)" transform="translate({150 + 78 * math.cos(a):.1f} {196 + 92 * math.sin(a):.1f}) rotate({math.degrees(a):.1f})"><ellipse rx="19" ry="12" fill="#fffefa" stroke="#dfe8d2" stroke-width="1.5"/><ellipse cx="-3" rx="8" ry="5" fill="#eef4df"/></g>' for a in (i * 2 * math.pi / 34 for i in range(34)))
    b += "".join(f'<circle cx="{150 + 61 * math.cos(a):.1f}" cy="{196 + 74 * math.sin(a):.1f}" r="7.5" fill="#6fae6b"/>' for a in (i * 2 * math.pi / 26 for i in range(26)))
    rose = lambda x, y, s: g(x, y, s, '<g filter="url(#t)"><circle r="22" fill="#c8324a"/><path d="M-20,-4 C-10,-24 14,-22 20,-4 C12,-14 -8,-14 -20,-4 Z" fill="#e5596c"/><path d="M-12,2 C-6,-12 10,-10 12,2 C6,-5 -6,-5 -12,2 Z" fill="#f08593"/><circle cy="4" r="5" fill="#a32038"/></g>')
    b += rose(150, 104, 1.0) + rose(150, 292, 1.35)
    for x, ln in ((104, 96), (150, 128), (196, 96)):
        top = 306
        b += f'<path d="M150,{top - 6} L{x},{top + 24}" stroke="#6fae6b" stroke-width="4"/>'
        for k in range(int(ln / 17)):
            b += f'<ellipse cx="{x}" cy="{top + 32 + k * 17}" rx="8" ry="10" fill="#fffefa" stroke="#dfe8d2" stroke-width="1.4"/>'
        yy = top + 34 + int(ln / 17) * 17
        b += p(f"M{x - 9},{yy - 6} C{x - 22},{yy + 26} {x - 8},{yy + 40} {x},{yy + 46} C{x + 8},{yy + 40} {x + 22},{yy + 26} {x + 9},{yy - 6} Z", "#c8324a", 'filter="url(#t)"')
        b += p(f"M{x - 3},{yy} C{x - 10},{yy + 22} {x - 4},{yy + 34} {x},{yy + 38} C{x + 2},{yy + 26} {x + 2},{yy + 10} {x - 3},{yy} Z", "#e5596c")
    return b


def cloud():
    """Thai scroll cloud."""
    b = ""
    for x, y, r in ((120, 120, 62), (210, 86, 84), (320, 104, 72), (410, 128, 54)):
        b += f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffffff"/>'
    b += '<rect x="66" y="118" width="390" height="66" rx="33" fill="#ffffff"/>'
    s = ""
    for x, y, r in ((120, 124, 40), (210, 92, 58), (320, 110, 48), (410, 132, 32)):
        for k in (1, .66, .34):
            s += f'<path d="M{x - r * k:.1f},{y + 4} A{r * k:.1f},{r * k:.1f} 0 1 1 {x + r * k:.1f},{y + 4}" fill="none" stroke="#dfeaf2" stroke-width="6" stroke-linecap="round"/>'
    return f'<g filter="url(#s)">{b}</g>{s}'


def band():
    """Seamless border strip, 480x96: lozenge flowers between gold lines."""
    b = f'<rect width="480" height="96" fill="#7b2d52"/><rect width="480" height="8" fill="url(#gold)"/><rect y="88" width="480" height="8" fill="url(#gold)"/><rect y="13" width="480" height="3" fill="{GOLD}" opacity=".7"/><rect y="80" width="480" height="3" fill="{GOLD}" opacity=".7"/>'
    for i in range(4):
        x = 60 + i * 120
        b += p(f"M{x},18 L{x + 44},48 L{x},78 L{x - 44},48 Z", "none", 'stroke="url(#gold)" stroke-width="4"')
        b += "".join(f'<path d="M0,0 C-9,-8 -8,-19 0,-25 C8,-19 9,-8 0,0 Z" transform="translate({x} 48) rotate({a})" fill="{"url(#gold)" if a % 90 == 0 else "#f4a9c0"}"/>' for a in range(0, 360, 45)) + f'<circle cx="{x}" cy="48" r="5" fill="{CREAM}"/>'
    for i in range(5):
        x = i * 120
        for f in (1, -1):
            b += p(f"M{x},{48} C{x - 14},{48 - 10 * f} {x - 10},{48 - 24 * f} {x},{48 - 32 * f} C{x + 10},{48 - 24 * f} {x + 14},{48 - 10 * f} {x},{48} Z", "#e9b949")
    return b


def paper(a, seed):
    """Adds a light paper grain so flat colours do not look digital."""
    r = np.random.default_rng(seed)
    n = r.normal(0, 1, a.shape[:2]).astype("f4")
    n = (n + np.roll(n, 1, 0) + np.roll(n, 1, 1)) * 1.1
    b = a.astype("f4")
    b[..., :3] += n[..., None]
    return b.clip(0, 255).round().astype("u1")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    only = sys.argv[2:] or ["lotus", "rice", "sea", "garden", "parts"]
    with tempfile.TemporaryDirectory() as tmp:

        def shot(name, body, x, y, w, h, scale=1.0, quality=90, size=None):
            pw, ph = round(w * scale), round(h * scale)
            Path(tmp, "a.html").write_text(f'<!doctype html><style>*{{margin:0}}body{{background:transparent;overflow:hidden}}svg{{display:block}}</style><svg xmlns="http://www.w3.org/2000/svg" width="{pw}" height="{ph}" viewBox="{x} {y} {w} {h}">{DEFS}{body}</svg>')
            subprocess.run([CHROME, "--headless", "--no-sandbox", "--hide-scrollbars", f"--user-data-dir={tmp}/p", "--force-device-scale-factor=1",
                            "--default-background-color=00000000", f"--window-size={pw},{ph + 200}", f"--screenshot={tmp}/a.png", f"file://{tmp}/a.html"],
                           check=True, capture_output=True, timeout=60)
            Image.open(f"{tmp}/a.png").crop((0, 0, pw, ph)).save(f"{tmp}/a.png")
            im = Image.open(f"{tmp}/a.png").convert("RGBA")
            a = paper(np.asarray(im.resize(size, Image.LANCZOS) if size else im), len(name))
            Image.fromarray(a).save(OUT / f"{name}.webp", quality=quality, method=4, alpha_quality=95)

        for s in only:
            if s == "parts":
                shot("garland", garland(), 40, 0, 220, 490, 1.3)
                shot("cloud", cloud(), 30, -20, 460, 230)
                shot("band", band(), 0, 0, 480, 96, 2, size=(512, 128))    # powers of two, so it can repeat
                continue
            for o in ("land", "port"):
                w, h, layers = scene_layers(s, o)
                for k, body in layers.items():
                    shot(f"{s}_{k}_{o}", body, -.05 * w, 0, 1.1 * w, 1.06 * h)
            (OUT / f"lamps_{s}.txt").write_text("\n".join(l for l in lamps if l.startswith(s)) + "\n")


if __name__ == "__main__":
    main()
