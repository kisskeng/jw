"""Bakes the light of the arena with Blender Cycles (bpy 5.2). Only light is stored, not the block colours.

Usage: bake.py THEME OUTDIR [SAMPLES]      writes light_<theme>.png: sqrt(light / RANGE)
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import world  # noqa: E402

RANGE = 3.0
# sun direction (towards the sun), sun colour and strength, sky colour and strength, crystal colour, strip colours, strength
THEMES = [
    dict(sun=(-.45, .80, .42), sc=(1, .90, .74), ss=3.4, sky=(.66, .78, 1), ks=.75, cry=(1, .70, .18), st=((1, .75, .25), (.25, .75, 1)), e=1.6),
    dict(sun=(.78, .36, .38), sc=(1, .55, .28), ss=3.8, sky=(.82, .55, .80), ks=.52, cry=(1, .20, .32), st=((1, .35, .5), (1, .72, .25)), e=2.4),
    dict(sun=(-.4, .8, .3), sc=(.45, .55, 1), ss=.45, sky=(.20, .24, .60), ks=.22, cry=(.15, .85, 1), st=((.1, .85, 1), (1, .18, .75)), e=6.0),
    dict(sun=(.35, .85, .45), sc=(1, .92, .82), ss=2.9, sky=(.95, .80, 1), ks=.80, cry=(.75, .35, 1), st=((1, .45, .75), (.35, .95, .75)), e=1.5),
]


def material(name, colour, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = 1
    b.inputs["Specular IOR Level"].default_value = 0
    if emit:
        b.inputs["Emission Color"].default_value = (*colour, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def mesh(name, pos, uv=None):
    n = len(pos) // 3
    me = bpy.data.meshes.new(name)
    p = np.stack([pos[:, 0], -pos[:, 2], pos[:, 1]], 1)
    me.from_pydata(p.tolist(), [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(n)])
    if uv is not None:
        layer = me.uv_layers.new(name="light")
        layer.data.foreach_set("uv", np.stack([uv[:, 0], 1 - uv[:, 1]], 1).astype("f4").ravel())
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def main():
    k, out, samples = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 192
    t = THEMES[k]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 5
    sc.cycles.sample_clamp_indirect = 3
    F = world.arena()
    v = world.triangles(F, F.pack())
    o = mesh("arena", v[:, :3], v[:, 6:8])
    mats = [material("block", (.62, .64, .70)), material("accent", (.62, .60, .66)), None, material("floor", (.66, .68, .74)),
            material("s0", t["st"][0], t["e"] * 3), material("s1", t["st"][1], t["e"] * 3)]
    for m in mats:
        o.data.materials.append(m or mats[0])
    o.data.polygons.foreach_set("material_index", v[::3, 12].astype("i4"))
    # faces nobody can see are missing from the arena; plain boxes behind it keep the shadows right
    for b in world.BOXES:
        bpy.ops.mesh.primitive_cube_add(size=1, location=((b[0] + b[1]) / 2, -(b[4] + b[5]) / 2, (b[2] + b[3]) / 2))
        c = bpy.context.object
        c.scale = (b[1] - b[0] - .02, b[5] - b[4] - .02, b[3] - b[2] - .02)
        c.data.materials.append(mats[0])
    c = mesh("crystals", world.clusters()[:, :3])
    c.data.materials.append(material("crystal", t["cry"], t["e"]))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.color, sun.data.angle = t["ss"], t["sc"], .03
    d = world.unit(np.array(t["sun"]))
    from mathutils import Vector
    sun.rotation_euler = Vector((d[0], -d[2], d[1])).to_track_quat("Z", "Y").to_euler()
    bpy.context.collection.objects.link(sun)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*t["sky"], 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = t["ks"]
    im = bpy.data.images.new("light", world.ATLAS, world.ATLAS, float_buffer=True)
    for m in o.data.materials:
        n = m.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = im
        m.node_tree.nodes.active = n
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=3, margin_type="EXTEND")
    a = np.empty(world.ATLAS ** 2 * 4, "f4")
    im.pixels.foreach_get(a)
    a = a.reshape(world.ATLAS, world.ATLAS, 4)[::-1, :, :3]
    np.save(f"{out}/light_{k}.npy", a.astype("f2"))
    print("light", k, "mean", a[a.sum(-1) > 0].mean(0), "99.9%", np.percentile(a, 99.9))


if __name__ == "__main__":
    main()
