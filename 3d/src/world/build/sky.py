"""空と遠景のパノラマを Cycles で描く。

    blender -b --factory-startup -P sky.py -- <キャッシュ> <作業先> [世界...]

本物の空の写真 (CC0 の HDRI) の下に、遠くの岬・街並み・森・雪山を作って一緒に写す。
正面だけ細かい絵 (_front) と、全方位の粗い絵 (_all) を線形の npy で残し、pack_sky.py が 1 枚にまとめる。
座標: +Y が進む向き、+X が右。
"""
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import manifest as M

ARGS = sys.argv[sys.argv.index("--") + 1:]
CACHE, WORK = Path(ARGS[0]).resolve(), Path(ARGS[1]).resolve()
WORK.mkdir(parents=True, exist_ok=True)

# 空の写真のどの方角 (度) を正面に向けるか / 明るさ
FACING = {"beach": (-118, 1.0), "town": (-78, 0.62), "festival": (28, 0.05), "snow": (-88, 0.5)}


def reset(world):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    sc.cycles.device = "GPU"
    sc.cycles.samples = 96
    sc.cycles.use_denoising = True
    sc.cycles.transparent_max_bounces = 24
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(CACHE / "hdri" / f"{M.HDRIS[world]}.hdr"))
    mapping = nt.nodes.new("ShaderNodeMapping")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    face, gain = FACING[world]
    mapping.inputs["Rotation"].default_value[2] = math.radians(-face - 90)
    nt.links.new(coord.outputs["Generated"], mapping.inputs[0])
    nt.links.new(mapping.outputs[0], env.inputs[0])
    nt.links.new(env.outputs[0], nt.nodes["Background"].inputs[0])
    nt.nodes["Background"].inputs[1].default_value = gain
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "PANO"
    cam.data.panorama_type = "EQUIRECTANGULAR"
    cam.data.clip_end = 1e5
    cam.location = (0, 0, 4.5)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc


def shoot(world):
    sc = bpy.context.scene
    cam = sc.camera.data
    for tag, lon, lat, size in (("front", 66, (-3, 33), (3300, 900)), ("all", 180, (-4, 90), (2880, 752))):
        cam.longitude_min, cam.longitude_max = math.radians(-lon), math.radians(lon)
        cam.latitude_min, cam.latitude_max = math.radians(lat[0]), math.radians(lat[1])
        sc.render.resolution_x, sc.render.resolution_y = size
        sc.render.image_settings.file_format = "OPEN_EXR"
        sc.render.filepath = str(WORK / f"{world}_{tag}.exr")
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath)
        px = np.empty(size[0] * size[1] * 4, np.float32)
        im.pixels.foreach_get(px)
        np.save(WORK / f"{world}_{tag}.npy", np.minimum(px, 60).reshape(size[1], size[0], 4)[::-1, :, :3].astype(np.float16))
        print("SHOT", world, tag)


# --- 地形 -------------------------------------------------------------------

def lattice(X, Y, seed):
    """格子点の乱数をなめらかにつないだ雑音 (-1..1)。どこの座標でも引ける"""
    i, j = np.floor(X).astype(np.int64), np.floor(Y).astype(np.int64)
    fx, fy = X - i, Y - j
    fx, fy = (f * f * f * (f * (f * 6 - 15) + 10) for f in (fx, fy))

    def h(a, b):
        v = (a * 374761393 + b * 668265263 + seed * 974634777) & 0xFFFFFFFF
        v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((v ^ (v >> 16)) & 0xFFFF) / 32767.5 - 1

    return (h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fy) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fy


def fbm(X, Y, size, octaves, seed):
    """size m くらいのうねりに、細かいうねりを重ねる"""
    out, amp = 0, 1.0
    for o in range(octaves):
        out = out + lattice(X / size * 2**o + o * 17.3, Y / size * 2**o - o * 9.1, seed + o) * amp
        amp *= 0.5
    return out


def ridged(X, Y, size, octaves, seed, sharp=2.0):
    """尾根のとがった山なみ (だいたい 0..1)"""
    X, Y = X + size * 0.35 * fbm(X, Y, size, 3, seed + 50), Y + size * 0.35 * fbm(X, Y, size, 3, seed + 60)
    out, amp, weight = 0, 0.5, 1.0
    for o in range(octaves):
        v = (1 - np.abs(lattice(X / size * 2**o + o * 5.7, Y / size * 2**o + o * 3.1, seed + o))) ** sharp * weight
        out = out + v * amp
        weight = np.clip(v * 1.8, 0, 1)
        amp *= 0.5
    return out


def grid(x0, x1, y0, y1, n):
    return np.meshgrid(np.linspace(x0, x1, n), np.linspace(y0, y1, n))


def ring(r0, r1, na, nr, spread=180):
    """カメラを囲む輪。角度 na × 半径 nr に切る"""
    A, R = np.meshgrid(np.radians(np.linspace(-spread, spread, na)), np.geomspace(r0, r1, nr))
    return np.sin(A) * R, np.cos(A) * R, A, R


def surface(name, X, Y, h, mat):
    """高さの表 h を面にする"""
    nr, na = h.shape
    co = np.stack([X, Y, h], -1).reshape(-1, 3)
    i = (np.arange(nr - 1)[:, None] * na + np.arange(na - 1)[None, :]).ravel()
    quads = np.stack([i, i + 1, i + na + 1, i + na], -1)
    me = bpy.data.meshes.new(name)
    me.from_pydata(co.tolist(), [], quads.tolist())
    me.shade_smooth()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


class Nodes:
    """ノードを短く書くための薄い道具"""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.nt = self.m.node_tree
        self.b = self.nt.nodes["Principled BSDF"]
        self.b.inputs["Roughness"].default_value = 0.95
        self.b.inputs["Specular IOR Level"].default_value = 0.1
        self.out = self.nt.nodes["Material Output"]

    def link(self, a, b):
        if hasattr(a, "links"):
            self.nt.links.new(a, b)
        else:
            b.default_value = a

    def math(self, op, a, b=0.0, c=0.0):
        n = self.nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for k, v in enumerate((a, b, c)):
            self.link(v, n.inputs[k])
        return n.outputs[0]

    def ramp(self, v, a, b):
        n = self.nt.nodes.new("ShaderNodeMapRange")
        self.link(v, n.inputs[0])
        self.link(a, n.inputs[1])
        self.link(b, n.inputs[2])
        return n.outputs[0]

    def mix(self, f, a, b):
        n = self.nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        self.link(f, n.inputs[0])
        self.link((*a, 1) if isinstance(a, tuple) else a, n.inputs[6])
        self.link((*b, 1) if isinstance(b, tuple) else b, n.inputs[7])
        return n.outputs[2]

    def noise(self, scale, detail=6):
        n = self.nt.nodes.new("ShaderNodeTexNoise")
        g = self.nt.nodes.new("ShaderNodeNewGeometry")
        self.nt.links.new(g.outputs["Position"], n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        return n.outputs[0]

    def geo(self):
        g = self.nt.nodes.new("ShaderNodeNewGeometry")
        s = self.nt.nodes.new("ShaderNodeSeparateXYZ")
        self.nt.links.new(g.outputs["Normal"], s.inputs[0])
        p = self.nt.nodes.new("ShaderNodeSeparateXYZ")
        self.nt.links.new(g.outputs["Position"], p.inputs[0])
        return s.outputs[2], p.outputs[2]

    def bump(self, h, strength, dist):
        n = self.nt.nodes.new("ShaderNodeBump")
        n.inputs["Strength"].default_value = strength
        n.inputs["Distance"].default_value = dist
        self.nt.links.new(h, n.inputs["Height"])
        self.nt.links.new(n.outputs[0], self.b.inputs["Normal"])

    def color(self, c):
        self.link((*c, 1) if isinstance(c, tuple) else c, self.b.inputs["Base Color"])

    def haze(self, dist, color, floor=0.0):
        """遠いほど空気の色にかすむ"""
        cd = self.nt.nodes.new("ShaderNodeCameraData")
        f = self.math("SUBTRACT", 1.0, self.math("EXPONENT", self.math("DIVIDE", cd.outputs["View Distance"], -dist)))
        f = self.math("MAXIMUM", f, floor)
        lp = self.nt.nodes.new("ShaderNodeLightPath")
        f = self.math("MULTIPLY", f, lp.outputs["Is Camera Ray"])
        em = self.nt.nodes.new("ShaderNodeEmission")
        em.inputs[0].default_value = (*color, 1)
        mx = self.nt.nodes.new("ShaderNodeMixShader")
        src = self.out.inputs[0].links[0].from_socket
        self.nt.links.new(f, mx.inputs[0])
        self.nt.links.new(src, mx.inputs[1])
        self.nt.links.new(em.outputs[0], mx.inputs[2])
        self.nt.links.new(mx.outputs[0], self.out.inputs[0])
        return self.m

    def cut(self, alpha):
        """もやをかけた後で、透明な所を抜く"""
        tr = self.nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = self.nt.nodes.new("ShaderNodeMixShader")
        self.nt.links.new(alpha, mx.inputs[0])
        self.nt.links.new(tr.outputs[0], mx.inputs[1])
        self.nt.links.new(self.out.inputs[0].links[0].from_socket, mx.inputs[2])
        self.nt.links.new(mx.outputs[0], self.out.inputs[0])


def lamp(az, el, energy, color, angle=1.0):
    """az は正面から右回りの度、el は高さの度"""
    li = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    li.data.energy, li.data.color, li.data.angle = energy, color, math.radians(angle)
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    li.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(li)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# --- 世界ごとの遠景 ---------------------------------------------------------

def beach():
    reset("beach")
    haze = (0.50, 0.62, 0.80)
    m = Nodes("cape")
    nz, z = m.geo()
    trees = m.noise(0.09, 10)
    green = m.mix(m.ramp(trees, 0.35, 0.65), (0.030, 0.052, 0.022), (0.105, 0.135, 0.050))
    rock = m.mix(m.ramp(m.noise(0.05, 12), 0.35, 0.65), (0.20, 0.15, 0.10), (0.42, 0.34, 0.25))
    col = m.mix(m.ramp(nz, 0.42, 0.62), rock, green)
    col = m.mix(m.ramp(m.math("ADD", z, m.math("MULTIPLY", trees, 6)), 5.5, 8), (0.62, 0.50, 0.34), col)
    m.color(col)
    m.bump(trees, 1.0, 9)
    m.haze(2600, haze)
    # 左手から正面へ伸びて、海に落ちる岬
    X, Y = grid(-1900, 260, 380, 2400, 800)
    r, f = ridged(X, Y, 420, 8, 4, 1.5), fbm(X, Y, 330, 7, 5)
    fall = 1 - smooth(-260, 60, X + 30 - 90 * f + 0.05 * (Y - 900))
    h = fall**0.8 * (14 + 150 * r) * smooth(360, 820, Y + 90 * f) - 4
    surface("cape", X, Y, h, m.m)
    # 右手の沖に浮かぶ島
    X, Y = grid(-420, 420, -300, 300, 420)
    dome = np.clip(1 - np.sqrt((X / 440) ** 2 + (Y / 230) ** 2) + 0.2 * fbm(X, Y, 140, 6, 12), 0, 1) ** 0.6
    o = surface("isle", X, Y, dome * (14 + 170 * ridged(X, Y, 220, 7, 11, 1.5)) - 5, m.m)
    o.location = (1150, 2500, 0)
    # 岬の灯台
    white = Nodes("white")
    white.color((0.85, 0.84, 0.8))
    white.haze(2600, haze)
    red = Nodes("red")
    red.color((0.6, 0.05, 0.03))
    red.haze(2600, haze)
    cape = bpy.data.objects["cape"]
    top = max((v.co for v in cape.data.vertices if -150 < v.co.x < -40 and 700 < v.co.y < 1000), key=lambda c: c.z)
    for r1, r2_, dz, z0, mat in ((5, 3.6, 26, 0, white), (4.6, 4.6, 1.6, 26, white), (2.6, 2.6, 5, 27, white), (3.4, 0.3, 4, 32, red)):
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r1, radius2=r2_, depth=dz, location=(top.x, top.y, top.z + z0 + dz / 2 - 1))
        bpy.context.object.data.materials.append(mat.m)
    sea("sea", (0.03, 0.17, 0.24), haze)
    shoot("beach")


def sea(name, color, haze):
    m = Nodes(name)
    m.color(color)
    m.b.inputs["Roughness"].default_value = 0.28
    m.b.inputs["Specular IOR Level"].default_value = 0.5
    m.bump(m.noise(0.05, 8), 0.4, 3)
    m.haze(3800, haze)
    bpy.ops.mesh.primitive_plane_add(size=60000, location=(0, 0, -0.6))
    bpy.context.object.data.materials.append(m.m)


def town():
    reset("town")
    haze = (0.72, 0.70, 0.66)
    lamp(150, 26, 2.6, (1.0, 0.78, 0.55))
    rng = random.Random(3)
    walls = [(0.62, 0.57, 0.50), (0.52, 0.50, 0.48), (0.68, 0.62, 0.54), (0.42, 0.36, 0.31), (0.58, 0.44, 0.36), (0.36, 0.40, 0.44), (0.70, 0.68, 0.64)]
    mats = []
    for i, c in enumerate(walls):
        m = Nodes(f"b{i}")
        br = m.nt.nodes.new("ShaderNodeTexBrick")
        uv = m.nt.nodes.new("ShaderNodeTexCoord")
        mp = m.nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1, 1, 1)
        m.nt.links.new(uv.outputs["UV"], mp.inputs[0])
        m.nt.links.new(mp.outputs[0], br.inputs["Vector"])
        br.offset = 0
        br.inputs["Color1"].default_value = (0.10, 0.14, 0.18, 1)
        br.inputs["Color2"].default_value = (0.30, 0.34, 0.38, 1)
        br.inputs["Mortar"].default_value = (*c, 1)
        br.inputs["Scale"].default_value = 1
        br.inputs["Mortar Size"].default_value = (0.55, 0.7, 0.85)[i % 3]
        br.inputs["Mortar Smooth"].default_value = 0
        br.inputs["Brick Width"].default_value = (1.9, 2.4, 3.6)[i % 3]
        br.inputs["Row Height"].default_value = 3.1
        m.color(br.outputs["Color"])
        m.haze(400, haze)
        mats.append(m.m)
    for _ in range(620):
        y = 190 + 900 * rng.random() ** 1.4
        x = rng.uniform(-1.3, 1.3) * y
        if abs(x) < 26:
            continue
        w, d = rng.uniform(10, 26), rng.uniform(10, 22)
        h = rng.choice([7, 7, 9, 9, 11, 13, 16, 22, 30]) * (1 + 0.35 * rng.random()) * (0.8 + y / 900)
        box(x, y, w, d, h, rng.choice(mats))
        if rng.random() < 0.5:
            box(x + rng.uniform(-3, 3), y, 4, 4, h + 3, mats[1])
    m = Nodes("hill")
    m.color(m.mix(m.noise(0.01), (0.05, 0.09, 0.04), (0.10, 0.14, 0.06)))
    m.haze(2300, (0.60, 0.66, 0.74))
    X, Y, A, R = ring(2600, 5200, 700, 160)
    surface("hill", X, Y, 40 + 520 * ridged(X, Y, 1500, 8, 21, 1.4) * smooth(2500, 4200, R), m.m)
    ground = Nodes("ground")
    ground.color((0.4, 0.38, 0.35))
    ground.haze(500, haze)
    bpy.ops.mesh.primitive_plane_add(size=20000, location=(0, 0, -0.2))
    bpy.context.object.data.materials.append(ground.m)
    shoot("town")


def box(x, y, w, d, h, mat):
    """窓割りが実寸になる UV つきの箱"""
    v = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    co = [(a, b, 0) for a, b in v] + [(a, b, h) for a, b in v]
    faces = [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)] + [(4, 5, 6, 7)]
    me = bpy.data.meshes.new("box")
    me.from_pydata(co, [], faces)
    uv = me.uv_layers.new().data
    off = random.random() * 40
    for p in me.polygons:
        ln = (w, d, w, d, 0)[p.index]
        for k, li in enumerate(p.loop_indices):
            uv[li].uv = ((0, 0), (ln, 0), (ln, h), (0, h))[k] if p.index < 4 else (0.02, 0.02)
            uv[li].uv.x += off if p.index < 4 else 0
    me.materials.append(mat)
    o = bpy.data.objects.new("box", me)
    o.location = (x, y, -1)
    o.rotation_euler.z = random.uniform(-0.12, 0.12)
    bpy.context.scene.collection.objects.link(o)


def cutout(name, path, tint, *haze):
    m = Nodes(name)
    t = m.nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(path))
    m.color(m.mix(tint[3], t.outputs["Color"], tint[:3]))
    m.haze(*haze)
    m.cut(t.outputs["Alpha"])
    return m.m


def plant(mat, spots, aspect):
    """木の板を、こちら向きにまとめて植える (x, y, z, 高さ)"""
    v, f, uvs = [], [], []
    for x, y, z, h in spots:
        w = h * aspect / 2
        d = math.hypot(x, y)
        sx, sy = y / d * w, -x / d * w
        b = len(v)
        v += [(x - sx, y - sy, z), (x + sx, y + sy, z), (x + sx, y + sy, z + h), (x - sx, y - sy, z + h)]
        f.append((b, b + 1, b + 2, b + 3))
        uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
    me = bpy.data.meshes.new("plants")
    me.from_pydata(v, [], f)
    layer = me.uv_layers.new().data
    for i, uv in enumerate(uvs):
        layer[i].uv = uv
    me.materials.append(mat)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("plants", me))


def festival():
    reset("festival")
    haze = (0.016, 0.022, 0.050)
    lamp(-35, 30, 0.10, (0.55, 0.68, 1.0))
    rng = random.Random(5)
    X, Y, A, R = ring(170, 1000, 720, 160)
    front = np.exp(-(X / 60) ** 2) * (Y > 0)
    h = 6 + (R - 170) * 0.105 + 30 * fbm(X, Y, 260, 5, 31) * smooth(170, 500, R) + 22 * np.abs(np.sin(A)) - 40 * front * smooth(170, 400, R)
    h = h * smooth(165, 215, R) - 12 * (1 - smooth(165, 215, R))
    m = Nodes("hill")
    m.color((0.02, 0.035, 0.02))
    m.haze(700, haze)
    surface("hill", X, Y, h, m.m)
    spots = []
    for _ in range(26000):
        j, i = int(rng.random() ** 1.3 * h.shape[0]), rng.randrange(h.shape[1])
        x, y = X[j, i], Y[j, i]
        if abs(x) < 15 and 0 < y < 420:
            continue
        spots.append((x + rng.uniform(-3, 3), y + rng.uniform(-3, 3), h[j, i] - 1, rng.uniform(11, 21)))
    plant(cutout("cedar", WORK.parent / "foliage" / "cedar.png", (0.02, 0.04, 0.03, 0.45), 700, haze), spots, 0.5)
    pagoda(-58, 230, 16, 1.5)
    # 参道の先にある、明かりのついた社殿
    warm = Nodes("warm")
    warm.b.inputs["Emission Color"].default_value = (1.5, 0.52, 0.06, 1)
    warm.b.inputs["Emission Strength"].default_value = 0.9
    for x in range(-9, 10, 3):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 236, 8.4), scale=(2.1, 0.2, 2.6))
        bpy.context.object.data.materials.append(warm.m)
    roof(0, 240, 10.4, 27, 14, 6.5)
    moon()
    shoot("festival")


DARK = None


def dark_mat():
    m = Nodes("dark")
    m.color((0.09, 0.05, 0.035))
    m.haze(900, (0.016, 0.022, 0.050))
    return m.m


def roof(x, y, z, w, d, h):
    """反りのある入母屋ふうの屋根"""
    k = 9
    v, f = [], []
    for i in range(k + 1):
        t = i / k
        s = 1 - t * 0.93
        zz = z + h * t ** 1.55 + 0.35 * (1 - t) ** 6
        v += [(x - w / 2 * s, y - d / 2 * s, zz), (x + w / 2 * s, y - d / 2 * s, zz), (x + w / 2 * s, y + d / 2 * s, zz), (x - w / 2 * s, y + d / 2 * s, zz)]
        if i:
            b = i * 4
            f += [(b - 4 + j, b - 4 + (j + 1) % 4, b + (j + 1) % 4, b + j) for j in range(4)]
    me = bpy.data.meshes.new("roof")
    me.from_pydata(v, [], f)
    me.materials.append(dark_mat())
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("roof", me))


def pagoda(x, y, z, s):
    warm = Nodes("pwarm")
    warm.color((0.5, 0.12, 0.05))
    warm.b.inputs["Emission Color"].default_value = (1.5, 0.36, 0.03, 1)
    warm.b.inputs["Emission Strength"].default_value = 0.5
    zz = z
    for i in range(5):
        w = (9 - i * 0.9) * s
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, zz + 1.6 * s), scale=(w * 0.72, w * 0.72, 3.4 * s))
        bpy.context.object.data.materials.append(warm.m)
        roof(x, y, zz + 3.0 * s, w * 1.75, w * 1.75, 2.3 * s)
        zz += 4.3 * s
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.45 * s, radius2=0.1 * s, depth=10 * s, location=(x, y, zz + 5 * s))
    bpy.context.object.data.materials.append(dark_mat())


def moon():
    """うさぎ模様がうっすら見える満月"""
    m = Nodes("moon")
    em = m.nt.nodes.new("ShaderNodeEmission")
    m.nt.links.new(m.mix(m.ramp(m.noise(0.022, 5), 0.42, 0.62), (0.86, 0.60, 0.26), (1.55, 1.12, 0.42)), em.inputs[0])
    em.inputs[1].default_value = 1.5
    m.nt.links.new(em.outputs[0], m.out.inputs[0])
    az, el, d = math.radians(7.5), math.radians(12.6), 4000
    p = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))) * d
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=d * math.tan(math.radians(1.25)), location=p)
    bpy.context.object.data.materials.append(m.m)


def alps(X, Y, half=9000, n=900):
    """雪山の高さ。とがりすぎた所を崩し、尾根から沢へ同じような傾きで落ちる形にして返す"""
    gx, gy = grid(-half, half, -half, half, n)
    cell = 2 * half / (n - 1)
    r, a = np.hypot(gx, gy), np.arctan2(gx, gy)

    def settle(h, slope, times):
        for _ in range(times):
            p = np.pad(h, 1, mode="edge")
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx or dy:
                        h = np.minimum(h, p[1 + dy : n + 1 + dy, 1 + dx : n + 1 + dx] + slope * cell * math.hypot(dx, dy))
        return h

    env = smooth(1500, 5000, r + 500 * fbm(gx, gy, 1700, 3, 62)) * (0.60 + 0.40 * smooth(0.03, 0.42, np.abs(a + 0.02)))
    h = 2500 * ridged(gx, gy, 3400, 6, 91, 1.5) ** 1.25 * env
    h = settle(h, 0.80 + 0.22 * fbm(gx, gy, 900, 3, 7), 130)
    h = h + 330 * (ridged(gx, gy, 760, 6, 100, 1.7) - 0.45) * smooth(200, 1200, h)
    h = np.maximum(settle(h, 1.10 + 0.3 * fbm(gx, gy, 400, 3, 8), 40), 0)
    u, v = (X + half) / cell, (Y + half) / cell
    i, j = np.clip(u.astype(int), 0, n - 2), np.clip(v.astype(int), 0, n - 2)
    fx, fy = u - i, v - j
    return (h[j, i] * (1 - fx) + h[j, i + 1] * fx) * (1 - fy) + (h[j + 1, i] * (1 - fx) + h[j + 1, i + 1] * fx) * fy


def snow():
    reset("snow")
    haze = (0.56, 0.60, 0.72)
    lamp(116, 22, 7.5, (1.0, 0.70, 0.46), 0.6)
    m = Nodes("mount")
    nz, z = m.geo()
    detail = m.noise(0.006, 15)
    rock = m.mix(m.ramp(m.noise(0.02, 12), 0.38, 0.62), (0.055, 0.06, 0.075), (0.17, 0.16, 0.165))
    white = (0.86, 0.89, 0.95)
    col = m.mix(m.ramp(m.math("ADD", nz, m.math("MULTIPLY", detail, 0.42)), 0.925, 0.965), rock, white)
    # ふもとは雪をかぶった森
    wood = m.mix(m.ramp(m.noise(0.05, 4), 0.42, 0.58), (0.035, 0.055, 0.05), (0.60, 0.65, 0.72))
    col = m.mix(m.ramp(m.math("ADD", z, m.math("MULTIPLY", detail, 420)), 420, 560), wood, col)
    m.color(col)
    m.bump(m.noise(0.02, 12), 0.5, 14)
    m.haze(9000, haze)
    X, Y, A, R = ring(1500, 8800, 2200, 620)
    top = alps(X, Y)
    h = top + 60 * (ridged(X, Y, 260, 6, 41, 1.6) - 0.5) * smooth(150, 900, top) - 20
    surface("mount", X, Y, h, m.m)
    # 手前の、雪の積もった森の丘
    hill = Nodes("hill")
    hill.color((0.72, 0.77, 0.86))
    hill.haze(2600, haze)
    X, Y, A, R = ring(190, 1500, 720, 160)
    f = fbm(X, Y, 330, 5, 71)
    valley = np.exp(-(X / 120) ** 2) * (Y > 0)
    h = -4 + smooth(190, 1200, R) * 74 + 22 * f * smooth(200, 600, R) + 20 * np.abs(np.sin(A)) - 34 * valley * smooth(250, 700, R)
    h = h * smooth(185, 240, R) - 12 * (1 - smooth(185, 240, R))
    surface("hill", X, Y, h, hill.m)
    rng = random.Random(6)
    spots = []
    for _ in range(30000):
        j, i = int(rng.random() ** 1.3 * h.shape[0]), rng.randrange(h.shape[1])
        x, y = X[j, i], Y[j, i]
        if f[j, i] < -0.2 or (abs(x) < 26 and 0 < y < 500):
            continue
        spots.append((x + rng.uniform(-4, 4), y + rng.uniform(-3, 3), h[j, i] - 1, rng.uniform(9, 18)))
    plant(cutout("fir", WORK.parent / "foliage" / "firsnow.png", (0.5, 0.6, 0.75, 0.1), 2600, haze), spots, 0.5)
    shoot("snow")


for name in ARGS[2:] or ("beach", "town", "festival", "snow"):
    {"beach": beach, "town": town, "festival": festival, "snow": snow}[name]()
