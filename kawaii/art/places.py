"""Builds and renders the five invented sweet places with Blender Cycles (bpy). Nothing here is a real place or a known brand.

Usage: places.py PLACE LAYER PASS OUT.png [SAMPLES] [SCALE]
  PLACE 0 strawberry village, 1 milk lake, 2 moon castle, 3 rainbow cloud hill, 4 tulip field with bridge
  LAYER far | mid | near      PASS day (sun and sky) | glow (only lamps, windows and stars)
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


def mat(name, c, emit=0.0, day=0.35, rough=.48, metal=0.0, trans=0.0, vcol=False, spec=.35):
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



MINT, LEAF, PINK, ROSE, RED = mat("mint", (.42, .80, .62)), mat("leaf", (.26, .66, .42)), mat("pink", (1, .50, .62)), mat("rose", (1, .30, .48)), mat("red", (.95, .12, .22))
CREAM, LILAC, PLUM, NIGHT = mat("cream", (1, .90, .78)), mat("lilac", (.70, .56, .96)), mat("plum", (.38, .22, .62)), mat("night", (.20, .11, .36))
WHITE, SKY, LEMON, PEACH = mat("white", (.98, .95, .98)), mat("sky", (.48, .76, 1)), mat("lemon", (1, .84, .36)), mat("peach", (1, .66, .46))
COCOA = mat("cocoa", (.42, .20, .13))
GOLD = mat("gold", (1, .66, .16), 2.2, .06, .3)
WARM = mat("warm", (1, .72, .36), 1.05, .76)
STAR = mat("starlight", (1, .82, .42), 1.05, .80)
HEART = mat("heartlight", (1, .46, .62), 1.0, .54)
MOON = mat("moonlight", (1, .88, .60), .92, .54)
SWEET = (PINK, LILAC, SKY, LEMON, MINT, PEACH)


def star(r, q=.50, k=6, n=5):
    p = []
    for a in np.linspace(0, 2 * math.pi, n * 2 * k, endpoint=False):
        s = (1 + math.cos(a * n)) / 2
        p.append((r * (q + (1 - q) * s ** 1.3) * math.sin(a), r * (q + (1 - q) * s ** 1.3) * math.cos(a)))
    return p[::-1]


def heart(r):
    return [(r * .062 * 16 * math.sin(t) ** 3, r * .062 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, 2 * math.pi, 44, endpoint=False)][::-1]


def crescent(r, off=.42):
    a = np.linspace(math.radians(38), math.radians(322), 44)
    o = [(r * math.cos(t), r * math.sin(t)) for t in a]
    b = math.atan2(o[-1][1], o[-1][0] - r * off)
    rr = math.hypot(o[-1][1], o[-1][0] - r * off)
    return o + [(r * off + rr * math.cos(t), rr * math.sin(t)) for t in np.linspace(b, b - 2 * (math.pi + b), 32)][1:-1]


def shape(p, x, y, z, depth, m, rot=0.0, tilt=0.0, bevel=.05):
    """a flat outline (x, z) made solid; tilt turns it in the picture, rot around the vertical"""
    n, a, t = len(p), math.radians(rot), math.radians(tilt)
    v = []
    for dy in (-depth / 2, depth / 2):
        for px, pz in p:
            qx, qz = px * math.cos(t) - pz * math.sin(t), px * math.sin(t) + pz * math.cos(t)
            v.append((x + qx * math.cos(a) - dy * math.sin(a), y + qx * math.sin(a) + dy * math.cos(a), z + qz))
    o = add("shape", v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], m, True)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
    return o


def ring(x, y, z, R, r, m, sz=1.0, axis="z", a0=0.0, a1=2 * math.pi, n=44, k=14, wave=0.0, waves=0):
    """a torus or a part of it. axis z: lying, y: standing and facing us"""
    full = a1 - a0 > 6.28
    v = []
    for i in range(n + (0 if full else 1)):
        a = a0 + (a1 - a0) * i / n
        for j in range(k):
            t = 2 * math.pi * j / k
            rr, h = R + r * math.cos(t) + wave * math.cos(a * waves), r * sz * math.sin(t)
            v.append((x + rr * math.cos(a), y + rr * math.sin(a), z + h) if axis == "z" else (x + rr * math.cos(a), y - h, z + rr * math.sin(a)))
    c = n if full else n + 1
    f = [(i * k + j, i * k + (j + 1) % k, ((i + 1) % c) * k + (j + 1) % k, ((i + 1) % c) * k + j) for i in range(n) for j in range(k)]
    return add("ring", v, f, m, True)


def fluted(x, y, prof, m, waves=18, amp=.05, n=108):
    v, f = [], []
    for r, z in prof:
        for j in range(n):
            a = 2 * math.pi * j / n
            q = r * (1 + amp * math.cos(a * waves))
            v.append((x + q * math.cos(a), y + q * math.sin(a), z))
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)]
    return add("fluted", v, f, m, True)


def soft(o, levels=1):
    b = o.modifiers.new("u", "SUBSURF")
    b.levels = b.render_levels = levels
    return o


def ground(x0, x1, y0, y1, nx, ny, height, colour):
    x, y = np.meshgrid(np.linspace(x0, x1, nx), y0 + (y1 - y0) * np.linspace(0, 1, ny) ** 1.7)
    z = height(x, y)
    c = colour(x, y, z).reshape(-1, 3)
    f = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    return add("ground", np.c_[x.ravel(), y.ravel(), z.ravel()], f, mat("ground", (1, 1, 1), vcol=True, rough=.9, spec=.1), True, c)


def lerp(a, b, k):
    k = np.clip(k, 0, 1)[..., None]
    k = k * k * (3 - 2 * k)
    return np.array(a) * (1 - k) + np.array(b) * k


def hills(dist, peaks, low, high, top, seed, depth=60, width=210, cream=.62):
    """round far hills with icing on top"""
    nx, ny = 260, 60
    x, y = np.meshgrid(np.linspace(-width / 2, width / 2, nx), np.linspace(dist, dist + depth, ny))
    z = np.full_like(x, -2.0)
    icing = np.zeros_like(x)
    for px, ph, pw in peaks:
        d2 = ((x - px) / pw) ** 2 + ((y - dist - depth * .5) / (pw * .9)) ** 2
        h = ph * np.exp(-d2 ** 1.25)
        icing = np.where(h > z, h / ph + .05 * np.sin(np.arctan2(y - dist - depth * .5, x - px) * 9 + px) + .05 * np.sin(x * .9 + px), icing)
        z = np.maximum(z, h - 2)
    c = lerp(low, high, z / z.max())
    c = np.where((icing > cream)[..., None], np.array(top), c)
    z = z + np.where(icing > cream, .9, 0) + noise(x, y, .06, seed, 3) * .7
    f = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    add("hills", np.c_[x.ravel(), y.ravel(), z.ravel()], f, mat("ground", (1, 1, 1), vcol=True, rough=.9, spec=.1), True, c.reshape(-1, 3))


def puff(x, y, z, s, m, n=9, flat=.7):
    for i in range(n):
        q = (i / (n - 1) - .5) * 2
        r = s * (.62 - .34 * abs(q)) * random.uniform(.85, 1.15)
        ball(x + q * s * 1.35, y + random.uniform(-.25, .25) * s, z + r * flat * .9, r, m, 1.0, 22)


def candy_tree(x, y, h, m, z=0.0):
    """cotton candy on a striped stick"""
    for i in range(7):
        turned(x, y, [(h * .035, z + h * .07 * i - .1), (h * .035, z + h * .07 * (i + 1) - .1)], WHITE if i % 2 else ROSE, 12, False)
    r = h * .27
    for dx, dz, k in ((0, .62, 1), (-.20, .52, .74), (.20, .54, .76), (-.12, .78, .74), (.13, .80, .70), (0, .92, .52), (.02, .50, .8)):
        ball(x + dx * h, y - .06 * h * k, z + dz * h, r * k, m, .95, 26)


def lolly(x, y, h, a, b, z=0.0):
    turned(x, y, [(h * .024, z - .1), (h * .024, z + h * .62)], WHITE, 10)
    R, cz = h * .25, z + h * .74
    turned2 = [(0, -.5), (.86, -.5), (1, -.2), (1, .2), (.86, .5), (0, .5)]
    v, n = [], 40
    for r, d in turned2:
        for j in range(n):
            t = 2 * math.pi * j / n
            v.append((x + R * r * math.cos(t), y + d * h * .07, cz + R * r * math.sin(t)))
    add("lolly", v, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(5) for j in range(n)], a, True)
    v, f, m = [], [], 90                                              # the swirl
    for i in range(m + 1):
        q = i / m
        for e in (-1, 1):
            rr, t = R * (.04 + .88 * q) + e * R * .062 * (.4 + .6 * q), q * 15.5
            v.append((x + rr * math.cos(t), y - h * .037, cz + rr * math.sin(t)))
    add("swirl", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(m)], b)


def lamp_post(x, y, h=2.7, z=0.0, what="heart"):
    turned(x, y, [(.17, z - .2), (.15, z + .16), (.06, z + .30), (.05, z + h)], WHITE, 14)
    p, m = (heart(.36), HEART) if what == "heart" else (star(.40), STAR) if what == "star" else (crescent(.36), STAR)
    shape(p, x, y, z + h + .34, .22, m, bevel=.07)
    light(x, y - .5, z + h + .3, 130, (1, .60, .62) if what == "heart" else (1, .80, .48))


def string(a, b, sag, n=13):
    """fairy lights between two points"""
    for i in range(n + 1):
        k = i / n
        p = [a[j] + (b[j] - a[j]) * k for j in range(3)]
        p[2] -= sag * 4 * k * (1 - k)
        ball(*p, .085, (STAR, HEART, MOON)[i % 3], seg=10)


def arch_window(P, x, z, w, h, f0):
    """round-topped warm window or door with a frame; P maps front coordinates to the world"""
    for g, dy, m in ((.09, 0, WHITE), (0, -.05, WARM)):
        o = [(x - w / 2 - g, z - g), (x + w / 2 + g, z - g)] + [(x + (w / 2 + g) * math.cos(t), z + h - w / 2 + (w / 2 + g) * math.sin(t)) for t in np.linspace(0, math.pi, 14)]
        add("win", [P(a, f0 + dy, b) for a, b in o], [tuple(range(len(o)))], m)
    for a, b, c, d in ((x - .025, z, .05, h), (x - w / 2, z + h * .42, w, .05)):
        add("bar", [P(a, f0 - .08, b), P(a + c, f0 - .08, b), P(a + c, f0 - .08, b + d), P(a, f0 - .08, b + d)], [(0, 1, 2, 3)], WHITE)


def front(x, y, r, rot=0.0, z=0.0):
    """maps the front of a round house: px along the wall, height; bends around radius r"""
    def P(px, off, pz, rr=None):
        q = rr or r
        a = -math.pi / 2 + math.radians(rot) + px / q
        return (x + (q - off) * math.cos(a), y + (q - off) * math.sin(a), z + pz)
    return P


def door(P, x, w, h, f0, m):
    o = [(x - w / 2, 0), (x + w / 2, 0)] + [(x + w / 2 * math.cos(t), h - w / 2 + w / 2 * math.sin(t)) for t in np.linspace(0, math.pi, 14)]
    g = [(x + (a - x) * 1.22, b * 1.07) for a, b in o]
    add("frame", [P(a, f0, b) for a, b in g], [tuple(range(len(g)))], WHITE)
    add("door", [P(a, f0 - .06, b) for a, b in o], [tuple(range(len(o)))], m)
    add("heartwin", [P(x + a, f0 - .12, h * .66 + b) for a, b in heart(w * .24)], [tuple(range(44))[::-1]], WARM)
    ball(*P(x + w * .32, f0 - .10, h * .42), .05, GOLD, seg=8)


def berry_house(x, y, s, rot=0.0):
    prof = [(0, -.1), (1.05, -.1), (1.42, .35), (1.62, 1.0), (1.62, 1.6), (1.42, 2.3), (1.02, 2.85), (.45, 3.12), (0, 3.18)]
    soft(turned(x, y, [(r * s, z * s) for r, z in prof], RED, 40), 1)
    for zz, r, n in ((.55, 1.52, 12), (1.25, 1.66, 13), (1.95, 1.55, 12), (2.5, 1.28, 9)):
        for j in range(n):
            a = 2 * math.pi * (j + (zz * 2 % 1)) / n
            ball(x + r * s * math.cos(a), y + r * s * math.sin(a), zz * s, .065 * s, LEMON, 1.5, 10)
    for j in range(8):
        a = 2 * math.pi * j / 8 + .2
        v = []
        for q, w in ((0, .10), (.4, .28), (.8, .30), (1.15, .18), (1.4, .0)):
            d = 3.24 - .42 * q ** 2
            for e in (-1, 1):
                v.append((x + s * (q * math.cos(a) - e * w * math.sin(a)), y + s * (q * math.sin(a) + e * w * math.cos(a)), s * (d - .05 * abs(e))))
        o = add("sepal", v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(4)], LEAF, True)
        t = o.modifiers.new("t", "SOLIDIFY")
        t.thickness = .09 * s
        soft(o)
    turned(x, y, [(.13 * s, 3.1 * s), (.11 * s, 3.55 * s), (.17 * s, 3.8 * s), (0, 3.82 * s)], LEAF, 12)
    P = front(x, y, 1.60 * s, rot)
    door(P, 0, .80 * s, 1.35 * s, -.16 * s, PINK)
    for k in (-1, 1):
        arch_window(P, k * 1.0 * s, .85 * s, .52 * s, .72 * s, -.13 * s)
    arch_window(P, 0, 1.78 * s, .46 * s, .52 * s, -.10 * s)
    c = P(0, -.42 * s, 1.52 * s)
    for i in range(6):                                               # awning
        q = P((i - 2.5) * .24 * s, -.34 * s, 1.44 * s)
        ball(q[0], q[1], q[2], .15 * s, WHITE if i % 2 else PINK, .75, 14)
    light(*P(0, -1.7 * s, 1.2 * s), 170, (1, .66, .40))


def cupcake(x, y, s, base, ice, rot=0.0, cherry=True, house=True):
    fluted(x, y, [(1.05 * s, -.1), (1.18 * s, .4 * s), (1.45 * s, 1.75 * s), (1.42 * s, 1.8 * s), (0, 1.8 * s)], base, 20, .035)
    z = 1.78 * s
    for i, (R, r) in enumerate(((1.10, .56), (.84, .48), (.56, .40), (.28, .32))):
        ring(x, y, z + .12 * s, R * s, r * s, ice, .80, wave=.05 * s, waves=9)
        ball(x, y, z + .1 * s, R * s, ice, .5)
        z += r * s * 1.12
    if cherry:
        ball(x, y, z + .28 * s, .32 * s, RED, 1, 24)
        turned(x, y, [(.03 * s, z + .5 * s), (.025 * s, z + 1.0 * s)], LEAF, 8)
    for i in range(26):
        a, q = random.uniform(math.pi, 2 * math.pi), random.random()
        rr, zz = (1.62 - 1.15 * q) * s, (1.95 + 1.35 * q) * s
        ball(x + rr * math.cos(a), y + rr * math.sin(a), zz, .065 * s, random.choice(SWEET), 1, 8)
    if house:
        P = front(x, y, 1.40 * s, rot)
        door(P, 0, .72 * s, 1.25 * s, -.16 * s, ROSE if base != PINK else LILAC)
        for k in (-1, 1):
            arch_window(P, k * .92 * s, .62 * s, .46 * s, .64 * s, -.20 * s)
        light(*P(0, -1.6 * s, 1.0 * s), 150, (1, .66, .40))


def mushroom(x, y, s, cap, rot=0.0):
    soft(turned(x, y, [(1.0 * s, -.1), (1.02 * s, .3 * s), (.86 * s, 1.0 * s), (.92 * s, 1.7 * s)], CREAM, 32))
    soft(turned(x, y, [(.8 * s, 1.62 * s), (1.72 * s, 1.50 * s), (1.84 * s, 1.70 * s), (1.62 * s, 2.25 * s), (1.10 * s, 2.78 * s), (.45 * s, 3.05 * s), (0, 3.10 * s)], cap, 40))
    for a, zz, r, q in ((-95, 2.18, 1.66, .24), (-55, 2.42, 1.48, .18), (-138, 2.40, 1.50, .20), (-78, 2.74, 1.16, .16), (-20, 2.1, 1.7, .22), (-165, 2.05, 1.72, .22), (-112, 2.86, 1.0, .12)):
        ball(x + r * s * math.cos(math.radians(a)), y + r * s * math.sin(math.radians(a)), zz * s, q * s, WHITE, .8, 16)
    P = front(x, y, .95 * s, rot)
    door(P, 0, .62 * s, 1.12 * s, -.12 * s, LILAC)
    for k in (-1, 1):
        arch_window(P, k * .68 * s, .55 * s, .36 * s, .52 * s, -.12 * s)
    light(*P(0, -1.4 * s, .9 * s), 130, (1, .66, .40))


def cake(x, y, s):
    z = 0
    for i, (r, h, m, ic) in enumerate(((2.5, 1.9, PINK, WHITE), (1.8, 1.7, CREAM, ROSE), (1.15, 1.5, LILAC, WHITE))):
        r, h = r * s, h * s
        o = turned(x, y, [(0, z), (r, z), (r, z + h), (0, z + h)], m, 60, False)
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method = .14 * s, 4, "ANGLE"
        ring(x, y, z + h, r * .93, .20 * s, ic, .8, n=60)
        turned(x, y, [(r * .95, z + h + .02), (0, z + h + .10 * s)], ic, 40)
        n = int(r / s * 9)
        for j in range(n):                                           # drips
            a = 2 * math.pi * j / n
            d = (.35 + .30 * math.sin(j * 2.4) ** 2) * s
            v = (x + r * 1.01 * math.cos(a), y + r * 1.01 * math.sin(a))
            turned(v[0], v[1], [(.0, z + h - d - .13 * s), (.10 * s, z + h - d - .06 * s), (.12 * s, z + h - d), (.12 * s, z + h)], ic, 12)
        for j in range(n):
            a = 2 * math.pi * (j + .5) / n
            ball(x + r * 1.03 * math.cos(a), y + r * 1.03 * math.sin(a), z + .16 * s, .17 * s, ic, 1, 14)
            if j % 2 == 0:
                ball(x + r * 1.03 * math.cos(a), y + r * 1.03 * math.sin(a), z + h * .48, .10 * s, (GOLD, HEART, STAR)[i], 1, 12)
            if i < 2 and j % 2 == 0:
                q = r * .86
                ball(x + q * math.cos(a), y + q * math.sin(a), z + h + .30 * s, .20 * s, RED, 1.2, 16)
        z += h
    shape(star(.95 * s), x, y, z + 1.35 * s, .34 * s, STAR, bevel=.12)
    turned(x, y, [(.06 * s, z), (.06 * s, z + .8 * s)], GOLD, 8)
    light(x, y - 3.6 * s, 3 * s, 520, (1, .72, .50), .8)


def donut(x, y, z, R, ice, lying=True, tilt=0.0):
    r = R * .46
    ax = "z" if lying else "y"
    ring(x, y, z, R, r, PEACH, .85, ax)
    ring(x, y if lying else y - r * .16, z + (r * .16 if lying else 0), R, r * .97, ice, .85, ax, wave=R * .02, waves=9)
    for i in range(34):
        a, t = random.random() * 6.28, random.uniform(.35, 2.6)
        rr, h = R + r * math.cos(t) * .98, r * .85 * math.sin(t) + r * .16
        p = (x + rr * math.cos(a), y + rr * math.sin(a), z + h) if lying else (x + rr * math.cos(a), y - h, z + rr * math.sin(a))
        ball(*p, R * .045, random.choice(SWEET), 1, 8)


def macaron(x, y, r, m, z=0.0):
    soft(turned(x, y, [(0, z), (r * .85, z), (r, z + r * .16), (r * .96, z + r * .28)], m, 32))
    turned(x, y, [(r * .93, z + r * .26), (r * .98, z + r * .33), (r * .93, z + r * .42)], WHITE, 32)
    soft(turned(x, y, [(r * .96, z + r * .40), (r, z + r * .52), (r * .82, z + r * .72), (0, z + r * .78)], m, 32))


def cone(x, y, h, m, z=0.0):
    """an ice cream standing on its scoop: a tree of the lake"""
    r = h * .20
    turned(x, y, [(.02, z - .2), (r * .98, z + h * .52), (r * 1.06, z + h * .56)], PEACH, 24)
    for k in range(5):
        q = .15 + k * .19
        ring(x, y, z + h * .52 * q, r * q, h * .010, COCOA, n=24, k=6)
    ball(x, y, z + h * .64, r * 1.18, m, .95, 28)
    ball(x, y, z + h * .84, r * .86, WHITE, .95, 24)
    ball(x, y, z + h * .99, r * .30, RED, 1, 16)
    ring(x, y, z + h * .57, r * 1.05, r * .20, m, .8, wave=r * .06, waves=8)


def tulip(x, y, h, m, z=0.0):
    turned(x, y, [(h * .035, z - .1), (h * .03, z + h * .62)], LEAF, 6)
    turned(x, y, [(0, z + h * .56), (h * .16, z + h * .62), (h * .19, z + h * .76), (h * .15, z + h * .93), (h * .10, z + h)], m, 8)
    for s in (-1, 1):
        add("leaf", [(x, y - .01, z), (x + s * h * .13, y - .02, z + h * .20), (x + s * h * .20, y - .02, z + h * .46), (x + s * h * .06, y - .02, z + h * .20)], [(0, 1, 2, 3)], LEAF)


def daisy(x, y, h, m, z=0.0, face=.75):
    turned(x, y, [(h * .04, z - .1), (h * .035, z + h * .9)], LEAF, 6)
    r = h * .26
    for j in range(7):
        a = 2 * math.pi * j / 7
        ball(x + r * math.cos(a), y - r * .5 * math.sin(a) * (1 - face), z + h * .95 + r * math.sin(a) * face, r * .52, m, .9, 10)
    ball(x, y - r * .32, z + h * .95, r * .52, LEMON, 1, 10)


# ---------------------------------------------------------------------------------------------------------------- places
def flat(x, y):
    """1 in the middle, 0 at the left and right edge of the picture, so that neighbouring places join"""
    half = (y + 12.5) * .51
    k = np.clip((half * .92 - np.abs(x)) / (half * (.42 if place == 3 and NOW == "near" else .30)), 0, 1)
    return k * k * (3 - 2 * k)


def mid_height(x, y):
    return (noise(x, y, .10, place + 1, 3) * .55 + noise(x, y, .33, place + 5, 2) * .06) * flat(x, y) * np.clip((y + 1) / 5, 0, 1) - .30 * np.clip((2 - y) / 2, 0, 1)


EDGE = np.array([.60, .86, .70])                                       # meadow colour that all places share at their ends
HOME = [(.58, .88, .62), (.70, .90, .78), (.50, .40, .74), (.86, .82, 1.0), (.60, .88, .56)][place]


def mid_colour(x, y, z):
    k = flat(x, y)[..., None]
    n = noise(x, y, .22, place + 40, 3)[..., None]
    c = EDGE * (1 - k) + np.array(HOME) * k
    if place != 3:                                                     # a sandy sugar path to the front
        w = np.abs(x - .9 * np.sin(y * .22)) - (1.2 + .02 * y)
        p = (np.clip(-w / .35, 0, 1) * np.clip((y + 3) / 3, 0, 1) * np.clip((24 - y) / 4, 0, 1))[..., None]
        if place == 0:
            c = c * (1 - p) + np.array((1.0, .84, .74)) * p
        if place == 2:
            c = c * (1 - p) + np.array((.86, .74, .98)) * p
    return np.clip(c * (1 + .16 * n), 0, 1)


def near_height(x, y):
    ridge = np.exp(-((y + 1.0) / 1.5) ** 2)
    wave = .30 + .13 * np.sin(x * .9 + place * 2) + .07 * np.sin(x * 2.1 + place)
    f = flat(x, y)
    z = ridge * (.30 * (1 - f) + wave * f) + noise(x, y, .6, place + 30, 3) * .03 * f
    if place == 3:                                                     # the slide: high on the right, down to the left
        z = z + 1.05 * f * np.clip((x + 1.0) / 5.0, 0, 1) ** 1.3 * np.exp(-((y + 1.2) / 2.6) ** 2)
    return z


ICING = np.array([1.0, .80, .87])


def near_colour(x, y, z):
    return np.clip(ICING + noise(x, y, .5, place + 60, 3)[..., None] * .05, 0, 1)


def near_flowers():
    """sugar pearls, sprinkles and small flowers on the icing, below its upper edge"""
    for i in range(150):
        y = random.uniform(-4.6, -1.7)
        x = random.uniform(-1, 1) * (y + 12.2) * .40
        z = float(near_height(np.array([[x]]), np.array([[y]]))[0, 0])
        q = i % 5
        if q < 3:
            a, l = random.random() * 3.14, .055
            m = random.choice(SWEET)
            for t in np.linspace(-1, 1, 5):
                ball(x + t * l * math.cos(a), y + t * l * math.sin(a), z + .015, .026, m, 1, 8)
        elif q == 3:
            ball(x, y, z + .02, .045, WHITE, 1, 10)
        else:
            m, r = random.choice((WHITE, PINK, LILAC, LEMON)), .055
            for j in range(5):
                t = 2 * math.pi * j / 5
                ball(x + r * math.cos(t), y + r * math.sin(t) * .8, z + .045 + .02 * math.sin(t), r * .62, m, .6, 10)
            ball(x, y - .01, z + .07, r * .45, LEMON if m != LEMON else ROSE, 1, 8)


NOW = "far"
ground(-400, 400, 60.2, 700, 12, 12, lambda x, y: x * 0 - .15, lambda x, y, z: np.broadcast_to(EDGE, x.shape + (3,)))
NOW = "near"
ground(-9, 9, -6.2, 1.2, 260, 90, near_height, near_colour)
if layer == "near":
    near_flowers()
NOW = "mid"
if place != 1:
    ground(-46, 46, -2.2, 60, 220, 120, mid_height, mid_colour)

if place == 0:
    NOW = "far"
    hills(85, ((-62, 24, 20), (-30, 17, 17), (4, 23, 20), (36, 18, 16), (66, 26, 22)), (.62, .86, .74), (1, .72, .80), (1, .95, .93), 2)
    NOW = "mid"
    berry_house(-7.6, 12.5, 1.28, 12)
    cupcake(7.8, 13, 1.32, SKY, PINK, -12)
    cake(0, 22, 1.25)
    mushroom(-11.6, 21.5, 1.35, LILAC, 14)
    mushroom(12.6, 22, 1.4, ROSE, -14)
    cupcake(-5.9, 27, 1.35, PINK, WHITE, 6)
    berry_house(6.6, 28, 1.35, -8)
    for x, y, h, m in ((-14.6, 15, 4.4, PINK), (14.2, 15.6, 4.6, LILAC), (-17.5, 25, 5.4, SKY), (18.5, 26, 5.4, PINK), (-9.6, 33, 6, LEMON), (11.5, 35, 6, SKY), (-22, 33, 6, LILAC), (23, 34, 6, PEACH)):
        candy_tree(x, y, h, m)
    for x, y in ((-3.6, 9.4), (4.0, 9.6)):
        lamp_post(x, y, 3.0)
    string((-3.6, 9.4, 3.2), (-7.6, 11.2, 4.4), .5, 11)
    string((4.0, 9.6, 3.2), (7.8, 11.4, 4.4), .5, 11)
    for i in range(16):
        s = random.choice((-1, 1))
        x, y = s * random.uniform(3.4, 9.5), random.uniform(5.2, 9.0)
        (daisy if i % 2 else tulip)(x, y, .7, random.choice((PINK, WHITE, LILAC, LEMON)))
elif place == 1:
    NOW = "far"
    hills(80, ((-58, 25, 18), (-24, 18, 15), (10, 15, 15), (38, 27, 19), (68, 18, 16)), (.72, .78, 1.0), (1, .80, .84), (1, .97, .92), 5)
    NOW = "mid"
    ground(-46, 46, -2.2, 60, 60, 60, lambda x, y: x * 0 - .02, mid_colour)
    v = [(11.5 * math.cos(a) * (1 + .10 * math.sin(3 * a)), 16.5 + 11 * math.sin(a) * (1 + .06 * math.cos(2 * a)), .04) for a in np.linspace(0, 2 * math.pi, 97)[:-1]]
    add("lake", v, [tuple(range(96))], mat("milk", (1, .74, .84), rough=.07, spec=.9))
    for k in range(80):                                                # whipped cream shore
        a = 2 * math.pi * k / 80
        ball(11.7 * math.cos(a) * (1 + .10 * math.sin(3 * a)), 16.5 + 11.2 * math.sin(a) * (1 + .06 * math.cos(2 * a)), -.05, random.uniform(.42, .66), WHITE, .62, 14)
    for i, c in enumerate(((1, .52, .62), (1, .70, .50), (1, .88, .52), (.56, .86, .66), (.52, .76, 1), (.74, .62, 1))):   # rainbow over the lake
        ring(0, 34, -.4, 12.6 - i * .62, .33, mat("bow%d" % i, c, .9, .16), 1, "y", 0, math.pi, 80, 12)
    puff(-10.9, 33, -.2, 2.6, WHITE)
    puff(10.9, 33, -.2, 2.6, WHITE)
    donut(-5.8, 12.5, .42, 1.25, PINK)
    donut(5.6, 19, .42, 1.15, LILAC)
    donut(-3.0, 22.5, .40, 1.0, SKY)
    for i, (x, y) in enumerate(((3.0, 8.0), (5.2, 9.0), (7.0, 10.8), (8.0, 13.2))):
        macaron(x, y, .82, (PINK, MINT, LEMON, LILAC)[i])
    cupcake(9.6, 19.5, 1.15, LILAC, WHITE, -16)
    for x, y, h, m in ((-10.6, 9.4, 4.6, PINK), (-13.4, 13.4, 5.6, MINT), (12.4, 9.8, 4.8, LEMON), (14.4, 14.2, 5.8, PINK), (-15.6, 21, 6.4, LILAC), (16.8, 22, 6.6, SKY)):
        cone(x, y, h, m)
    for x, y, h, a, b in ((-8.2, 7.4, 3.0, WHITE, ROSE), (9.6, 7.6, 3.0, WHITE, LILAC), (-19, 28, 6, LEMON, WHITE), (20, 29, 6, PINK, WHITE)):
        lolly(x, y, h, a, b)
    for x, y in ((-6.0, 6.0), (6.4, 6.0), (-1.8, 5.0)):
        turned(x, y, [(.20, 0), (.28, .08), (.30, .42), (.18, .50)], WARM, 14)
        light(x, y - .1, .8, 34, (1, .66, .42), .15)
    string((-8.2, 7.4, 2.6), (-2.6, 9, 3.4), .6, 14)
elif place == 2:
    NOW = "far"
    hills(88, ((-64, 22, 17), (-36, 28, 17), (36, 29, 18), (66, 21, 17)), (.44, .36, .72), (.66, .50, .92), (.96, .82, 1), 8)
    NOW = "mid"
    y0 = 27
    ROOF, WALL, TRIM = mat("roof", (.30, .15, .50)), mat("wall", (.74, .60, .97)), mat("trim", (1, .64, .80))
    shape(crescent(5.4), 0, 40, 9.6, .7, MOON, 0, 24, .2)                 # the great moon behind the castle

    def tower(x, y, r, h, roof, cat=False):
        o = turned(x, y, [(r * 1.18, -.3), (r * 1.05, .8), (r, 1.4), (r, h), (r * 1.24, h + .4), (r * 1.24, h + .85), (0, h + .85)], WALL, 32)
        ring(x, y, h + .84, r * 1.20, .17, TRIM, .9, n=40)
        ring(x, y, .9, r * 1.08, .14, TRIM, .9, n=40)
        if cat:                                                          # a round roof with ears: a cat looks over the land
            soft(turned(x, y, [(r * 1.22, h + .85), (r * 1.30, h + 1.2), (r * 1.12, h + 2.0), (r * .6, h + 2.6), (0, h + 2.75)], ROOF, 36))
            for s in (-1, 1):
                shape([(-.62 * r, 0), (.62 * r, 0), (s * .28 * r, 1.25 * r)], x + s * r * .72, y - .1, h + 2.0, .42 * r, ROOF, 0, -s * 14, .10)
                shape([(-.34 * r, 0), (.34 * r, 0), (s * .16 * r, .74 * r)], x + s * r * .72, y - .1 - .24 * r, h + 2.16, .10 * r, TRIM, 0, -s * 14, .04)
                ring(x + s * r * .46, y - r * 1.22, h + 1.55, .25 * r, .075, STAR, 1, "y", math.pi * 1.06, math.pi * 1.94, 20, 10)     # asleep
        else:
            soft(turned(x, y, [(r * 1.32, h + .78), (r * 1.22, h + 1.0), (r * .70, h + 1.0 + roof * .36), (r * .34, h + 1.0 + roof * .70), (.03, h + 1.0 + roof)], ROOF, 32))
            for q in range(3):
                zz = h + 1.0 + roof * (.12 + .22 * q)
                ring(x, y, zz, r * (1.08 - .30 * q), .07, TRIM, .8, n=32, k=8)
            shape(star(.46), x, y, h + 1.4 + roof, .18, STAR, bevel=.05)
        P = front(x, y, r)
        for q in range(int(h / 2.6)):
            arch_window(P, 0, 1.9 + q * 2.3, .52, 1.05, -.06)
    tower(0, y0 + 5, 2.5, 7.0, 0, True)
    tower(-5.0, y0 + 2.4, 1.6, 6.7, 4.2)
    tower(5.0, y0 + 2.4, 1.6, 7.1, 4.2)
    tower(-9.4, y0, 1.7, 4.9, 3.6)
    tower(9.4, y0, 1.7, 4.9, 3.6)
    box(0, y0 + .6, -.3, 18, 1.5, 4.4, WALL, 0, .1)
    for i in range(20):
        ball(-8.6 + i * .905, y0 - .1, 4.25, .36, TRIM, .9, 16)
    box(0, y0 - .5, -.3, 4.8, 1.2, 5.4, WALL, 0, .12)
    shape(heart(.8), 0, y0 - 1.2, 4.45, .28, HEART, bevel=.1)
    add("gate", [(1.35 * math.cos(a), y0 - 1.14, 1.7 + 1.35 * math.sin(a)) for a in np.linspace(0, math.pi, 17)] + [(-1.35, y0 - 1.14, 0), (1.35, y0 - 1.14, 0)], [tuple(range(19))], WARM)
    ring(0, y0 - 1.15, 1.7, 1.42, .16, TRIM, 1, "y", 0, math.pi)
    light(0, y0 - 3.4, 1.6, 420, (1, .66, .5), .6)
    for s in (-1, 1):
        light(s * 7, y0 - 5, 2.5, 420, (.80, .45, 1), .8)
        for y in (8, 12.4, 17):
            lamp_post(s * 3.1, y, 2.2, 0, "moon" if y != 12.4 else "star")
        for x, y, h, m in ((8.2, 11, 4.0, PLUM), (11.4, 14.5, 5.2, LILAC), (13.6, 20, 6.4, PLUM), (17.6, 25, 7, LILAC)):
            candy_tree(s * x, y, h, m)
        for x, y, r in ((5.6, 9.2, .5), (6.7, 8.4, .36), (9.8, 9.6, .42)):       # pumpkins with star light inside
            for j in range(9):
                a = 2 * math.pi * j / 9
                ball(s * x + r * .55 * math.cos(a), y + r * .55 * math.sin(a), r * .72, r * .62, (PEACH, LILAC, PINK)[int(x * 10) % 3], 1.15, 16)
            turned(s * x, y, [(.07, r * 1.2), (.05, r * 1.7), (0, r * 1.72)], LEAF, 8)
            shape(star(r * .42), s * x, y - r * 1.17, r * .72, .10, STAR, bevel=.02)
    for i in range(18):
        s = random.choice((-1, 1))
        daisy(s * random.uniform(3.8, 9), random.uniform(5, 8), .62, random.choice((LILAC, PINK, WHITE)))
elif place == 3:
    NOW = "far"
    hills(85, ((-54, 20, 18), (-18, 29, 20), (22, 22, 17), (56, 27, 20)), (.70, .74, 1.0), (.96, .78, .96), (1, .98, 1), 12)
    NOW = "mid"
    for i, c in enumerate(((1, .52, .62), (1, .70, .50), (1, .88, .52), (.56, .86, .66), (.52, .76, 1), (.74, .62, 1))):
        ring(-1.5, 30, -1.0, 13.0 - i * .72, .38, mat("bow%d" % i, c, .9, .16), 1, "y", 0, math.pi, 90, 12)
    for x, y, s in ((-13.4, 28, 3.4), (10.5, 28, 3.4), (-12, 14, 2.0), (11.6, 13, 2.0), (-6.4, 20, 2.2), (6.2, 21, 2.2), (-19, 22, 3), (18.5, 22, 3), (0.4, 25, 2.4), (-24, 34, 4), (24, 34, 4)):
        puff(x, y, -.3, s, WHITE)
    for x, y, h, m in ((-10.2, 10.6, 4.6, PINK), (9.4, 11.8, 4.6, SKY), (-15.6, 18, 5.8, LILAC), (14.8, 18, 5.8, PINK), (-8.6, 24, 5.4, SKY), (8.6, 25, 5.6, LEMON)):
        candy_tree(x, y, h, m)
    mushroom(-5.6, 14.5, 1.15, PINK, 10)
    cupcake(4.6, 15, 1.05, LEMON, LILAC, -10)
    for x, y, z, r in ((-8.4, 16, 7.0, .62), (-3.4, 18, 8.4, .5), (3.2, 18, 7.6, .62), (8.2, 16, 6.7, .5), (0, 20, 9.4, .7), (-12, 18, 8.2, .5), (12, 18, 8.4, .55)):   # stars on strings
        shape(star(r), x, y, z, .26, STAR, random.uniform(-14, 14), random.uniform(-12, 12), .08)
        turned(x, y, [(.018, z + r * .8), (.018, z + 14)], WHITE, 6)
    for i, (x, y) in enumerate(((-6.8, 6.4), (-3.4, 5.6), (.4, 5.4), (4.0, 6.0), (7.0, 7.2))):
        lolly(x, y, 1.9, (WHITE, LEMON, WHITE, PINK, WHITE)[i], (ROSE, WHITE, SKY, WHITE, LILAC)[i])
    lamp_post(2.2, 9.4, 3, 0, "star")
    lamp_post(-8.6, 9.4, 3, 0, "star")
else:
    NOW = "far"
    hills(95, ((-70, 20, 20), (-32, 27, 22), (12, 17, 18), (50, 29, 22)), (.60, .84, .70), (.98, .76, .82), (1, .96, .95), 21)
    NOW = "mid"
    y0, n, sp, top = 34, 9, 5.0, 6.2                                    # a pastel bridge for the candy train
    COL = (mat("b0", (1, .74, .80)), mat("b1", (1, .86, .72)), mat("b2", (.80, .76, 1)))
    for i in range(n):
        x = (i - (n - 1) / 2) * sp
        box(x, y0, -.5, .95, 1.7, top - .1, COL[i % 3], 0, .12)
        if i < n - 1:
            r = sp / 2 - .45
            cx = x + sp / 2
            pts = [(cx + r * math.cos(t), top - 1.0 - r + .1 + r * math.sin(t)) for t in np.linspace(0, math.pi, 17)]
            v = [(p, y, q) for y in (y0 - .8, y0 + .8) for p, q in pts] + [(p, y, top - .5) for y in (y0 - .8, y0 + .8) for p, q in pts]
            f = [(j, j + 1, 34 + j + 1, 34 + j) for j in range(16)] + [(17 + j, 51 + j, 51 + j + 1, 17 + j + 1) for j in range(16)] + [(j, 17 + j, 17 + j + 1, j + 1) for j in range(16)]
            add("arch", v, f, COL[(i + 1) % 3])
            shape(heart(.55), cx, y0 - 1.0, top - 1.0 + .22, .16, HEART, bevel=.05)
    box(0, y0, top - .62, sp * (n - 1) + 2, 2.1, .30, WHITE, 0, .05)
    box(0, y0 - 1.05, top - .34, sp * (n - 1) + 2, .22, .42, PINK, 0, .05)
    for i in range(52):
        ball(-20.4 + i * .8, y0 - 1.05, top + .12, .24, WHITE, .8, 12)
    for j, (y, m) in enumerate(((7.2, PINK), (8.6, WHITE), (10.2, LEMON), (12.0, LILAC), (14.2, ROSE), (16.8, PEACH), (20, PINK), (23.6, LEMON))):   # tulips in rows
        w = (y + 12) * .46
        k = int(w * 2 / (.52 + .012 * y))
        for i in range(k):
            x = -w + 2 * w * (i + .5 * (j % 2)) / k + random.uniform(-.08, .08)
            if abs(x) > w * .94:
                continue
            tulip(x, y + random.uniform(-.15, .15), .95 + .02 * y, m)
    x, y = -9.4, 24.5                                                     # windmill
    soft(turned(x, y, [(1.9, -.1), (1.75, .5), (1.25, 4.4), (1.20, 4.6)], WHITE, 32))
    soft(turned(x, y, [(1.45, 4.5), (1.40, 4.8), (.85, 5.8), (0, 6.3)], ROSE, 32))
    P = front(x, y, 1.62)
    door(P, 0, .8, 1.5, -.16, SKY)
    arch_window(front(x, y, 1.36), 0, 2.6, .55, .8, -.14)
    light(x, y - 3, 1.4, 150, (1, .66, .4))
    for q in range(4):
        shape([(-.10, .25), (.10, .25), (.42, 1.0), (.42, 3.2), (.2, 3.4), (-.2, 3.4), (-.10, 3.2)], x, y - 1.75, 4.95, .10, (PINK, LILAC, SKY, LEMON)[q], 0, 28 + q * 90, .04)
    shape(heart(.42), x, y - 1.95, 4.98, .3, ROSE, bevel=.09)
    berry_house(10.4, 21, 1.25, -12)
    for x, y, h, m in ((-13.6, 12.6, 5.0, PINK), (13.2, 11.5, 4.8, LILAC), (16.0, 16, 5.6, SKY), (-17, 18, 6, LEMON), (18.6, 23, 7, PINK), (-21, 27, 7, LILAC), (21, 40, 7, PEACH), (-12, 41, 7, SKY), (4, 42, 7, PINK)):
        candy_tree(x, y, h, m)
    lamp_post(-5.6, 6.6)
    lamp_post(6.4, 6.6)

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
    bg.inputs[0].default_value = (.72, .76, 1.0, 1)
    bg.inputs[1].default_value = .62
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.data.energy, s.data.color, s.data.angle = 2.1, (1, .88, .76), .12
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
