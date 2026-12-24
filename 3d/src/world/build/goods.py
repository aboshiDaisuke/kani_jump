"""店先の棚の絵を Cycles で描く (看板アトラスに入る)。

    blender -b --factory-startup -P goods.py -- <作業先>
"""
import math
import random
import sys
from pathlib import Path

import bpy

WORK = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
WORK.mkdir(parents=True, exist_ok=True)


def mat(c, rough=0.6, emit=0):
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def put(kind, loc, scale, m, rot=(0, 0, 0)):
    me = SHAPES[kind].copy()
    me.materials.clear()
    me.materials.append(m)
    o = bpy.data.objects.new(kind, me)
    o.location, o.scale, o.rotation_euler = loc, scale, rot
    bpy.context.scene.collection.objects.link(o)


def stage(back):
    """奥行きのある店の中。幅 4 m、高さ 2 m"""
    global SHAPES
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.25, 0.28, 1)
    SHAPES = {}
    for kind, op in (("box", lambda: bpy.ops.mesh.primitive_cube_add(size=1)), ("ball", lambda: bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.5)),
                     ("can", lambda: bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.5, depth=1))):
        op()
        o = bpy.context.object
        if kind != "box":
            bpy.ops.object.shade_smooth()
        else:
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments = 0.04, 2
            bpy.ops.object.modifier_apply(modifier="b")
        SHAPES[kind] = o.data
        bpy.data.objects.remove(o)
    wall = mat(back)
    put("box", (0, 1.5, 1), (4.4, 0.1, 2.4), wall)
    put("box", (0, 0.8, -0.06), (4.4, 1.8, 0.1), mat((0.3, 0.24, 0.18)))
    put("box", (0, 0.8, 2.1), (4.4, 1.8, 0.1), mat((0.8, 0.78, 0.72)))
    for x in (-2.15, 2.15):
        put("box", (x, 0.8, 1), (0.1, 1.8, 2.4), wall)
    for x in (-1.1, 1.1):
        l = bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA"))
        l.data.energy, l.data.size, l.data.color = 42, 0.9, (1, 0.86, 0.66)
        l.location = (x, 0.3, 1.98)
        sc.collection.objects.link(l)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 4
    cam.location = (0, -5, 1.22)
    cam.rotation_euler = (math.radians(87), 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 1024, 512
    sc.view_settings.view_transform = "Standard"


def shoot(name):
    bpy.context.scene.render.filepath = str(WORK / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)


def shelves(rng, zs, y0, step, wood):
    for k, z in enumerate(zs):
        put("box", (0, y0 + k * step, z - 0.03), (4.1, 0.42, 0.05), wood)


def greengrocer():
    stage((0.75, 0.70, 0.60))
    rng = random.Random(1)
    wood = mat((0.45, 0.28, 0.14))
    kinds = [((0.75, 0.05, 0.03), 0.11), ((0.85, 0.35, 0.03), 0.10), ((0.16, 0.38, 0.05), 0.15), ((0.80, 0.62, 0.05), 0.11), ((0.32, 0.05, 0.22), 0.12), ((0.55, 0.65, 0.18), 0.12), ((0.85, 0.80, 0.68), 0.12), ((0.60, 0.12, 0.05), 0.1)]
    for row in range(3):
        z, y = 0.16 + row * 0.48, 0.0 + row * 0.42
        put("box", (0, y + 0.1, z - 0.16), (4.1, 0.5, 0.28), wood)
        for k in range(8):
            c, r = rng.choice(kinds)
            m = [mat(tuple(min(1, x * rng.uniform(0.75, 1.25)) for x in c), 0.35) for _ in range(3)]
            for _ in range(26):
                put("ball", (-1.78 + k * 0.51 + rng.uniform(-0.19, 0.19), y - 0.05 + rng.uniform(-0.1, 0.2), z + rng.uniform(0.0, 0.15)), (r * rng.uniform(1.2, 1.6),) * 3, rng.choice(m))
            put("box", (-1.78 + k * 0.51, y - 0.2, z - 0.02), (0.2, 0.02, 0.13), mat((0.9, 0.9, 0.85)))
    shoot("greengrocer")


def books():
    stage((0.40, 0.26, 0.16))
    rng = random.Random(2)
    wood = mat((0.30, 0.17, 0.09))
    zs = [0.1, 0.55, 1.0, 1.45]
    shelves(rng, zs, 0.9, 0, wood)
    for x in (-2, -1, 0, 1, 2):
        put("box", (x, 0.92, 1), (0.06, 0.4, 2), wood)
    for z in zs:
        x = -1.95
        while x < 1.95:
            w, h = rng.uniform(0.022, 0.055), rng.uniform(0.24, 0.36)
            c = rng.choice([(0.65, 0.1, 0.08), (0.1, 0.2, 0.45), (0.12, 0.35, 0.2), (0.85, 0.8, 0.68), (0.8, 0.55, 0.1), (0.3, 0.1, 0.3), (0.05, 0.06, 0.08), (0.75, 0.3, 0.35)])
            if min(abs(x - k) for k in (-2, -1, 0, 1, 2)) > 0.06:
                put("box", (x, 0.78 + rng.uniform(0, 0.03), z + h / 2), (w * 0.92, 0.2, h), mat(tuple(k * rng.uniform(0.7, 1.2) for k in c)))
            x += w
    put("box", (0, 0.05, 0.3), (3.2, 0.7, 0.6), wood)
    for k in range(9):
        put("box", (-1.4 + k * 0.35, 0.0, 0.66 + rng.uniform(0, 0.05)), (0.24, 0.34, 0.1), mat((rng.random() * 0.8, rng.random() * 0.6, rng.random() * 0.7)), (0.35, 0, 0))
    shoot("books")


def bakery():
    stage((0.86, 0.74, 0.56))
    rng = random.Random(3)
    wood = mat((0.55, 0.36, 0.18))
    zs = [0.35, 0.8, 1.25, 1.68]
    shelves(rng, zs, 0.45, 0.16, wood)
    for k, z in enumerate(zs):
        for i in range(17):
            c = rng.choice([(0.62, 0.30, 0.09), (0.72, 0.42, 0.15), (0.50, 0.22, 0.07), (0.80, 0.55, 0.26), (0.85, 0.70, 0.5)])
            x = -1.9 + i * 0.235
            if (i // 4 + k) % 3 == 0:
                put("ball", (x, 0.4 + k * 0.16, z + 0.09), (0.21, 0.5, 0.19), mat(c, 0.4), (0, 0, 0.3))
            elif (i // 4 + k) % 3 == 1:
                put("ball", (x, 0.36 + k * 0.16, z + 0.08), (0.22, 0.22, 0.17), mat(c, 0.3))
            else:
                put("box", (x, 0.4 + k * 0.16, z + 0.11), (0.19, 0.34, 0.21), mat(c, 0.6))
    shoot("bakery")


def sundries():
    stage((0.80, 0.80, 0.76))
    rng = random.Random(4)
    wood = mat((0.82, 0.80, 0.74))
    zs = [0.08, 0.5, 0.92, 1.34, 1.72]
    shelves(rng, zs, 0.8, 0, wood)
    for z in zs:
        x = -1.95
        while x < 1.9:
            c = tuple(rng.choice([0.08, 0.25, 0.5, 0.8]) for _ in range(3))
            w, h = rng.uniform(0.07, 0.17), rng.uniform(0.14, 0.32)
            m = mat(c, 0.3)
            for _ in range(rng.randrange(2, 5)):
                if x > 1.9:
                    break
                put(rng.choice(["can", "box"]) if w < 0.12 else "box", (x + w / 2, 0.72, z + h / 2), (w * 0.92, w * 0.9, h), m)
                x += w
    shoot("sundries")


greengrocer()
books()
bakery()
sundries()
