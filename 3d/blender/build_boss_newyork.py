"""かいとう アライグマ (ニューヨークのボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_newyork.py -- src/models/boss_newyork.glb

まるい黄色いタクシーで にげる怪盗。車は うしろ (トランク) が正面 (+z)、アライグマは こちらを ふり向いて立つ。
Arm・Glove・Tail・Cape・Sweat と、道に出す Loot (Jewel は その色のある所)・Can・Crate・Cover (Paint は そのもよう) は、原点を付け根にして置く (骨ではない)。
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_kit import *  # noqa: E402,F403
from boss_kit import mats  # noqa: E402

CAB, CAB_D, BLACK = srgb(0xFFD21C), srgb(0xE89A00), srgb(0x1B1D26)
WHITE, CREAM, STEEL = srgb(0xFBF8EE), srgb(0xF6EFE2), srgb(0xC3CAD3)
FUR, FUR_D, MASK = srgb(0xB6BFCF), srgb(0x747E95), srgb(0x23232E)
RED, RED_D, GOLD, GLASS = srgb(0xD81F36), srgb(0x8E1024), srgb(0xFFD25A), srgb(0x2A4A6A)
RUBY, BLUE, GREEN, PINK = srgb(0xF0284A), srgb(0x2FA8FF), srgb(0x27D07A), srgb(0xFF6FC0)
mix = lambda a, c, t: tuple(np.array(a) * (1 - t) + np.array(c) * t)
clamp = lambda v: min(1.0, max(0.0, v))
tube_, ball_, lathe_ = tube, ball, lathe


# 小さな部品が多いので、面を ひかえめにする
def tube(*a, nv=10, **k):
    return tube_(*a, nv=max(5, round(nv * 0.62)), **k)


def ball(name, seat, pos, scale, mat, color, segs=16, rings=10):
    return ball_(name, seat, pos, scale, mat, color, max(7, round(segs * 0.64)), max(5, round(rings * 0.64)))


def lathe(name, seat, prof, seg, mat, color, **k):
    return lathe_(name, seat, prof, seg if seg <= 8 else max(10, round(seg * 0.66)), mat, color, **k)


def lighten(o, limit, keep=None):
    """面を減らす。keep(点) が 1 の所は、細かいまま のこす"""
    d = o.modifiers.new("d", "DECIMATE")
    d.ratio = min(1, limit / tris(o))
    if keep:
        v = o.vertex_groups.new(name="k")
        for q in o.data.vertices:
            v.add([q.index], 1 - keep(g(q.co)), "REPLACE")
        d.vertex_group, d.vertex_group_factor = "k", 1.0
    apply_modifiers(o)
    return o


def rbox(c, half, n, segs=48, rings=30):
    """角の丸い箱"""
    o = ball("rbox", O, (0, 0, 0), 1, mats["Felt"], CAB, segs, rings)
    return reshape(o, lambda p: np.array(c) + np.array(half) * p * float(np.sum(np.abs(p) ** n)) ** (-1 / n))


def crisp(o, angle=38):
    """切り口の角を、くっきりさせる"""
    o.data.shade_smooth()
    activate_(o)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    apply_modifiers(o)
    return o


def activate_(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def cut(o, tool):
    m = o.modifiers.new("c", "BOOLEAN")
    m.operation, m.object, m.solver = "DIFFERENCE", tool, "EXACT"
    apply_modifiers(o)
    bpy.data.objects.remove(tool)


def hit(tree, p, d, out=0.0):
    """d の向きから見て p にある、表面の点"""
    p, d = np.array(p, float), unit(np.array(d, float))
    q, n, _, _ = tree.ray_cast(b(p + d * 3), b(-d))
    if q is None:
        q, n, _, _ = tree.find_nearest(b(p))
    n = g(n)
    return g(q) + (n if n @ d >= 0 else -n) * out


def patch(tree, d, fn, nu, nv, out, color):
    """表面にはりつく 1 枚。fn(u, v) → だいたいの場所"""
    vs = [hit(tree, fn(u, v), d, out) for u in np.linspace(0, 1, nu) for v in np.linspace(0, 1, nv)]
    o = new_object("patch", vs, grid_faces(nu, nv), mats["Felt"])
    if sum(g(f.normal) @ np.array(d, float) for f in o.data.polygons) < 0:
        o.data.flip_normals()
    box_uv(o, FELT_SIZE)
    return paint(o, color)


def quad(a, c, d, e):
    a, c, d, e = (np.array(p, float) for p in (a, c, d, e))
    return lambda u, v: (a * (1 - u) + c * u) * (1 - v) + (d * (1 - u) + e * u) * v


def rim(fn, n=7):
    t = np.linspace(0, 1, n)[:-1]
    return [fn(q, 0) for q in t] + [fn(1, q) for q in t] + [fn(1 - q, 1) for q in t] + [fn(0, 1 - q) for q in t]


# --- 宝もの -----------------------------------------------------------------

def coin(seat, r):
    o = lathe("coin", seat, [(0, -0.11 * r), (0.95 * r, -0.13 * r), (r, 0), (0.95 * r, 0.13 * r), (0.76 * r, 0.13 * r), (0.72 * r, 0.06 * r), (0, 0.06 * r)], 18, mats["Shiny"], GOLD, closed=True)
    return crisp(o, 50)


def gem(seat, r, color):
    """カットした宝石"""
    o = lathe("gem", seat, [(0, -1.0 * r), (0.98 * r, 0.10 * r), (0.98 * r, 0.20 * r), (0.60 * r, 0.52 * r), (0, 0.52 * r)], 8, mats["Shiny"], color, closed=True)
    o.data.shade_flat()
    return paint(o, lambda p: mix(color, WHITE, clamp(0.12 + 0.5 * speckle(p, 5 / r * 0.12))))


def crown(bn, seat, r, h, n=5):
    seg, vs = n * 8, []
    for i in range(seg):
        a = i / seg * 2 * math.pi
        k = abs(((i / 8) % 1) * 2 - 1)  # とがりの所で 1
        y = h * (0.42 + 0.58 * k ** 1.1)
        for q, z in ((1, 0), (1.03, y * 0.5), (1.12, y), (1.06, y), (0.95, y * 0.5), (0.92, 0)):
            vs.append((math.sin(a) * r * q, z, math.cos(a) * r * q))
    o = outward(new_object("crown", seat(vs), grid_faces(seg, 6, close_u=True, close_v=True), mats["Shiny"]))
    put(bn, "Gold", crisp(paint(o, GOLD), 50))
    put(bn, "Gold", tube("band", seat, [(math.sin(a) * r, h * 0.10, math.cos(a) * r) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], h * 0.10, mats["Shiny"], GOLD, nv=8, close=True))
    for i in range(n):
        a = i / n * 2 * math.pi
        put(bn, "Gold", ball("tip", seat, (math.sin(a) * r * 1.09, h * 1.06, math.cos(a) * r * 1.09), r * 0.13, mats["Shiny"], GOLD, 12, 8))
        put(bn, "Shiny", ball("stone", seat, (math.sin(a) * r * 1.03, h * 0.36, math.cos(a) * r * 1.03), r * 0.125, mats["Shiny"], (RUBY, BLUE)[i % 2], 12, 8))
    put(bn, "Leather", ball("lining", seat, (0, h * 0.10, 0), (r * 0.90, h * 0.50, r * 0.90), mats["Shiny"], RED, 24, 12))


# --- タクシー ---------------------------------------------------------------

WHEELS = [("FL", -1, -0.47), ("FR", 1, -0.47), ("BL", -1, 0.46), ("BR", 1, 0.46)]
HOLE = ((-0.365, 0.365), (0.350, 0.700))  # トランクの口 (x, z)


def liner(vs, nu, nv, to):
    o = new_object("liner", vs, grid_faces(nu, nv), mats["Felt"])
    if sum(g(f.normal) @ (to - g(f.center)) for f in o.data.polygons) < 0:
        o.data.flip_normals()
    box_uv(o, FELT_SIZE)
    put("Body", "Leather", paint(o, srgb(0x7A1830)))


def make_car():
    bone("Body", (0, 0.20, 0))
    lumps = [rbox((0, 0.42, 0), (0.555, 0.235, 0.80), 4.2), rbox((0, 0.655, -0.12), (0.475, 0.265, 0.41), 2.9)]
    for s in (-1, 1):
        for z, r in ((0.47, 0.32), (-0.48, 0.31)):
            lumps.append(ball("fender", O, (s * 0.470, 0.385, z), (0.172, 0.225, r), None, CAB, 24, 16))
        fin = spline([(s * 0.475, 0.585, 0.16), (s * 0.485, 0.650, 0.46), (s * 0.495, 0.690, 0.755)], 10)
        lumps.append(tube("fin", O, fin, np.linspace(0.03, 0.062, 10), None, CAB, nv=14))
    shell = lighten(blend(lumps, 0.021, 6), 4000)
    tree = bvh_of([shell])
    for _, s, z in WHEELS:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.226, depth=0.42, location=b((s * 0.60, 0.205, z)), rotation=(0, math.pi / 2, 0))
        cut(shell, bpy.context.active_object)
    (x0, x1), (z0, z1) = HOLE
    bpy.ops.mesh.primitive_cube_add(size=1, location=b((0, 0.76, (z0 + z1) / 2)))
    box = bpy.context.active_object
    box.scale = (x1 - x0, z1 - z0, 0.76)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    cut(shell, box)
    crisp(shell)
    box_uv(shell, FELT_SIZE)

    def color(p):
        x, y, z = p
        deep = np.linalg.norm(g(tree.find_nearest(b(p))[0]) - p) > 0.006
        if deep and any(math.hypot(y - 0.205, z - w) < 0.232 and x * s > 0.3 for _, s, w in WHEELS):
            return BLACK
        if deep:
            return srgb(0x4A1420)
        return mix(BLACK, CAB, clamp((y - 0.215) / 0.012))
    put("Body", "Shiny", paint(shell, color))

    # トランクの内ばり
    top = lambda x, z: hit(tree, (x, 0.6, z), (0, 1, 0))[1] - 0.004
    q = 0.004
    a0, a1, c0, c1 = x0 + q, x1 - q, z0 + q, z1 - q
    walls = [((a0, c0), (a1, c0)), ((a1, c0), (a1, c1)), ((a1, c1), (a0, c1)), ((a0, c1), (a0, c0))]
    mid = np.array((0, 0.5, (z0 + z1) / 2))
    for (xa, za), (xb, zb) in walls:
        vs = [(x, 0.384 + (top(x, z) - 0.384) * v, z) for x, z in ((xa + (xb - xa) * u, za + (zb - za) * u) for u in np.linspace(0, 1, 9)) for v in np.linspace(0, 1, 4)]
        liner(vs, 9, 4, mid)
    liner([(x, 0.385, z) for x in np.linspace(a0, a1, 7) for z in np.linspace(c0, c1, 4)], 7, 4, mid)

    def around(y, out, n=400):
        return [hit(tree, (0, y, 0), (math.sin(a), 0, math.cos(a)), out) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    # 市松の帯
    lo, hi, N = 0.472, 0.568, 92
    ring = np.array(around(0.52, 0))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(ring, -1, 0) - ring, axis=1))])
    ang = lambda q: np.interp(q % 1 * s[-1], s, np.linspace(0, 2 * math.pi, 401))
    spot = lambda q, y, out: hit(tree, (0, y, 0), (math.sin(ang(q)), 0, math.cos(ang(q))), out)
    base = outward(new_object("belt", [spot(i / 184, y, 0.005) for i in range(184) for y in np.linspace(lo, hi, 3)], grid_faces(184, 3, close_u=True), mats["Felt"]))
    if sum(g(f.normal) @ (g(f.center) * (1, 0, 1)) for f in base.data.polygons) < 0:
        base.data.flip_normals()
    box_uv(base, FELT_SIZE)
    put("Body", "Shiny", paint(base, WHITE))
    vs, fs = [], []
    for i in range(N):
        for j in range(2):
            if (i + j) % 2:
                k = len(vs)
                y0 = lo + (hi - lo) * j / 2
                vs += [spot((i + u) / N, y0 + v * (hi - lo) / 2, 0.009) for u in (0, 0.5, 1) for v in (0, 1)]
                fs += [(k, k + 2, k + 3, k + 1), (k + 2, k + 4, k + 5, k + 3)]
    o = new_object("check", vs, fs, mats["Felt"])
    if sum(g(f.normal) @ (g(f.center) * (1, 0, 1)) for f in o.data.polygons) < 0:
        o.data.flip_normals()
    box_uv(o, FELT_SIZE)
    put("Body", "Shiny", paint(o, BLACK))

    # まど
    for s in (-1, 1):
        for f in (quad((s * 0.4, 0.690, -0.095), (s * 0.4, 0.690, 0.165), (s * 0.4, 0.835, -0.095), (s * 0.4, 0.835, 0.090)),
                  quad((s * 0.4, 0.690, -0.415), (s * 0.4, 0.690, -0.145), (s * 0.4, 0.835, -0.320), (s * 0.4, 0.835, -0.145))):
            put("Body", "Shiny", patch(tree, (s, 0, 0), f, 10, 8, 0.006, lambda p: mix(GLASS, srgb(0x9FD0EE), clamp(1 - abs((p[2] + 0.12) - (p[1] - 0.76) * 0.7) / 0.05) * 0.0 + clamp((p[1] - 0.69) / 0.3))))
            put("Body", "Steel", tube("frame", O, [hit(tree, q, (s, 0, 0), 0.006) for q in rim(f)], 0.011, mats["Shiny"], STEEL, nv=7, close=True))
        # とびらの線と取っ手
        door = spline([(s * 0.5, 0.665, -0.135), (s * 0.5, 0.50, -0.135), (s * 0.5, 0.30, -0.135), (s * 0.5, 0.245, -0.10), (s * 0.5, 0.245, 0.08), (s * 0.5, 0.34, 0.165), (s * 0.5, 0.50, 0.185), (s * 0.5, 0.665, 0.180)], 40)
        put("Body", "Leather", tube("door", O, [hit(tree, q, (s, 0, 0), 0.0) for q in door], 0.0065, mats["Shiny"], CAB_D, nv=6))
        put("Body", "Steel", tube("handle", O, [hit(tree, (s * 0.5, 0.605, z), (s, 0, 0), 0.016) for z in (-0.085, -0.045, 0.0)], [0.012, 0.017, 0.012], mats["Shiny"], STEEL, nv=10))
    for d, zz in ((-1, -0.4), (1, 0.2)):
        f = quad((-0.350, 0.695, zz), (0.350, 0.695, zz), (-0.285, 0.835, zz), (0.285, 0.835, zz))
        put("Body", "Shiny", patch(tree, (0, 0, d), f, 16, 8, 0.006, lambda p: mix(GLASS, srgb(0x9FD0EE), clamp((p[1] - 0.69) / 0.3))))
        put("Body", "Steel", tube("frame", O, [hit(tree, q, (0, 0, d), 0.006) for q in rim(f)], 0.011, mats["Shiny"], STEEL, nv=7, close=True))
        # バンパー
        path = [hit(tree, (0, 0.265, 0), (math.sin(a), 0, d * math.cos(a)), 0.030) for a in np.linspace(-0.62, 0.62, 24)]
        put("Body", "Steel", tube("bumper", O, path, 0.040 * np.minimum(1, np.sin(np.linspace(0.12, math.pi - 0.12, 24)) * 4), mats["Shiny"], STEEL, nv=14))
        for x in (-0.22, 0.22):
            put("Body", "Steel", ball("guard", O, hit(tree, (x, 0.275, 0), (0, 0, d), 0.045), (0.030, 0.066, 0.040), mats["Shiny"], STEEL, 14, 10))
    # テールランプ (大きな丸)
    for s in (-1, 1):
        for y, r, c in ((0.400, 0.066, RUBY),):
            p = hit(tree, (s * 0.445, y, 0), (0, 0, 1), 0)
            put("Body", "Steel", tube("bezel", O, [p + (math.sin(a) * r * 1.06, math.cos(a) * r * 1.06, 0.014) for a in np.linspace(0, 2 * math.pi, 36, endpoint=False)], 0.017, mats["Shiny"], STEEL, nv=9, close=True))
            put("Body", "Shiny", ball("lamp", O, p, (r, r, 0.048), mats["Shiny"], c, 24, 14))
            put("Body", "Shiny", ball("shine", O, p + (0, 0, 0.030), (r * 0.46, r * 0.46, 0.028), mats["Shiny"], srgb(0xFFB0A0), 16, 10))
        p = hit(tree, (s * 0.495, 0.690, 0), (0, 0, 1), 0)
        put("Body", "Shiny", ball("finlamp", O, p, (0.034, 0.036, 0.036), mats["Shiny"], srgb(0xFF6A2A), 14, 10))
        # 前のライト
        p = hit(tree, (s * 0.400, 0.400, 0), (0, 0, -1), 0)
        put("Body", "Steel", ball("ring", O, p, (0.098, 0.098, 0.034), mats["Shiny"], STEEL, 24, 12))
        put("Body", "Shiny", ball("light", O, p - (0, 0, 0.016), (0.078, 0.078, 0.040), mats["Shiny"], srgb(0xFFF3C0), 24, 12))
    for i in range(4):
        y = 0.330 + 0.037 * i
        put("Body", "Steel", tube("grille", O, [hit(tree, (x, y, 0), (0, 0, -1), 0.008) for x in np.linspace(-0.24, 0.24, 12)], 0.012, mats["Shiny"], STEEL, nv=8))
    # ナンバー
    p = hit(tree, (0, 0.392, 0), (0, 0, 1), 0.012)
    m = facing(p, (0, 0.06, 1))
    put("Body", "Shiny", slab("plate", m, 0.330, 0.128, 0.024, BLACK), slab("plate2", m, 0.308, 0.106, 0.031, WHITE), text("にげろ！", m, 0.076, 0.0175, RED))
    # はいき管
    put("Body", "Steel", tube("pipe", O, [(-0.30, 0.175, 0.55), (-0.30, 0.175, 0.86), (-0.30, 0.175, 0.875), (-0.30, 0.175, 0.80)], [0.036, 0.040, 0.028, 0.026], mats["Shiny"], STEEL, nv=18))

    # トランクの ふた。内がわは赤い布ばり
    t = bone("Trunk", (0, 0.660, z0 - 0.010))
    bx = (x1 - x0) / 2 + 0.015

    def lid(q):  # q: (横 -1〜1, 高さ 0〜1, うしろへの厚み)
        x, y, d = q
        return np.array((x * bx * (1 - 0.10 * y ** 3), y * 0.300, -0.045 * y + d - 0.030 * y * y - 0.020 * x * x)) + t
    corner = lambda u, v: (max(-1, min(1, u)), v)
    for d, col, kind, k in ((0.0, CAB, "Shiny", 1.0), (0.026, RED, "Leather", 0.88)):
        o = rbox((0, 0, 0), (1, 1, 1), 7, 30, 18)
        reshape(o, lambda p, d=d, k=k: lid((p[0] * k, 0.5 + p[1] * 0.5 * k, d + p[2] * 0.019)))
        put("Trunk", kind, paint(o, col))
    for x in (-0.55, 0, 0.55):
        for y in (0.30, 0.68):
            put("Trunk", "Gold", ball("stud", O, lid((x + (0.27 if y > 0.5 and x < 0.5 else 0), y, 0.046)), (0.013, 0.013, 0.008), mats["Shiny"], GOLD, 10, 6))

    # 屋根の行灯
    c = np.array((0, 1.008, 0.105))
    put("Body", "Leather", slab("foot", lambda v: np.asarray(v) + (0, 0.922, 0.105), 0.42, 0.05, 0.13, BLACK, 0.015))
    put("Body", "Shiny", slab("sign", lambda v: np.asarray(v) * (1, 1, 1) + c, 0.44, 0.145, 0.115, srgb(0xFFF6D0), 0.035, seg=5))
    for d in (1, -1):
        put("Body", "Shiny", text("TAXI", facing(c + (0, 0, d * 0.0580), (0, 0, d)), 0.118, 0.002, BLACK))

    # 車輪
    for k, s, z in WHEELS:
        w = bone("Wheel" + k, (s * 0.492, 0.200, z))
        at = lambda v, w=w, s=s: np.asarray(v, float)[:, [1, 0, 2]] * (s, 1, 1) + w
        o = lathe("tyre", at, [(0.0, -0.085), (0.150, -0.085), (0.188, -0.070), (0.200, -0.040), (0.200, 0.040), (0.188, 0.070), (0.160, 0.082), (0.150, 0.080), (0.146, 0.060), (0.0, 0.055)], 40, mats["Shiny"], BLACK, closed=True)
        put("Wheel" + k, "Leather", outward(o))
        put("Wheel" + k, "Shiny", outward(lathe("white", at, [(0.140, 0.055), (0.146, 0.086), (0.172, 0.086), (0.178, 0.070)], 40, mats["Shiny"], WHITE, closed=True)))
        put("Wheel" + k, "Steel", outward(lathe("cap", at, [(0.140, 0.050), (0.135, 0.074), (0.105, 0.068), (0.080, 0.090), (0.035, 0.104), (0.0, 0.106)], 32, mats["Shiny"], STEEL, closed=True)))
        for i in range(5):
            a = i / 5 * 2 * math.pi
            put("Wheel" + k, "Shiny", ball("dot", O, w + (s * 0.076, math.cos(a) * 0.107, math.sin(a) * 0.107), (0.012, 0.019, 0.019), mats["Shiny"], RED, 10, 6))
    return tree


def make_loot(tree):
    """トランクの宝。ひろわれるごとに Spill → Crown → Gems と なくなり、Heap は しずんでいく"""
    r = np.random.default_rng(5)
    h = bone("Heap", (0, 0.42, 0.525))
    c, half = np.array((0, 0.52, 0.525)), np.array((0.335, 0.190, 0.155))
    mound = reshape(ball("mound", O, (0, 0, 0), 1, mats["Shiny"], CAB_D, 36, 20), lambda p: c + half * p * (1 + 0.05 * speckle(p, 5)))
    put("Heap", "Gold", paint(mound, srgb(0xD98E10)))
    for i in range(19):
        q = unit(np.array((r.uniform(-1, 1), r.uniform(0.25, 1.1), r.uniform(-0.8, 1))))
        p = c + half * q
        n = unit(q / half * 0.2 + r.normal(size=3) * 0.35)
        m = facing(p, n, up=unit(r.normal(size=3)))
        put("Heap", "Gold", coin(lambda v, m=m: m(np.asarray(v)[:, [0, 2, 1]] * (1, -1, 1)), 0.047))
    bone("Crown", (-0.150, 0.690, 0.560))
    crown("Crown", Seat((-0.150, 0.675, 0.565), back=-16, roll=14), 0.105, 0.135)
    bone("Gems", (0.150, 0.690, 0.560))
    for p, s, col, back, roll in (((0.135, 0.770, 0.575), 0.100, BLUE, -58, -10), ((0.275, 0.690, 0.570), 0.066, RUBY, -50, -30), ((0.015, 0.730, 0.625), 0.058, GREEN, -62, 12)):
        put("Gems", "Shiny", gem(Seat(p, back=back, roll=roll), s, col))
    # ふちから たれる真珠の首かざりと、こぼれそうな金貨
    bone("Spill", (0.10, 0.62, 0.72))
    path = spline([(-0.03, 0.690, 0.640), (0.02, 0.665, 0.705), (0.05, 0.600, 0.82), (0.11, 0.515, 0.84), (0.19, 0.500, 0.84), (0.245, 0.590, 0.82), (0.260, 0.665, 0.705), (0.24, 0.680, 0.640)], 21)
    for i, p in enumerate(path):
        if p[2] > 0.74:
            p = hit(tree, p, (0, 0.45, 1), 0.020)
        put("Spill", "Shiny", ball("pearl", O, p, 0.0205, mats["Shiny"], WHITE, 11, 7))
    for x, a in ((-0.20, 14), (-0.09, -20)):
        p = hit(tree, (x, 0.628, 0.742), (0, 0.6, 1), 0.012)
        put("Spill", "Gold", coin(Seat(p, back=-38, roll=a), 0.052))


# --- アライグマ -------------------------------------------------------------

EYE_Y, EYE_X, EYE = 1.650, 0.166, 0.128


def make_raccoon():
    bone("Torso", (0, 0.98, -0.10))
    prof = spline([(0.0, 0.965), (0.150, 0.975), (0.215, 1.04), (0.222, 1.12), (0.190, 1.24), (0.135, 1.34), (0.0, 1.40)], 26)
    prof[:, 0] = np.maximum(prof[:, 0], 0)
    torso = reshape(lathe("torso", O, prof, 40, mats["Felt"], BLACK, closed=True), lambda p: p * (1, 1, 0.84) + (0, 0, -0.10))
    tree = bvh_of([torso])
    put("Torso", "Shiny", torso)
    f = lambda u, v: ((u - 0.5) * 2 * (0.012 + 0.115 * v ** 0.8), 1.07 + 0.26 * v, 0)
    put("Torso", "Shiny", patch(tree, (0, 0, 1), f, 10, 12, 0.006, WHITE))
    for s in (-1, 1):
        put("Torso", "Leather", tube("lapel", O, [hit(tree, (s * (0.012 + 0.130 * v ** 0.8), 1.065 + 0.265 * v, 0), (0, 0, 1), 0.008) for v in np.linspace(0, 1, 12)], np.linspace(0.012, 0.034, 12), mats["Shiny"], RED, nv=10, flat=0.45))
        # 足は、行灯を またいで立つ
        put("Torso", "Shiny", tube("leg", O, spline([(s * 0.10, 1.03, -0.10), (s * 0.20, 0.99, -0.08), (s * 0.255, 0.92, -0.06)], 8), np.linspace(0.095, 0.058, 8), mats["Shiny"], BLACK, nv=16))
        put("Torso", "Leather", ball("shoe", O, (s * 0.268, 0.918, -0.020), (0.070, 0.048, 0.115), mats["Shiny"], RED, 22, 14))
        put("Torso", "Shiny", ball("spat", O, (s * 0.262, 0.945, -0.055), (0.062, 0.040, 0.068), mats["Shiny"], WHITE, 18, 10))
        # ちょうネクタイ
        c = np.array((0, 1.325, 0.075))
        put("Torso", "Shiny", tube("bow", O, [c + (s * x, 0, 0.004) for x in (0.0, 0.03, 0.08, 0.120, 0.128)], [0.016, 0.028, 0.056, 0.062, 0.045], mats["Shiny"], RED, nv=16, flat=0.45))
    put("Torso", "Shiny", ball("knot", O, (0, 1.325, 0.082), (0.026, 0.032, 0.026), mats["Shiny"], RED_D, 14, 10))
    for y in (1.040, 1.135, 1.205):
        put("Torso", "Gold", ball("button", O, hit(tree, (0, y, 0), (0, 0, 1), 0.008), (0.016, 0.016, 0.010), mats["Shiny"], GOLD, 12, 8))

    # 頭
    bone("Head", (0, 1.345, -0.09))
    H = np.array((0, 1.610, -0.055))
    lumps = [ball("skull", O, H, (0.390, 0.268, 0.300), None, FUR, 36, 24),
             ball("muzzle", O, (0, 1.500, 0.205), (0.205, 0.118, 0.140), None, FUR, 28, 16),
             ball("snout", O, (0, 1.545, 0.290), (0.090, 0.062, 0.085), None, FUR, 20, 12),
             ball("chin", O, (0, 1.440, 0.06), (0.25, 0.100, 0.20), None, FUR, 24, 14)]
    t = np.linspace(0, 1, 8)
    for s in (-1, 1):
        lumps.append(tube("cheek", O, spline([(s * 0.20, 1.560, -0.01), (s * 0.36, 1.525, -0.02), (s * 0.485, 1.470, -0.05)], 8), 0.165 * (1 - t) ** 0.7 + 0.018, None, FUR, nv=18, flat=0.75))
        lumps.append(tube("ear", O, [np.array((s * 0.300, 1.770, -0.09)) * (1 - q) + np.array((s * 0.415, 1.985, -0.09)) * q for q in t], np.interp(t, [0, 0.5, 0.85, 1], [0.110, 0.098, 0.060, 0.022]), None, FUR, nv=18, flat=0.55))
    head = lighten(blend(lumps, 0.0135, 7), 8500, lambda p: 0.9 if p[2] > 0.02 else 0.0)
    tree = bvh_of([head])

    def coat(p):
        x, y, z = abs(p[0]), p[1], p[2]
        if y > 1.835 and x > 0.26:
            return CREAM if (y - 1.80) + (x - 0.30) * 0.5 > 0.165 else FUR_D
        if z < -0.02 - 0.10 * (x > 0.33):
            return FUR
        # 目のまわりの黒いマスク。外へ たれる
        q = ((x - 0.215) / 0.215, (y - (EYE_Y - 0.004) + 0.30 * max(0, x - 0.20)) / 0.136)
        if q[0] ** 2 + q[1] ** 2 < 1 or (x < 0.12 and abs(y - 1.645) < 0.042 and z > 0):
            return MASK
        if x < 0.030 and y > 1.6:
            return FUR_D
        q = ((x - 0.200) / 0.250, (y - (EYE_Y + 0.040) + 0.22 * max(0, x - 0.20)) / 0.170)
        if q[0] ** 2 + q[1] ** 2 < 1 and y > 1.6:
            return CREAM
        if y < 1.590 - 0.10 * max(0, x - 0.2):
            return CREAM
        return FUR
    k = np.arange(12) + 0.5
    near = np.stack([np.cos(k * 2.4) * np.sqrt(1 - (k / 6 - 1) ** 2), np.sin(k * 2.4) * np.sqrt(1 - (k / 6 - 1) ** 2), k / 6 - 1], 1) * 0.012
    box_uv(head, FELT_SIZE)
    head.data.materials.clear()
    put("Head", "Skin", paint(head, lambda p: tuple(np.mean([coat(p + q) for q in near], 0))))
    for s in (-1, 1):
        put("Head", "Skin", patch(tree, (0, 0, 1), lambda u, v, s=s: (s * (0.330 + 0.062 * v + (u - 0.5) * 0.105 * math.sqrt(max(0.02, 1 - v ** 3))), 1.830 + 0.112 * v, 0), 9, 9, 0.004, MASK))
    put("Head", "Leather", ball("nose", O, hit(tree, (0, 1.556, 0), (0, 0, 1), 0.012), (0.048, 0.036, 0.036), mats["Shiny"], BLACK, 24, 14))
    eyelids(tree, EYE_X, EYE_Y, EYE, FUR_D, BLACK, "Shiny", BLACK, sink=0.24, brow=0.058)
    for n in ("BrowL", "BrowR"):
        for o in parts[(n, "Shiny")]:
            reshape(o, lambda p, c=pivots[n]: c + (p - c) * (0.92, 0.92, 0.92))

    for n in ("LidL", "LidR"):
        lighten(parts[(n, "Shiny")][0], 760)

    # ニヤリの口と、あせった口 (入れかわる)
    bone("Grin", (0, 1.470, 0.25))
    grin(tree, "Grin", 1.452, 0.150, 0.080, BLACK, teeth=6, lift=-0.022, gold=4)
    bone("Oops", hit(tree, (0, 1.465, 0), (0, 0, 1), 0))
    wave = lambda u: 1.450 + 0.012 * math.sin(u * 9.4)
    vs = [hit(tree, (u * 0.115, wave(u) + (v - 0.5) * 0.075 * math.sqrt(max(0, 1 - u * u)), 0), (0, 0, 1), 0.007) for u in np.linspace(-1, 1, 25) for v in np.linspace(0, 1, 6)]
    o = outward(new_object("oops", vs, grid_faces(25, 6), mats["Felt"]))
    if sum(g(f.normal)[2] for f in o.data.polygons) < 0:
        o.data.flip_normals()
    box_uv(o, FELT_SIZE)
    put("Oops", "Shiny", paint(o, WHITE))
    ring = [hit(tree, (u * 0.115, wave(u) + e * 0.0375 * math.sqrt(max(0, 1 - u * u)), 0), (0, 0, 1), 0.010) for e, us in ((1, np.linspace(-1, 1, 22)), (-1, np.linspace(1, -1, 22)[1:-1])) for u in us]
    put("Oops", "Felt", tube("lips", O, ring, 0.013, mats["Felt"], BLACK, nv=7, close=True))
    put("Oops", "Felt", tube("bite", O, [hit(tree, (u * 0.108, wave(u), 0), (0, 0, 1), 0.009) for u in np.linspace(-1, 1, 22)], 0.0065, mats["Felt"], BLACK, nv=6))

    # 片めがねと くさり
    e = pivots["LidR"]
    rr, zz = EYE * 1.20, e[2] + 0.050
    ring = []
    for a in np.linspace(0, 2 * math.pi, 48, endpoint=False):
        x, y = e[0] + math.sin(a) * rr, e[1] + math.cos(a) * rr
        ring.append((x, y, max(zz, hit(tree, (x, y, 0), (0, 0, 1), 0.010)[2])))
    ring = np.array(ring)
    for _ in range(4):
        ring[:, 2] = np.maximum(ring[:, 2], (np.roll(ring[:, 2], 1) + np.roll(ring[:, 2], -1)) / 2)
    put("Head", "Gold", tube("monocle", O, ring, 0.0145, mats["Shiny"], GOLD, nv=10, close=True))
    a = ring[15]
    chain = spline([a, (0.338, 1.572, 0), (0.372, 1.625, 0), (0.378, 1.705, 0), (0.352, 1.775, 0)], 40)
    chain = np.array([hit(tree, p, (0, 0, 1), 0.009) for p in chain])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(chain, axis=0), axis=1))])
    for q in np.linspace(0, far[-1], 15):
        put("Head", "Gold", ball("link", O, [np.interp(q, far, chain[:, k]) for k in range(3)], 0.0100, mats["Shiny"], GOLD, 8, 6))

    # シルクハット
    bone("Hat", (0.015, 1.845, -0.07))
    at = Seat((0.015, 1.838, -0.075), back=5, roll=-9)
    hat = lathe("hat", at, [(0.0, 0.0), (0.262, 0.012), (0.285, 0.034), (0.272, 0.046), (0.196, 0.026), (0.184, 0.050), (0.178, 0.15), (0.190, 0.27), (0.206, 0.325), (0.198, 0.342), (0.0, 0.348)], 52, mats["Shiny"], BLACK, closed=True)
    put("Hat", "Leather", crisp(hat, 50))
    put("Hat", "Shiny", lathe("ribbon", at, [(0.180, 0.034), (0.196, 0.036), (0.192, 0.060), (0.187, 0.095), (0.187, 0.104), (0.176, 0.104)], 52, mats["Shiny"], RED, closed=True))
    put("Hat", "Shiny", gem(Seat(at([(0.0, 0.070, 0.192)])[0], back=-82, roll=0), 0.038, GREEN))


def make_limbs():
    ts = np.linspace(0, 1, 26)
    put("Arm", "Shiny", tube("arm", O, [(0, t * 0.40, 0) for t in ts], np.interp(ts, [0, 0.2, 1], [0.078, 0.066, 0.054]), mats["Shiny"], BLACK, nv=16))
    # 白い手ぶくろ (指は上、親指は +x)
    put("Glove", "Shiny", tube("cuff", O, [(0, y, 0) for y in (-0.050, -0.045, 0.0, 0.012)], [0.060, 0.078, 0.070, 0.050], mats["Shiny"], WHITE, nv=22))
    fist = [ball("palm", O, (0, 0.085, 0), (0.088, 0.088, 0.056), None, WHITE, 20, 14)]
    for a, L in ((-24, 0.105), (0, 0.120), (24, 0.105)):
        d = np.array((math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
        fist.append(tube("finger", O, [np.array((0, 0.075, 0)) + d * q + (0, 0, 0.3 * max(0, q - 0.10) ** 1.2) for q in np.linspace(0.02, 0.075 + L, 8)], [0.036, 0.036, 0.036, 0.036, 0.037, 0.037, 0.033, 0.018], None, WHITE, nv=12))
    fist.append(tube("thumb", O, spline([(0.04, 0.05, 0.01), (0.105, 0.075, 0.022), (0.140, 0.125, 0.03)], 8), [0.034, 0.034, 0.034, 0.034, 0.035, 0.034, 0.030, 0.016], None, WHITE, nv=12))
    o = thin(blend(fist, 0.0095, 3), 1250)
    put("Glove", "Shiny", paint(o, WHITE))
    # つるんとした しましまの しっぽ
    n, L = 41, 0.92
    ts = np.linspace(0, 1, n)
    rad = np.interp(ts, [0, 0.12, 0.35, 0.65, 0.85, 0.94, 0.98, 1], [0.050, 0.085, 0.135, 0.160, 0.140, 0.095, 0.055, 0.006])
    for _ in range(3):
        rad[1:-1] = (rad[:-2] + rad[1:-1] * 2 + rad[2:]) / 4
    put("Tail", "Skin", paint(tube("tail", O, [(0, t * L, 0) for t in ts], rad, mats["Shiny"], FUR, nv=26), lambda p: MASK if p[1] / L > 0.86 or int(p[1] / L * 7.2 + 0.001) % 2 else FUR))
    # マント。上へのびた形で作り、さかさに下げる。+z が赤い裏地
    nu, nv, vs = 25, 10, []
    for i in range(nu):
        u = i / (nu - 1) * 2 - 1
        for j in range(nv):
            v = j / (nv - 1)
            w = 0.150 + 0.46 * v ** 0.75
            y = v * (0.40 + 0.13 * abs(u) ** 1.6 - 0.035 * abs(math.cos(u * math.pi * 2.5)) * v)
            vs.append((u * w, y, 0.055 * abs(u) ** 2 * (1 + v) + 0.028 * v * math.cos(u * math.pi * 5)))
    vs = np.array(vs)
    for d, col, face in ((0.0, RED, 1), (-0.014, BLACK, -1)):
        o = new_object("cape", vs + (0, 0, d), grid_faces(nu, nv), mats["Felt"])
        if sum(g(f.normal)[2] for f in o.data.polygons) * face < 0:
            o.data.flip_normals()
        box_uv(o, FELT_SIZE)
        put("Cape", "Shiny", paint(o, col))
    edge = [vs[i * nv] for i in range(nu)] + [vs[(nu - 1) * nv + j] for j in range(1, nv)] + [vs[i * nv + nv - 1] for i in range(nu - 2, -1, -1)] + [vs[j] for j in range(nv - 2, 0, -1)]
    put("Cape", "Shiny", tube("hem", O, np.array(edge) + (0, 0, -0.007), 0.012, mats["Felt"], BLACK, nv=7, close=True))
    # 汗
    put("Sweat", "Shiny", lathe("drop", O, [(0, -0.034), (0.022, -0.026), (0.030, -0.006), (0.022, 0.020), (0.008, 0.050), (0, 0.062)], 16, mats["Shiny"], srgb(0x8FDCFF), closed=True))


# --- 道に出す物 -------------------------------------------------------------

def star(bn, kind, m, r, z, color, depth=0.02):
    """5 つの角の星 (板)"""
    ring = [(math.sin(i * math.pi / 5) * (r if i % 2 == 0 else r * 0.52), math.cos(i * math.pi / 5) * (r if i % 2 == 0 else r * 0.52)) for i in range(10)]
    vs = [(x, y, z) for x, y in ring] + [(x, y, z - depth) for x, y in ring] + [(0, 0, z + depth * 0.4)]
    fs = [(i, (i + 1) % 10, 20) for i in range(10)] + [(i + 10, (i + 1) % 10 + 10, (i + 1) % 10, i) for i in range(10)]
    o = new_object("star", m(vs), fs, mats["Shiny"], smooth=False)
    o.data.flip_normals()
    box_uv(o, FELT_SIZE)
    return put(bn, kind, paint(o, color))


def steel_can(seat, r, h):
    """たてみぞの入った、丸いゴミかん (口は開いている)"""
    prof = [(0.0, 0.0), (r * 0.86, 0.0), (r * 0.90, 0.03), (r * 0.91, h * 0.22), (r * 0.92, h * 0.45), (r * 0.94, h * 0.7), (r * 0.955, h * 0.94), (r * 1.0, h * 0.955), (r * 1.0, h), (r * 0.93, h), (r * 0.90, h * 0.9), (r * 0.86, h * 0.35), (0.0, h * 0.35)]
    raw = lathe("can", O, prof, 66, mats["Shiny"], STEEL, closed=True)

    inner = lambda p: p[1] > h * 0.3 and p[1] < h * 0.97 and math.hypot(p[0], p[2]) < r * (0.875 + 0.055 * p[1] / h)

    def dent(p):
        if inner(p) or p[1] > h * 0.93:
            return p
        k = clamp((p[1] - 0.03) / 0.05) * clamp((h * 0.93 - p[1]) / 0.05)
        return p * (1 + 0.022 * k * math.cos(math.atan2(p[0], p[2]) * 11), 1, 1 + 0.022 * k * math.cos(math.atan2(p[0], p[2]) * 11))
    reshape(raw, dent)
    paint(raw, lambda p: srgb(0x353B48) if inner(p) or (p[1] > h * 0.3 and math.hypot(p[0], p[2]) < 0.01) else STEEL)
    for v, q in zip(raw.data.vertices, seat([g(v.co) for v in raw.data.vertices])):
        v.co = b(q)
    out = [crisp(raw, 50)]
    for y in (0.24, 0.70):
        out.append(tube("hoop", seat, [(math.sin(a) * r * 0.945, y * h, math.cos(a) * r * 0.945) for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)], 0.020, mats["Shiny"], STEEL, nv=8, close=True))
    for s in (-1, 1):
        out.append(tube("grip", seat, spline([(s * r * 0.93, h * 0.80, -0.10), (s * r * 1.10, h * 0.76, -0.07), (s * r * 1.10, h * 0.76, 0.07), (s * r * 0.93, h * 0.80, 0.10)], 12), 0.019, mats["Shiny"], srgb(0x8A93A2), nv=8))
    return out


def steel_cover(bn, at, r):
    """ゴミかんの ふた。at: まん中が原点、+y が おもて"""
    prof = [(0.0, 0.155), (r * 0.25, 0.150), (r * 0.52, 0.120), (r * 0.80, 0.055), (r * 0.86, 0.030), (r * 0.97, 0.022), (r, 0.0), (r, -0.060), (r * 0.965, -0.060), (r * 0.955, -0.010), (r * 0.78, 0.020), (r * 0.5, 0.085), (0.0, 0.115)]
    o = lathe("cover", at, prof, 64, mats["Shiny"], STEEL, closed=True)
    put(bn, "Steel", crisp(outward(o), 40))
    for q, y in ((0.52, 0.122), (0.80, 0.057)):
        put(bn, "Steel", tube("ring", at, [(math.sin(a) * r * q, y, math.cos(a) * r * q) for a in np.linspace(0, 2 * math.pi, 34, endpoint=False)], 0.017, mats["Shiny"], srgb(0x9AA3B2), nv=8, close=True))
    put("Paint" if bn == "Cover" else bn, "Shiny", tube("grip", at, spline([(-r * 0.27, 0.13, 0), (-r * 0.23, 0.235, 0), (r * 0.23, 0.235, 0), (r * 0.27, 0.13, 0)], 14), 0.034, mats["Shiny"], RED, nv=12))


def crate(c, w, h, d, turn, tint, mark, mc):
    """木ばこ。わくと、楽しい印つき"""
    a = math.radians(turn)
    at = lambda v: (np.asarray(v, float) @ np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])) + c
    dark, light = mix(tint, srgb(0x5A3110), 0.45), mix(tint, WHITE, 0.10)
    n = 4
    for i in range(n):  # 横板
        y = -h / 2 + h * (i + 0.5) / n
        put("Crate", "Leather", slab("plank", lambda v, y=y: at(np.asarray(v) + (0, y, 0)), w * 0.95, h / n * 0.95, d * 0.95, tint if i % 2 else light, 0.02, seg=1))
    put("Crate", "Leather", slab("core", at, w * 0.90, h * 0.96, d * 0.90, dark, 0.02, seg=1))
    k = 0.125
    for sx in (-1, 1):
        for sz in (-1, 1):
            put("Crate", "Leather", slab("post", lambda v, x=sx * (w - k) / 2, z=sz * (d - k) / 2: at(np.asarray(v) + (x, 0, z)), k, h, k, dark, 0.018, seg=1))
    for sy in (-1, 1):
        for sz in (-1, 1):
            put("Crate", "Leather", slab("rail", lambda v, y=sy * (h - k) / 2, z=sz * (d - k * 0.8) / 2: at(np.asarray(v) + (0, y, z)), w - k * 1.6, k, k * 0.76, dark, 0.018, seg=1))
        for sx in (-1, 1):
            put("Crate", "Leather", slab("rail", lambda v, y=sy * (h - k) / 2, x=sx * (w - k * 0.8) / 2: at(np.asarray(v) + (x, y, 0)), k * 0.76, k, d - k * 1.6, dark, 0.018, seg=1))
    face = lambda v: at(np.asarray(v, float) + (0, 0, d * 0.475))
    r = min(w, h) * 0.30
    put("Crate", "Shiny", tube("board", face, [(0, 0, -0.01), (0, 0, 0.018), (0, 0, 0.024)], [r * 1.12, r * 1.12, r * 1.06], mats["Shiny"], CREAM, nv=40, up=(0, 1, 0)))
    if mark == "star":
        star("Crate", "Shiny", face, r * 0.92, 0.036, mc, 0.012)
    elif mark == "paw":
        put("Crate", "Shiny", ball("pad", face, (0, -r * 0.22, 0.026), (r * 0.42, r * 0.34, 0.018), mats["Shiny"], mc, 24, 10))
        for x, y in ((-0.56, 0.12), (-0.21, 0.46), (0.21, 0.46), (0.56, 0.12)):
            put("Crate", "Shiny", ball("toe", face, (x * r, y * r, 0.026), (r * 0.17, r * 0.22, 0.016), mats["Shiny"], mc, 16, 8))
    else:
        for sx, sy in ((-1, 0.27), (1, 0.27)):  # ハート
            put("Crate", "Shiny", tube("heart", face, spline([(sx * r * 0.30, r * sy, 0.026), (sx * r * 0.26, r * 0.02, 0.026), (0, -r * 0.58, 0.026)], 10), r * np.array([0.30, 0.37, 0.385, 0.37, 0.34, 0.30, 0.24, 0.17, 0.10, 0.03]), mats["Shiny"], mc, nv=16, flat=0.06, up=(0, 0, 1)))
            put("Crate", "Shiny", ball("heart", face, (sx * r * 0.29, r * 0.24, 0.026), (r * 0.36, r * 0.36, r * 0.024), mats["Shiny"], mc, 24, 8))


def make_drops():
    # 取る物: 王冠をかぶった金の ふくろと、まわりの大きな宝石・金貨 (直径 0.9)
    bag = reshape(ball("bag", O, (0, 0.27, 0), (0.300, 0.270, 0.300), mats["Shiny"], GOLD, 40, 26), lambda p: p + (0, -0.02 * (p[1] < 0.06), 0) + np.array((p[0], 0, p[2])) * 0.05 * clamp((p[1] - 0.34) / 0.1) * math.cos(math.atan2(p[0], p[2]) * 9))
    put("Jewel", "Shiny", paint(bag, srgb(0xFFCB2E)))
    put("Loot", "Shiny", tube("cord", O, [(math.sin(a) * 0.165, 0.505, math.cos(a) * 0.165) for a in np.linspace(0, 2 * math.pi, 30, endpoint=False)], 0.030, mats["Shiny"], RED, nv=9, close=True))
    crown("Loot", Seat((0, 0.540, 0)), 0.225, 0.280)
    for d in (1, -1):
        p = np.array((0, 0.300, d * 0.302))
        star("Loot", "Shiny", facing(p, (0, 0.08, d)), 0.120, 0.012, WHITE, 0.03)
    for i, col in enumerate((RUBY, BLUE, GREEN, PINK)):
        a = (i + 0.5) / 4 * 2 * math.pi
        put("Loot", "Shiny", gem(Seat((math.sin(a) * 0.330, 0.165, math.cos(a) * 0.330)), 0.165, col))
    for i in range(8):
        a = i / 8 * 2 * math.pi + 0.2
        p = np.array((math.sin(a) * 0.345, 0.040 + 0.035 * (i % 2), math.cos(a) * 0.345))
        put("Loot", "Gold", coin(Seat(p, back=8 * math.cos(a), roll=-8 * math.sin(a)), 0.105))

    for k in ("Shiny", "Leather"):  # 金の所 (Loot) と、色のある所 (Jewel) に分ける
        parts[("Jewel", "Shiny")] += parts.pop(("Loot", k))

    # たおれた ゴミかん 2 つ (上は 0.95)
    A = Seat((-0.98, 0.425, -0.05), roll=-90)
    put("Can", "Steel", *steel_can(lambda v: A(v), 0.415, 1.06))
    yaw = math.radians(24)
    ry = np.array([[math.cos(yaw), 0, -math.sin(yaw)], [0, 1, 0], [math.sin(yaw), 0, math.cos(yaw)]])
    B = lambda v: (np.asarray(v, float)[:, [0, 2, 1]] * (1, -1, 1)) @ ry + (0.42, 0.455, -0.42)
    put("Can", "Steel", *steel_can(B, 0.445, 0.86))
    # 口から出た、ジュースのカップ・紙の箱・バナナの皮
    cup = lambda v: B(np.asarray(v, float) @ np.array([[0.94, -0.34, 0], [0.34, 0.94, 0], [0, 0, 1]]) + (-0.17, 0.42, 0.02))
    put("Can", "Leather", paint(lathe("cup", cup, [(0, 0), (0.115, 0), (0.125, 0.12), (0.135, 0.24), (0.148, 0.38), (0.168, 0.385), (0.168, 0.415), (0.10, 0.44), (0, 0.44)], 34, mats["Shiny"], WHITE, closed=True), WHITE))
    put("Can", "Shiny", lathe("stripe", cup, [(0.1235, 0.12), (0.130, 0.12), (0.142, 0.26), (0.136, 0.26)], 34, mats["Shiny"], BLUE, closed=True))
    put("Can", "Shiny", tube("straw", cup, [(0.03, 0.42, 0), (0.05, 0.56, 0), (0.13, 0.62, 0)], 0.018, mats["Shiny"], RED, nv=10))
    put("Can", "Leather", slab("carton", lambda v: B(np.asarray(v) @ np.array([[0.8, 0.6, 0], [-0.6, 0.8, 0], [0, 0, 1]]) + (0.17, 0.72, -0.10)), 0.24, 0.36, 0.22, RED, 0.02))
    c = B([(-0.02, 0.98, -0.02)])[0] * (1, 0, 1) + (0.02, 0.10, 0.10)
    for i in range(4):
        a = i / 4 * 2 * math.pi + 0.5
        d = np.array((math.sin(a), 0, math.cos(a)))
        put("Can", "Skin", tube("peel", O, spline([c + (0, 0.13, 0), c + d * 0.11 + (0, 0.08, 0), c + d * 0.25 + (0, -0.075, 0)], 10), np.interp(np.linspace(0, 1, 10), [0, 0.5, 1], [0.040, 0.058, 0.018]), mats["Shiny"], srgb(0xFFDD3A), nv=10, flat=0.45, up=(0, 1, 0.01)))
    put("Can", "Leather", tube("stem", O, [c + (0, 0.11, 0), c + (0.01, 0.20, 0)], [0.034, 0.022], mats["Shiny"], srgb(0x8A6A1A), nv=10))
    tilt = Seat((-0.52, 0.290, 0.50), back=-68, roll=10)
    steel_cover("Can", tilt, 0.300)

    # つみ上げた木ばこ (上は 3.6)
    W1, W2, W3 = srgb(0xEDB668), srgb(0xE09E50), srgb(0xF6C680)
    crate((0, 0.60, 0), 2.00, 1.20, 1.30, 0, W1, "paw", srgb(0x2F6FD0))
    crate((-0.50, 1.775, 0.03), 0.97, 1.15, 1.10, 3, W3, "heart", RUBY)
    crate((0.50, 1.775, -0.02), 0.97, 1.15, 1.10, -4, W2, "star", srgb(0xFF9A1A))
    crate((-0.04, 2.965, 0), 1.40, 1.23, 1.10, 6, W1, "star", srgb(0x2FAE6A))

    # 立って ころがる ふた (半径 0.67。軸は x、おもては +x)
    at = lambda v: np.asarray(v, float)[:, [1, 0, 2]] - (0.03, 0, 0)
    steel_cover("Cover", at, 0.67)
    for i in range(6):
        a = i / 6 * 2 * math.pi
        p = np.array((0.045, math.cos(a) * 0.445, math.sin(a) * 0.445))
        put("Paint", "Shiny", ball("paint", O, p + (0.030, 0, 0), (0.022, 0.075, 0.075), mats["Shiny"], CAB if i % 2 else RED, 18, 8))


start()
car = make_car()
make_loot(car)
make_raccoon()
make_limbs()
make_drops()
for (_, kind), objs in parts.items():  # もようの絵を使わない材質は、貼る場所の表がいらない
    for o in objs if kind != "Felt" else ():
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
face = ("Head", "BrowL", "BrowR", "LidL", "LidR")
finish({"Head": face, "LidL": ("LidL", "Head"), "LidR": ("LidR", "Head"), "Grin": ("Grin", "Head"), "Oops": ("Oops", "Head"), "Hat": ("Hat", "Head"), "Trunk": ("Trunk", "Body"), "Heap": ("Heap", "Body"), **{"Wheel" + k: ("Wheel" + k, "Body") for k, _, _ in WHEELS}})
