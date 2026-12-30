"""ボスを作るときの共通の道具。形の道具は build_boss_gotanda.py の物を使い、顔の作り・影の焼きこみ・書き出しをここにまとめる"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_boss_gotanda as cat  # noqa: E402
from build_boss_gotanda import O, blend, bone, facing, parts, pivots, put, reshape, slab, spline, stitches, text  # noqa: E402,F401
from build_mikuchan import FELT_SIZE, OUT, Seat, apply_modifiers, b, ball, box_uv, bvh_of, g, grid_faces, join, lathe, material, new_object, outward, paint, srgb, tris, tube, unit  # noqa: E402,F401

mats = {}


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n in ("Felt", "Shiny", "Gold", "Leather", "Skin", "Steel"):
        mats[n] = material(n)
    cat.felt, cat.shiny, cat.gold, cat.leather = (mats[n] for n in ("Felt", "Shiny", "Gold", "Leather"))
    return mats


def on(tree, x, y, out=0.0):
    """正面から見て (x, y) にある、表面の点"""
    hit, n, _, _ = tree.ray_cast(b((x, y, 4)), b((0, 0, -1)))
    if hit is None:
        hit, n, _, _ = tree.find_nearest(b((x, y, 0.5)))
    n = g(n)
    return g(hit) + (n if n[2] >= 0 else -n) * out


def thin(o, limit):
    """面を減らして、なめらかに見せる"""
    if tris(o) > limit:
        d = o.modifiers.new("d", "DECIMATE")
        d.ratio = limit / tris(o)
        apply_modifiers(o)
    o.data.shade_smooth()
    o.data.materials.clear()
    o.data.materials.append(mats["Felt"])
    box_uv(o, FELT_SIZE)
    return o


def eyelids(tree, x, y, r, color, dark, kind, brow_color, sink=0.25, brow=0.062):
    """目の場所を決め、まぶたと太いまゆを付ける。sink: 目玉を体へ うめる深さ (半径の何倍か)"""
    for s, k in ((-1, "L"), (1, "R")):
        e = on(tree, s * x, y) * (1, 0, 1) + (0, y, -r * sink)
        bone("Lid" + k, e)
        bone("Brow" + k, e + (0, r * 1.30, r * 0.2))
        vs, nu, nv = [], 28, 12
        for i in range(nu):
            for j in range(nv):
                a, q = math.pi * i / (nu - 1), math.pi * 0.62 * j / (nv - 1)
                vs.append(e + r * 1.075 * np.array((-math.cos(a), math.sin(a) * math.sin(q), math.sin(a) * math.cos(q))))
        o = new_object("lid", vs, grid_faces(nu, nv), mats["Felt"])
        sol = o.modifiers.new("t", "SOLIDIFY")
        sol.thickness, sol.offset = 0.018, 0
        apply_modifiers(o)
        outward(o)
        o.data.shade_smooth()
        box_uv(o, FELT_SIZE)
        put("Lid" + k, kind, paint(o, color))
        put("Lid" + k, kind, tube("lash", O, [e + r * 1.085 * np.array((-math.cos(a), 0, math.sin(a))) for a in np.linspace(0.04, math.pi - 0.04, 22)], 0.016, mats["Felt"], dark, nv=6))
        c = pivots["Brow" + k]
        z = lambda dx: on(tree, c[0] + dx, c[1])[2] - c[2]
        path = spline([c + (-s * 0.135, -0.030, max(0.05, z(-s * 0.135) + 0.03)), c + (0, 0.022, max(0.05, z(0) + 0.035)), c + (s * 0.150, 0.0, z(s * 0.150) + 0.02)], 12)
        put("Brow" + k, kind, tube("brow", O, path, brow * np.linspace(1, 0.5, 12) * np.sin(np.linspace(0.45, 3.05, 12)) + 0.004, mats["Felt"], brow_color, nv=14, flat=0.62, up=(0, 0, 1)))


def grin(tree, bn, y, w, h, dark, teeth=6, lift=0.05, gold=None, x0=0.0):
    """とがった歯の ならぶ、ニヤリとした口。w: 半分の幅、h: まん中の開き、lift: かた方だけ上がる高さ、gold: 金歯の番号"""
    top = lambda u: y + 0.30 * w * u * u + lift * u
    low = lambda u: top(u) - h * max(0.0, 1 - u * u) ** 0.6
    vs = [on(tree, x0 + u * w, low(u) + (top(u) - low(u)) * v, 0.007) for u in np.linspace(-1, 1, 25) for v in np.linspace(0, 1, 7)]
    o = outward(new_object("mouth", vs, grid_faces(25, 7), mats["Felt"]))
    if sum(g(f.normal)[2] for f in o.data.polygons) < 0:
        o.data.flip_normals()
    box_uv(o, FELT_SIZE)
    put(bn, "Shiny", paint(o, lambda p: srgb(0x4A0C1C) if p[1] > y - h * 0.62 else srgb(0xD8506A)))
    ring = [on(tree, x0 + u * w, top(u), 0.010) for u in np.linspace(-1, 1, 26)] + [on(tree, x0 + u * w, low(u), 0.010) for u in np.linspace(1, -1, 26)[1:-1]]
    put(bn, "Felt", tube("lips", O, ring, 0.0150, mats["Felt"], dark, nv=7, close=True))
    step = 2 / teeth
    for i in range(teeth):
        u = -1 + step * (i + 0.5)
        size = min(h * 0.62, (top(u) - low(u)) * 0.75)
        a, d, t = (on(tree, x0 + q * w, top(q) - e, 0.004 + 0.016 * (e > 0)) for q, e in ((u - step * 0.44, 0), (u + step * 0.44, 0), (u, size)))
        mid = (a + d) / 2
        path = [mid + (t - mid) * q for q in np.linspace(-0.08, 1, 7)]
        half = np.linalg.norm(d - a) / 2
        tooth = tube("tooth", O, path, half * (1 - np.linspace(0, 1, 7)) ** 0.75 + 0.002, mats["Shiny"], srgb(0xFFFBEF), nv=12, flat=0.4, up=(0, 0, 1))
        put(bn, "Gold" if i == gold else "Shiny", paint(tooth, srgb(0xFFC44A)) if i == gold else tooth)


def speckle(p, size, seed=0.0):
    """-1〜1 の、なめらかな まだら"""
    q = np.array(p, float) * size + seed
    return noise.noise(q.tolist())


def finish(shade=None):
    """影を焼きこみ、骨ごとにまとめて書き出す"""
    cat.SHADE.clear()
    cat.SHADE.update(shade or {})
    bpy.context.view_layer.update()
    cat.bake_shade()
    total = 0
    for (bn, kind), objs in parts.items():
        o = join(f"{bn}_{kind}", objs)
        o.data.materials.clear()
        total += tris(o)
        print(f"[boss] {o.name:16s} tris={tris(o):6d}")
    for name, p in pivots.items():
        e = bpy.data.objects.new("Pivot_" + name, None)
        e.location = b(p)
        bpy.context.scene.collection.objects.link(e)
    print("[boss] 合計", total, "三角形")
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_yup=True, export_apply=False, use_mesh_vertices=True, export_animations=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False)
    print(f"[boss] {OUT} {os.path.getsize(OUT) / 1024:.0f} KB")
