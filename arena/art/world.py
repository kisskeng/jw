"""Geometry of the block arena, the crystal blaster and the block bots. All of it is original.

Usage: world.py ASSETDIR      writes world.bin (see save()) and leaves the arena for bake.py
Units are metres, y is up, the camera looks along -z.
"""
import math
import random
import struct
import sys

import numpy as np

EYE = np.array([0, 1.9, 9.0])
ATLAS = 2048

# ---- arena: boxes x0 x1 y0 y1 z0 z1 material (0 block, 1 accent) -----------------------------------------------------
BOXES = [
    (-14, -8.2, 0, 7.5, -4, 5, 0), (-13, -7.4, 0, 11, -11, -4.6, 0), (-8.2, -6.2, 0, 3.4, -4.4, -1.6, 0),
    (-7.4, -4.6, 0, 5.4, -13, -9, 0), (-7.4, -4.4, 7.2, 9.0, -9.6, -7, 1), (-5.9, -3.6, 0, .9, -4.2, -2.0, 1),
    (6.4, 9.6, 0, 10, -5.4, -2.2, 0), (9.6, 15, 0, 13, -13, -5.4, 0), (9.6, 14, 0, 5.6, -2.2, 5, 0),
    (4.0, 6.2, 0, .7, -2.6, -.6, 1), (5.4, 8.2, 0, 4.4, -12, -9, 0), (5.0, 9.6, 6.4, 7.5, -9.2, -7.4, 1),
    (-4.6, 5.4, 5.6, 6.6, -15.6, -13.8, 0), (-4.4, -1.8, 0, 12, -24, -21, 0), (2.6, 6.0, 0, 9, -25, -22, 0),
    (-12, -7, 0, 15, -23, -17, 0), (8, 14, 0, 16, -24, -17, 0), (-1.2, 2.0, 0, 3.0, -21, -18, 1),
    (-17, -13, 0, 19, -34, -28, 0), (13, 18, 0, 21, -35, -28, 0), (-7, -3, 0, 7, -34, -30, 0), (3, 8, 0, 14, -36, -31, 0),
    (.9, 3.4, 0, 3.6, -12.4, -8.6, 0),
    # floating
    (-3.2, -1.2, 8.8, 9.6, -19, -17, 1), (3.0, 4.6, 10.4, 11.2, -20, -18.4, 0), (-10, -8.4, 15.4, 16.4, -16, -14.4, 1),
]
WEDGE = (-3.4, .9, 0, 3.6, -12.4, -8.6)                        # rises to the right, up to the block next to it
FLOOR = (-22, 22, -40, 10)
STRIPS = [                                                      # glowing edges: box, colour 0 or 1
    (-5.95, -3.55, .78, .86, -2.02, -1.95, 0), (-3.62, -3.55, .78, .86, -4.2, -2.0, 0),
    (3.95, 6.25, .58, .66, -.62, -.55, 1), (3.95, 4.02, .58, .66, -2.6, -.6, 1),
    (-7.4, -4.4, 7.12, 7.22, -7.02, -6.95, 1), (5.0, 6.4, 6.32, 6.42, -7.42, -7.35, 0),
    (-4.6, 5.4, 5.52, 5.62, -13.82, -13.75, 0), (-8.24, -8.16, 0, 7.5, 4.93, 5.03, 0), (6.36, 6.44, 0, 10, -2.24, -2.16, 1),
    (-7.44, -7.36, 0, 11, -4.64, -4.56, 1), (.9, 3.4, 3.5, 3.6, -8.62, -8.55, 1), (-1.2, 2.0, 2.9, 3.0, -18.02, -17.95, 0),
    (-3.2, -1.2, 8.75, 8.83, -17.02, -16.95, 0), (9.56, 9.64, 0, 13, -5.44, -5.36, 0), (8, 8.1, 0, 16, -17.02, -16.92, 1), (-7.1, -7, 0, 15, -17.02, -16.92, 0),
]
CLUSTERS = [                                                    # crystals: x y z size count seed
    (-6.4, 0, -.9, 1.15, 7, 1), (6.9, 0, -1.2, 1.25, 8, 2), (-3.9, 0, -8.4, .9, 6, 3), (4.6, 0, -8.6, 1.1, 7, 4), (-7.0, 3.4, -3.0, .7, 5, 5),
    (2.6, 3.6, -11.6, .75, 5, 6), (-5.9, 9.0, -8.6, .8, 5, 7), (8.0, 7.5, -8.4, .9, 5, 8), (-2.2, 9.6, -18, .9, 6, 9), (0, 0, -16.5, 1.4, 8, 10), (-8.6, 0, 5.4, .8, 5, 11)]


def unit(v):
    return v / np.linalg.norm(v)


class Faces:
    """Flat polygons with room in the light atlas."""
    def __init__(self):
        self.f = []                                             # corners (n,3), normal, local (n,2), size, material

    def quad(self, a, b, d, material, tri=False):
        """a is the origin, b along u, d along v."""
        a, b, d = (np.array(p, float) for p in (a, b, d))
        u, v = b - a, d - a
        su, sv = np.linalg.norm(u), np.linalg.norm(v)
        n = unit(np.cross(u, v))
        pts, loc = [a, b, b + v, d], [(0, 0), (su, 0), (su, sv), (0, sv)]
        if tri:
            pts, loc = [a, b, b + v], [(0, 0), (su, 0), (su, sv)]
        seen = any(np.dot(n, np.array([ex, ey, ez]) - p) > 0 for p in pts for ex in (-2.5, 2.5) for ey in (1, 4) for ez in (8, 10))
        if seen and max(p[2] for p in pts) > -60:
            self.f.append((np.array(pts), n, np.array(loc), (su, sv), material))

    def box(self, x0, x1, y0, y1, z0, z1, m):
        self.quad((x0, y0, z1), (x1, y0, z1), (x0, y1, z1), m)
        self.quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z1), m)
        self.quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z0), m)
        self.quad((x0, y1, z1), (x1, y1, z1), (x0, y1, z0), m)
        self.quad((x0, y0, z0), (x1, y0, z0), (x0, y0, z1), m)

    def pack(self):
        """Shelf packing; near faces get more texels."""
        dens = []
        for pts, *_ in self.f:
            near = min(np.linalg.norm(p - EYE) for p in [*pts, pts.mean(0)])
            dens.append(1 / max(5.0, near) ** .8)
        lo, hi = 1.0, 2000.0
        for _ in range(30):
            k = (lo + hi) / 2
            r = self._try([k * d for d in dens])
            lo, hi = (k, hi) if r else (lo, k)
        return self._try([lo * d for d in dens])

    def _try(self, dens):
        items = sorted(((max(3, round(f[3][1] * d)), max(3, round(f[3][0] * d)), i) for i, (f, d) in enumerate(zip(self.f, dens))), reverse=True)
        out, x, y, row = [None] * len(items), 2, 2, 0
        for h, w, i in items:
            if w > ATLAS - 4:
                w = ATLAS - 4
            if x + w + 2 > ATLAS:
                x, y, row = 2, y + row + 5, 0
            if y + h + 2 > ATLAS:
                return None
            out[i] = (x, y, w, h)
            x, row = x + w + 5, max(row, h)
        return out


def arena():
    F = Faces()
    x0, x1, z0, z1 = FLOOR
    # the floor in pieces, so that near ones get finer light
    for zz in ((z1, 4), (4, -2), (-2, -8), (-8, -16), (-16, z0)):
        xs = (x0, -8, 0, 8, x1)
        for a, b in zip(xs, xs[1:]):
            F.quad((a, 0, zz[0]), (b, 0, zz[0]), (a, 0, zz[1]), 3)
    for b in BOXES:
        F.box(*b)
    x0, x1, y0, y1, z0, z1 = WEDGE
    F.quad((x0, y0, z1), (x1, y0, z1), (x0, y1, z1), 0, tri=True)
    F.quad((x0, y0, z1), (x1, y1, z1), (x0, y0, z0), 1)
    for s in STRIPS:
        F.box(*s[:6], 4 + s[6])
    return F


def triangles(F, place):
    """Vertex: position 3, normal 3, light uv 2, local 2, size 2, material 1."""
    out = []
    for (pts, n, loc, (su, sv), m), (x, y, w, h) in zip(F.f, place):
        uv = np.array([(x + l[0] / su * w, y + l[1] / sv * h) for l in loc]) / ATLAS
        order = (0, 1, 2) if len(pts) == 3 else (0, 1, 2, 0, 2, 3)
        for i in order:
            out.append([*pts[i], *n, *uv[i], *loc[i], su, sv, m])
    return np.array(out, "f4")


# ---- crystals --------------------------------------------------------------------------------------------------------
def crystal(base, axis, length, radius, r, tip=.35, sides=6, back=.0, squash=1.0):
    """A faceted crystal with flat normals. Vertex: position 3, normal 3, shade 1, glow 1."""
    axis = unit(np.array(axis, float))
    side = unit(np.cross(axis, [0.13, 1, .21] if abs(axis[1]) < .9 else [1, .1, .2]))
    up = np.cross(side, axis)
    base = np.array(base, float)
    ring = lambda t, k: [base + axis * length * (t + r.uniform(-.03, .03)) + radius * k * r.uniform(.84, 1.14)
                         * (side * math.cos(a) + up * squash * math.sin(a)) for a in (i * 2 * math.pi / sides + r.uniform(-.12, .12) for i in range(sides))]
    rings = [ring(0, .72), ring(.18, 1.0), ring(1 - tip, .86)]
    top, low = base + axis * length, base - axis * length * back
    tris = []
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            tris += [(a[i], a[j], b[j], 0), (a[i], b[j], b[i], 0)]
    for i in range(sides):
        j = (i + 1) % sides
        tris.append((rings[-1][i], rings[-1][j], top, 1))
        tris.append((rings[0][j], rings[0][i], low, 0))
    centre = base + axis * length * .5
    out = []
    for a, b, c, t in tris:
        n = np.cross(b - a, c - a)
        if np.linalg.norm(n) < 1e-9:
            continue
        n = unit(n)
        m = (a + b + c) / 3
        if np.dot(n, m - centre - axis * np.dot(m - centre, axis)) < 0:
            n, b, c = -n, c, b
        shade = r.uniform(.72, 1.12) + .12 * t
        for q in (a, b, c):
            out.append([*q, *n, shade, np.clip(np.dot(q - base, axis) / length, 0, 1)])
    return out


def clusters():
    out = []
    for x, y, z, s, n, seed in CLUSTERS:
        r = random.Random(seed)
        for i in range(n):
            a = i * 2.4 + r.uniform(-.3, .3)
            lean = 0 if i == 0 else r.uniform(.35, .8)
            ln = s * (1.75 if i == 0 else r.uniform(.6, 1.2))
            d = 0 if i == 0 else s * r.uniform(.15, .38)
            out += crystal((x + d * math.cos(a), y - .06, z + d * math.sin(a)), (lean * math.cos(a), 1, lean * math.sin(a)), ln, s * (.24 if i == 0 else r.uniform(.11, .19)), r, tip=.3)
    return np.array(out, "f4")


def blaster():
    """Points along -z, muzzle at (0, 0, -2.3)."""
    r = random.Random(21)
    o = []
    o += crystal((0, 0, -.1), (0, .01, -1), 2.2, .125, r, tip=.12)                                    # barrel
    o += crystal((.03, .06, .1), (.0, .03, -1), 1.55, .13, r, tip=.25)
    o += crystal((-.05, -.05, .15), (-.02, -.02, -1), 1.35, .15, r, tip=.3)
    o += crystal((0, -.02, 1.15), (0, .02, -1), 1.75, .235, r, tip=.25, back=.05)                     # body
    o += crystal((.10, -.12, .95), (.05, -.05, -1), 1.2, .19, r, tip=.3, back=.1)
    o += crystal((-.12, .04, .9), (-.05, .03, -1), 1.1, .17, r, tip=.35, back=.1)
    o += crystal((.02, -.1, .75), (.06, -.32, 1), 1.5, .23, r, tip=.2, back=.1)                       # stock
    o += crystal((.10, -.05, .85), (.10, -.18, 1), 1.2, .18, r, tip=.25, back=.1)
    o += crystal((0, .27, .62), (0, 0, -1), 1.0, .125, r, tip=.10, sides=8)                           # scope
    o += crystal((0, .27, -.22), (0, 0, -1), .30, .165, r, tip=.45, sides=8)
    o += crystal((0, .27, .50), (0, 0, 1), .32, .165, r, tip=.30, sides=8)
    for z in (.35, -.05):
        o += crystal((0, .06, z), (0, 1, 0), .22, .055, r)
    for i in range(9):                                                                                # spikes below the barrel, pointing back
        z = -2.0 + i * .22
        o += crystal((r.uniform(-.03, .03), -.06, z), (r.uniform(-.25, .25), -1, .75), .26 + .035 * i + r.uniform(0, .06), .05 + .006 * i, r, tip=.6)
    for i in range(14):                                                                               # shards along the sides
        z = -1.9 + i * .19
        s = 1 if i % 2 else -1
        o += crystal((s * .07, r.uniform(-.02, .1), z), (s * r.uniform(.25, .6), r.uniform(.05, .5), -1), r.uniform(.28, .48), r.uniform(.045, .085), r, tip=.55)
    o += crystal((0, .02, -1.92), (0, .55, -1), .42, .07, r, tip=.6)
    o += crystal((0, -.02, -1.92), (.35, -.3, -1), .40, .06, r, tip=.6)
    o += crystal((0, -.02, -1.92), (-.4, .1, -1), .38, .06, r, tip=.6)
    return np.array(o, "f4")


# ---- toon meshes: position 3, normal 3, colour 3, bone 1, uv 2 -------------------------------------------------------
def rounded(c, s, rad, col, bone, n=3, tilt=None):
    c, s = np.array(c, float), np.array(s, float) / 2
    inner = np.maximum(s - rad, 0)
    out = []
    for ax in range(3):
        for sg in (1, -1):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            fine = (.35,) if n > 3 else ()                       # more steps round the big parts
            gu, gv = (sorted({-s[k], -inner[k], inner[k], s[k], *(e * (s[k] - rad * f) for f in fine for e in (-1, 1))}) for k in (u, v))

            def pt(a, b):
                p = np.zeros(3)
                p[ax], p[u], p[v] = sg * s[ax], a, b
                q = np.clip(p, -inner, inner)
                nn = unit(p - q)
                return q + nn * rad, nn
            for i in range(len(gu) - 1):
                for j in range(len(gv) - 1):
                    q = [pt(gu[i], gv[j]), pt(gu[i + 1], gv[j]), pt(gu[i + 1], gv[j + 1]), pt(gu[i], gv[j + 1])]
                    for k in ((0, 1, 2, 0, 2, 3) if sg > 0 else (0, 2, 1, 0, 3, 2)):
                        out.append([*q[k][0], *q[k][1], *col, bone, -1, -1])
    out = np.array(out)
    if tilt is not None:
        a, b = math.cos(tilt), math.sin(tilt)
        R = np.array([[a, -b, 0], [b, a, 0], [0, 0, 1]])
        out[:, :3], out[:, 3:6] = out[:, :3] @ R.T, out[:, 3:6] @ R.T
    out[:, :3] += c
    return out.tolist()


def panel(c, w, h, col, bone, uv):
    x, y, z = c
    q = [(-w / 2, -h / 2, 0, 1), (w / 2, -h / 2, 1, 1), (w / 2, h / 2, 1, 0), (-w / 2, h / 2, 0, 0)]
    return [[x + q[k][0], y + q[k][1], z, 0, 0, 1, *col, bone, uv + q[k][2], q[k][3]] for k in (0, 1, 2, 0, 2, 3)]


# pivots of the six bones; Scene.java has the same numbers
PIVOT = [(0, .92, 0), (0, 1.24, 0), (-.42, 1.18, 0), (.42, 1.18, 0), (-.17, .62, 0), (.17, .62, 0)]


def bot(kind):
    main, light, dark = [((.93, .20, .22), (1, .52, .45), (.55, .08, .14)), ((.17, .48, .98), (.48, .78, 1), (.07, .22, .58)),
                         ((1, .76, .12), (1, .92, .50), (.70, .42, .04)), ((.58, .30, .95), (.82, .62, 1), (.30, .12, .60))][kind]
    ink, white = (.09, .10, .17), (.97, .97, 1)
    o = []
    o += rounded((0, .93, 0), (.62, .60, .38), .07, main, 0)
    o += rounded((0, .70, 0), (.64, .10, .40), .04, dark, 0)
    o += rounded((0, 1.0, .20), (.26, .26, .05), .025, light, 0, tilt=math.pi / 4)
    o += rounded((0, 1.60, 0), (.80, .68, .66), .13, main, 1, 4)                                         # big cartoon head
    o += rounded((0, 1.58, .325), (.64, .46, .06), .03, ink, 1)
    o += panel((0, 1.58, .358), .60, .42, white, 1, 0)                                                # face, drawn from the atlas
    for s in (-1, 1):
        a, l = (2, 4) if s < 0 else (3, 5)
        o += rounded((s * .43, .96, 0), (.21, .52, .24), .07, main, a)
        o += rounded((s * .43, .68, 0), (.25, .20, .28), .08, white, a)
        o += rounded((s * .17, .42, 0), (.25, .46, .28), .06, dark, l)
        o += rounded((s * .17, .11, .04), (.29, .22, .40), .08, white, l)
    if kind == 0:                                                                                     # little horns
        for s in (-1, 1):
            o += rounded((s * .28, 2.0, 0), (.12, .24, .12), .05, white, 1, tilt=-s * .35)
    elif kind == 1:                                                                                   # headphones
        o += rounded((0, 1.99, 0), (.94, .10, .16), .05, light, 1)
        for s in (-1, 1):
            o += rounded((s * .46, 1.62, 0), (.16, .38, .34), .07, light, 1)
            o += rounded((s * .46, 1.86, 0), (.09, .26, .14), .04, light, 1)
    elif kind == 2:                                                                                   # crown
        o += rounded((0, 1.98, 0), (.52, .10, .44), .03, light, 1)
        for x, z in ((-.2, .17), (0, .17), (.2, .17), (-.2, -.17), (.2, -.17)):
            o += rounded((x, 2.10, z), (.11, .20, .08), .035, light, 1, tilt=0)
        o += rounded((0, 2.0, .22), (.09, .09, .04), .02, (.95, .2, .35), 1)
    else:                                                                                             # cat ears
        for s in (-1, 1):
            o += rounded((s * .26, 1.98, 0), (.24, .24, .14), .045, main, 1, tilt=math.pi / 4)
            o += rounded((s * .26, 1.98, .06), (.13, .13, .06), .025, light, 1, tilt=math.pi / 4)
    return np.array(o, "f4")


def arm():
    """White sleeve and glove that hold the blaster; bone 0."""
    o = rounded((-.02, -.24, -.42), (.27, .22, .34), .09, (1, 1, 1), 0)
    o += rounded((-.17, -.16, -.42), (.09, .20, .28), .04, (.96, .96, 1), 0)
    s = np.array(rounded((0, 0, 0), (.30, .30, 1.7), .10, (.93, .94, 1), 0))
    a, b = .52, -.42                                                                                  # down and to the left, towards the player
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    for k in (0, 3):
        s[:, k:k + 3] = s[:, k:k + 3] @ (Ry @ Rx).T
    s[:, :3] += np.array([-.40, -.74, .30])
    return np.array(o + s.tolist(), "f4")


def target():
    """A thick disc facing +z; uv 1 marks the painted front (atlas slot 8)."""
    o = []
    n = 28
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        A, B = (math.cos(a), math.sin(a)), (math.cos(b), math.sin(b))
        for q in ((0, 0), A, B):
            o.append([q[0] * .5, q[1] * .5, .05, 0, 0, 1, 1, 1, 1, 0, 8 + .5 + q[0] * .5, .5 - q[1] * .5])
        for q, z in ((A, .05), (A, -.05), (B, -.05), (A, .05), (B, -.05), (B, .05)):
            o.append([q[0] * .5, q[1] * .5, z, q[0], q[1], 0, .93, .22, .25, 0, -1, -1])
    return np.array(o, "f4")


def save(path):
    F = arena()
    place = F.pack()
    parts = [triangles(F, place), clusters(), blaster()] + [bot(k) for k in range(4)] + [arm(), target()]
    with open(path, "wb") as f:
        f.write(struct.pack("<i", len(parts)))
        for p in parts:
            f.write(struct.pack("<ii", p.shape[0], p.shape[1]))
        for p in parts:
            f.write(p.astype("<f4").tobytes())
        solid = BOXES                                            # for finding where a shot lands
        f.write(struct.pack("<i", len(solid)))
        f.write(np.array([b[:6] for b in solid], "<f4").tobytes())
    return parts


if __name__ == "__main__":
    print([p.shape for p in save(sys.argv[1].rstrip("/") + "/world.bin")])
