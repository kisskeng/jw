"""Renders the open pink car, its wheel, the cat balloon and the candy train with Blender Cycles (bpy).

Usage: props.py car | back | wheel | balloon | train | sled OUT.png [SAMPLES] [SCALE]
Sizes: car and back 1150x540, wheel 180x180, balloon 256x350, train 655x84, sled 1240x220. One unit is 100 px, z = 0 is the lower edge.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

import friends as F
from friends import ball, heart, mat, mesh, shape, star

what, out = sys.argv[1:3]
samples = int(sys.argv[3]) if len(sys.argv) > 3 else 48
scale = float(sys.argv[4]) if len(sys.argv) > 4 else 1
bpy.ops.wm.read_factory_settings(use_empty=True)
PINK, DEEP, WHITE = mat("carpink", (1, .44, .60), .28, .9), mat("deep", (.96, .24, .46), .3, .8), mat("white", (1, .96, .97), .3, .7)
DARK, GOLD, CREAM = mat("dark", (.20, .09, .16), .6), mat("gold", (1, .70, .24), .25, .6, metal=.35, emit=.1), mat("seat", (1, .90, .78), .7, 0, .5)
LILAC, MINT, LEMON, SKY = mat("lilac", (.70, .58, .98), .3, .7), mat("mint", (.46, .86, .70), .3, .7), mat("lemon", (1, .84, .40), .3, .7), mat("sky", (.50, .78, 1), .3, .7)
LAMP, RED, CHROME = mat("lamp", (1, .95, .74), .1, 1, emit=.5), mat("tail", (1, .20, .28), .2, 1, emit=.3), mat("chrome", (.93, .90, .95), .12, 1, metal=.7)


def tube(ps, r, m, k=12):
    ps = np.array(ps, float)
    n = len(ps)
    v = []
    for i in range(n):
        t = ps[min(i + 1, n - 1)] - ps[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        a = np.cross(t, (0, 1, 0) if abs(t[1]) < .9 else (1, 0, 0))
        a /= np.linalg.norm(a)
        b = np.cross(t, a)
        v += [ps[i] + r * (a * math.cos(q) + b * math.sin(q)) for q in np.linspace(0, 2 * math.pi, k, endpoint=False)]
    f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)]
    return mesh("tube", v, f + [tuple(range(k)), tuple(range(n * k - 1, (n - 1) * k - 1, -1))], m)


def spline(ps, n=14):
    """smooth closed outline through points"""
    p, o = np.array(ps, float), []
    c = len(p)
    for i in range(c):
        a, b, d, e = p[i - 1], p[i], p[(i + 1) % c], p[(i + 2) % c]
        for t in np.linspace(0, 1, n, endpoint=False):
            o.append(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t + (3 * b - a - 3 * d + e) * t ** 3))
    return [tuple(q) for q in o]


def lathe(prof, c, m, n=40, axis="y"):
    v = []
    for r, d in prof:
        for a in np.linspace(0, 2 * math.pi, n, endpoint=False):
            v.append((c[0] + r * math.cos(a), c[1] + d, c[2] + r * math.sin(a)) if axis == "y" else (c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] + d))
    return mesh("lathe", v, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)], m)


def arc(cx, cz, r, a0, a1, y, n=24):
    return [(cx + r * math.cos(a), y, cz + r * math.sin(a)) for a in np.linspace(a0, a1, n)]


def body(front=True):
    """a round little convertible, driving to the right"""
    top = [(.75, 2.35), (1.2, 2.72), (2.2, 2.80), (4.6, 2.66), (7.6, 2.68), (8.6, 2.66), (10.0, 2.36), (10.75, 1.80)]
    o = spline(top + [(10.9, 1.2), (10.4, .82), (5.7, .78), (1.1, .82), (.55, 1.2), (.52, 1.8)])
    if front:
        shape(o[::-1], (0, 0, 0), 2.2, PINK, bevel=.42)
        for x in (2.48, 9.04):                                              # wheel houses
            shape([(1.0 * math.cos(a), 1.0 * math.sin(a)) for a in np.linspace(-.02, math.pi + .02, 30)][::-1], (x, -1.12, .84), .06, DARK, bevel=.01)
            tube(arc(x, .84, 1.06, -.05, math.pi + .05, -1.12), .085, WHITE)
        tube([(3.6, -1.14, 1.0), (7.9, -1.14, 1.0)], .10, WHITE)                # side strip
        tube([(.95, -1.10, 1.78), (3, -1.16, 1.86), (7, -1.16, 1.86), (10.4, -1.08, 1.70)], .045, WHITE)
        tube([(7.35, -1.13, 2.56), (7.45, -1.15, 1.9), (7.2, -1.14, 1.15)], .022, DEEP)        # door
        tube([(4.25, -1.13, 2.56), (4.15, -1.15, 1.9), (4.3, -1.14, 1.15)], .022, DEEP)
        tube([(4.55, -1.20, 2.16), (5.1, -1.24, 2.16)], .06, CHROME)
        for x, z, r, m in ((5.75, 1.52, .30, WHITE), (6.45, 1.44, .20, LILAC), (5.14, 1.42, .20, LEMON)):
            shape(heart(r), (x, -1.13, z), .10, m, bevel=.035)
        ball((10.32, -.78, 1.98), (.36, .36, .36), CHROME)
        ball((10.44, -.84, 1.99), (.29, .32, .29), LAMP)
        ball((.80, -.98, 1.90), (.15, .22, .24), RED)
        tube([(10.0, -1.06, .98), (10.95, -.7, 1.02), (11.1, 0, 1.02)], .13, CHROME)
        tube([(1.3, -1.06, .98), (.45, -.7, 1.02), (.3, 0, 1.02)], .13, CHROME)
        tube([(1.0, -.86, 2.68), (2.2, -1.0, 2.84), (4.6, -1.02, 2.72), (7.4, -1.0, 2.74)], .10, WHITE)   # rim of the open top
        tube([(7.45, -.92, 2.70), (7.05, -.90, 3.35), (6.72, -.86, 3.88)], .075, CHROME)               # windscreen
        ball((7.62, -1.14, 2.92), (.17, .13, .14), PINK)
        shape(spline([(2.0, 0), (2.0, .55), (2.5, .62), (3.1, .55), (3.1, 0)][::-1]), (-1.55, .2, 2.70), .9, LILAC, bevel=.12)      # luggage on the tail
        tube([(.98, -.28, 2.72), (.98, -.30, 3.3)], .05, WHITE)
    else:
        shape(o[::-1], (0, .9, .10), .3, DEEP, bevel=.12)
        for x in (2.5, 4.35, 6.05):
            shape(spline([(-.42, 0), (-.50, 1.0), (-.28, 1.5), (.18, 1.5), (.36, 1.0), (.34, 0)])[::-1], (x, .6, 2.1), 1.2, CREAM, bevel=.16)
        tube([(7.2, .92, 2.7), (6.85, .90, 3.4), (6.55, .86, 3.9)], .07, CHROME)
        tube(arc(6.78, 2.98, .40, -.4, 5.9, .2), .065, WHITE)


def wheel():
    lathe([(0, .2), (.80, .2), (.90, .1), (.90, -.14), (.80, -.24), (.62, -.26), (.60, -.16), (0, -.16)], (.9, 0, .9), DARK)
    lathe([(.62, -.20), (.60, -.27), (.50, -.28), (.49, -.20)], (.9, 0, .9), WHITE)
    lathe([(0, -.19), (.52, -.18)], (.9, 0, .9), PINK)
    for i in range(5):
        a = 2 * math.pi * i / 5
        ball((.9 + .25 * math.sin(a), -.24, .9 + .25 * math.cos(a)), (.155, .06, .155), WHITE)
    ball((.9, -.30, .9), (.13, .07, .13), GOLD)


def sled():
    """a long cloud that carries everybody down the hill"""
    rng = np.random.default_rng(8)
    cloud = mat("cloud", (.97, .95, 1), .8, 0, .5)
    for i in range(34):
        q = i / 33
        r = (.42 + .20 * math.sin(q * 3.14)) * rng.uniform(.85, 1.15)
        ball((.62 + 11.2 * q, rng.uniform(-.4, .2), .62 + rng.uniform(-.06, .16)), (r, r, r), cloud)
    for i in range(12):
        ball((1.0 + 10.5 * i / 11, -.2, .42), (.62, .5, .36), cloud)
    for i, m in enumerate((LEMON, PINK, LILAC, MINT, SKY)):
        shape(star(.26) if i % 2 == 0 else heart(.24), (1.75 + 2.2 * i, -1.05, .70), .12, m, bevel=.04)
    tube([(11.6, -.3, .8), (12.05, -.3, 1.25), (12.0, -.3, 1.6)], .07, PINK)
    shape(star(.36), (11.95, -.3, 1.78), .16, GOLD, bevel=.05)


def balloon():
    c = (1.28, 0, 2.25)
    n = 12
    ms = (PINK, WHITE, LILAC)
    for i in range(n):                                                       # round balloon of soft segments
        v, k = [], 24
        for q in np.linspace(0, 1, k):
            t = math.pi * q
            r = 1.12 * math.sin(t) ** .92 if q < .55 else 1.12 * math.sin(t) ** .92 * (1 - .16 * (q - .55) / .45) + .16 * (q - .55) / .45
            for j in range(9):
                a = 2 * math.pi * (i + j / 8) / n
                b = 1 + .05 * math.sin(math.pi * j / 8)
                v.append((c[0] + r * b * math.cos(a), r * b * math.sin(a), c[2] + 1.10 * math.cos(t) * (1 if q < .5 else 1.12)))
        mesh("seg", v, [(p * 9 + j, (p + 1) * 9 + j, (p + 1) * 9 + j + 1, p * 9 + j + 1) for p in range(k - 1) for j in range(8)], ms[i % 3])
    for s in (-1, 1):                                                        # ears, closed eyes, blush: a sleepy cat
        ball((c[0] + s * .70, .1, 3.10), (.30, .16, .40), PINK, (0, s * 32, 0))
        ball((c[0] + s * .70, -.04, 3.08), (.17, .08, .25), WHITE, (0, s * 32, 0))
        tube([(c[0] + s * .42 + .17 * math.cos(a), -1.13 + .05 * abs(math.cos(a)), 2.36 + .13 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 12)], .032, DARK)
        ball((c[0] + s * .68, -.93, 2.10), (.15, .05, .09), DEEP)
        tube([(c[0] + s * .085 + .085 * math.cos(a), -1.18, 2.13 + .06 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 9)], .022, DARK)
        tube([(c[0] + s * .19, -.1, 1.06), (c[0] + s * .20, -.1, .50)], .018, WHITE)
    ball((c[0], -1.19, 2.18), (.05, .03, .035), DEEP)
    lathe([(0, .08), (.20, .08), (.27, .50), (.24, .52), (0, .30)], (c[0], 0, 0), GOLD, axis="z")
    lathe([(.27, .46), (.31, .50), (.27, .54)], (c[0], 0, 0), WHITE, axis="z")


def train():
    for i, m in enumerate((LILAC, LEMON, MINT, PINK)):
        x = .62 + i * 1.24
        shape(spline([(-.54, .22), (-.56, .46), (-.44, .62), (0, .66), (.44, .62), (.56, .46), (.54, .22), (0, .16)], 6)[::-1], (x, 0, 0), .5, m, bevel=.07)
        for j in range(3):
            ball((x - .30 + j * .30, -.27, .46), (.10, .03, .10), LAMP)
        for j in range(5):
            ball((x - .40 + j * .20, 0, .64), (.12, .24, .07), WHITE)
        for s in (-.32, .32):
            ball((x + s, -.24, .14), (.12, .05, .12), DARK)
            ball((x + s, -.29, .14), (.055, .03, .055), WHITE)
    shape(spline([(5.05, .20), (5.05, .60), (5.35, .66), (5.62, .48), (6.1, .48), (6.36, .36), (6.36, .20), (5.7, .16)], 6)[::-1], (0, 0, 0), .5, DEEP, bevel=.07)
    ball((5.30, -.27, .47), (.12, .03, .10), LAMP)
    lathe([(0, .40), (.07, .40), (.12, .74), (0, .74)], (6.0, 0, 0), GOLD, axis="z")
    ball((6.38, -.05, .34), (.08, .10, .08), LAMP)
    shape(heart(.12), (5.72, -.26, .33), .06, WHITE, bevel=.02)
    for x in (5.25, 5.62, 6.02):
        ball((x, -.24, .14), (.13, .05, .13), DARK)
        ball((x, -.29, .14), (.06, .03, .06), GOLD)


SIZE = dict(car=(11.5, 5.4), back=(11.5, 5.4), wheel=(1.8, 1.8), balloon=(2.56, 3.5), train=(6.55, .84), sled=(12.4, 2.2))
dict(car=lambda: body(True), back=lambda: body(False), wheel=wheel, balloon=balloon, train=train, sled=sled)[what]()
w, h = SIZE[what]
F.stage(int(h * 100 * scale), samples, (0, w, 0, h))
for o in bpy.data.objects:                                                    # the light follows the size of the thing
    if o.type == "LIGHT":
        o.location = Vector((w / 2, 0, h / 2)) + (o.location - Vector((0, 0, 1.6)))
if what in ("car", "back"):
    sc = bpy.context.scene
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.data.energy *= 2.1
            o.data.size *= 1.6
            o.location = Vector((w / 2, 0, h / 2)) + (o.location - Vector((w / 2, 0, h / 2))) * 1.35
r = bpy.context.scene.render
r.resolution_x = int(w * 100 * scale)
r.filepath = str(Path(out).resolve())
bpy.ops.render.render(write_still=True)
