"""Models and renders the five plush friends with Blender Cycles (bpy). All of them are original designs.

Usage: friends.py WHO POSE EYES OUT.png [HEIGHT] [SAMPLES]
  WHO   plumi (plum kitten with wings), berry (cream strawberry kitten), nimbus (lilac cloud lamb),
        minty (mint baby dragon), maple (caramel red panda)
  POSE  wave | cheer | sit | dance | ride        EYES  open | shut | joy
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw, ImageFilter

TMP = Path("/tmp")
STATE = "open"
YAW = dict(wave=-13, cheer=0, sit=14, dance=10, ride=-27)          # the friend looks a little to one side


# ---------------------------------------------------------------------------------------------------------------- basics
def mat(name, c=(1, 1, 1), rough=.6, coat=0.0, sheen=0.0, emit=0.0, vcol=False, image=None, sss=0.0, metal=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree
    b = n.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = .05
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Subsurface Radius"].default_value = (.12, .06, .05)
    if emit:
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = emit
    if vcol:
        a = n.nodes.new("ShaderNodeAttribute")
        a.attribute_name = "c"
        n.links.new(a.outputs["Color"], b.inputs["Base Color"])
        n.links.new(a.outputs["Color"], b.inputs["Emission Color"])                    # soft light through the fur
        b.inputs["Emission Strength"].default_value = emit
    if image:
        t = n.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(image))
        t.extension = "CLIP"
        n.links.new(t.outputs["Color"], b.inputs["Base Color"])
        n.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
        n.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    return m


def mesh(name, v, f, m, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in v], [], f)
    me.validate()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if m:
        me.materials.append(m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return o


def sphere(seg=32):
    v, f = [], []
    for i in range(seg // 2 + 1):
        t = math.pi * i / (seg // 2)
        for j in range(seg):
            p = 2 * math.pi * j / seg
            v.append((math.sin(t) * math.cos(p), math.sin(t) * math.sin(p), math.cos(t)))
    for i in range(seg // 2):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            f.append((a, a + seg, b + seg, b))
    return np.array(v), f


SV, SF = sphere()


def rot(ax=0.0, ay=0.0, az=0.0):
    from mathutils import Euler
    return np.array(Euler([math.radians(a) for a in (ax, ay, az)]).to_matrix())


def ball(c, r, m, turn=(0, 0, 0)):
    return mesh("ball", (SV * np.array(r)) @ rot(*turn).T + np.array(c), SF, m)


def shape(outline, c, depth, m, turn=(0, 0, 0), bevel=.03, sub=0):
    """a flat outline (x, z) made solid and rounded, for bows, stars, moons, wings, leaves"""
    n = len(outline)
    p = np.array(outline, float)
    v = np.r_[np.c_[p[:, 0], np.full(n, -depth / 2), p[:, 1]], np.c_[p[:, 0], np.full(n, depth / 2), p[:, 1]]] @ rot(*turn).T + np.array(c)
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    o = mesh("shape", v, f, m, False)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method = bevel, 4, "ANGLE"
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    return o


def star(r, q=.5, n=5, k=6):
    """soft star outline"""
    p = []
    for a in np.linspace(0, 2 * math.pi, n * 2 * k, endpoint=False):
        s = (1 + math.cos(a * n)) / 2
        rr = r * (q + (1 - q) * s ** 1.3)
        p.append((rr * math.sin(a), rr * math.cos(a)))
    return p[::-1]


def heart(r):
    return [(r * .062 * 16 * math.sin(t) ** 3, r * .062 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)][::-1]


def fuse(parts, voxel=.028, smooth=14):
    """one seamless skin around many round parts"""
    v, f = [], []
    for c, r, t in parts:
        k = len(v)
        if isinstance(r, str):                                   # a cone: ear
            base, high, thick = t[0]
            R = rot(*t[1])
            ring = 28
            pts = []
            for q in np.linspace(0, 1, 12):
                w = base * (1 - q ** 1.7) ** .9 + .03
                for j in range(ring):
                    a = 2 * math.pi * j / ring
                    pts.append((w * math.cos(a), thick * (w / base) * math.sin(a), high * q))
            pts = np.array(pts) @ R.T + np.array(c)
            v += list(pts)
            f += [(k + i * ring + j, k + i * ring + (j + 1) % ring, k + (i + 1) * ring + (j + 1) % ring, k + (i + 1) * ring + j) for i in range(11) for j in range(ring)]
            f += [tuple(range(k + ring - 1, k - 1, -1)), tuple(range(k + 11 * ring, k + 12 * ring))]
        else:
            v += list((SV * np.array(r)) @ rot(*t).T + np.array(c))
            f += [tuple(k + i for i in q) for q in SF]
    o = mesh("skin", v, f, None)
    m = o.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size = "VOXEL", voxel
    s = o.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = .5, smooth
    d = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(d)
    me = bpy.data.meshes.new_from_object(e)
    o.modifiers.clear()
    o.data = me
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return o


def points(me):
    a = np.empty(len(me.vertices) * 3, "f4")
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def paint(o, colour, m):
    me = o.data
    p = points(me)
    c = colour(p)
    a = me.color_attributes.new("c", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[c, np.ones(len(c))].astype("f4").ravel())
    me.materials.clear()
    me.materials.append(m)


def fur(o, colour, length, n, seed=1, curl=0.0, thick=.0042, comb=(0, 0, -.35), clump=.0):
    """hair curves on a skin. length: function of points and normals, 0 = bald"""
    rng = np.random.default_rng(seed)
    me = o.data
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, "i4")
    me.loop_triangles.foreach_get("vertices", t)
    t = t.reshape(-1, 3)
    p = points(me)
    a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    cr = np.cross(b - a, c - a)
    ar = np.linalg.norm(cr, axis=1)
    k = rng.choice(len(t), n, p=ar / ar.sum())
    u, w = rng.random(n), rng.random(n)
    q = u + w > 1
    u[q], w[q] = 1 - u[q], 1 - w[q]
    pos = a[k] + (b - a)[k] * u[:, None] + (c - a)[k] * w[:, None]
    nor = cr[k] / ar[k][:, None]
    L = length(pos, nor) * rng.uniform(.65, 1.15, n)
    keep = L > .004
    pos, nor, L = pos[keep], nor[keep], L[keep]
    n = len(pos)
    d = nor + np.array(comb) + rng.normal(0, .22, (n, 3))
    d -= nor * np.minimum(0, (d * nor).sum(1) - .35)[:, None]
    d /= np.linalg.norm(d, axis=1)[:, None]
    S = 6 if curl else 4
    pts = np.empty((n, S, 3), "f4")
    side = np.cross(d, rng.normal(0, 1, (n, 3)))
    side /= np.linalg.norm(side, axis=1)[:, None]
    up = np.cross(d, side)
    ph = rng.random(n) * 6.28
    for i in range(S):
        s = i / (S - 1)
        bend = pos + d * (L * s)[:, None] + np.array([0, 0, -1.0]) * (L * .35 * s * s)[:, None]
        if curl:
            bend = bend + (side * np.cos(ph + s * 7)[:, None] + up * np.sin(ph + s * 7)[:, None]) * (curl * s)
        pts[:, i] = bend
    h = bpy.data.hair_curves.new("fur")
    h.add_curves([S] * n)
    h.points.foreach_set("position", pts.ravel())
    rad = np.tile(np.linspace(1, .25, S), n) * thick
    h.points.foreach_set("radius", rad.astype("f4"))
    col = np.clip(colour(pos) * rng.uniform(.90, 1.10, (n, 1)), 0, 1)
    at = h.attributes.new("c", "FLOAT_COLOR", "CURVE")
    at.data.foreach_set("color", np.c_[col, np.ones(n)].astype("f4").ravel())
    ob = bpy.data.objects.new("fur", h)
    bpy.context.collection.objects.link(ob)
    m = bpy.data.materials.get("fur")
    if not m:
        m = mat("fur", rough=.75, sheen=.45, vcol=True, emit=.10)
    h.materials.append(m)
    return ob


def decal(o, image, cx, cz, w, h, off=.012, emit=.25, coat=0.0, n=26, tilt=0.0, name="d"):
    """a painted patch that lies on the front of a skin"""
    d = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(o, d)
    v, f, uv = [], [], []
    ca, sa = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    last = -1.0
    for j in range(n + 1):
        for i in range(n + 1):
            a, b = (i / n - .5) * w, (j / n - .5) * h
            x, z = cx + a * ca - b * sa, cz + a * sa + b * ca
            hit = tree.ray_cast(Vector((x, -6, z)), Vector((0, 1, 0)))[0]
            last = hit.y if hit else last
            bulge = off + (.045 * max(0, 1 - (2 * a / w) ** 2 - (2 * b / h) ** 2) if coat else 0)
            v.append((x, last - bulge, z))
            uv.append((i / n, j / n))
    f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    ob = mesh("decal", v, f, mat(name, rough=.35 if coat else .8, coat=coat, emit=emit, image=image))
    l = ob.data.uv_layers.new(name="uv")
    idx = np.empty(len(ob.data.loops), "i4")
    ob.data.loops.foreach_get("vertex_index", idx)
    l.data.foreach_set("uv", np.array(uv, "f4")[idx].ravel())
    ob.visible_shadow = False
    return ob


# ---------------------------------------------------------------------------------------------------------------- painted eyes
def eye(kind, top, low, flip, lash=(40, 22, 50), extra="star"):
    S, K = 640, 2
    im = Image.new("RGBA", (S, S), (*lash, 0))
    d = ImageDraw.Draw(im)
    if kind == "open":
        d.ellipse((92, 50, 548, 600), fill=(*lash, 255))
        g = np.zeros((S, S, 4), "f")
        yy = np.linspace(0, 1, S)[:, None, None]
        k = np.clip((yy - .22) / .62, 0, 1)
        g[..., :3] = np.array(top) * (1 - k) + np.array(low) * k
        g[..., 3] = 255
        m = Image.new("L", (S, S), 0)
        ImageDraw.Draw(m).ellipse((124, 96, 516, 572), fill=255)
        im.paste(Image.fromarray(g.astype("u1"), "RGBA"), (0, 0), m)
        ImageDraw.Draw(im).ellipse((222, 178, 418, 420), fill=(*[int(v * .45) for v in lash], 255))        # pupil
        glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse((190, 420, 450, 566), fill=(255, 255, 255, 120))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(22)))
        d = ImageDraw.Draw(im)
        x = 214 if not flip else 214
        d.ellipse((x - 66, 116, x + 92, 290), fill=(255, 255, 255, 255))
        d.ellipse((398, 392, 470, 470), fill=(255, 255, 255, 235))
        sx, sy = 372, 210
        d.polygon([(sx + a * 30, sy - b * 30) for a, b in star(1.0, .42)], fill=(255, 246, 200, 255))
        for i, (a, r) in enumerate(((-.62, 86), (-.30, 70))):                 # lashes, outer side
            s = -1 if flip else 1
            cx, cy = 320 + s * 218 * math.cos(a), 325 + 268 * math.sin(a)
            d.line((cx - s * 20, cy, cx + s * r * .8, cy - r * .62), fill=(*lash, 255), width=24)
            d.ellipse((cx + s * r * .8 - 12, cy - r * .62 - 12, cx + s * r * .8 + 12, cy - r * .62 + 12), fill=(*lash, 255))
    else:
        up = kind == "joy"
        box = (112, 230, 528, 640) if up else (112, 60, 528, 430)
        d.arc(box, 188 if up else 8, 352 if up else 172, fill=(*lash, 255), width=46)
        for t in ((190, 350) if up else (10, 170)):
            r = math.radians(t)
            cx, cy = (box[0] + box[2]) / 2 + 185 * math.cos(r), (box[1] + box[3]) / 2 + (box[3] - box[1] - 46) / 2 * math.sin(r)
            d.ellipse((cx - 23, cy - 23, cx + 23, cy + 23), fill=(*lash, 255))
    p = TMP / f"eye_{kind}_{int(flip)}_{top[0]}.png"
    im.resize((S // K * K, S // K * K)).save(p)
    return p


def mouth(fang, ink=(92, 34, 66), open_=True):
    im = Image.new("RGBA", (640, 480), (*ink, 0))
    d = ImageDraw.Draw(im)
    if open_:
        m = Image.new("L", (640, 480), 0)
        q = ImageDraw.Draw(m)
        q.pieslice((200, -20, 440, 400), 0, 180, fill=255)
        im.paste(Image.new("RGBA", (640, 480), (150, 36, 74, 255)), (0, 0), m)
        t = Image.new("L", (640, 480), 0)
        ImageDraw.Draw(t).ellipse((232, 288, 408, 470), fill=255)
        im.paste(Image.new("RGBA", (640, 480), (255, 128, 150, 255)), (0, 0), Image.fromarray(np.minimum(np.asarray(m), np.asarray(t))))
        d.arc((200, -20, 440, 400), 0, 180, fill=(*ink, 255), width=20)
    for x in (110, 320):                                                       # w-shaped lip
        d.arc((x, 70, x + 212, 230), 0, 180, fill=(*ink, 255), width=24)
        for e in (x + 12, x + 200):
            d.ellipse((e - 12, 138, e + 12, 162), fill=(*ink, 255))
    if fang:
        d.polygon([(395, 206), (446, 214), (424, 276)], fill=(255, 255, 255, 255), outline=(*ink, 255))
    p = TMP / f"mouth_{int(fang)}_{int(open_)}.png"
    im.save(p)
    return p


# ---------------------------------------------------------------------------------------------------------------- the friends
def limb(a, b, r0, r1, n=9):
    a, b = np.array(a, float), np.array(b, float)
    return [(a + (b - a) * t, (r0 + (r1 - r0) * t,) * 3, (0, 0, 0)) for t in np.linspace(0, 1, n)]


def curve(ps, r0, r1, n=26):
    ps = np.array(ps, float)
    out = []
    for t in np.linspace(0, 1, n):
        q = ps.copy()
        while len(q) > 1:
            q = q[:-1] + (q[1:] - q[:-1]) * t
        out.append((q[0], (r0 + (r1 - r0) * t,) * 3, (0, 0, 0)))
    return out


def near(p, c, r):
    """1 at c, 0 beyond radius r; r may be three numbers"""
    d = np.sqrt((((p - np.array(c)) / np.array(r)) ** 2).sum(1))
    k = np.clip((1.12 - d) / .24, 0, 1)
    return (k * k * (3 - 2 * k))[:, None]


def mix(a, b, k):
    return a * (1 - k) + np.array(b) * k


HEAD = np.array([0, 0, 2.42])
ARMS = dict(wave=((-1.05, -.45, 1.12), (1.42, -.40, 1.95)), cheer=((-1.36, -.35, 2.0), (1.36, -.35, 2.0)), sit=((-.62, -.98, .98), (.62, -.98, .98)), dance=((-1.36, -.35, 1.98), (1.12, -.45, .98)), ride=((-.62, -1.05, 1.22), (.66, -1.05, 1.22)))


def bow(c, s, m, knot, turn=(0, 0, 0)):
    R = rot(*turn)
    for k in (-1, 1):
        for dz, sz in ((0, 1),):
            o = [(k * (.10 + .92 * t) * s, s * (.17 + .44 * math.sin(min(1, t * 1.25) * math.pi / 2)) * w) for t in np.linspace(0, 1, 9) for w in (1,)]
            top = o + [(k * 1.10 * s, s * .28), (k * 1.10 * s, -s * .28)] + [(x, -z) for x, z in o[::-1]]
            shape(top if k < 0 else top[::-1], c, .30 * s, m, turn, .11 * s)
        tail = [(k * .06 * s, -.10 * s), (k * .52 * s, -1.02 * s), (k * .30 * s, -.90 * s), (k * .10 * s, -1.10 * s), (-k * .06 * s, -.12 * s)]
        shape(tail if k > 0 else tail[::-1], np.array(c) + R @ np.array([0, .05 * s, 0]), .10 * s, m, turn, .03 * s)
    ball(np.array(c) + R @ np.array([0, -.10 * s, 0]), (.22 * s, .20 * s, .24 * s), knot, turn)


def ruffle(z, r, m, n=13):
    v, f = [], []
    k = n * 8
    for i, (rr, dz) in enumerate(((r * .72, .07), (r * 1.0, .04), (r * 1.28, -.05), (r * 1.34, -.10))):
        for j in range(k):
            a = 2 * math.pi * j / k
            w = math.cos(a * n) * (0, .02, .07, .085)[i]
            v.append((rr * math.cos(a), rr * .92 * math.sin(a), z + dz + w))
    f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(3) for j in range(k)]
    o = mesh("ruffle", v, f, m)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = .035
    b = o.modifiers.new("u", "SUBSURF")
    b.render_levels = b.levels = 1


def body_parts(pose, legs=True):
    al, ar = ARMS[pose]
    p = [((0, .02, .98), (.66, .58, .74), (0, 0, 0)), ((0, 0, .72), (.72, .64, .56), (0, 0, 0))]
    p += limb((-.50, -.05, 1.38), al, .23, .24) + limb((.50, -.05, 1.38), ar, .23, .24)
    if pose == "sit":
        p += limb((-.40, -.2, .42), (-.62, -1.02, .30), .32, .30) + limb((.40, -.2, .42), (.62, -1.02, .30), .32, .30)
    elif pose == "dance":                                      # one foot kicks up
        p += limb((-.34, -.05, .55), (-.36, -.08, .22), .31, .28) + limb((.36, -.05, .55), (.92, -.30, .44), .30, .27)
        p += [((-.37, -.20, .17), (.29, .36, .19), (0, 0, 0)), ((1.02, -.44, .52), (.27, .24, .32), (0, 30, 0))]
    elif legs:
        p += limb((-.34, -.05, .55), (-.40, -.08, .22), .31, .28) + limb((.34, -.05, .55), (.40, -.08, .22), .31, .28)
        p += [((-.41, -.20, .17), (.29, .36, .19), (0, 0, 0)), ((.41, -.20, .17), (.29, .36, .19), (0, 0, 0))]
    return p


def eyes(o, state, top, low, x=.55, z=-.23, w=.76, h=.80):
    for s in (-1, 1):
        im = eye(state, top, low, s < 0)
        decal(o, im, s * x, HEAD[2] + z, w, h, .052, .42, .45 if state == "open" else 0, tilt=-s * 4, name="eye%d" % s)


def bald(p, x=.55, z=-.23, w=.76, h=.80):
    """0 on the eyes and the mouth"""
    k = np.ones(len(p))
    front = p[:, 1] < -.3
    for s in (-1, 1):
        d = ((p[:, 0] - s * x) / (w * .43)) ** 2 + ((p[:, 2] - HEAD[2] - z) / (h * .48)) ** 2
        k *= np.where(front, np.clip((d - .92) / .5, 0, 1), 1)
    if STATE != "open":                                          # closed eyes lie in short fur
        k = np.maximum(k, .45)
    d = (p[:, 0] / .20) ** 2 + ((p[:, 2] - HEAD[2] + .47) / .15) ** 2
    return k * np.where(front, np.clip((d - .5) / .8, .25, 1), 1)


def plumi(pose, state):
    ears = [((-.70, .05, 2.98), "cone", ((.46, .98, .20), (0, -24, 0))), ((.70, .05, 2.98), "cone", ((.46, .98, .20), (0, 24, 0)))]
    tail = curve(((.35, .5, .5), (1.25, .75, .0), (1.85, .55, .45), (1.52, .5, 1.12)), .15, .12)
    head = [(HEAD, (1.18, .98, .98), (0, 0, 0)), (HEAD + (0, -.10, -.36), (1.22, .86, .60), (0, 0, 0)), (HEAD + (0, -.80, -.36), (.34, .24, .22), (0, 0, 0))]
    o = fuse((body_parts(pose) + tail if pose != "head" else []) + head + ears)
    DARK, PALE, PINK = np.array([.060, .034, .100]), (.86, .74, .98), (1.0, .36, .58)

    def colour(p):
        c = np.tile(DARK, (len(p), 1))
        c = mix(c, (.10, .055, .17), np.clip((p[:, 2:3] - 2.3) * .4, 0, 1))
        f = (p[:, 1] < -.25)[:, None]
        q = p * [1, 0, 1]
        c = mix(c, PALE, near(q, (-.36, 0, 2.10), (.66, 1, .50)) * f)                 # heart-shaped pale face
        c = mix(c, PALE, near(q, (.36, 0, 2.10), (.66, 1, .50)) * f)
        c = mix(c, PALE, near(q, (0, 0, 1.92), (.70, 1, .42)) * f * (p[:, 2:3] > 1.6))
        c = mix(c, PINK, .75 * near(q, (-.93, 0, 1.94), (.20, 1, .13)) * f)
        c = mix(c, PINK, .75 * near(q, (.93, 0, 1.94), (.20, 1, .13)) * f)
        c = mix(c, PALE, near(q, (0, 0, .82), (.40, 1, .46)) * f)
        for s in (-1, 1):
            c = mix(c, PINK, near((p - np.array([s * .92, 0, 3.32])) @ rot(0, s * 24, 0) * [1, 0, 1], (0, 0, 0), (.21, 1, .42)) * (p[:, 1:2] < .02))
        e = p[:, 2] < .34
        c = mix(c, PALE, (e & (p[:, 1] < -.36))[:, None] * .9)
        return c
    paint(o, colour, mat("skin", rough=.8, sheen=.3, vcol=True, emit=.05))
    fur(o, colour, lambda p, n: .062 * bald(p) * np.where(p[:, 2] > 3.25, .75, 1), 210000)
    eyes(o, state, (112, 38, 176), (255, 104, 190))
    decal(o, mouth(True), 0, HEAD[2] - .45, .38, .285, .035, .3, name="mouth")
    ball((0, -1.115, HEAD[2] - .315), (.068, .045, .048), mat("nose", (.95, .24, .46), .25, .8))
    pinky, gold, night = mat("satin", (1.0, .30, .56), .38, .3, .6), mat("gold", (1, .66, .16), .28, .6, metal=.35, emit=.10), mat("wing", (.80, .42, .92), .5, .2, .5)
    bow((-.62, -.46, 3.22), .40, pinky, mat("satin2", (1, .22, .48), .38, .3, .6), (8, -20, -14))
    ball((-.62, -.66, 3.20), (.15, .13, .15), gold)                                      # a bell on the bow
    ball((-.62, -.775, 3.145), (.034, .02, .034), mat("slot", (.25, .12, .05)))
    ball((-.62, -.67, 3.215), (.162, .142, .022), gold)
    if pose != "head":
        for s in (-1, 1):                                                              # little bat wings
            w = [(0, .10), (.30, .52), (.72, .74), (1.08, .60), (.98, .30), (.78, .12), (.70, .24), (.50, .00), (.40, .12), (.18, -.16), (0, -.12)]
            w = [(s * x * 1.22, z * 1.22) for x, z in w]
            shape(w if s < 0 else w[::-1], (s * .50, .52, 1.36), .08, night, (0, 0, s * 14), .025)
        shape(heart(.26), (1.50, .47, 1.24), .16, pinky, (0, -8, 0), .06)
        ruffle(1.52, .52, mat("lace", (.93, .84, 1.0), .7, 0, .4))
        shape(star(.17), (0, -.79, 1.38), .08, gold, (0, 0, 0), .025)
    return o


def berry(pose, state):
    ears = [((-.70, .05, 2.96), "cone", ((.44, .74, .20), (0, -30, 0))), ((.70, .05, 2.96), "cone", ((.44, .74, .20), (0, 30, 0)))]
    tail = curve(((-.35, .5, .6), (-1.2, .8, .3), (-1.55, .6, 1.0), (-1.30, .5, 1.62)), .17, .19)
    head = [(HEAD, (1.20, .98, .96), (0, 0, 0)), (HEAD + (0, -.10, -.36), (1.26, .86, .60), (0, 0, 0)), (HEAD + (0, -.80, -.36), (.34, .24, .22), (0, 0, 0))]
    o = fuse((body_parts(pose) + tail if pose != "head" else []) + head + ears)
    CREAM, PEACH, PINK = np.array([1.0, .91, .80]), (1.0, .60, .36), (1.0, .38, .46)

    def colour(p):
        c = np.tile(CREAM, (len(p), 1))
        q = p * [1, 0, 1]
        f = (p[:, 1] < -.2)[:, None]
        c = mix(c, PEACH, .9 * near(p, (.98, -.1, 3.05), (.62, 1.1, .72)))              # one peach patch over the ear
        c = mix(c, PEACH, .9 * near(p, (-1.38, .5, 1.62), (.36, .5, .46)))
        c = mix(c, (1, .97, .93), near(q, (0, 0, 1.98), (.55, 1, .36)) * f)
        c = mix(c, PINK, .80 * near(q, (-.95, 0, 1.94), (.21, 1, .13)) * f)
        c = mix(c, PINK, .80 * near(q, (.95, 0, 1.94), (.21, 1, .13)) * f)
        for s in (-1, 1):
            c = mix(c, (1, .52, .58), near((p - np.array([s * .92, 0, 3.22])) @ rot(0, s * 30, 0) * [1, 0, 1], (0, 0, 0), (.20, 1, .32)) * (p[:, 1:2] < .02))
        return c
    paint(o, colour, mat("skin", rough=.8, sheen=.3, vcol=True, emit=.05))
    fur(o, colour, lambda p, n: .066 * bald(p) * np.where(p[:, 2] > 3.2, .75, 1), 210000, 2)
    eyes(o, state, (24, 96, 130), (110, 226, 208))
    decal(o, mouth(False), 0, HEAD[2] - .45, .38, .285, .035, .3, name="mouth")
    ball((0, -1.115, HEAD[2] - .315), (.068, .045, .048), mat("nose", (1.0, .36, .42), .25, .8))
    red, leaf, seed = mat("berry", (.95, .10, .17), .34, .5, .3), mat("leaf", (.20, .62, .22), .5, .2, .4), mat("seed", (1, .82, .38), .4, .3)
    c, R = np.array([-.18, -.12, 3.44]), rot(-6, -10, 0)                                # a strawberry as a hat
    prof = [(.0, -.26), (.42, -.24), (.60, -.10), (.62, .08), (.50, .30), (.30, .46), (.0, .52)]
    v, n = [], 40
    for r, z in prof:
        for j in range(n):
            a = 2 * math.pi * j / n
            v.append(c + R @ np.array([r * math.cos(a), r * math.sin(a), z]))
    h = mesh("hat", v, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)], red)
    u = h.modifiers.new("u", "SUBSURF")
    u.levels = u.render_levels = 2
    for z, r, k, o0 in ((-.02, .605, 11, 0), (.16, .565, 10, .3), (.32, .44, 8, .1)):
        for j in range(k):
            a = 2 * math.pi * (j + o0) / k
            ball(c + R @ np.array([r * math.cos(a), r * math.sin(a), z]), (.030, .030, .044), seed)
    for j in range(7):
        a = 360 * j / 7
        lf = [(-.05, 0), (-.13, .20), (-.07, .38), (0, .46), (.07, .38), (.13, .20), (.05, 0)]
        shape(lf[::-1], c + R @ np.array([0, 0, .51]), .035, leaf, (0, 0, 0), .012).rotation_euler = (0, 0, 0)
        ob = bpy.context.collection.objects[-1]
        base = c + R @ np.array([0, 0, .51])
        pts = points(ob.data) - base
        pts = pts @ rot(-68 - 14 * (j % 2), 0, 0).T @ rot(0, 0, a).T @ R.T + base
        ob.data.vertices.foreach_set("co", pts.astype("f4").ravel())
    m = limb(c + R @ np.array([0, 0, .50]), c + R @ np.array([.08, 0, .76]), .045, .055)
    for q, r, _ in m:
        ball(q, r, leaf)
    if pose != "head":
        ruffle(1.52, .52, mat("lace", (1.0, .80, .86), .7, 0, .4))
        bow((0, -.80, 1.36), .27, mat("satin", (1.0, .34, .46), .38, .3, .6), mat("satin2", (1, .24, .38), .38, .3, .6))
    return o


def nimbus(pose, state):
    head = [(HEAD, (1.08, .92, .90), (0, 0, 0)), (HEAD + (0, -.10, -.36), (1.14, .82, .60), (0, 0, 0)), (HEAD + (0, -.78, -.36), (.36, .24, .22), (0, 0, 0))]
    ears = [((-1.24, -.05, 2.42), (.44, .15, .22), (0, 28, 0)), ((1.24, -.05, 2.42), (.44, .15, .22), (0, -28, 0))]
    o = fuse((body_parts(pose) if pose != "head" else []) + head + ears)
    rng = np.random.default_rng(5)
    wool = []
    for i in range(46):                                                                 # a cloud on the head
        a, b = rng.random() * 6.28, rng.uniform(.10, 1.0)
        d = np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b) * .9 + .12, math.sin(b)])
        if d[1] < -.30 and d[2] < .55:
            continue
        r = rng.uniform(.24, .36)
        wool.append((HEAD + d * [1.06, .92, .98] + (0, .08, .06), (r, r, r), (0, 0, 0)))
    for x in (-.52, -.18, .20, .54):
        wool.append((HEAD + (x, -.66, .72 - abs(x) * .20), (.26, .24, .24), (0, 0, 0)))
    if pose != "head":
        for i in range(70):
            a, b = rng.random() * 6.28, rng.uniform(-.75, .72)
            d = np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)])
            r = rng.uniform(.17, .25)
            wool.append((np.array([0, .02, .92]) + d * [.66, .58, .62], (r, r, r), (0, 0, 0)))
        wool.append(((0, .75, .72), (.26, .26, .26), (0, 0, 0)))
    w = fuse(wool, .03, 6)
    FACE, WOOL, PINK = np.array([1.0, .80, .80]), np.array([.88, .84, 1.0]), (1.0, .40, .54)

    def colour(p):
        c = np.tile(FACE, (len(p), 1))
        q = p * [1, 0, 1]
        f = (p[:, 1] < -.2)[:, None]
        c = mix(c, (1, .95, .93), near(q, (0, 0, 1.98), (.52, 1, .34)) * f)
        c = mix(c, PINK, .85 * near(q, (-.93, 0, 1.94), (.21, 1, .13)) * f)
        c = mix(c, PINK, .85 * near(q, (.93, 0, 1.94), (.21, 1, .13)) * f)
        c = mix(c, (.62, .50, .86), (p[:, 2:3] < .30) * .9)
        for s in (-1, 1):
            c = mix(c, PINK, .8 * near(q, (s * 1.32, 0, 2.38), (.24, 1, .11)) * (p[:, 1:2] < -.05))
        return c

    def cloud(p):
        k = np.clip((p[:, 2:3] - .4) / 3.2, 0, 1)
        return mix(np.tile(np.array([.80, .87, 1.0]), (len(p), 1)), (1.0, .89, .99), k)
    paint(o, colour, mat("skin", rough=.8, sheen=.3, vcol=True, emit=.05))
    paint(w, cloud, mat("skin"))
    fur(o, colour, lambda p, n: .040 * bald(p), 120000, 3)
    fur(w, cloud, lambda p, n: np.full(len(p), .085), 150000, 4, curl=.020, comb=(0, 0, 0), thick=.0050)
    eyes(o, state, (54, 74, 170), (150, 190, 255))
    decal(o, mouth(False, open_=pose in ("cheer",)), 0, HEAD[2] - .45, .38, .285, .035, .3, name="mouth")
    ball((0, -1.09, HEAD[2] - .315), (.070, .045, .045), mat("nose", (1.0, .40, .52), .25, .8))
    gold = mat("gold", (1, .70, .24), .28, .6, metal=.35, emit=.10)
    for s in (-1, 1):                                                                   # small curled horns
        for i, t in enumerate(np.linspace(0, 4.4, 16)):
            r = .115 - .0050 * i
            ball((s * (.80 + .16 * math.sin(t) + .02 * t), -.42 - .02 * t, 3.02 + .17 * math.cos(t)), (r, r, r), gold)
    shape(star(.21), (.02, -.98, 3.20), .09, gold, (14, 0, 0), .03)
    if pose != "head":
        bow((0, -.80, 1.40), .30, mat("satin", (.52, .50, .98), .38, .3, .6), mat("satin2", (.42, .38, .95), .38, .3, .6))
    return o


def minty(pose, state):
    ears = [((-1.22, .05, 2.62), (.46, .10, .26), (0, 24, 0)), ((1.22, .05, 2.62), (.46, .10, .26), (0, -24, 0))]       # little fins
    tail = curve(((-.3, .5, .5), (-1.1, .8, .1), (-1.75, .6, .3), (-1.62, .5, 1.05)), .30, .10)
    head = [(HEAD, (1.14, .96, .98), (0, 0, 0)), (HEAD + (0, -.10, -.36), (1.24, .88, .60), (0, 0, 0)), (HEAD + (0, -.78, -.34), (.50, .30, .27), (0, 0, 0))]
    o = fuse(body_parts(pose) + tail + head + ears)
    MINT, BELLY, PINK = np.array([.42, .88, .72]), (1.0, .95, .76), (1.0, .46, .56)

    def colour(p):
        c = mix(np.tile(MINT, (len(p), 1)), (.30, .74, .72), np.clip((p[:, 2:3] - 2.5) * .7, 0, 1))
        q = p * [1, 0, 1]
        f = (p[:, 1] < -.2)[:, None]
        c = mix(c, BELLY, near(q, (0, 0, 1.96), (.62, 1, .40)) * f)
        c = mix(c, BELLY, near(q, (0, 0, .84), (.44, 1, .52)) * f)
        for s in (-1, 1):
            c = mix(c, PINK, .8 * near(q, (s * .95, 0, 1.94), (.21, 1, .13)) * f)
            c = mix(c, (1, .70, .62), near(q, (s * 1.32, 0, 2.62), (.26, 1, .13)) * (p[:, 1:2] < 0))
        return mix(c, BELLY, ((p[:, 2] < .30) & (p[:, 1] < -.36))[:, None] * .9)
    paint(o, colour, mat("skin", rough=.8, sheen=.3, vcol=True, emit=.05))
    fur(o, colour, lambda p, n: .040 * bald(p), 190000, 6)
    eyes(o, state, (150, 70, 20), (255, 196, 84))
    decal(o, mouth(True), 0, HEAD[2] - .45, .38, .285, .035, .3, name="mouth")
    for s in (-1, 1):
        ball((s * .09, -1.13, HEAD[2] - .27), (.030, .022, .038), mat("nostril", (.12, .42, .42), .4, .4))
    horn, spine = mat("horn", (1.0, .86, .56), .3, .5, .2), mat("spine", (1.0, .58, .56), .4, .3, .5)
    for s in (-1, 1):
        for t in np.linspace(0, 1, 12):
            r = .17 * (1 - t) + .045
            ball((s * (.46 + .20 * t + .06 * math.sin(t * 3)), .02, 3.28 + .52 * t), (r, r, r), horn)
    for t, r in ((-.62, .20), (-.30, .24), (.08, .24), (.46, .20)):                    # soft spikes over the head
        a = math.pi / 2 + t
        ball((0, -.98 * math.cos(a) * 1.0, 2.42 + 1.02 * math.sin(a)), (.09, r, r * 1.15), spine, (math.degrees(t), 0, 0))
    shape(heart(.24), (-1.62, .46, 1.16), .16, spine, (0, 0, 0), .06)
    w = [(0, .10), (.36, .62), (.80, .78), (1.02, .50), (.86, .20), (.62, .16), (.52, -.06), (.28, -.02), (0, -.14)]
    for s in (-1, 1):
        k = [(s * x * 1.1, z * 1.1) for x, z in w]
        shape(k if s < 0 else k[::-1], (s * .50, .52, 1.34), .10, mat("wing", (1.0, .84, .62), .5, .2, .5), (0, 0, s * 12), .035)
    shape(star(.20), (0, -.80, 1.36), .09, mat("gold", (1, .66, .16), .28, .6, metal=.35, emit=.10), (0, 0, 0), .03)
    ring = [((.60 * math.cos(a), .02 + .56 * math.sin(a), 1.52), (.085, .085, .085)) for a in np.linspace(0, 6.28, 30)]
    for i, (c, r) in enumerate(ring):                                                    # a string of beads
        ball(c, r, mat("bead%d" % (i % 3), ((1, .52, .62), (1, .84, .40), (.70, .60, 1))[i % 3], .3, .6))
    return o


def maple(pose, state):
    ears = [((-.80, .05, 3.16), (.42, .20, .42), (0, 0, 0)), ((.80, .05, 3.16), (.42, .20, .42), (0, 0, 0))]
    tail = curve(((.3, .55, .5), (1.0, .8, .0), (1.50, .6, .6), (1.24, .5, 1.42)), .25, .31)
    head = [(HEAD, (1.20, .98, .94), (0, 0, 0)), (HEAD + (0, -.10, -.36), (1.32, .86, .60), (0, 0, 0)), (HEAD + (0, -.80, -.36), (.38, .26, .24), (0, 0, 0))]
    o = fuse(body_parts(pose) + tail + head + ears)
    RUST, CREAM, COCOA = np.array([.86, .36, .15]), (1.0, .92, .80), (.24, .10, .07)

    def colour(p):
        c = np.tile(RUST, (len(p), 1))
        q = p * [1, 0, 1]
        f = (p[:, 1] < -.2)[:, None]
        c = mix(c, CREAM, near(q, (0, 0, 1.96), (.56, 1, .38)) * f)
        for s in (-1, 1):
            c = mix(c, CREAM, near(q, (s * .52, 0, 2.86), (.25, 1, .13)) * f)              # brows
            c = mix(c, CREAM, near(q, (s * .98, 0, 2.10), (.34, 1, .34)) * f)              # cheeks
            c = mix(c, (1.0, .46, .44), .75 * near(q, (s * .97, 0, 1.93), (.18, 1, .11)) * f)
            c = mix(c, CREAM, near(q, (s * .82, 0, 3.18), (.25, 1, .26)) * (p[:, 1:2] < -.02))
        t = (p[:, 0] > .9) & (p[:, 1] > .25) & (p[:, 2] < 2.0)                               # rings on the tail
        c = mix(c, CREAM, (t & (np.sin((p[:, 2] + .35 * p[:, 0]) * 13) > .25))[:, None] * .85)
        low = np.clip((.62 - p[:, 2:3]) * 6, 0, 1) * (p[:, 1:2] < .45) * (np.abs(p[:, 0:1]) < 1.35)
        c = mix(c, COCOA, low)
        al, ar = ARMS[pose]
        for a in (al, ar):
            c = mix(c, COCOA, near(p, a, .42))
        return c
    paint(o, colour, mat("skin", rough=.8, sheen=.3, vcol=True, emit=.05))
    fur(o, colour, lambda p, n: .072 * bald(p) * np.where((p[:, 0] > .9) & (p[:, 1] > .25) & (p[:, 2] < 2), 1.5, 1), 220000, 8)
    eyes(o, state, (70, 110, 30), (190, 226, 96))
    decal(o, mouth(False), 0, HEAD[2] - .45, .38, .285, .035, .3, name="mouth")
    ball((0, -1.12, HEAD[2] - .315), (.080, .050, .055), mat("nose", (.20, .08, .07), .25, .8))
    leaf = mat("mleaf", (1.0, .62, .14), .45, .2, .4)                                      # a golden autumn leaf behind the ear
    shape(star(.30, .42), (.42, -.52, 3.32), .07, leaf, (10, 18, 0), .02)
    scarf = mat("scarf", (.24, .62, .74), .8, 0, .7)
    for a in np.linspace(0, 6.28, 40):
        ball((.60 * math.cos(a), .02 + .56 * math.sin(a), 1.52 + .02 * math.sin(a * 9)), (.13, .13, .12), scarf)
    for i in range(7):
        ball((.26 + .02 * i, -.68 - .02 * i, 1.42 - .085 * i), (.13, .07, .08), scarf if i % 3 else mat("scarf2", (1, .90, .72), .8, 0, .7))
    return o


def chibi():
    """a bigger head on a shorter body: bends the whole friend, fur included"""
    for o in bpy.context.collection.objects:
        if o.type not in ("MESH", "CURVES"):
            continue
        a = o.data.vertices if o.type == "MESH" else o.data.points
        key = "co" if o.type == "MESH" else "position"
        p = np.empty(len(a) * 3, "f4")
        a.foreach_get(key, p)
        p = p.reshape(-1, 3)
        k = np.clip((p[:, 2] - 1.35) / .5, 0, 1)
        k = k * k * (3 - 2 * k) * np.exp(-np.maximum(0, np.abs(p[:, 0]) - 1.35) * 2)
        p[:, 2] = np.where(p[:, 2] < 1.5, p[:, 2] * .76, 1.14 + (p[:, 2] - 1.5) * 1.03)
        p[:, :2] *= (1 + .09 * k)[:, None]
        a.foreach_set(key, p.ravel())
        o.data.update_tag()


def stage(res, samples, box, yaw=0):
    """camera and soft studio light. box: x0, x1, z0, z1 of the picture"""
    sc = bpy.context.scene
    x0, x1, z0, z1 = box
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", max(x1 - x0, z1 - z0)
    a = math.radians(yaw)
    mx = (x0 + x1) / 2
    cam.location, cam.rotation_euler = (mx * math.cos(a) + 14 * math.sin(a), mx * math.sin(a) - 14 * math.cos(a), (z0 + z1) / 2), (math.pi / 2, 0, a)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.86, .84, 1.0, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .56
    for loc, power, c, size in (((-5, -7, 7), 640, (1, .93, .84), 4), ((6, -6, 3), 270, (1, .80, .92), 5), ((2, 6, 6), 520, (.90, .84, 1), 3), ((-5, 5, 3), 240, (1, .78, .90), 3)):
        l = bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA"))
        l.data.energy, l.data.color, l.data.size = power, c, size
        l.location = loc
        l.rotation_euler = (Vector(loc) - Vector((0, 0, 1.6))).to_track_quat("Z", "Y").to_euler()
        bpy.context.collection.objects.link(l)
    r = sc.render
    r.engine, sc.cycles.device, sc.cycles.samples = "CYCLES", "CPU", samples
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.transparent_max_bounces = 5, 3, 12
    sc.cycles.sample_clamp_indirect = 3
    sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold = True, .02
    r.film_transparent = True
    r.resolution_y = res
    r.resolution_x = int(round(res * (x1 - x0) / (z1 - z0)))
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    sc.view_settings.view_transform = "Standard"
    r.threads_mode, r.threads = "FIXED", 4


FRIENDS = dict(plumi=plumi, berry=berry, nimbus=nimbus, minty=minty, maple=maple)
BOX = dict(ride=(-2.0, 2.0, -.16, 4.02), dance=(-2.0, 2.0, -.16, 4.02), sit=(-2.0, 2.0, -.16, 4.02), wave=(-2.0, 2.0, -.16, 4.02), cheer=(-2.0, 2.0, -.16, 4.02))

if __name__ == "__main__":
    who, pose, state, out = sys.argv[1:5]
    STATE = state
    res = int(sys.argv[5]) if len(sys.argv) > 5 else 1000
    TMP = Path(out).resolve().parent
    bpy.ops.wm.read_factory_settings(use_empty=True)
    FRIENDS[who](pose, state)
    chibi()
    stage(res, int(sys.argv[6]) if len(sys.argv) > 6 else 64, BOX[pose], YAW[pose])
    r = bpy.context.scene.render
    if state != "open":                                                                  # only the eyes and cheeks are used
        r.use_border, r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = True, .10, .90, .24, .62
    r.filepath = str(Path(out).resolve())
    bpy.ops.render.render(write_still=True)
