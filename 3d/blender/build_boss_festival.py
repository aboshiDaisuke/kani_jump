"""おばけ ちょうちん (おまつりのボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_festival.py -- src/models/boss_festival.glb

まん中に もえる目が 1 つ、胴は さけて口になった、大きな赤ちょうちん。はっぴ・ねじりはちまき・うちわ・下駄の 1 本足。
下の胴 Low (口の高さまで) は、ゲーム側で じゃばらのように のびちぢみさせる。
Low・Tongue・Arm・Sleeve・Hand・Grip・Wick (まつげの火) と、道に出す Lamp・Wisp・Wall・Orb・Lick は、原点を付け根にして置く (骨ではない)。
"""

import glob
import math
import os
import sys

import bmesh
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_kit import *  # noqa: E402,F403
from boss_kit import mats  # noqa: E402

RED, DEEP, HOT = srgb(0xE3281C), srgb(0x8E1218), srgb(0xFF6A1E)
BLACK, GOLD, CREAM = srgb(0x1B181E), srgb(0xFFC44A), srgb(0xFBF1DC)
NAVY, NAVY_D, SKIN = srgb(0x24408C), srgb(0x101C44), srgb(0xF2B48A)
TOOTH, INK, WOOD = srgb(0xFFFBEF), srgb(0x14101A), srgb(0xC98A4C)
BAMBOO, SCORCH = srgb(0xD9A85A), srgb(0x3A0D08)
mix = lambda a, c, t: tuple(np.array(a) * (1 - t) + np.array(c) * t)
clamp = lambda v: min(1.0, max(0.0, v))
D = math.pi / 180

LONG = 0.42  # 下の胴の長さ
FLOOR = 0.60  # 下の胴の底の高さ
RIM = FLOOR + LONG  # 口の高さ


def around(tree, az, y, out=0.0):
    """まわりから軸に向かって見た、表面の点。az: 正面からの向き (度)"""
    d = np.array((math.sin(az * D), 0, math.cos(az * D)))
    hit = tree.ray_cast(b(d * 3 + (0, y, 0)), b(-d))[0]
    return g(hit) + d * out


def paper(name, env, y0, y1, ribs, color, amp=0.024, seg=60, dent=0.0):
    """骨の段が見える紙の胴。env(y) → 半径"""
    prof = []
    for i in range(ribs):
        for t in (0.0, 0.10, 0.32, 0.68, 0.90):
            y = y0 + (y1 - y0) * (i + t) / ribs
            prof.append((env(y) + amp * (1 - abs(2 * t - 1) ** 2.4), y))
    prof.append((env(y1), y1))
    o = lathe(name, O, prof, seg, mats["Felt"], RED)
    step = (y1 - y0) / ribs
    if dent:  # 骨と骨のあいだの紙の、へこみと しわ
        def push(p):
            k = ((p[1] - y0) / step) % 1
            r = math.hypot(p[0], p[2])
            a = math.atan2(p[0], p[2])
            q = (speckle(p, 4.5, 3.0) * 0.9 + 0.5 * speckle((math.cos(a) * 9, p[1] * 5, math.sin(a) * 9), 1.0, 8.0)) * dent * math.sin(math.pi * k) ** 0.7
            return p * ((r + q) / r, 1, (r + q) / r)
        reshape(o, push)

    def c(p):
        k = ((p[1] - y0) / step) % 1
        line = clamp(1 - min(k, 1 - k) / 0.09)
        return mix(color(p[1]), tuple(np.array(color(p[1])) * 0.34), line)
    return paint(o, c)


FONTS = {}


def brush(bn, kind, s, size, place, color, font="WeibeiTC-Bold.otf", cuts=11, fat=0.0):
    """筆文字を、細かく切って面にそわせる。place(x, y) → 表面の点。面は place の右・上から決まる向きを おもてにする"""
    if font not in FONTS:
        hit = glob.glob(f"/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*/AssetData/{font}")
        FONTS[font] = bpy.data.fonts.load(hit[0] if hit else "/System/Library/Fonts/ヒラギノ角ゴシック W9.ttc")
    c = bpy.data.curves.new("t", "FONT")
    c.body, c.font, c.size, c.resolution_u, c.offset = s, FONTS[font], 1, 3, fat
    o = bpy.data.objects.new("t", c)
    bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.active_object
    v = np.array([q.co for q in o.data.vertices])
    lo, hi = v.min(0), v.max(0)
    k = size / (hi - lo)[:2].max()
    for q, p in zip(o.data.vertices, (v - (lo + hi) / 2) * k):
        q.co = p
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for ax in (0, 1):
        for t in np.linspace(-size / 2, size / 2, cuts + 2)[1:-1]:
            co, no = [0, 0, 0], [0, 0, 0]
            co[ax], no[ax] = t, 1
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for q in bm.verts:
        q.co = b(place(q.co.x, q.co.y))
    bm.normal_update()
    want = b(np.cross(np.array(place(0.01, 0)) - place(0, 0), np.array(place(0, 0.01)) - place(0, 0)))
    if sum(f.normal.dot(want) * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    o.data.materials.clear()
    o.data.materials.append(mats["Felt"])
    o.data.shade_smooth()
    box_uv(o, FELT_SIZE)
    return put(bn, kind, paint(o, color))


def outside(o, center=(0, 0, 0)):
    """面を、軸の外がわへ向ける"""
    if sum((np.array(g(p.normal)) * (np.array(g(p.center)) - center) * (1, 0, 1)).sum() * p.area for p in o.data.polygons) < 0:
        o.data.flip_normals()
    box_uv(o, FELT_SIZE)
    return o


def tear(bn, tree, az, y, w, h, rib, seed):
    """紙の やぶれ。中の火が見え、竹の骨が 1 本わたる。まわりの紙は めくれて、ふちが こげている"""
    n = 15
    rnd = np.random.default_rng(seed)
    far = 1 + rnd.uniform(-0.28, 0.22, n)
    r0 = float(np.linalg.norm(around(tree, az, y) * (1, 0, 1)))
    at = lambda u, v, out: around(tree, az + u / r0 / D, y + v, out)
    edge = [(math.sin(i / n * 2 * math.pi) * w * far[i], math.cos(i / n * 2 * math.pi) * h * far[i]) for i in range(n)]
    vs, fs = [at(0, 0, 0.012)], []
    for k in (0.35, 0.7, 1.0):
        vs += [at(u * k, v * k, 0.012 if k < 1 else 0.004) for u, v in edge]
    fs += [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + k * n + i, 1 + (k + 1) * n + i, 1 + (k + 1) * n + (i + 1) % n, 1 + k * n + (i + 1) % n) for k in range(2) for i in range(n)]
    o = outside(new_object("hole", vs, fs, mats["Felt"]))
    c = np.array(vs[0])
    put(bn, "Throat", paint(o, lambda p: mix(srgb(0xFFE07A), srgb(0xE0500C), clamp(np.linalg.norm(p - c) / (0.95 * min(w, h))) ** 1.5)))
    ring_ = [at(u * 1.03, v * 1.03, 0.006) for u, v in edge]
    put(bn, "Cotton", tube("burnt", O, ring_, 0.0085, mats["Felt"], SCORCH, nv=5, close=True))
    for i in range(n):  # めくれた紙
        if rnd.random() < 0.35:
            continue
        (u0, v0), (u1, v1) = edge[i], edge[(i + 1) % n]
        m, k = np.array(((u0 + u1) / 2, (v0 + v1) / 2)), rnd.uniform(0.30, 0.62)
        a, e = at(u0 * 1.02, v0 * 1.02, 0.007), at(u1 * 1.02, v1 * 1.02, 0.007)
        mid0, mid1 = at(u0 * (1 + k * 0.4) * 0.6 + m[0] * 0.44, v0 * (1 + k * 0.4) * 0.6 + m[1] * 0.44, 0.034), at(u1 * (1 + k * 0.4) * 0.6 + m[0] * 0.44, v1 * (1 + k * 0.4) * 0.6 + m[1] * 0.44, 0.034)
        tip = at(m[0] * (1 + k), m[1] * (1 + k), 0.030)
        o = outside(new_object("flap", [a, e, mid1, mid0, tip], [(0, 1, 2, 3), (3, 2, 4)], mats["Felt"]))
        put(bn, "Cotton", paint(o, lambda p, a=a, e=e: mix(SCORCH, srgb(0xF6A06A), clamp(np.linalg.norm(p - (a + e) / 2) / 0.030))))
    q = np.linspace(-1.04, 1.04, 7)
    put(bn, "Wood", tube("rib", O, [at(w * t, rib - y, 0.022) for t in q], 0.0080, mats["Felt"], BAMBOO, nv=6))


def patch(bn, tree, az, y, w, h, roll, color, thread, seed):
    """上から はった、あて紙。ふちは ちぎれていて、糸で とめてある"""
    rnd = np.random.default_rng(seed)
    r0 = float(np.linalg.norm(around(tree, az, y) * (1, 0, 1)))

    def at(u, v, out):
        u, v = u * math.cos(roll) - v * math.sin(roll), u * math.sin(roll) + v * math.cos(roll)
        return around(tree, az + u / r0 / D, y + v, out)
    ln = min(0.020, 0.26 * min(w, h))
    nu, nv = 9, 9
    vs = []
    for i in range(nu):
        for j in range(nv):
            u, v = i / (nu - 1) * 2 - 1, j / (nv - 1) * 2 - 1
            k = 1 + rnd.uniform(-0.07, 0.07) * (abs(u) == 1 or abs(v) == 1)
            vs.append(at(u * w * k, v * h * k, 0.009 if max(abs(u), abs(v)) < 1 else 0.003))
    o = outside(new_object("patch", vs, grid_faces(nu, nv), mats["Felt"]))
    c = at(0, 0, 0)
    put(bn, "Leather2", paint(o, lambda p: mix(color, tuple(np.array(color) * 0.62), clamp(np.linalg.norm(p - c) / math.hypot(w, h) - 0.35 + 0.35 * speckle(p, 14)))))
    for a, e in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        m = max(2, round(math.hypot((e[0] - a[0]) * w, (e[1] - a[1]) * h) / 0.055))
        for i in range(m):
            t = (i + 0.5) / m
            u, v = (a[0] + (e[0] - a[0]) * t) * 0.93, (a[1] + (e[1] - a[1]) * t) * 0.93
            n = np.array((a[0] + e[0], a[1] + e[1])) / 2
            put(bn, "Cotton", tube("st", O, [at(u * w - n[0] * ln, v * h - n[1] * ln, 0.013), at(u * w, v * h, 0.016), at(u * w + n[0] * ln, v * h + n[1] * ln, 0.009)], 0.0055, mats["Felt"], thread, nv=5))


def ring(bn, kind, r, y, w, color, n=40, flat=1.0, at=O, nv=6):
    return put(bn, kind, tube("ring", at, [(math.sin(a) * r, y, math.cos(a) * r) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)], w, mats["Felt"], color, nv=nv, close=True, flat=flat, up=(0, 1, 0)))


def frame(bn, y, h, r, way):
    """黒塗りに金の ふちどりの枠"""
    prof = [(0, y), (r - 0.02, y), (r, y + 0.018), (r, y + h - 0.018), (r - 0.02, y + h), (r - 0.12, y + h + 0.012 * way), (0, y + h + 0.012 * way)]
    put(bn, "Lacq", lathe("frame", O, prof, 48, mats["Felt"], BLACK, closed=True))
    for q in (y + 0.020, y + h - 0.020):
        ring(bn, "Gold", r + 0.002, q, 0.013, GOLD)
    for i in range(12):
        a = (i + 0.5) / 12 * 2 * math.pi
        put(bn, "Gold", ball("stud", O, (math.sin(a) * r, y + h / 2, math.cos(a) * r), 0.016, mats["Felt"], GOLD, 8, 4))


def teeth(bn, tree_r, y, way, list_):
    """口のふちの歯。way: -1 = 下向き。list_: (向き, 長さ, 半分の幅)"""
    for i, (az, long, half) in enumerate(list_):
        d = np.array((math.sin(az * D), 0, math.cos(az * D)))
        q = np.linspace(0, 1, 7)
        path = [d * (tree_r - 0.02 * t) + (0, y + way * (long * t - 0.012), 0) for t in q]
        root = path[0]
        o = tube("tooth", O, path, half * (1 - q) ** 0.72 + 0.003, mats["Felt"], TOOTH, nv=9, flat=0.42, up=tuple(d))
        put(bn, "Shiny", paint(o, lambda p, root=root, long=long: mix(srgb(0xE8A94E), TOOTH, clamp(np.linalg.norm(p - root) / long * 2.2 - 0.1))))


def drop(t, r):
    """しずく形の炎の太さ"""
    return r * max(0.0, math.sin(math.pi * t ** 0.62)) ** 0.85


def flame(bn, kind, c, r, h, color, bend=(0, 0), seg=20, n=16, flat=1.0):
    ts = np.linspace(0, 1, n)
    o = lathe("flame", O, [(drop(t, r) if 0 < t < 1 else 0, t * h) for t in ts], seg, mats["Felt"], (1, 1, 1), closed=True)
    paint(o, lambda p: color(clamp(p[1] / h), p))
    reshape(o, lambda p: np.array((p[0], p[1], p[2] * flat)) + (bend[0] * (p[1] / h) ** 2 + r * 0.22 * math.sin(p[1] / h * 5), 0, bend[1] * (p[1] / h) ** 2) + c)
    return put(bn, kind, o)


ENV_U = spline([(0.620, 1.045), (0.632, 1.22), (0.612, 1.45), (0.545, 1.65), (0.440, 1.79), (0.350, 1.865)], 60)
ENV_L = spline([(0.345, 0.0), (0.450, 0.08), (0.555, 0.20), (0.608, 0.32), (0.620, LONG)], 40)
env_u = lambda y: float(np.interp(y, ENV_U[:, 1], ENV_U[:, 0]))
env_l = lambda y: float(np.interp(y, ENV_L[:, 1], ENV_L[:, 0]))


def make_eye(tree, y=1.385, r=0.272):
    """紙を やぶって のぞく、大きな目 1 つ。目玉の火は ゲーム側で えがく。まぶたは ちょうちんの じゃばら、まつげは 炭になって先が もえている"""
    e = bone("Eye", on(tree, 0, y) * (1, 0, 1) + (0, y, -r * 0.40))
    folds, end = 5, math.pi * 0.60
    fold = lambda q: abs(math.sin(q / end * folds * math.pi)) ** 0.6
    qs = [(i + t) / folds * end for i in range(folds) for t in (0, 0.22, 0.5, 0.78)] + [end]
    nu = 40
    for name, way, k, dip in (("LidU", 1, 1.075, 0.20), ("LidD", -1, 1.055, -0.05)):
        bone(name, e)

        def dome(a, q, up=1.0):
            q2 = q - dip * math.sin(a) ** 3 * (1 - q / end)  # 上のふちは、まん中が さがった V の形
            return e + r * k * up * np.array((-math.cos(a), way * math.sin(a) * math.sin(q2), math.sin(a) * math.cos(q2)))
        o = new_object("lid", [dome(math.pi * i / (nu - 1), q, 1 + 0.060 * fold(q) * math.sin(math.pi * i / (nu - 1))) for i in range(nu) for q in qs], grid_faces(nu, len(qs)), mats["Felt"])
        t = o.modifiers.new("t", "SOLIDIFY")
        t.thickness, t.offset = 0.016, 0
        apply_modifiers(o)
        outward(o)
        o.data.shade_smooth()

        def color(p):
            q = math.atan2(way * (p[1] - e[1]), max(1e-4, p[2] - e[2]))
            return mix(tuple(np.array(DEEP) * 0.30), mix(srgb(0xC22018), DEEP, clamp(q / 1.6)), clamp(fold(max(0, q)) * 1.6))
        put(name, "Leather2", paint(o, color))
        n = 34  # こげた紙のふち。太さが ふぞろい
        put(name, "Shiny", tube("rim", O, [dome(a, 0, 1.02) for a in np.linspace(0.04, math.pi - 0.04, n)], [(0.021 if way > 0 else 0.015) + 0.005 * math.sin(i * 2.4) for i in range(n)], mats["Felt"], INK, nv=7))
        if way < 0:
            continue
        for i, u in enumerate((-0.98, -0.64, -0.32, 0.0, 0.32, 0.64, 0.98)):  # まつげ
            a = math.pi / 2 + u
            root = dome(a, 0.03, 1.03)
            out = unit(np.array((math.sin(u) * 0.95, 0.30, 0.75 * math.cos(u) + 0.15)))
            long = 0.150 - 0.022 * abs(u)
            path = spline([root - out * 0.02, root + out * long * 0.55 + (0, long * 0.10, 0), root + out * long * 0.88 + (0, long * 0.62, 0)], 9)
            put(name, "Shiny", tube("lash", O, path, np.linspace(0.024, 0.009, 9), mats["Felt"], INK, nv=8))
            bone(f"Lash{i}", path[-1] - (0, 0.012, 0))
    flame("Wick", "Flame", (0, 0, 0), 0.030, 0.125, lambda t, p: mix(srgb(0xFFE060), mix(srgb(0xFFA014), srgb(0xF04A04), clamp(t * 1.8 - 0.6)), clamp(t * 2.8 - 0.2)), (0, 0), 10, 9)
    # やぶれた紙の ふち。外へ めくれて、内がわが こげている
    n = 26
    rnd = np.random.default_rng(12)
    at = lambda a, k, out: on(tree, math.sin(a) * r * k, y + math.cos(a) * r * k) + np.array((math.sin(a) * 0.35, 0, 0.94)) * out
    put("Head", "Cotton", tube("burnt", O, [at(i / 60 * 2 * math.pi, 1.07, 0.010) for i in range(60)], 0.022, mats["Felt"], SCORCH, nv=7, close=True))
    for i in range(n):
        a0, a1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
        am, k = (a0 + a1) / 2 + rnd.uniform(-0.05, 0.05), rnd.uniform(0.13, 0.27)
        vs = [at(a0, 1.09, 0.022), at(a1, 1.09, 0.022), at(a1 * 0.8 + am * 0.2, 1.09 + k * 0.5, 0.050), at(a0 * 0.8 + am * 0.2, 1.09 + k * 0.5, 0.050), at(am, 1.09 + k, 0.040)]
        o = new_object("flap", vs, [(0, 1, 2, 3), (3, 2, 4)], mats["Felt"])
        if sum(g(q.normal)[2] for q in o.data.polygons) < 0:
            o.data.flip_normals()
        root = (vs[0] + vs[1]) / 2
        put("Head", "Cotton", paint(o, lambda p, root=root: mix(SCORCH, srgb(0xF6A06A), clamp(np.linalg.norm(p - root) / 0.055 - 0.15))))
    # 筆で かいた、かぶきの くまどり。目じりから はね上がる線と、ほほへ さがる線
    for s in (-1, 1):
        for pts, w in ((((1.30, 0.20), (1.66, 0.42), (2.02, 1.02)), 0.050), (((1.26, -0.42), (1.66, -0.40), (2.10, 0.08)), 0.040)):
            q = np.linspace(0, 1, 24)
            line = []
            for x, v in spline(pts, 24):  # 紙の段の、いちばん高い所を つないで のせる
                az, h = s * x * r / 0.64, y + v * r
                line.append(np.array((math.sin(az), 0, math.cos(az))) * (env_u(h) + 0.026) + (0, h, 0))
            put("Head", "Ink", tube("kuma", O, line, w * np.interp(q, [0, 0.10, 0.40, 1], [0.30, 0.90, 1.0, 0.06]), mats["Felt"], INK, nv=9, flat=0.26, up=(s * 0.75, 0, 0.66)))


def make_head():
    bone("Body", (0, 0.50, 0))
    bone("Rim", (0, RIM, 0))
    bone("Head", (0, 1.045, -0.60))  # 口の おくの ちょうつがい
    up = paper("up", env_u, 1.045, 1.865, 9, lambda y: mix(HOT, RED, clamp((y - 1.03) / 0.30)) if y < 1.4 else mix(RED, DEEP, clamp((y - 1.5) / 0.6)), seg=84, dent=0.013)
    tree = bvh_of([up])
    put("Head", "Leather", up)
    frame("Head", 1.845, 0.115, 0.385, 1)
    put("Head", "Shiny", tube("handle", O, spline([(-0.235, 1.95, 0), (-0.215, 2.05, 0), (0, 2.125, 0), (0.215, 2.05, 0), (0.235, 1.95, 0)], 28), 0.026, mats["Felt"], BLACK, nv=12))
    put("Head", "Gold", ball("knob", O, (0, 2.135, 0), (0.052, 0.050, 0.052), mats["Felt"], GOLD, 14, 8))
    make_eye(tree)

    # 口のふち・歯・中の炎
    lip = srgb(0x5E0A12)
    ring("Head", "Shiny", 0.622, 1.043, 0.020, lip, 64)
    ring("Rim", "Shiny", 0.622, RIM + 0.002, 0.020, lip, 64)
    teeth("Head", 0.606, 1.043, -1, [((i - 5) * 16.5, 0.075 + (0.115 if i % 2 else 0.070) * math.cos((i - 5) * 16.5 * D) ** 0.7, 0.078) for i in range(11)])
    teeth("Rim", 0.606, RIM, 1, [(az, 0.055 + 0.050 * math.cos(az * D), 0.062) for az in (-74, -58, -41, -24, -7, 48, 63, 78)])
    y0 = 1.045
    bone("Dome", pivots["Head"])
    put("Dome", "Throat", lathe("dome", O, [(0.612, y0), (0.585, y0 + 0.05), (0.50, y0 + 0.115), (0.34, y0 + 0.165), (0.17, y0 + 0.185), (0, y0 + 0.19)], 48, mats["Felt"], RED))
    paint(parts[("Dome", "Throat")][0], lambda p: mix(srgb(0xF07A12), srgb(0xA81C08), clamp(math.hypot(p[0], p[2]) / 0.60)))
    bone("Bowl", pivots["Rim"])
    put("Bowl", "Throat", lathe("bowl", O, [(0.612, RIM), (0.57, RIM - 0.045), (0.45, RIM - 0.085), (0.25, RIM - 0.105), (0, RIM - 0.11)], 48, mats["Felt"], RED))
    paint(parts[("Bowl", "Throat")][0], lambda p: mix(srgb(0xF58A14), srgb(0xB02408), clamp(math.hypot(p[0], p[2]) / 0.58)))
    for o, want in ((parts[("Dome", "Throat")][0], -1), (parts[("Bowl", "Throat")][0], 1)):  # 口の中を向ける
        if sum(g(f.normal)[1] for f in o.data.polygons) * want < 0:
            o.data.flip_normals()
    bone("Fire", (0, RIM - 0.10, -0.04))  # 炎そのものは ゲーム側で えがく
    # やぶれと つぎはぎ
    step = 0.82 / 9
    tear("Head", tree, 63, 1.045 + step * 3.05, 0.085, 0.078, 1.045 + step * 3, 4)
    tear("Head", tree, 204, 1.045 + step * 5.9, 0.110, 0.070, 1.045 + step * 6, 9)
    patch("Head", tree, 152, 1.270, 0.110, 0.095, 0.12, srgb(0xF2B45A), NAVY_D, 1)
    patch("Head", tree, -98, 1.560, 0.090, 0.080, -0.22, srgb(0xF7D9A0), NAVY_D, 2)
    patch("Head", tree, -33, 1.140, 0.066, 0.050, 0.14, srgb(0xF2B45A), NAVY_D, 3)

    # ねじりはちまき
    n, turns = 132, 12
    for k, c in ((0, CREAM), (math.pi, NAVY)):
        path = []
        for i in range(n):
            a = i / n * 2 * math.pi
            y = 1.752 - 0.018 * math.cos(a)
            q = around(tree, a / D, y, 0.022)
            d = np.array((math.sin(a), 0, math.cos(a)))
            t = a * turns + k
            path.append(q + (d * math.cos(t) + np.array((0, 1, 0)) * math.sin(t)) * 0.025)
        put("Head", "Cotton", tube("twist", O, path, 0.036, mats["Felt"], c, nv=7, close=True))
    k = around(tree, 27, 1.742, 0.065)
    put("Head", "Cotton", ball("knot", O, k, (0.062, 0.056, 0.050), mats["Felt"], CREAM, 18, 12))
    for s, tip in ((-1, (-0.085, 0.175, 0.05)), (1, (0.165, 0.125, 0.02))):
        q = np.linspace(0, 1, 12)
        o = tube("end", O, spline([k, k + np.array(tip) * 0.5 + (0, 0.02, 0.03), k + tip], 12), np.interp(q, [0, 0.3, 0.85, 1], [0.028, 0.044, 0.062, 0.050]), mats["Felt"], CREAM, nv=12, flat=0.36)
        end = np.linalg.norm(tip)
        put("Head", "Cotton", paint(o, lambda p, e=end: NAVY if 0.62 < np.linalg.norm(p - k) / e < 0.82 else CREAM))
    # 紙の やぶれに はった ばんそうこう
    for s in (-1, 1):
        vs = []
        for u in np.linspace(-1, 1, 11):
            for w in np.linspace(-1, 1, 5):
                x, y = u * 0.115, w * 0.030
                x, y = (x - s * y) * 0.707, (s * x + y) * 0.707
                a, q = (-62 + x / 0.61 / D) * D, env_u(1.27 + y) + 0.031 + 0.005 * (s > 0)
                vs.append((math.sin(a) * q, 1.27 + y, math.cos(a) * q))
        o = outward(new_object("patch", vs, grid_faces(11, 5), mats["Felt"]))
        if sum((np.array(g(p.normal)) * (math.sin(-62 * D), 0, math.cos(-62 * D))).sum() for p in o.data.polygons) < 0:
            o.data.flip_normals()
        box_uv(o, FELT_SIZE)
        put("Head", "Cotton", paint(o, CREAM))
    frame("Body", 0.500, 0.110, 0.385, 1)


def make_low():
    """下の胴。底が原点。はっぴも いっしょに のびちぢみする"""
    low = paper("low", env_l, 0, LONG, 7, lambda y: mix(DEEP, mix(RED, HOT, clamp((y - 0.28) / 0.14)), clamp(y / 0.16 + 0.15)), seg=84, dent=0.011)
    tree = bvh_of([low])
    put("Low", "Leather", low)
    brush("Low", "Ink", "祭", 0.350, lambda x, y: around(tree, -14 + x / 0.60 / D, 0.205 + y, 0.010), INK, cuts=20)
    # はっぴ
    top, hem, edge = LONG - 0.035, -0.075, 47

    def cloth(az, y, out=0.0):
        t = (top - y) / (top - hem)
        r = 0.668 - 0.050 * t ** 2 + t * (0.020 * math.cos(az * D * 9 + 0.8 * math.sin(az * D * 2)) + 0.010 * math.sin(az * D * 17 + 5 * t)) + 0.007 * math.sin(math.pi * t) * math.sin(az * D * 6 + 11 * t) + out
        return np.array((math.sin(az * D) * r, y, math.cos(az * D) * r))
    nu, nv = 84, 8
    vs = [cloth(edge + (360 - 2 * edge) * i / (nu - 1), top + (hem - top) * j / (nv - 1)) for i in range(nu) for j in range(nv)]
    o = new_object("happi", vs, grid_faces(nu, nv), mats["Felt"])
    s = o.modifiers.new("t", "SOLIDIFY")
    s.thickness, s.offset = 0.018, 0
    apply_modifiers(o)
    outward(o)
    o.data.shade_smooth()
    box_uv(o, FELT_SIZE)
    put("Low", "Cotton", paint(o, lambda p: mix(NAVY_D, NAVY, clamp((math.hypot(p[0], p[2]) - 0.668 + 0.050 * ((top - p[1]) / (top - hem)) ** 2) / 0.036 + 0.62))))
    # すその 白い山形
    n = 17
    w = (360 - 2 * edge - 8) / n
    for i in range(n):
        a0 = edge + 4 + w * i
        vs, fs, m = [], [], 5
        for j in range(m + 1):
            for q in range(j + 1):
                t = j / m
                vs.append(cloth(a0 + w * (0.5 - t / 2 + (q / j if j else 0) * t), hem + 0.012 + 0.125 * (1 - t), 0.0125))
        at = lambda j, q: j * (j + 1) // 2 + q
        for j in range(m):
            for q in range(j + 1):
                fs.append((at(j, q), at(j + 1, q), at(j + 1, q + 1)))
                if q < j:
                    fs.append((at(j, q), at(j + 1, q + 1), at(j, q + 1)))
        o = new_object("peak", vs, fs, mats["Felt"])
        d = np.array((math.sin((a0 + w / 2) * D), 0, math.cos((a0 + w / 2) * D)))
        if sum((np.array(g(p.normal)) * d).sum() for p in o.data.polygons) < 0:
            o.data.flip_normals()
        box_uv(o, FELT_SIZE)
        put("Low", "Cotton", paint(o, CREAM))
    # せなかの まん中の ぬい目と、そでの付け根、あて布
    for az in (150, 210):
        put("Low", "Cotton", *stitches([cloth(az, y, 0.011) for y in np.linspace(hem + 0.14, top - 0.03, 12)], 0.028, 0.022, 0.0055, CREAM))
    put("Low", "Cotton", *stitches([cloth(a, hem + 0.010, 0.013) for a in np.linspace(edge + 6, 354 - edge, 90)], 0.030, 0.026, 0.0050, NAVY))
    vs = [cloth(112 + (u + 0.12 * v) * 8.5, 0.215 + (v - 0.10 * u) * 0.075, 0.014) for u in np.linspace(-1, 1, 7) for v in np.linspace(-1, 1, 5)]
    put("Low", "Cotton", paint(outside(new_object("patch", vs, grid_faces(7, 5), mats["Felt"])), srgb(0x5A78C8)))
    put("Low", "Cotton", *stitches([cloth(112 + (u + 0.12 * v) * 7.6, 0.215 + (v - 0.10 * u) * 0.066, 0.017) for u, v in [(-1, t) for t in np.linspace(-1, 1, 5)] + [(t, 1) for t in np.linspace(-1, 1, 5)] + [(1, -t) for t in np.linspace(-1, 1, 5)] + [(-t, -1) for t in np.linspace(-1, 1, 5)]], 0.024, 0.020, 0.0050, CREAM))
    # えり
    for s in (-1, 1):
        d = (s * math.sin(edge * D), 0, math.cos(edge * D))
        put("Low", "Cotton", tube("collar", O, [cloth(s * edge, y, 0.004) for y in np.linspace(hem - 0.004, top + 0.012, 14)], 0.050, mats["Felt"], CREAM, nv=12, flat=0.36, up=d))
        for q in (-3.0, 3.0):  # えりの 2 本線
            put("Low", "Cotton", tube("line", O, [cloth(s * edge + q, y, 0.017) for y in np.linspace(hem + 0.004, top, 14)], 0.0065, mats["Felt"], NAVY_D, nv=5, flat=0.5, up=d))
        for i, c in enumerate("まつり"):
            brush("Low", "Cotton", c, 0.078, lambda x, v, i=i, s=s: cloth(s * edge + x / 0.66 / D, 0.285 - 0.115 * i + v, 0.0245), RED, font="ToppanBunkyuMidashiMinchoStdN-ExtraBold.otf", cuts=2)
        put("Low", "Cotton", *stitches([cloth(s * (edge + 7.5), y, 0.011) for y in np.linspace(hem + 0.13, top - 0.03, 14)], 0.028, 0.022, 0.0055, CREAM))
    put("Low", "Cotton", tube("collar", O, [cloth(a, top - 0.006, 0.004) for a in np.linspace(edge, 360 - edge, 60)], 0.020, mats["Felt"], CREAM, nv=10, flat=1.9, up=(0, 1, 0)))
    # 背中の 丸に「祭」
    disc = [cloth(180, 0.175, 0.0125)]
    vs = [(0, 0)] + [(math.sin(a) * r, math.cos(a) * r) for r in (0.05, 0.10, 0.15) for a in np.linspace(0, 2 * math.pi, 36, endpoint=False)]
    on_back = lambda out: lambda x, y: cloth(180 + x / 0.65 / D, 0.175 + y, out)
    fs = [(0, 1 + i, 1 + (i + 1) % 36) for i in range(36)] + [(1 + k * 36 + i, 1 + (k + 1) * 36 + i, 1 + (k + 1) * 36 + (i + 1) % 36, 1 + k * 36 + (i + 1) % 36) for k in range(2) for i in range(36)]
    o = new_object("disc", [on_back(0.013)(*v) for v in vs], fs, mats["Felt"])
    if sum(g(p.normal)[2] for p in o.data.polygons) > 0:
        o.data.flip_normals()
    box_uv(o, FELT_SIZE)
    put("Low", "Cotton", paint(o, CREAM))
    brush("Low", "Cotton", "祭", 0.225, on_back(0.018), RED)


def make_limbs():
    # 舌 (上へのびた 1 本。+z がうら)
    L = 0.86
    ts = np.linspace(0, 1, 32)
    o = tube("tongue", O, [(0, t * L, 0) for t in ts], [0.128 * (1 - 0.10 * t) * (1 - max(0, (t - 0.80) / 0.20) ** 2.4) ** 0.5 + 0.003 for t in ts], mats["Felt"], RED, nv=18, flat=0.30)
    reshape(o, lambda p: p + (0, 0, 0.022 * math.exp(-(p[0] / 0.028) ** 2) * (p[2] < 0) * clamp((L - p[1]) / 0.15)))
    put("Tongue", "Skin", paint(o, lambda p: mix(srgb(0xF0587A), srgb(0xB02048), 0.75 * math.exp(-(p[0] / 0.024) ** 2) * (p[2] < 0) + 0.30 * clamp(1 - p[1] / 0.3))))

    # うで・そで
    ts = np.linspace(0, 1, 26)
    put("Arm", "Skin", tube("arm", O, [(0, t * 0.60, 0) for t in ts], np.interp(ts, [0, 0.5, 0.75, 1], [0.078, 0.074, 0.070, 0.056]), mats["Felt"], SKIN, nv=16))
    prof = [(0.0, -0.04), (0.105, -0.03), (0.135, 0.06), (0.165, 0.18), (0.190, 0.305), (0.180, 0.312), (0.165, 0.290), (0.120, 0.24), (0.0, 0.22)]
    o = lathe("sleeve", O, prof, 28, mats["Felt"], NAVY, closed=True)
    reshape(o, lambda p: p * ((lambda k: (k, 1, k))(1 + 0.07 * math.sin(3 * math.atan2(p[0], p[2]) + 26 * p[1]) * clamp((p[1] - 0.02) / 0.08) * clamp((0.25 - p[1]) / 0.05))))  # しわ
    put("Sleeve", "Cotton", paint(o, lambda p: NAVY_D if math.hypot(p[0], p[2]) < 0.05 + 0.4 * (p[1] - 0.03) and p[1] > 0.2 else NAVY))
    ring("Sleeve", "Cotton", 0.186, 0.285, 0.013, CREAM, 30, flat=2.2)
    ring("Sleeve", "Cotton", 0.176, 0.232, 0.006, CREAM, 30, flat=1.6)

    put("Sleeve", "Cotton", *stitches([(math.sin(a) * 0.192, 0.262, math.cos(a) * 0.192) for a in np.linspace(0, 2 * math.pi, 33)], 0.026, 0.022, 0.0050, CREAM))

    # ひらいた手
    def finger(bn, path, r):
        q = np.linspace(0, 1, 10)
        put(bn, "Skin", tube("finger", O, spline(path, 10), r * np.sqrt(np.clip(1 - np.maximum(0, (q - 0.72) / 0.28) ** 2, 0, 1)) + 0.002, mats["Felt"], SKIN, nv=8))
    put("Hand", "Skin", ball("palm", O, (0, 0.090, 0), (0.092, 0.108, 0.056), mats["Felt"], SKIN, 24, 16))
    for i, (a, h) in enumerate(((-34, 0.150), (-11, 0.175), (12, 0.170), (34, 0.140))):
        d = np.array((math.sin(a * D), math.cos(a * D), 0))
        c = np.array((0, 0.10, 0)) + d * 0.045
        finger("Hand", [c, c + d * h * 0.55, c + d * h + (0, 0, 0.045)], 0.034)
        put("Hand", "Shiny", ball("nail", O, c + d * (h - 0.004) + (0, 0.002, 0.018), (0.019, 0.022, 0.012), mats["Felt"], srgb(0xF7D3BC), 10, 6))
    finger("Hand", [(0.045, 0.060, 0.01), (0.125, 0.085, 0.03), (0.165, 0.150, 0.045)], 0.035)

    # うちわを にぎった手
    d = unit(np.array((0.62, 0.78, 0)))
    e = np.array((d[1], -d[0], 0))
    c = np.array((0.0, 0.095, 0.0))
    put("Grip", "Skin", ball("fist", O, c - e * 0.012 + (0, 0, -0.02), (0.090, 0.096, 0.070), mats["Felt"], SKIN, 24, 16))
    for i in range(4):
        k = c + d * (0.075 - 0.050 * i) + (0, 0, 0.030)
        finger("Grip", [k + e * 0.075 + (0, 0, -0.01), k + e * 0.055 + (0, 0, 0.042), k + (0, 0, 0.058), k - e * 0.050 + (0, 0, 0.040), k - e * 0.066 + (0, 0, 0.012)], 0.030)
    finger("Grip", [c + e * 0.05 + (0, 0, -0.01), c + e * 0.015 + d * 0.10 + (0, 0, 0.03), c - e * 0.045 + d * 0.105 + (0, 0, 0.058)], 0.031)
    q = c + (0, 0, 0.034)
    put("Grip", "Wood", tube("stick", O, [q - d * 0.17, q + d * 0.235], [0.021, 0.018], mats["Felt"], WOOD, nv=12))
    f = q + d * 0.50
    m = facing(f, (0, 0, 1), up=d)
    turn = lambda v: m(np.asarray(v, float)[:, [0, 2, 1]] * (1.06, 1, 1))
    put("Grip", "Paper", lathe("fan", turn, [(0, -0.011), (0.09, -0.011), (0.18, -0.011), (0.25, -0.010), (0.290, 0), (0.25, 0.010), (0.18, 0.011), (0.09, 0.011), (0, 0.011)], 40, mats["Felt"], CREAM, closed=True))
    paint(parts[("Grip", "Paper")][-1], lambda p: mix(CREAM, srgb(0xE2B877), 0.9 * clamp(np.linalg.norm(p - f) / 0.30 - 0.55 + 0.4 * speckle(p, 7))))
    for way in (1, -1):  # 紙の下の 竹の骨
        for a in np.linspace(-0.98, 0.98, 11):
            e2, k2 = np.array((math.sin(a), math.cos(a))), []
            for t in np.linspace(0.06, 1, 6):
                u = np.array((0, -0.285)) + e2 * 0.565 * t * math.cos(a)
                k2.append((u[0] * 1.03, u[1], way * (0.0112 - 0.0085 * clamp((np.linalg.norm(u) - 0.20) / 0.09))))
            put("Grip", "Paper", tube("rib", m, k2, 0.0042, mats["Felt"], srgb(0xCFA468), nv=5))
    put("Grip", "Shiny", tube("edge", m, [(math.sin(a) * 0.307, math.cos(a) * 0.290, 0) for a in np.linspace(0, 2 * math.pi, 44, endpoint=False)], 0.016, mats["Felt"], RED, nv=8, close=True))
    for way in (1, -1):
        m = facing(f, (0, 0, way), up=d)
        for s, y in (("大", 0.122), ("入", -0.112)):
            brush("Grip", "Ink", s, 0.265, lambda x, v, m=m, y=y: m([(x, v + y, 0.0172)])[0], RED, cuts=1, fat=0.022)


def make_leg():
    """下駄をはいた 1 本足"""
    bone("Leg", (0, 0.52, 0))
    f = bone("Foot", (0, 0.20, 0))
    ts = np.linspace(0, 1, 12)
    put("Leg", "Skin", tube("leg", O, [(0, 0.54 - 0.35 * t, 0) for t in ts], np.interp(ts, [0, 0.45, 0.8, 1], [0.105, 0.108, 0.078, 0.082]), mats["Felt"], SKIN, nv=22))
    put("Leg", "Cotton", lathe("momohiki", O, [(0, 0.55), (0.150, 0.55), (0.160, 0.46), (0.155, 0.385), (0.140, 0.375), (0.10, 0.385), (0, 0.39)], 36, mats["Felt"], NAVY, closed=True))
    ring("Leg", "Cotton", 0.156, 0.388, 0.012, CREAM, 30, flat=1.8)
    o = ball("foot", O, (0, 0.196, 0.075), (0.118, 0.080, 0.205), mats["Felt"], SKIN, 24, 14)
    put("Foot", "Skin", reshape(o, lambda p: np.array((p[0] * (1 + 0.25 * clamp((p[2]) / 0.25)), max(p[1], 0.155), p[2]))))
    put("Foot", "Skin", ball("heel", O, (0, 0.215, -0.01), (0.090, 0.075, 0.095), mats["Felt"], SKIN, 16, 10))
    for i, (x, r) in enumerate(((-0.098, 0.050), (-0.022, 0.040), (0.044, 0.037), (0.102, 0.033))):
        put("Foot", "Skin", ball("toe", O, (x, 0.153 + r * 0.85, 0.268 - 0.020 * i), (r, r * 0.9, r * 1.25), mats["Felt"], SKIN, 12, 8))
        put("Foot", "Shiny", ball("nail", O, (x, 0.153 + r * 1.30, 0.268 - 0.020 * i + r * 0.80), (r * 0.52, r * 0.34, r * 0.34), mats["Felt"], srgb(0xF7D3BC), 8, 5))
    put("Foot", "Wood", slab("geta", lambda v: np.asarray(v) + (0, 0.127, 0.060), 0.370, 0.056, 0.640, WOOD, 0.022))
    for z in (-0.115, 0.200):
        put("Foot", "Wood", slab("tooth", lambda v, z=z: np.asarray(v) + (0, 0.052, z), 0.350, 0.104, 0.080, mix(WOOD, (0, 0, 0), 0.25), 0.010))
    for o in parts[("Foot", "Wood")]:
        c0 = tuple(o.data.color_attributes["Color"].data[0].color)[:3]
        paint(o, lambda p, c0=c0: mix(mix(c0, srgb(0xE8B878), 0.6 * clamp(1 - math.hypot(p[0] / 0.14, (p[2] - 0.08) / 0.25)) * (p[1] > 0.13)), srgb(0x3A2412), clamp((0.05 - p[1]) / 0.05) * 0.7))
    for s in (-1, 1):
        put("Foot", "Shiny", tube("strap", O, spline([(-0.058, 0.158, 0.262), (-0.050, 0.225, 0.225), (s * 0.075 - 0.01, 0.268, 0.120), (s * 0.152, 0.205, 0.025), (s * 0.160, 0.150, -0.015)], 20), 0.022, mats["Felt"], RED, nv=10))


# --- 道に出す物 --------------------------------------------------------------

def angry(bn, c, r, s, lid, tilt=0.42, pupil=None):
    """おこった目。s: 左右"""
    c = np.array(c, float)
    put(bn, "Shiny", ball("eye", O, c, r, mats["Felt"], (0.95, 0.97, 1.0), 18, 10))
    put(bn, "Shiny", ball("pupil", O, c + (-s * r * 0.20, -r * 0.16, r * 0.80), (r * 0.40, r * 0.44, r * 0.26), mats["Felt"], pupil or INK, 14, 8))
    put(bn, "Shiny", ball("glint", O, c + (-s * r * 0.20 - r * 0.12, r * 0.06, r * 1.02), r * 0.095, mats["Felt"], (1, 1, 1), 10, 6))
    vs, nu, nv = [], 18, 7
    for i in range(nu):
        for j in range(nv):
            a, q = math.pi * i / (nu - 1), math.pi * (0.05 + 0.60 * j / (nv - 1))
            p = 1.09 * r * np.array((-math.cos(a), math.sin(a) * math.sin(q + 0.22), math.sin(a) * math.cos(q + 0.22)))
            t = s * tilt
            vs.append(c + (p[0] * math.cos(t) - p[1] * math.sin(t), p[0] * math.sin(t) + p[1] * math.cos(t), p[2]))
    o = new_object("lid", vs, grid_faces(nu, nv), mats["Felt"])
    m = o.modifiers.new("t", "SOLIDIFY")
    m.thickness, m.offset = r * 0.09, 0
    apply_modifiers(o)
    outward(o)
    o.data.shade_smooth()
    box_uv(o, FELT_SIZE)
    put(bn, "Skin", paint(o, lid))


def make_drops():
    # さわる ちょうちん (まん中が原点、高さ 0.95)
    env = lambda y: 0.225 + 0.195 * max(0.0, 1 - (y / 0.36) ** 2) ** 0.62
    o = paper("lamp", env, -0.325, 0.325, 7, lambda y: mix(srgb(0xFFF4B8), srgb(0xFFC53A), clamp(abs(y) / 0.36) ** 1.6), amp=0.020, seg=32)
    tree = bvh_of([o])
    put("Lamp", "Skin", o)
    for back in (0, 180):
        brush("Lamp", "Skin", "★", 0.36, lambda x, y, k=back: around(tree, k + x / 0.42 / D, y, 0.008), srgb(0xD8300A), font="ヒラギノ", cuts=9)
    for s in (-1, 1):
        y = s * 0.352
        put("Lamp", "Shiny", lathe("cap", O, [(0, y - 0.035), (0.235, y - 0.035), (0.250, y - 0.018), (0.250, y + 0.018), (0.235, y + 0.035), (0, y + 0.035)], 36, mats["Felt"], BLACK, closed=True))
        ring("Lamp", "Gold", 0.252, y, 0.014, GOLD, 32)
    put("Lamp", "Gold", tube("loop", O, spline([(-0.12, 0.38, 0), (-0.09, 0.465, 0), (0, 0.50, 0), (0.09, 0.465, 0), (0.12, 0.38, 0)], 18), 0.018, mats["Felt"], GOLD, nv=8))
    put("Lamp", "Skin", tube("tassel", O, [(0, -0.37, 0), (0, -0.42, 0), (0, -0.52, 0)], [0.020, 0.034, 0.046], mats["Felt"], RED, nv=12))

    # 地面の青い火 (1 本。ゲーム側で 5 本ならべる)
    ice, blue, dark = srgb(0xD6FBFF), srgb(0x2FA8FF), srgb(0x2A34D8)
    cool = lambda t, p: mix(ice, blue, clamp(t / 0.42)) if t < 0.42 else mix(blue, dark, clamp((t - 0.42) / 0.5))
    o = flame("Wisp", "Skin", np.zeros(3), 0.255, 0.95, cool, (0.05, -0.10), 20, 15, 0.85)
    tree = bvh_of([o])
    for s in (-1, 1):
        e = on(tree, s * 0.090 + 0.05, 0.335, 0.002)
        seat = Seat(e, 0, s * 30)
        put("Wisp", "Shiny", ball("eye", seat, (0, 0, 0), (0.064, 0.036, 0.022), mats["Felt"], INK, 14, 8))
    put("Wisp", "Shiny", tube("mouth", O, [on(tree, 0.05 + x, 0.185 + 0.075 * (x / 0.1) ** 2 + 0.030 * (i % 2), 0.004) for i, x in enumerate(np.linspace(-0.105, 0.105, 9))], 0.014, mats["Felt"], INK, nv=6))

    # ぬりかべ (幅 2.0、高さ 3.6)
    half, rr, k = np.array((0.98, 1.74, 0.46)), 0.20, 13
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=k, use_grid_fill=True)
    me = bpy.data.meshes.new("wall")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("wall", me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mats["Felt"])

    def block(p):
        q = np.sin(p * math.pi / 2) * half
        inner = np.clip(q, -(half - rr), half - rr)
        q = inner + unit(q - inner) * rr
        n = speckle(q, 1.3, 5) * 0.045
        return q * (1 + n * 0.7, 1 + n * 0.2, 1 + n) + (0.05 * math.sin(q[1] * 1.3), 1.80, 0)
    reshape(o, block)
    o.data.shade_smooth()
    box_uv(o, FELT_SIZE)
    stone, stone_d = srgb(0x9C93D8), srgb(0x51459C)
    put("Wall", "Skin", paint(o, lambda p: mix(stone_d, stone, clamp(0.25 + p[1] / 3.4 + 0.30 * speckle(p, 2.2)))))
    tree = bvh_of([o])
    for s in (-1, 1):
        e = on(tree, s * 0.375, 2.62)
        angry("Wall", e + (0, 0, -0.07), 0.295, s, stone_d, 0.36)
        path = [on(tree, s * x, y, 0.13) for x, y in ((0.10, 2.80), (0.36, 2.99), (0.70, 3.12))]
        put("Wall", "Shiny", tube("brow", O, spline(path, 12), 0.105 * np.sin(np.linspace(0.5, 2.9, 12)) + 0.01, mats["Felt"], INK, nv=10, flat=0.6))
        put("Wall", "Skin", ball("foot", O, (s * 0.46, 0.12, 0.34), (0.32, 0.16, 0.34), mats["Felt"], stone_d, 18, 10))
        h = on(tree, s * 0.66, 1.18, 0.05)  # とおせんぼの手
        put("Wall", "Skin", ball("palm", O, h, (0.20, 0.21, 0.13), mats["Felt"], stone, 16, 10))
        for i in range(3):
            a = (i - 1) * 32 * D
            put("Wall", "Skin", tube("finger", O, [h + (math.sin(a) * r, math.cos(a) * r, 0.03) for r in (0.10, 0.22, 0.31, 0.34)], [0.075, 0.080, 0.062, 0.01], mats["Felt"], stone, nv=12))
    mouth = [on(tree, x, 1.86 - 0.20 * (x / 0.5) ** 2, 0.012) for x in np.linspace(-0.52, 0.52, 22)]
    put("Wall", "Shiny", tube("mouth", O, mouth, 0.062 * np.sin(np.linspace(0.35, math.pi - 0.35, 22)) + 0.012, mats["Felt"], INK, nv=9, flat=0.5))
    for x in (-0.28, 0.28):
        q = on(tree, x, 1.80, 0.02)
        put("Wall", "Shiny", tube("fang", O, [q + (0, t * 0.22, 0.02) for t in np.linspace(0, 1, 7)], 0.080 * (1 - np.linspace(0, 1, 7)) ** 0.75 + 0.003, mats["Felt"], TOOTH, nv=12, flat=0.45))
    for pts in (((0.93, 2.05), (0.74, 2.16), (0.80, 1.98), (0.60, 2.02)), ((-0.90, 1.62), (-0.74, 1.72), (-0.72, 1.55), (-0.56, 1.60)), ((-0.10, 0.95), (0.04, 0.78), (-0.06, 0.66), (0.10, 0.48)), ((-0.72, 3.42), (-0.62, 3.26), (-0.72, 3.16))):
        fine = [np.array(p) * (1 - t) + np.array(q) * t for p, q in zip(pts[:-1], pts[1:]) for t in (0, 0.33, 0.66)] + [np.array(pts[-1])]
        put("Wall", "Shiny", tube("crack", O, [on(tree, x, y, 0.001) for x, y in fine], np.linspace(0.026, 0.006, len(fine)), mats["Felt"], srgb(0x2A2160), nv=6, flat=0.5))

    # 火の玉 (まん中が原点)。炎の舌 Lick は ゲーム側で まわりに付ける
    R = 0.47
    body = ball("orb", O, (0, 0, 0), (R, R * 0.96, R), mats["Felt"], blue, 32, 20)
    violet = srgb(0x7A35F0)
    put("Orb", "Skin", paint(body, lambda p: mix(srgb(0xBFEFFF), mix(srgb(0x4B7BFF), violet, clamp((p[1] + 0.1) / 0.5)), clamp(0.42 + p[1] / 0.7 + (0.25 - p[2]) * 0.6))))
    tree = bvh_of([body])
    for s in (-1, 1):
        angry("Orb", on(tree, s * 0.180, 0.120) + (0, 0, -0.03), 0.135, s, srgb(0x4A1CB0), 0.42)
    grin(tree, "Orb", -0.135, 0.250, 0.170, srgb(0x2A1070), teeth=6, lift=0.02)
    flame("Lick", "Skin", (0, 0, 0), 0.20, 0.68, lambda t, p: mix(violet, srgb(0x36B4FF), clamp(t * 1.2)), (0.05, 0), 14, 11)


start()
make_head()
make_low()
make_limbs()
make_leg()
make_drops()
for bn, kind in [k for k in parts if k[0] in ("Lamp", "Wisp", "Wall", "Orb") and k[1] != "Skin"]:  # ゲーム側で材質ごとに取りだせる名前にする
    objs = parts.pop((bn, kind))
    kind = "Gold" if kind == "Gold" else "Shiny"
    put(bn + kind, kind, *objs)
for objs in parts.values():  # 絵を貼らないので、UV は いらない (軽くなる)
    for o in objs:
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
finish({"Head": ("Head", "LidU", "LidD"), "LidU": ("LidU", "Head"), "LidD": ("LidD", "Head"), "Leg": ("Leg", "Body"), "Foot": ("Foot", "Leg")})
