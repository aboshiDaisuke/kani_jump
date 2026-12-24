"""葉っぱの板ポリ用アトラスを Cycles で焼く。

    blender -b --factory-startup --disable-autoexec -P foliage.py -- <キャッシュ> <作業先>

1 マスずつ真っ白な空の下で描くので、色 = 素材の色 × 自分どうしの陰 になる。
マスの並びは foliage_cells.json (JS と Blender が読む) と同じ。
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
CACHE, WORK = (Path(a).resolve() for a in sys.argv[sys.argv.index("--") + 1:][:2])
only = set(sys.argv[sys.argv.index("--") + 3:])
CELLS = json.loads((HERE.parent / "foliage_cells.json").read_text())["cells"]
WORK.mkdir(parents=True, exist_ok=True)


def setup(name, center, width, pitch=0.0, yaw=0.0, samples=48, sun=1.2):
    """中心 center を幅 width m で写す正射影カメラと、真っ白な空を用意する"""
    sc = bpy.context.scene
    x, y, w, h = CELLS[name]
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    sc.cycles.device = "GPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.transparent_max_bounces = 32
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (1, 1, 1, 1)
    bg.inputs[1].default_value = 0.75
    for o in list(bpy.data.objects):
        if o.type in ("LIGHT", "CAMERA"):
            bpy.data.objects.remove(o)
    li = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    li.data.energy = sun
    li.data.angle = 0.6
    li.rotation_euler = (math.radians(25), 0, math.radians(-30))
    sc.collection.objects.link(li)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = width * max(1, h / w)
    cam.data.clip_end = 500
    cam.rotation_euler = (math.pi / 2 - pitch, 0, yaw)
    back = Vector((0, 0, 1))
    back.rotate(cam.rotation_euler)
    cam.location = Vector(center) + back * 60
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = str(WORK / f"{name}.png")


def shoot():
    bpy.ops.render.render(write_still=True)
    print("SHOT", bpy.context.scene.render.filepath)


def open_model(asset, keep):
    bpy.ops.wm.open_mainfile(filepath=str(CACHE / "models" / asset / f"{asset}.blend"), load_ui=False, use_scripts=False)
    kept = None
    for o in list(bpy.data.objects):
        if o.name == keep:
            kept = o
        else:
            bpy.data.objects.remove(o)
    # 元ファイルでは非表示のコレクションに入っている物があるので、直下へ出す
    for c in list(kept.users_collection):
        c.objects.unlink(kept)
    bpy.context.scene.collection.objects.link(kept)
    kept.hide_render = kept.hide_viewport = False
    kept.location = (0, 0, 0)
    return kept


def grade(color=(1, 1, 1), gain=1.0, snow=0.0):
    """素材の色を整える。snow > 0 なら上を向いた面に雪を乗せる"""
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        nt = m.node_tree
        for b in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
            b.inputs["Roughness"].default_value = 1
            for key in ("Roughness", "Specular IOR Level"):
                for l in list(b.inputs[key].links):
                    nt.links.remove(l)
            b.inputs["Specular IOR Level"].default_value = 0
            link = b.inputs["Base Color"].links
            if not link:
                continue
            src = link[0].from_socket
            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
            mul.inputs[0].default_value = 1
            nt.links.new(src, mul.inputs[6])
            mul.inputs[7].default_value = (*[c * gain for c in color], 1)
            mul.clamp_result = False
            out = mul.outputs[2]
            if snow:
                geo = nt.nodes.new("ShaderNodeNewGeometry")
                sep = nt.nodes.new("ShaderNodeSeparateXYZ")
                nt.links.new(geo.outputs["Normal"], sep.inputs[0])
                ab = nt.nodes.new("ShaderNodeMath")
                ab.operation = "ABSOLUTE"
                nt.links.new(sep.outputs[2], ab.inputs[0])
                noise = nt.nodes.new("ShaderNodeTexNoise")
                noise.inputs["Scale"].default_value = 5
                add = nt.nodes.new("ShaderNodeMath")
                add.operation = "MULTIPLY_ADD"
                nt.links.new(noise.outputs[0], add.inputs[0])
                add.inputs[1].default_value = 1.2
                nt.links.new(ab.outputs[0], add.inputs[2])
                ramp = nt.nodes.new("ShaderNodeMapRange")
                nt.links.new(add.outputs[0], ramp.inputs[0])
                ramp.inputs[1].default_value = 1.55 - snow
                ramp.inputs[2].default_value = 1.95 - snow
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                nt.links.new(ramp.outputs[0], mix.inputs[0])
                nt.links.new(out, mix.inputs[6])
                mix.inputs[7].default_value = (0.86, 0.9, 0.97, 1)
                out = mix.outputs[2]
            nt.links.new(out, b.inputs["Base Color"])


def flat_mat(name, color, noise=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 1
    b.inputs["Specular IOR Level"].default_value = 0
    return m


def snow_pads(tree, count, size, seed=1, min_z=0.6):
    """枝の上に積もった雪のかたまり"""
    rng = random.Random(seed)
    me = tree.data
    twig = [i for i, m in enumerate(me.materials) if m and "twig" in m.name]
    faces = [p for p in me.polygons if p.material_index in twig and p.center.z > min_z and p.area > 0.002 and abs(p.normal.z) > 0.45]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
    pad = bpy.context.object
    tex = bpy.data.textures.new("n", "CLOUDS")
    tex.noise_scale = 0.6
    d = pad.modifiers.new("d", "DISPLACE")
    d.texture, d.strength = tex, 0.6
    bpy.ops.object.modifier_apply(modifier="d")
    pad.data.materials.append(flat_mat("snow", (0.88, 0.92, 0.98)))
    bpy.ops.object.shade_smooth()
    for _ in range(count):
        p = rng.choice(faces)
        o = bpy.data.objects.new("pad", pad.data)
        s = size * rng.uniform(0.5, 1.2)
        o.location = tree.matrix_world @ p.center + Vector((0, 0, s * 0.12))
        n = p.normal if p.normal.z > 0 else -p.normal
        o.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
        o.scale = (s, s * rng.uniform(0.6, 1), s * 0.34)
        bpy.context.scene.collection.objects.link(o)
    bpy.data.objects.remove(pad)


def ribbon(verts, faces, pts, widths, side):
    """点列 pts に沿った細い帯を足す"""
    base = len(verts)
    for p, w in zip(pts, widths):
        verts += [p - side * w, p + side * w]
    for i in range(len(pts) - 1):
        a = base + i * 2
        faces.append((a, a + 1, a + 3, a + 2))


def add_mesh(name, verts, faces, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# --- それぞれのマス ---------------------------------------------------------

def tree_card(name, asset, obj, pitch, gain, color, snow, pads=0):
    o = open_model(asset, obj)
    grade(color, gain, snow)
    if pads:
        snow_pads(o, pads, 0.42)
    h, w = o.dimensions.z, max(o.dimensions.x, o.dimensions.y)
    cw, ch = CELLS[name][2:]
    width = max(w * 1.04, h * 1.03 * cw / ch)
    setup(name, (0, 0, width * ch / cw * 0.5 - 0.02 * h), width, pitch)
    shoot()


def fir_snow():
    """雪をかぶったモミ。重ねてすき間を埋め、枝の上に雪だまりを置く"""
    o = open_model("fir_sapling_medium", "fir_sapling_medium_a_LOD1")
    grade((0.7, 0.95, 0.95), 1.3, 0.34)
    h = o.dimensions.z
    snow_pads(o, 620, 0.24)
    c = bpy.data.objects.new("c", o.data)
    c.rotation_euler.z = 2.4
    c.scale = (0.94, 0.94, 0.98)
    bpy.context.scene.collection.objects.link(c)
    setup("firsnow", (0, 0, h * 0.5), h * 0.56, 0.14)
    shoot()


def cedar():
    """杉。3 本重ねて、すき間のない円すい形にする"""
    o = open_model("fir_sapling_medium", "fir_sapling_medium_a_LOD1")
    grade((0.85, 1.05, 0.75), 1.5)
    h = o.dimensions.z
    for a in (2.1, 4.2):
        c = bpy.data.objects.new("c", o.data)
        c.rotation_euler.z = a
        c.scale = (0.9, 0.9, 1.0)
        bpy.context.scene.collection.objects.link(c)
    setup("cedar", (0, 0, h * 0.5), h * 0.55, 0.05)
    shoot()


def broadleaf():
    tree_card("broadleaf", "tree_small_02", "tree_small_02_LOD1", 0.05, 1.35, (1.0, 1.1, 0.8), 0)


def fir_branch(name, snow, gain, color):
    """枝 1 本を真上から。根元が下、先が上"""
    o = open_model("fir_sapling_medium", "fir_sapling_medium_twigs_a_LOD1")
    grade(color, gain, snow)
    # いちばん長い向きを上 (Y) にそろえて、上から写す
    co = [v.co for v in o.data.vertices]
    lo = Vector((min(c.x for c in co), min(c.y for c in co), 0))
    hi = Vector((max(c.x for c in co), max(c.y for c in co), 0))
    c = (lo + hi) / 2
    setup(name, (c.x, c.y, 0), max(hi.x - lo.x, hi.y - lo.y) * 1.05, math.pi / 2)
    shoot()


def leaf_cluster(name, asset, obj, count, radius, gain, color, seed, squash=0.8, size=1.0, pad=0.24):
    src = open_model(asset, obj)
    grade(color, gain)
    rng = random.Random(seed)
    for _ in range(count):
        v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * radius * rng.random() ** 0.4
        v.z *= squash
        o = bpy.data.objects.new("leaf", src.data)
        o.location = v
        o.rotation_euler = (rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), rng.uniform(0, 6.28))
        k = rng.uniform(0.8, 1.2) * size
        o.scale = (k, k, k)
        bpy.context.scene.collection.objects.link(o)
    bpy.data.objects.remove(src)
    setup(name, (0, 0, 0), radius * 2.35 + pad, 0.3)
    shoot()


def palm(name, seed, green, dry):
    """ヤシの葉 1 枚。横長で、左が付け根、右が先"""
    empty()
    rng = random.Random(seed)
    mats = [flat_mat("g1", green), flat_mat("g2", tuple(c * 0.72 for c in green)), flat_mat("d", dry)]
    length = 4.0
    v, f = [], []
    ribbon(v, f, [Vector((i / 12 * length * 0.97, 0, 0.04)) for i in range(13)], [0.034 * (1 - i / 14) for i in range(13)], Vector((0, 1, 0)))
    add_mesh("rib", v, f, flat_mat("rib", (0.36, 0.36, 0.12)))
    n = 74
    for i in range(n):
        t = 0.09 + 0.9 * i / n
        for s in (-1, 1):
            if rng.random() < 0.03:
                continue
            ln = 0.52 * math.sin(math.pi * min(1, 0.12 + t * 0.93)) ** 0.6 * rng.uniform(0.82, 1.08)
            ang = math.radians(74 - 50 * t + rng.uniform(-6, 6))
            d = Vector((math.cos(ang), s * math.sin(ang), 0))
            p0 = Vector((t * length, 0, rng.uniform(-0.03, 0.03)))
            pts, ws = [], []
            for k in range(6):
                u = k / 5
                pts.append(p0 + d * ln * u + Vector((0.12 * u * u, 0, -0.18 * u * u * rng.uniform(0.6, 1.3))))
                ws.append(0.026 * (1 - u) ** 0.6 * (0.5 + 1.2 * min(1, u * 3)) + 0.001)
            vv, ff = [], []
            side = Vector((-d.y, d.x, 0.35 * s)).normalized()
            ribbon(vv, ff, pts, ws, side)
            add_mesh("l", vv, ff, mats[2] if rng.random() < 0.06 else rng.choice(mats[:2]))
    setup(name, (length / 2, 0, 0), length * 1.01, math.pi / 2)
    shoot()


def blades(name, seed, count, height, spread, colors, width=0.012, lean=0.5, heads=0):
    """細い葉が根元から広がる草むら"""
    empty()
    rng = random.Random(seed)
    mats = [flat_mat(f"b{i}", c) for i, c in enumerate(colors)]
    head = flat_mat("head", (0.62, 0.47, 0.25))
    for i in range(count):
        a = rng.uniform(0, 6.283)
        r = spread * rng.random() ** 0.7
        root = Vector((math.cos(a) * r, math.sin(a) * r, 0))
        out = Vector((math.cos(a + rng.uniform(-0.8, 0.8)), math.sin(a), 0))
        h = height * rng.uniform(0.55, 1.0)
        bend = lean * rng.uniform(0.3, 1.2)
        pts = [root + Vector((0, 0, h * u * (1 - 0.35 * bend * u))) + out * (h * bend * u * u) for u in (0, 0.2, 0.4, 0.6, 0.8, 1)]
        w = width * rng.uniform(0.7, 1.3)
        v, f = [], []
        side = Vector((-out.y, out.x, 0)) if abs(out.y) > 0.5 else Vector((1, 0, 0))
        ribbon(v, f, pts, [w, w * 1.1, w, w * 0.8, w * 0.5, w * 0.08], side.normalized())
        add_mesh("b", v, f, rng.choice(mats))
        if i < heads:
            v, f = [], []
            tip = pts[-1]
            up = (pts[-1] - pts[-2]).normalized()
            ribbon(v, f, [tip + up * 0.12 * k * height for k in range(5)], [0.002, 0.007, 0.008, 0.005, 0.001], Vector((1, 0, 0)))
            add_mesh("h", v, f, head)
    w = CELLS[name][2] / CELLS[name][3] * height * 1.16
    setup(name, (0, 0, height * 0.56), w, 0.06)
    shoot()


def flowers():
    empty()
    rng = random.Random(8)
    leaf = [flat_mat("l1", (0.10, 0.22, 0.05)), flat_mat("l2", (0.16, 0.30, 0.07))]
    pet = [flat_mat(f"p{i}", c) for i, c in enumerate([(0.75, 0.12, 0.2), (0.85, 0.5, 0.08), (0.8, 0.72, 0.68), (0.55, 0.2, 0.55)])]
    eye = flat_mat("eye", (0.8, 0.5, 0.05))
    for _ in range(260):
        a, r = rng.uniform(0, 6.283), 0.5 * rng.random() ** 0.6
        p = Vector((math.cos(a) * r, math.sin(a) * r * 0.6, rng.uniform(0.02, 0.42) * (1.1 - r)))
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.1, 1))).normalized()
        v, f = [], []
        side = d.cross(Vector((0.3, 0.9, 0.2))).normalized()
        ribbon(v, f, [p + d * 0.13 * k / 3 for k in range(4)], [0.008, 0.03, 0.026, 0.002], side)
        add_mesh("l", v, f, rng.choice(leaf))
    for _ in range(90):
        a, r = rng.uniform(0, 6.283), 0.5 * rng.random() ** 0.6
        c = Vector((math.cos(a) * r, -abs(math.sin(a)) * r * 0.6 - 0.05, 0.16 + 0.42 * rng.random() * (1.15 - r)))
        n = Vector((rng.uniform(-0.5, 0.5), -1, rng.uniform(0.1, 0.9))).normalized()
        u = n.cross(Vector((0, 0, 1))).normalized()
        w = n.cross(u)
        m = rng.choice(pet)
        R = rng.uniform(0.026, 0.042)
        for k in range(8):
            t = k * math.pi / 4
            d = u * math.cos(t) + w * math.sin(t)
            v, f = [], []
            ribbon(v, f, [c + d * R * q / 3 + n * 0.012 * q for q in range(4)], [0.005, 0.017, 0.02, 0.006], n.cross(d).normalized())
            add_mesh("p", v, f, m)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=R * 0.28, location=c + n * 0.012)
        bpy.context.object.data.materials.append(eye)
    setup("flowers", (0, 0, 0.3), 1.12, 0.12)
    shoot()


def fern():
    """ふちどりのシダ・下草"""
    src = open_model("fern_02", next(n for n in ("fern_02_a_LOD0", "fern_02_a", "fern_02_a_LOD1") if n in FERN))
    grade((1, 1.1, 0.8), 1.5)
    w = max(src.dimensions.x, src.dimensions.y)
    setup("fern", (0, 0, w * 0.32), w * 1.02, 0.35)
    shoot()


FERN = set()
if (CACHE / "models/fern_02/fern_02.blend").exists():
    with bpy.data.libraries.load(str(CACHE / "models/fern_02/fern_02.blend")) as (src, _):
        FERN = set(src.objects)

JOBS = {
    "firsnow": fir_snow, "cedar": cedar, "broadleaf": broadleaf, "fern": fern, "flowers": flowers,
    "firbranch": lambda: fir_branch("firbranch", 0.3, 1.3, (0.8, 1.0, 1.0)),
    "cedarbranch": lambda: fir_branch("cedarbranch", 0, 1.7, (0.9, 1.1, 0.75)),
    "leafA": lambda: leaf_cluster("leafA", "tree_small_02", "tree_small_02_leaves_b_LOD0", 150, 0.5, 1.4, (1.0, 1.1, 0.75), 3),
    "leafB": lambda: leaf_cluster("leafB", "shrub_04", "shrub_04_a_LOD0", 130, 0.26, 1.2, (0.7, 1.0, 0.5), 5),
    "palmA": lambda: palm("palmA", 1, (0.16, 0.30, 0.05), (0.42, 0.36, 0.13)),
    "palmB": lambda: palm("palmB", 2, (0.24, 0.32, 0.07), (0.45, 0.36, 0.14)),
    "dune": lambda: blades("dune", 3, 620, 1.0, 0.16, [(0.30, 0.36, 0.13), (0.42, 0.42, 0.18), (0.52, 0.45, 0.22), (0.22, 0.30, 0.10)], 0.0055, 0.72, 34),
    "tuft": lambda: blades("tuft", 4, 760, 0.5, 0.15, [(0.12, 0.26, 0.05), (0.18, 0.33, 0.07), (0.26, 0.36, 0.09), (0.09, 0.20, 0.05)], 0.0042, 0.75),
}
for name, job in JOBS.items():
    if not only or name in only:
        job()
