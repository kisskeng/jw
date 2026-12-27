"""Builds and renders the five invented winter places with Blender Cycles (bpy). Nothing here is a real place.

Usage: places.py PLACE LAYER PASS OUT.png [SAMPLES] [SCALE]
  PLACE 0 village, 1 frozen lake, 2 ice castle, 3 slide hill, 4 snow field with viaduct
  LAYER far | mid | near      PASS day (sun and sky) | glow (only lamps, windows and ice light)
"""
import math
import random
import sys

import bpy
import numpy as np

place, layer, kind, out = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
samples = int(sys.argv[5]) if len(sys.argv) > 5 else 48
scale = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
GLOW = kind == "glow"
random.seed(place * 7 + 3)
rng = np.random.default_rng(place + 11)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
NOW = "mid"                                     # layer that new objects belong to


def mat(name, c, emit=0.0, day=0.35, rough=1.0, metal=0.0, trans=0.0, vcol=False, spec=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree
    b = n.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Transmission Weight"].default_value = trans
    if emit:
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = emit if GLOW else emit * day
    if vcol:
        a = n.nodes.new("ShaderNodeVertexColor")
        a.layer_name = "c"
        n.links.new(a.outputs[0], b.inputs["Base Color"])
    return m


SNOW = mat("snow", (.90, .93, .98))
WOOD = mat("wood", (.30, .15, .075))
WOOD2 = mat("wood2", (.42, .23, .12))
DARK = mat("dark", (.10, .06, .05))
WARM = mat("warm", (1, .60, .22), 9, .30)
STONE = mat("stone", (.42, .42, .48))
RED = mat("red", (.72, .06, .07))


def add(name, v, f, m, smooth=False, col=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in v], [], f)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if col is not None:
        a = me.color_attributes.new("c", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.c_[col, np.ones(len(col))].astype("f4").ravel())
    o["layer"] = NOW
    return o


def box(x, y, z, w, d, h, m, rot=0.0, bevel=0.0):
    """centre x, y; bottom z"""
    a = math.radians(rot)
    v = []
    for dz in (0, h):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            px, py = sx * w / 2, sy * d / 2
            v.append((x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), z + dz))
    o = add("box", v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel, 3
    return o


def ball(x, y, z, r, m, sz=1.0, seg=20):
    v, f = [], []
    for i in range(seg // 2 + 1):
        t = math.pi * i / (seg // 2)
        for j in range(seg):
            p = 2 * math.pi * j / seg
            v.append((x + r * math.sin(t) * math.cos(p), y + r * math.sin(t) * math.sin(p), z + r * sz * math.cos(t)))
    for i in range(seg // 2):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            f.append((a, a + seg, b + seg, b))
    return add("ball", v, f, m, True)


def turned(x, y, prof, m, n=24, smooth=True, turn=0.0):
    """a turned shape from (radius, z) pairs"""
    v, f = [], []
    for r, z in prof:
        for j in range(n):
            p = 2 * math.pi * j / n + turn
            v.append((x + r * math.cos(p), y + r * math.sin(p), z))
    for i in range(len(prof) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            f.append((a, b, b + n, a + n))
    return add("turned", v, f, m, smooth)


def pine(x, y, h, z=0.0, snow=1.0, lights=False):
    green = mat("pine%d" % random.randrange(3), ((.05, .17, .15), (.06, .20, .16), (.045, .14, .15))[random.randrange(3)])
    turned(x, y, [(h * .03, z - .3), (h * .022, z + h * .3)], DARK, 8)
    tiers = 7
    for t in range(tiers):
        k = t / (tiers - 1)
        r = h * .27 * (1 - k) ** .85 + h * .035
        zb = z + h * (.10 + .74 * k)
        zt = zb + h * (.27 - .10 * k)
        n = 11 + random.randrange(4)
        off = random.random() * 6.28
        for cap in (0, 1):
            v, f = [(x, y, zt + cap * h * .006)], []
            rings = 5
            for i in range(1, rings + 1):
                q = i / rings
                for j in range(n * 2):
                    a = off + math.pi * j / n
                    tip = j % 2 == 0
                    rr = r * q * (1.0 if tip else .74 + .1 * (1 - q)) * (1 if not cap else (.93 if tip else .88))
                    droop = (zt - zb) * (q ** 1.25) + (0 if tip else -h * .012 * q)
                    v.append((x + rr * math.cos(a), y + rr * math.sin(a), zt - droop + cap * h * (.016 + .010 * (1 - q)) * snow))
            m2 = n * 2
            for j in range(m2):
                f.append((0, 1 + j, 1 + (j + 1) % m2))
            for i in range(rings - 1):
                for j in range(m2):
                    a, b = 1 + i * m2 + j, 1 + i * m2 + (j + 1) % m2
                    f.append((a, a + m2, b + m2, b))
            add("tier", v, f, SNOW if cap else green, bool(cap))
        if lights:
            for j in range(n):
                a = off + 2 * math.pi * j / n
                c = random.choice(((1, .62, .2), (1, .25, .2), (.35, .8, 1), (1, .85, .4), (.5, 1, .45)))
                ball(x + r * .97 * math.cos(a), y + r * .97 * math.sin(a), zb + h * .012, h * .0125, mat("bulb%s" % (c,), c, 26, .16), seg=8)
    if lights:
        v = []
        for i in range(10):
            a, r = math.pi * i / 5 + math.pi / 2, h * (.055 if i % 2 == 0 else .024)
            v.append((x + r * math.cos(a), y - .02, z + h * 1.02 + h * .03 + r * math.sin(a)))
        v += [(x, y - .12, z + h * 1.05), (x, y + .1, z + h * 1.05)]
        add("star", v, [(i, (i + 1) % 10, 10) for i in range(10)] + [((i + 1) % 10, i, 11) for i in range(10)], mat("star", (1, .8, .3), 30, .12))


def cabin(x, y, w, d, h, rot=0.0, m=None, pitch=.95, z=0.0, chimney=True):
    m = m or WOOD
    a = math.radians(rot)

    def P(px, py, pz):
        return (x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), z + pz)
    rise = w / 2 * pitch
    add("walls", [P(-w / 2, -d / 2, -.3), P(w / 2, -d / 2, -.3), P(w / 2, d / 2, -.3), P(-w / 2, d / 2, -.3),
                  P(-w / 2, -d / 2, h), P(w / 2, -d / 2, h), P(w / 2, d / 2, h), P(-w / 2, d / 2, h), P(0, -d / 2, h + rise), P(0, d / 2, h + rise)],
        [(0, 1, 5, 8, 4), (1, 2, 6, 5), (2, 3, 7, 9, 6), (3, 0, 4, 7)], m)
    logs = int((h + .2) / .26)                                         # logs along the front and the sides
    for i in range(logs):
        zz = .12 + i * .26
        for s, ln, side in ((-1, w, 0), (1, d, 1)):
            v, f = [], []
            for e in (-1, 1):
                for j in range(8):
                    t = 2 * math.pi * j / 8
                    if side == 0:
                        v.append(P(e * (ln / 2 + .12), -d / 2 + .13 * math.cos(t), zz + .13 * math.sin(t)))
                    else:
                        v.append(P((1 if rot < 0 else -1) * -(w / 2) + .13 * math.cos(t), e * (ln / 2 + .12), zz + .13 * math.sin(t)))
            f = [(j, (j + 1) % 8, 8 + (j + 1) % 8, 8 + j) for j in range(8)] + [tuple(range(7, -1, -1)), tuple(range(8, 16))]
            add("log", v, f, m, True)
    ov, t, sn = .42, .10, .34                                          # overhang, boards, snow on top
    for thick, base, mm, grow in ((t, 0, DARK, 0), (sn, t, SNOW, .10)):
        for s in (-1, 1):
            e = w / 2 + ov + grow
            zl = h - (ov + grow) * pitch
            v = []
            for yy in (-d / 2 - ov - grow, d / 2 + ov + grow):
                v += [P(0, yy, h + rise + base), P(s * e, yy, zl + base), P(s * e, yy, zl + base + thick * (.8 if grow else 1)), P(0, yy, h + rise + base + thick * 1.25)]
            f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
            o = add("roof", v, f if s > 0 else [q[::-1] for q in f], mm, bool(grow))
            if grow:
                b = o.modifiers.new("b", "BEVEL")
                b.width, b.segments, b.limit_method = .13, 4, "NONE"
    dw = min(.95, w * .24)                                             # door, windows with frames
    f0 = -d / 2 - .15

    def window(px, pz, ww, hh):
        v = [P(px - ww / 2, f0, pz), P(px + ww / 2, f0, pz), P(px + ww / 2, f0, pz + hh), P(px - ww / 2, f0, pz + hh)]
        add("win", v, [(0, 1, 2, 3)], WARM)
        for bx, bz, bw, bh in ((px - ww / 2, pz + hh / 2, .09, hh + .16), (px + ww / 2, pz + hh / 2, .09, hh + .16), (px, pz, ww + .1, .09), (px, pz + hh, ww + .1, .09),
                               (px, pz + hh / 2, .05, hh), (px, pz + hh / 2, ww, .05)):
            v = [P(bx - bw / 2, f0 - .05, bz - bh / 2), P(bx + bw / 2, f0 - .05, bz - bh / 2), P(bx + bw / 2, f0 - .05, bz + bh / 2), P(bx - bw / 2, f0 - .05, bz + bh / 2)]
            add("bar", v, [(0, 1, 2, 3)], WOOD2)
        c = P(px, f0 - .08, pz - .02)
        box(c[0], c[1], c[2], ww + .22, .24, .11, SNOW, rot, .05)
    window(-w * .29, h * .36, w * .24, h * .40)
    window(w * .29, h * .36, w * .24, h * .40)
    if w > 3:
        window(0, h + rise * .22, w * .17, rise * .34)
    v = [P(-dw / 2, f0, 0), P(dw / 2, f0, 0), P(dw / 2, f0, h * .78), P(-dw / 2, f0, h * .78)]
    add("door", v, [(0, 1, 2, 3)], RED)
    wr = [P(.24 * math.cos(q) * r, f0 - .06, h * .55 + .24 * math.sin(q) * r) for r in (1, .6) for q in np.linspace(0, 2 * math.pi, 17)[:-1]]
    add("wreath", wr, [(i, (i + 1) % 16, 16 + (i + 1) % 16, 16 + i) for i in range(16)], mat("pine0", (.05, .17, .15)))
    for s in (-1, 1):                                                  # fairy lights under the eaves
        for i in range(9):
            k = (i + .5) / 9
            c = P(s * (w / 2 + ov) * (1 - k), -d / 2 - ov - .16, h - ov * pitch + (rise + ov * pitch) * k - .10 - .05 * math.sin(k * 20))
            ball(*c, .055, mat("fairy%d" % (i % 3), ((1, .62, .22), (1, .8, .45), (1, .45, .25))[i % 3], 22, .2), seg=8)
    if chimney:
        c = P(w * .24, d * .12, 0)
        box(c[0], c[1], z + h + rise * .30, .55, .55, rise * .95, STONE, rot, .04)
        box(c[0], c[1], z + h + rise * 1.25, .68, .68, .20, SNOW, rot, .08)
    lamp = bpy.data.objects.new("porch", bpy.data.lights.new("porch", "POINT"))
    lamp.data.energy, lamp.data.color, lamp.data.shadow_soft_size = (170 if GLOW else 12), (1, .62, .28), .3
    lamp.location = P(0, -d / 2 - 1.3, h * .8)
    lamp["layer"] = "all"
    bpy.context.collection.objects.link(lamp)


def lamp_post(x, y, h=2.6, z=0.0):
    turned(x, y, [(.13, z - .2), (.10, z + .2), (.05, z + .35), (.045, z + h)], DARK, 10)
    turned(x, y, [(.10, z + h), (.17, z + h + .08), (.21, z + h + .42), (.05, z + h + .45)], mat("lantern", (1, .68, .3), 16, .16), 6, False)
    turned(x, y, [(.27, z + h + .42), (.06, z + h + .62), (0, z + h + .66)], DARK, 6, False)
    ball(x, y, z + h + .60, .19, SNOW, .5)
    light(x, y - .4, z + h + .2, 150, (1, .64, .30))


def light(x, y, z, power, c, size=.25):
    o = bpy.data.objects.new("l", bpy.data.lights.new("l", "POINT"))
    o.data.energy, o.data.color, o.data.shadow_soft_size = power if GLOW else power * .05, c, size
    o.location = (x, y, z)
    o["layer"] = "all"
    bpy.context.collection.objects.link(o)


def noise(x, y, f, seed, octaves=5, ridge=False):
    from mathutils import noise as N, Vector
    a = np.zeros(x.size)
    for i, (p, q) in enumerate(zip(x.ravel(), y.ravel())):
        s, w, g = 0, 1, f
        for _ in range(octaves):
            n = N.noise(Vector((p * g + seed * 13.7, q * g + seed * 5.1, seed)))
            s += w * ((1 - abs(n) * 2) if ridge else n)
            w, g = w * .5, g * 2.03
        a[i] = s
    return a.reshape(x.shape)


def ground(x0, x1, y0, y1, nx, ny, height, m, flip=False):
    x, y = np.meshgrid(np.linspace(x0, x1, nx), y0 + (y1 - y0) * np.linspace(0, 1, ny) ** 1.7)
    z = height(x, y)
    v = np.c_[x.ravel(), y.ravel(), z.ravel()]
    f = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    return add("ground", v, f, m, True)


def mountains(dist, height, seed, width, base=-2.0, peaks=None, depth=70):
    nx, ny = 230, 60
    x, y = np.meshgrid(np.linspace(-width / 2, width / 2, nx), np.linspace(dist, dist + depth, ny))
    r = noise(x, y, .021, seed, 6, True)
    r = (r - r.min()) / (r.max() - r.min())
    env = np.zeros_like(x)
    for px, ph, pw in peaks:
        env = np.maximum(env, ph * np.exp(-np.abs((x - px) / pw) ** 1.5) * np.exp(-((y - dist - depth * .5) / (depth * .30)) ** 2))
    edge = np.clip((width / 2 - np.abs(x)) / (width * .10), 0, 1)
    z = base + height * env * (.35 + .75 * r) * edge + noise(x, y, .12, seed + 3, 3) * height * .035 * env
    gy, gx = np.gradient(z, y[:, 0], x[0])
    steep = np.clip((np.hypot(gx, gy) - 1.05) / .8, 0, 1) * np.clip(.3 + 1.3 * noise(x, y, .10, seed + 9, 4), 0, 1)
    c = np.array([.90, .93, .99])[None, None] * (1 - steep[..., None]) + np.array([.30, .36, .50])[None, None] * steep[..., None]
    f = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    add("mountains", np.c_[x.ravel(), y.ravel(), z.ravel()], f, mat("rock", (1, 1, 1), vcol=True), True, c.reshape(-1, 3))


def forest(n, x0, x1, y0, y1, h0, h1, gaps=(), z=0.0):
    done = []
    tries = 0
    while len(done) < n and tries < n * 40:
        tries += 1
        y = random.uniform(y0, y1)
        x = random.uniform(x0, x1) * (y + 12) / (y1 + 12)
        if any(a * (y + 12) / 24 < x < b * (y + 12) / 24 for a, b in gaps) or any(math.hypot(x - p, (y - q) * .7) < 1.25 for p, q in done):
            continue
        done.append((x, y))
        pine(x, y, random.uniform(h0, h1), z - .1)


ICE = mat("ice", (.36, .66, .90), .17, .38, .18, spec=.6)
ICE2 = mat("ice2", (.50, .78, .97), .30, .29, .12, spec=.6)
ICEL = mat("icelight", (.35, .85, 1), 7, .14)


def crystal(x, y, r, h, m=ICE, lean=0.0, turn=0.0, z=0.0, n=6):
    v = []
    for q, k in ((1, 0), (1.08, .55), (.72, .82)):
        for j in range(n):
            a = 2 * math.pi * j / n + turn
            v.append((x + r * q * math.cos(a) + lean * h * k, y + r * q * math.sin(a), z - .2 + h * k))
    v.append((x + lean * h, y, z - .2 + h))
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(2) for j in range(n)]
    f += [(2 * n + j, 2 * n + (j + 1) % n, 3 * n) for j in range(n)]
    add("crystal", v, f, m)


def snowman(x, y, s, z=0.0):
    for r, q in ((.62, .52), (.45, 1.36), (.32, 1.98)):
        ball(x, y, z + q * s, r * s, SNOW)
    for dx in (-.11, .11):
        ball(x + dx * s, y - .29 * s, z + 2.06 * s, .04 * s, DARK, seg=8)
    v = [(x + .05 * s * math.cos(a), y - .30 * s, z + 1.97 * s + .05 * s * math.sin(a)) for a in np.linspace(0, 6.28, 9)[:-1]] + [(x + .03, y - .68 * s, z + 1.94 * s)]
    add("nose", v, [(i, (i + 1) % 8, 8) for i in range(8)], mat("carrot", (1, .32, .05)))
    turned(x, y, [(.36 * s, z + 1.62 * s), (.40 * s, z + 1.70 * s), (.34 * s, z + 1.80 * s)], RED)
    turned(x, y, [(.34 * s, z + 2.20 * s), (.30 * s, z + 2.40 * s), (.08 * s, z + 2.72 * s), (0, z + 2.74 * s)], RED)
    turned(x, y, [(.345 * s, z + 2.14 * s), (.39 * s, z + 2.20 * s), (.35 * s, z + 2.28 * s)], SNOW)
    ball(x, y, z + 2.78 * s, .10 * s, SNOW)


# ---------------------------------------------------------------------------------------------------------------- places
def flat(x, y, w=26):
    """1 in the middle, 0 at the left and right edge of the picture, so that neighbouring places join"""
    half = (y + 12.5) * .51
    k = np.clip((half * .92 - np.abs(x)) / (half * (.42 if place == 3 and NOW == "near" else .30)), 0, 1)
    return k * k * (3 - 2 * k)


def mid_ground(x, y):
    return (noise(x, y, .10, place + 1, 3) * .55 + noise(x, y, .33, place + 5, 2) * .10) * flat(x, y) * np.clip((y + 1) / 5, 0, 1) - .30 * np.clip((2 - y) / 2, 0, 1)


def near_ground(x, y):
    ridge = np.exp(-((y + 1.0) / 1.5) ** 2)
    wave = .30 + .13 * np.sin(x * .9 + place * 2) + .07 * np.sin(x * 2.1 + place)
    f = flat(x, y)
    z = ridge * (.30 * (1 - f) + wave * f) + noise(x, y, .6, place + 30, 3) * .05 * f
    if place == 3:                                                     # the slide: high on the right, down to the left
        z = z + 1.05 * f * np.clip((x + 1.0) / 5.0, 0, 1) ** 1.3 * np.exp(-((y + 1.2) / 2.6) ** 2)
    return z


NOW = "far"
ground(-400, 400, 60.2, 700, 12, 12, lambda x, y: x * 0 - .15, SNOW)
NOW = "near"
ground(-9, 9, -6.2, 1.2, 220, 80, near_ground, SNOW)
NOW = "mid"
if place != 1:
    ground(-46, 46, -2.2, 60, 200, 110, mid_ground, SNOW)

if place == 0:
    NOW = "far"
    mountains(95, 40, 2, 190, peaks=((-58, .80, 26), (-22, .55, 20), (18, 1.0, 26), (60, .75, 24)))
    NOW = "mid"
    cabin(-8.8, 13, 4.6, 4.2, 2.3, 16)
    cabin(9.2, 14, 5.0, 4.4, 2.5, -16, WOOD2)
    cabin(-4.0, 23, 4.4, 4, 2.2, 8, WOOD2)
    cabin(5.0, 28, 5.0, 4, 2.4, -6)
    cabin(-13.5, 24, 5, 4, 2.4, 18)
    cabin(14.5, 26, 5, 4, 2.3, -18)
    pine(.4, 17, 9.2, 0, lights=True)
    light(.4, 13, 2.5, 420, (1, .66, .32), .8)
    for x, y in ((-4.0, 9.5), (4.6, 9.8), (-10.6, 14), (11.4, 14.5)):
        lamp_post(x, y)
    forest(34, -30, 30, 26, 44, 5, 9, ((-2, 3),))
    snowman(-5.4, 9.2, .8)
elif place == 1:
    NOW = "far"
    mountains(80, 44, 5, 170, peaks=((-46, 1.0, 22), (-8, .62, 20), (30, .95, 20), (62, .6, 18)))
    NOW = "mid"
    LAKE = mat("lake", (.50, .70, .84), rough=.10, spec=.9)
    ground(-46, 46, -2.2, 60, 30, 30, lambda x, y: x * 0 - .02, SNOW)
    v = [(9.5 * math.cos(a) * (1 + .10 * math.sin(3 * a)), 15 + 9 * math.sin(a) * (1 + .06 * math.cos(2 * a)), .03) for a in np.linspace(0, 2 * math.pi, 65)[:-1]]
    add("lake", v, [tuple(range(64))], LAKE)
    for k in range(64):                                                # snowy shore
        a = 2 * math.pi * k / 64
        ball(9.7 * math.cos(a) * (1 + .10 * math.sin(3 * a)), 15 + 9.2 * math.sin(a) * (1 + .06 * math.cos(2 * a)), -.12, random.uniform(.45, .75), SNOW, .55, 12)
    r = 2.3                                                            # igloo
    turned(7.8, 14.5, [(r * math.cos(t), r * math.sin(t) * .95) for t in np.linspace(0, math.pi / 2, 14)], mat("igloo", (.80, .90, .98)), 32)
    for i in range(1, 6):
        t = math.pi / 2 * i / 6.4
        turned(7.8, 14.5, [(r * math.cos(t) + q, r * math.sin(t) * .95 + p) for q, p in ((.012, -.022), (.018, 0), (.012, .022))], mat("seam", (.45, .66, .86)), 32)
    turned(6.95, 12.35, [(.02, 1.05), (.55, .85), (.72, .4), (.72, -.1)], mat("igloo", (.8, .9, .98)), 20)
    add("mouth", [(6.95 + .46 * math.cos(a), 11.60, max(0, .72 * math.sin(a)) + .02) for a in np.linspace(0, math.pi, 15)], [tuple(range(15))], WARM)
    light(6.9, 11.0, .7, 160, (1, .6, .28))
    cabin(-8.6, 16, 4.4, 4, 2.2, 18)
    for x, y in ((-5.2, 6.6), (-2.2, 5.4), (1.2, 5.0), (4.4, 5.8), (-7.6, 9.0), (-3.0, 24.6), (2.5, 25.2)):   # ice lanterns
        turned(x, y, [(.22, 0), (.26, .10), (.24, .46), (.16, .50)], mat("lan", (1, .66, .30), 12, .2), 12)
        light(x, y - .1, .8, 34, (1, .62, .28), .15)
    for x, y, h in ((-13, 14, 6.5), (-15, 19, 7.6), (-11.8, 22, 7), (12.6, 12.5, 6.2), (15, 18, 7.8), (12.2, 23, 7), (18, 25, 8)):
        pine(x, y, h)
    forest(26, -30, 30, 30, 46, 4.5, 7.5, ((-3, 3),))
elif place == 2:
    NOW = "far"
    mountains(90, 42, 8, 180, peaks=((-62, .75, 20), (-34, .95, 18), (36, 1.0, 20), (66, .7, 18)))
    NOW = "mid"
    y0 = 27

    def tower(x, y, r, h, roof, m=ICE):
        turned(x, y, [(r * 1.18, -.3), (r * 1.05, .8), (r, 1.4), (r, h), (r * 1.25, h + .35), (r * 1.25, h + .95)], m, 10, False)
        for j in range(10):
            a = 2 * math.pi * (j + .5) / 10
            box(x + r * 1.2 * math.cos(a), y + r * 1.2 * math.sin(a), h + .9, r * .36, r * .30, .38, ICE2, math.degrees(a) + 90)
        turned(x, y, [(r * 1.06, h + 1.0), (r * .62, h + 1.0 + roof * .42), (.03, h + 1.0 + roof)], ICE2, 10, False)
        turned(x, y, [(r * 1.10, h + 1.02), (r * .80, h + 1.05 + roof * .24), (r * .78, h + 1.0 + roof * .20)], SNOW, 10, False)
        ball(x, y, h + 1.1 + roof, .16, ICEL, seg=10)
        for q in range(int(h / 2.3)):
            zz = 1.9 + q * 2.1
            add("slit", [(x - .20, y - r * 1.02, zz), (x + .20, y - r * 1.02, zz), (x + .20, y - r * 1.02, zz + .8), (x, y - r * 1.02, zz + 1.15), (x - .20, y - r * 1.02, zz + .8)], [(0, 1, 2, 3, 4)], ICEL)
    tower(0, y0 + 5, 2.3, 7.8, 3.9)
    tower(-4.6, y0 + 2.4, 1.6, 6.9, 4.4)
    tower(4.6, y0 + 2.4, 1.6, 7.3, 4.4)
    tower(-8.8, y0, 1.7, 5.0, 3.7)
    tower(8.8, y0, 1.7, 5.0, 3.7)
    box(0, y0 + .6, -.3, 17, 1.5, 4.6, ICE, 0, .06)
    for i in range(18):
        box(-8 + i * .94, y0 - .1, 4.3, .5, .36, .5, ICE2)
    box(0, y0 - .5, -.3, 4.6, 1.2, 5.7, ICE2, 0, .08)
    add("gate", [(1.35 * math.cos(a), y0 - 1.14, 1.9 + 1.35 * math.sin(a)) for a in np.linspace(0, math.pi, 17)] + [(-1.35, y0 - 1.14, 0), (1.35, y0 - 1.14, 0)], [tuple(range(19))], WARM)
    light(0, y0 - 3.4, 1.6, 420, (1, .66, .35), .6)
    for s in (-1, 1):
        light(s * 7, y0 - 5, 2.5, 330, (.35, .8, 1), .8)
        for x, y, r, h, l in ((5.2, 9.5, .42, 2.8, .10), (5.9, 10.2, .55, 4.2, .16), (6.8, 9.4, .40, 2.6, .28), (8.6, 13, .6, 4.8, .1), (9.7, 12.4, .5, 3.4, .25), (11.6, 17, .8, 6, .12)):
            crystal(s * x, y, r, h, random.choice((ICE, ICE2)), s * l, random.random())
        for y in (8, 12, 16.5):
            turned(s * 2.5, y, [(.24, 0), (.28, .1), (.26, .5), (.16, .55)], mat("lan", (1, .66, .30), 12, .2), 12)
            light(s * 2.5, y - .2, .9, 40, (1, .62, .28), .15)
    for x, y, h in ((-14, 17, 6.5), (-16.5, 22, 7.6), (14.5, 17, 6.4), (17, 23, 7.8), (-19, 27, 7), (20, 28, 7.6)):
        pine(x, y, h)
elif place == 3:
    NOW = "far"
    mountains(85, 41, 12, 180, peaks=((-50, .62, 20), (-14, 1.05, 24), (26, .75, 18), (56, .95, 22)))
    NOW = "mid"
    for x, y, h in ((-11.2, 9.5, 5.6), (-13.6, 13, 7), (-9.2, 17, 6.6), (11.8, 10, 6.2), (13.8, 14.5, 7.4), (9.6, 19, 6.6)):
        pine(x, y, h)
    cabin(-5.4, 15, 4.4, 4, 2.2, 14)
    forest(38, -30, 30, 26, 46, 5, 8.5, ((-3, 3),))
    for i, (x, y) in enumerate(((-6.8, 6.4), (-3.4, 5.6), (.4, 5.4), (4.0, 6.0), (7.0, 7.2))):     # flags along the run
        turned(x, y, [(.035, -.1), (.03, 1.5)], DARK, 8)
        c = ((.85, .10, .12), (.10, .45, .80), (.95, .62, .10))[i % 3]
        add("flag", [(x + .03, y, 1.48), (x + .75, y - .05, 1.24), (x + .03, y, 1.0)], [(0, 1, 2)], mat("flag%d" % (i % 3), c))
    lamp_post(2.4, 9, 3)
    lamp_post(-8.4, 11, 3)
    snowman(5.8, 10.4, .8)
else:
    NOW = "far"
    mountains(100, 40, 21, 200, peaks=((-70, .7, 22), (-30, .85, 24), (14, .6, 22), (52, 1.05, 24)))
    NOW = "mid"
    y0, n, sp, top = 34, 9, 5.0, 6.2                                    # stone viaduct
    for i in range(n - 1):
        x = (i - (n - 2) / 2) * sp
        r = sp / 2 - .45
        a = [(x + r * math.cos(t), top - 1.0 - r + .1 + r * math.sin(t)) for t in np.linspace(0, math.pi, 13)]
        ring = [(x - sp / 2, -.5), (x - r, -.5)] + a[::-1] + [(x + r, -.5), (x + sp / 2, -.5), (x + sp / 2, top - .6), (x - sp / 2, top - .6)]
        v = [(p, y0 - .8, q) for p, q in ring] + [(p, y0 + .8, q) for p, q in ring]
        m = len(ring)
        for yo, idx in ((0, 0), (m, 1)):
            for j in range(13):
                pass
        f = []
        tl, tr = m - 1, m - 2
        arch = list(range(1, m - 3 + 0))                                 # inner outline, left foot to right foot
        half = len(arch) // 2
        for yo in (0, m):
            L = [0 + yo, tl + yo]
            for j in range(half):
                f.append((L[0] if j == 0 else tl + yo, arch[j] + yo, arch[j + 1] + yo) if j else (0 + yo, arch[0] + yo, arch[1] + yo, tl + yo))
            for j in range(half, len(arch) - 1):
                last = j == len(arch) - 2
                f.append((tr + yo, arch[j] + yo, arch[j + 1] + yo) if not last else (tr + yo, arch[j] + yo, arch[j + 1] + yo, m - 3 + yo))
            f.append((tl + yo, arch[half] + yo, tr + yo))
        f += [(arch[j], arch[j + 1], arch[j + 1] + m, arch[j] + m) for j in range(len(arch) - 1)]
        add("arch", v, f, STONE)
    box(0, y0, top - .62, sp * (n - 1) + 2, 2.1, .30, STONE)
    box(0, y0 - 1.05, top - .34, sp * (n - 1) + 2, .22, .42, STONE)
    box(0, y0 - 1.05, top + .06, sp * (n - 1) + 2, .32, .16, SNOW, 0, .06)
    cabin(-9.8, 14, 4.4, 4, 2.2, 18, WOOD2)
    for x, y, h in ((-13.8, 12.6, 6.4), (-15.4, 17, 7.4), (12.2, 11.5, 6.4), (14.6, 15, 7.6), (10.8, 18, 6.6), (-7, 24, 6), (17.5, 22, 8)):
        pine(x, y, h)
    forest(20, -30, 30, 40, 50, 4.5, 7, ())
    lamp_post(-5.6, 9)
    lamp_post(6.4, 9.6)

# ---------------------------------------------------------------------------------------------------------------- render
for o in bpy.data.objects:
    if o.type == "MESH":
        o.visible_camera = o["layer"] == layer
        if (layer == "mid" and o["layer"] == "near") or (layer == "near" and o.name.startswith("ground") and o["layer"] == "mid"):
            o.hide_render = True
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.lens, cam.data.shift_y, cam.data.clip_end = 35, .055, 900
cam.location, cam.rotation_euler = (0, -12.2, 1.75), (math.pi / 2, 0, 0)
bpy.context.collection.objects.link(cam)
sc.camera = cam
from mathutils import Vector  # noqa: E402
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
if GLOW:
    bg.inputs[1].default_value = 0
else:
    bg.inputs[0].default_value = (.50, .70, 1.0, 1)
    bg.inputs[1].default_value = .50
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.data.energy, s.data.color, s.data.angle = 2.5, (1, .86, .68), .02
    s.rotation_euler = Vector((-.62, -.42, .52)).to_track_quat("Z", "Y").to_euler()
    bpy.context.collection.objects.link(s)
r = sc.render
r.engine, sc.cycles.device, sc.cycles.samples = "CYCLES", "CPU", samples
sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 4, 3, 2
sc.cycles.sample_clamp_indirect, sc.cycles.sample_clamp_direct = 2, 6
sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold = True, .03
r.resolution_x, r.resolution_y, r.resolution_percentage = 2400, 1080, int(100 * scale)
r.film_transparent = True
r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
sc.view_settings.view_transform = "Standard"
r.threads_mode, r.threads = "FIXED", 4
r.filepath = out
bpy.ops.render.render(write_still=True)
