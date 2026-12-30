"""タコ船長 (海のボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_beach.py -- src/models/boss_beach.glb

つるんとした肌のタコに、船長の帽子とスカーフ。古い船のり らしく、傷・フジツボ・いかりのいれずみ・つぎはぎを付ける。足 (Leg) は まっすぐな 1 本だけ作り、ゲーム側で 8 本に増やして曲げる。
Leg・Foot・Wheel・Glass・Wrap・Band・Rope・Drop は原点を付け根にして置く (骨ではない)。
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_kit import *  # noqa: E402,F403
from boss_kit import mats  # noqa: E402
from build_mikuchan import apply_modifiers, b, g, grid_faces, new_object  # noqa: E402

SKIN, DEEP, SPOT, CUP = srgb(0x8A3FB0), srgb(0x5A2388), srgb(0xC48BE0), srgb(0xFFB9A0)
NAVY, GOLD, RED, CREAM, WOOD = srgb(0x22305C), srgb(0xFFC44A), srgb(0xD2202B), srgb(0xFFF3DC), srgb(0xB06A34)
HAZE, SHELL = srgb(0xA85AC8), srgb(0xE9DFCF)
mix = lambda a, c, t: tuple(np.array(a) * (1 - t) + np.array(c) * t)
clamp = lambda v: min(1.0, max(0.0, v))
TATTOO = np.array((0.545, 1.47, 0.16))  # いかりの いれずみの まん中。うすい色の まだらの上に描く
SPOTS = [((x, y, z), r) for x, y, z, r in ((0.36, 1.66, 0.36, 0.060), (-0.44, 1.60, 0.28, 0.080), (-0.54, 1.38, 0.18, 0.090), (-0.30, 1.73, 0.34, 0.045), (-0.36, 1.50, 0.40, 0.032), (0.24, 1.72, 0.42, 0.030),
                                          (0.50, 1.50, -0.25, 0.10), (-0.48, 1.45, -0.30, 0.10), (0.15, 1.55, -0.55, 0.12), (-0.20, 1.25, -0.52, 0.09), (0.28, 1.15, -0.45, 0.07), (0.0, 1.78, -0.38, 0.08), (-0.30, 1.62, -0.44, 0.05), (0.34, 1.34, -0.44, 0.05))]
CENTER = np.array((0, 1.16, 0.0))


def skin(p):
    q = np.array(p)
    c = mix(DEEP, SKIN, clamp((p[1] - 0.45) / 0.7 + 0.25 * speckle(p, 3)))
    c = mix(c, HAZE, 0.30 * clamp((p[1] - 1.25) / 0.5) * clamp(0.5 + speckle(p, 2.2)))
    c = mix(c, DEEP, 0.42 * clamp(speckle(p, 5.5, 4) * 2.4 - 0.55))  # 雲のような、こい まだら
    for o, r in SPOTS + [(TATTOO, 0.150)]:
        d = np.linalg.norm(q - o)
        c = mix(c, DEEP, 0.55 * clamp(1 - abs(d - r - 0.026) / 0.026))  # まだらの まわりを こく
        c = mix(c, SPOT, clamp((r - d) / 0.030 + 0.5))
    return c


def head_at(d):
    """まん中から d の向きにある、頭の表面までの距離。玉を なめらかに つないだ形を、式のまま解く (段々が出ない)"""
    lumps = [((0, 1.40, -0.06), (0.610, 0.620, 0.560)), ((0, 1.05, 0.08), (0.540, 0.350, 0.450)), ((0, 0.76, 0.02), (0.400, 0.260, 0.360))]
    lumps += [((s * 0.30, 0.98, 0.26), (0.220, 0.180, 0.200)) for s in (-1, 1)]
    lumps += [((s * 0.20, 1.395, 0.40), (0.150, 0.050, 0.110)) for s in (-1, 1)]  # まゆの下の、出っぱった骨

    def far(p):
        out = None
        for c, r in lumps:
            q = p - c
            a = np.linalg.norm(q / r, axis=1)
            e = a * (a - 1) / np.maximum(1e-6, np.linalg.norm(q / np.square(r), axis=1))
            if out is None:
                out = e
            else:
                h = np.clip(0.5 + 0.5 * (out - e) / 0.09, 0, 1)
                out = out * (1 - h) + e * h - 0.09 * h * (1 - h)
        return out
    low, high = np.zeros(len(d)), np.full(len(d), 1.4)
    for _ in range(26):
        m = (low + high) / 2
        inside = far(CENTER + d * m[:, None]) < 0
        low, high = np.where(inside, m, low), np.where(inside, high, m)
    p = CENTER + d * low[:, None]
    front = np.clip(p[:, 2] / 0.30, 0, 1)
    for y, k in ((1.535, 0.010), (1.600, 0.007)):  # ひたいの しわ
        bow = y + 0.05 * np.cos(p[:, 0] * 7)
        low = low - k * front * np.exp(-((p[:, 1] - bow) / 0.012) ** 2) * np.clip(1.4 - np.abs(p[:, 0]) / 0.22, 0, 1)
    return low


def flat_on(tree, c, n, pts, r, color, name, kind="Skin", out=0.002, flat=0.35, nv=6):
    """表面に描いた線。pts: まん中 c から見た [横, 上]"""
    m = facing(c, n)
    path = []
    for x, y in pts:
        hit, k, _, _ = tree.ray_cast(b(m([(x, y, 0.3)])[0]), b(-unit(np.array(n, float))))
        path.append(g(hit) + g(k) * out)
    return put(name, kind, tube("mark", O, path, r, mats["Felt"], color, nv=nv, flat=flat, up=n))


def barnacle(name, c, n, r):
    """フジツボ。口のあいた、たてすじの小さな山"""
    m = facing(np.array(c), n)
    ridge = lambda v: np.asarray(v, float) * np.stack([1 + 0.10 * np.cos(np.arctan2(np.asarray(v)[:, 0], np.asarray(v)[:, 2]) * 7)] * 3, 1) ** (1, 0, 1)
    o = lathe("barnacle", lambda v: m(ridge(v)[:, [0, 2, 1]] * (1, -1, 1)), [(p * r, q * r) for p, q in ((1.05, -0.2), (1.0, 0.05), (0.80, 0.45), (0.56, 0.86), (0.44, 0.88), (0.34, 0.55), (0.0, 0.42))], 21, mats["Stone"], CREAM, closed=True)
    top = np.array(c) + unit(np.array(n, float)) * r * 0.6
    put(name, "Stone", paint(o, lambda p: mix(srgb(0x4A3A58), SHELL, clamp(np.linalg.norm(np.array(p) - top) / (r * 0.42) - 0.25))))


def eyes(tree):
    """眠そうな重いまぶたと、先が くるんと まいたまゆ。右目 (画面の右) は、古い傷で まゆが切れている"""
    x, y, r = 0.215, 1.235, 0.165
    lid, dark = mix(SKIN, DEEP, 0.45), srgb(0x2C0F48)
    for s, k in ((-1, "L"), (1, "R")):
        e = on(tree, s * x, y) * (1, 0, 1) + (0, y, -r * 0.20)
        bone("Lid" + k, e)
        c = bone("Brow" + k, e + (0, r * 1.30, r * 0.2))
        dome = lambda a, q, up=1.0: e + r * 1.075 * up * np.array((-math.cos(a), math.sin(a) * math.sin(q), math.sin(a) * math.cos(q)))
        nu, nv = 30, 14
        o = new_object("lid", [dome(math.pi * i / (nu - 1), math.pi * 0.62 * j / (nv - 1), 1 + 0.030 * math.exp(-((j / (nv - 1) - 0.13) / 0.10) ** 2)) for i in range(nu) for j in range(nv)], grid_faces(nu, nv), mats["Felt"])
        sol = o.modifiers.new("t", "SOLIDIFY")
        sol.thickness, sol.offset = 0.018, 0
        apply_modifiers(o)
        outward(o)
        o.data.shade_smooth()
        put("Lid" + k, "Skin", paint(o, lambda p, e=e: mix(srgb(0x4B1C78), mix(lid, HAZE, 0.35), clamp((p[1] - e[1]) / (r * 0.75)))))
        put("Lid" + k, "Skin", tube("lash", O, [dome(a, 0, 1.01) for a in np.linspace(0.04, math.pi - 0.04, 24)], 0.018, mats["Felt"], dark, nv=7))
        for q, w in ((0.42, 0.0060), (0.66, 0.0045)):  # まぶたの しわ
            put("Lid" + k, "Skin", tube("fold", O, [dome(a, q, 1.012) for a in np.linspace(0.45, math.pi - 0.45, 16)], w * np.sin(np.linspace(0.3, 2.84, 16)), mats["Felt"], dark, nv=5))
        # 目の下の、たるみ
        for rr, w, sp in ((1.17, 0.017, 0.95), (1.36, 0.011, 0.70)):
            arc = [(e[0] + math.sin(q) * r * rr, e[1] - math.cos(q) * r * rr) for q in np.linspace(-sp, sp, 16)]
            put("Head", "Skin", tube("bag", O, [on(tree, px, py, -0.003) for px, py in arc], w * np.sin(np.linspace(0.25, 2.9, 16)) + 0.001, mats["Felt"], mix(SKIN, DEEP, 0.75), nv=7, flat=0.7))
        path = spline([(-0.150, -0.040), (-0.02, 0.012), (0.105, 0.040), (0.185, 0.085), (0.205, 0.145), (0.165, 0.180), (0.128, 0.155), (0.138, 0.122)], 40)
        w = np.interp(np.linspace(0, 1, 40), [0, 0.06, 0.28, 0.55, 0.80, 0.97, 1], [0.012, 0.040, 0.060, 0.044, 0.030, 0.020, 0.004])
        pts = np.array([on(tree, c[0] + s * px, c[1] + py, 0.012 + h * 0.45) for (px, py), h in zip(path, w)])
        cut = [(0, 40)] if s < 0 else [(0, 16), (20, 40)]
        for i, j in cut:
            q = w[i:j].copy()
            q[-1 if i == 0 and s > 0 else 0] *= 0.35
            put("Brow" + k, "Skin", paint(tube("brow", O, pts[i:j], q, mats["Felt"], dark, nv=14, flat=0.72), lambda p, c=c: mix(dark, srgb(0x5A2A86), clamp((p[1] - c[1]) / 0.20))))
    # 傷。まゆの切れ目から ほほまで
    pale = srgb(0xE3B4E6)
    for a, c in (((0.262, 1.640), (0.318, 1.410)), ((0.335, 1.030), (0.350, 0.930))):
        q = [on(tree, a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, 0.001) for t in np.linspace(0, 1, 9)]
        put("Head", "Skin", tube("scar", O, q, 0.013 * np.sin(np.linspace(0.3, 2.84, 9)), mats["Felt"], pale, nv=7, flat=0.6))
        for t in ((0.16, 0.36) if a[1] > 1.5 else (0.30, 0.68)):
            m = np.array(a) + (np.array(c) - a) * t
            put("Head", "Skin", tube("sew", O, [on(tree, m[0] + d, m[1] + d * 0.25, 0.003) for d in np.linspace(-0.034, 0.034, 5)], 0.0065, mats["Felt"], dark, nv=6, flat=0.7))


def make_head():
    bone("Body", (0, 0.30, 0))
    bone("Head", (0, 0.72, 0))
    head = ball("head", O, (0, 0, 0), 1.0, mats["Felt"], SKIN, 124, 88)
    d = unit(np.array([g(v.co) for v in head.data.vertices]))
    for v, p in zip(head.data.vertices, CENTER + d * head_at(d)[:, None]):
        v.co = b(p)
    head.data.update()
    head.data.shade_smooth()
    tree = bvh_of([head])
    put("Head", "Skin", paint(head, skin))
    eyes(tree)
    grin(tree, "Head", 0.965, 0.255, 0.125, srgb(0x2C0F48), teeth=7, lift=0.045, gold=5)
    for x, y, h in ((0.300, 1.045, 0.055), (-0.292, 0.968, 0.040)):  # 口のはしの、笑いじわ
        put("Head", "Skin", tube("dimple", O, [on(tree, x + math.copysign(0.022, x) * math.cos(q), y + h * math.sin(q), 0.0) for q in np.linspace(-1.4, 1.4, 12)], 0.011 * np.sin(np.linspace(0.25, 2.9, 12)), mats["Felt"], DEEP, nv=6))

    # いれずみ
    hit, n, _, _ = tree.find_nearest(b(TATTOO))
    c, n = g(hit), g(n)
    T = lambda pts, r: flat_on(tree, c, n, pts, r, srgb(0x23124A), "Head")
    T([(0, 0.060), (0, 0.0), (0, -0.075)], 0.0125)
    T([(-0.045, 0.030), (0, 0.030), (0.045, 0.030)], 0.0110)
    T([(math.sin(a) * 0.078, -0.002 - math.cos(a) * 0.075) for a in np.linspace(-1.25, 1.25, 16)], [0.004] + [0.0125] * 14 + [0.004])
    T([(math.sin(a) * 0.021, 0.082 + math.cos(a) * 0.021) for a in np.linspace(0, 2 * math.pi, 15)], 0.0080)
    # フジツボ
    for x, y, z, r in ((-0.52, 1.24, -0.22, 0.060), (-0.50, 1.33, -0.30, 0.042), (-0.45, 1.20, -0.36, 0.038), (-0.55, 1.13, -0.10, 0.034), (0.20, 1.40, -0.60, 0.056), (0.30, 1.46, -0.55, 0.038), (0.25, 1.30, -0.58, 0.034), (-0.41, 1.10, 0.36, 0.030), (-0.455, 1.145, 0.31, 0.022)):
        hit, k, _, _ = tree.find_nearest(b((x, y, z)))
        barnacle("Head", g(hit), g(k), r)

    # スカーフ。より合わせた布の しわ
    ring = []
    for a in np.linspace(0, 2 * math.pi, 96, endpoint=False):
        d = np.array((math.sin(a), 0, math.cos(a)))
        hit = tree.ray_cast(b(d * 3 + (0, 0.735, 0)), b(-d))[0]
        ring.append(g(hit) + d * 0.022 + (0, -0.05 * max(0, math.cos(a)), 0))

    def dots(p):
        a = math.atan2(p[0], p[2]) / (2 * math.pi) * 26
        row = math.floor((p[1] - 0.70 + 0.05 * max(0, math.cos(math.atan2(p[0], p[2])))) / 0.048)
        u, v = (a + 0.5 * (row % 2)) % 1 - 0.5, ((p[1] - 0.70 + 0.05 * max(0, math.cos(math.atan2(p[0], p[2])))) / 0.048) % 1 - 0.5
        return CREAM if math.hypot(u * 1.5, v) < 0.34 else RED
    scarf = tube("scarf", O, ring, 0.070, mats["Felt"], RED, nv=26, close=True, flat=0.62, up=(0, 0.0, 1))
    pleat = lambda p: np.array(p) * (1, 1, 1) + unit(np.array((p[0], 0, p[2]))) * 0.007 * math.sin(p[1] * 150 + 3.0 * math.sin(math.atan2(p[0], p[2]) * 3))
    put("Head", "Felt", paint(reshape(scarf, pleat), dots))
    k = bone("Scarf", ring[0] + (0.0, 0.0, 0.05))
    knot = ball("knot", O, k, (0.074, 0.060, 0.054), mats["Felt"], RED, 26, 16)
    put("Scarf", "Felt", reshape(knot, lambda p: p + unit(p - k) * 0.006 * math.sin(math.atan2(p[1] - k[1], p[0] - k[0]) * 6)))
    for s in (-1, 1):
        end = tube("end", O, spline([k, k + (s * 0.085, -0.065, 0.030), k + (s * 0.150, -0.175, 0.020), k + (s * 0.175, -0.235, 0.005)], 18), np.linspace(0.030, 0.080, 18), mats["Felt"], RED, nv=18, flat=0.22)
        put("Scarf", "Felt", paint(reshape(end, lambda p: p + (0, 0, 0.010 * math.sin((p[0] - k[0]) * 60 + p[1] * 30))), lambda p: CREAM if p[1] < k[1] - 0.222 or math.hypot((p[0] * 17 + 0.5 * (math.floor(p[1] * 17) % 2)) % 1 - 0.5, (p[1] * 17) % 1 - 0.5) < 0.30 else RED))
    # 足の付け根をかくす、すそ
    skirt = lathe("skirt", O, [(0.0, 0.62), (0.34, 0.62), (0.43, 0.52), (0.47, 0.42), (0.44, 0.33), (0.30, 0.24), (0.0, 0.20)], 48, mats["Felt"], DEEP, closed=True)
    put("Body", "Skin", paint(reshape(skirt, lambda p: p * (1, 1, 0.92)), skin))


def make_hat():
    """つばを 3 方向に折り上げた、船長の帽子。使いこんで、つぎが当ててある。横に大きな羽根"""
    bone("Hat", (0.0, 1.790, -0.05))
    seat = Seat((0.0, 1.800, -0.05), back=7, roll=-6)
    fold = lambda a: 0.5 + 0.5 * math.cos(3 * a)  # 正面・左右のうしろで高く、角でさがる

    def brim(v):
        out = []
        for x, y, z in np.asarray(v, float):
            r, a = math.hypot(x, z), math.atan2(x, z)
            k = clamp((r - 0.40) / 0.32)
            h = 0.34 * k ** 1.1 * (0.30 + 0.70 * fold(a))
            r2 = r - 0.20 * k * fold(a) + 0.08 * k * (1 - fold(a))
            out.append((r2 * math.sin(a), y + h, r2 * math.cos(a)))
        return seat(out)
    prof = [(0.0, 0.0)] + [(r, 0.0) for r in np.linspace(0.30, 0.70, 12)] + [(0.715, 0.018)] + [(r, 0.036) for r in np.linspace(0.70, 0.30, 12)] + [(0.0, 0.036)]
    worn = lambda p: mix(mix(NAVY, srgb(0x0E1734), 0.55), srgb(0x3C5090), clamp((math.hypot(p[0], p[2] + 0.05) - 0.36) / 0.34) ** 2 * clamp(0.75 + 0.6 * speckle(p, 6)))
    put("Hat", "Felt", paint(lathe("brim", brim, prof, 96, mats["Felt"], NAVY, closed=True), worn))
    put("Hat", "Gold", tube("trim", brim, [(math.sin(a) * 0.715, 0.018, math.cos(a) * 0.715) for a in np.linspace(0, 2 * math.pi, 120, endpoint=False)], 0.022, mats["Gold"], GOLD, nv=8, close=True))
    put("Hat", "Felt", lathe("crown", seat, [(0.44, 0.0), (0.435, 0.10), (0.40, 0.20), (0.31, 0.285), (0.17, 0.325), (0.0, 0.335)], 56, mats["Felt"], NAVY, closed=True))
    put("Hat", "Gold", *[tube("band", seat, [(math.sin(a) * 0.425, 0.150 + 0.016 * math.sin(a * 24 + q), math.cos(a) * 0.425) for a in np.linspace(0, 2 * math.pi, 120, endpoint=False)], 0.013, mats["Gold"], GOLD, nv=6, close=True) for q in (0, math.pi)])  # より合わせた ひも
    # 正面の いかりの印
    front = brim([(0, 0.0, 0.60)])[0]
    n = unit(np.array((0.0, -0.10, 1.0)))
    m = facing(front + n * 0.045 + (0, 0.01, 0), n)
    T = lambda pts, r: put("Hat", "Gold", tube("anchor", m, pts, r, mats["Gold"], GOLD, nv=10))
    T([(0, 0.085, 0), (0, -0.100, 0)], 0.0165)
    T([(-0.060, 0.045, 0), (0.060, 0.045, 0)], 0.0145)
    T([(math.sin(a) * 0.100, -0.005 - math.cos(a) * 0.095, 0) for a in np.linspace(-1.25, 1.25, 18)], [0.006] + [0.017] * 16 + [0.006])
    put("Hat", "Gold", tube("eyelet", m, [(math.sin(a) * 0.027, 0.112 + math.cos(a) * 0.027, 0) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], 0.010, mats["Gold"], GOLD, nv=8, close=True))
    # つばの ぬい目と、つぎ
    rim = lambda a, r, y=-0.004: brim([(math.sin(a) * r, y, math.cos(a) * r)])[0]
    put("Hat", "Felt", *stitches([rim(a, 0.655) for a in np.linspace(0, 2 * math.pi, 160)], 0.030, 0.026, 0.0060, srgb(0xC9A968)))
    n = 8
    for a0, a1, r0, r1, color in ((-0.70, -0.42, 0.50, 0.625, srgb(0x9C2F3A)), (2.35, 2.62, 0.49, 0.62, srgb(0x4E7C8C))):
        o = new_object("patch", [rim(a0 + (a1 - a0) * i / (n - 1), r0 + (r1 - r0) * j / (n - 1), -0.010) for i in range(n) for j in range(n)], grid_faces(n, n), mats["Felt"])
        sol = o.modifiers.new("t", "SOLIDIFY")
        sol.thickness, sol.offset = 0.012, 0
        apply_modifiers(o)
        outward(o)
        o.data.shade_smooth()
        put("Hat", "Felt", paint(o, color))
        t = np.linspace(0, 1, 9)
        q = 0.10
        edge = [(a0 + (a1 - a0) * (q + (1 - 2 * q) * u), r0 + (r1 - r0) * (q + (1 - 2 * q) * v)) for u, v in [*zip(t, t * 0), *zip(t * 0 + 1, t), *zip(1 - t, t * 0 + 1), *zip(t * 0, 1 - t)]]
        put("Hat", "Felt", *stitches([rim(a, r, -0.018) for a, r in edge], 0.022, 0.016, 0.0055, CREAM))
    # 羽根
    c = bone("Plume", (0.36, 1.90, 0.02))
    spine = spline([c + (-0.02, -0.06, 0.02), c + (0.10, 0.13, -0.02), c + (0.24, 0.27, -0.16), c + (0.36, 0.30, -0.38), c + (0.40, 0.18, -0.60), c + (0.36, 0.02, -0.70)], 60)
    ts = np.linspace(0, 1, 60)
    side = unit(np.cross(np.gradient(spine, axis=0), (0.75, 0.55, 0.2)))
    out = unit(np.cross(side, np.gradient(spine, axis=0)))
    wide = 0.150 * np.sin(np.pi * np.clip(ts * 0.93 + 0.05, 0, 1)) ** 0.62 * np.clip(ts * 9 - 0.6, 0.02, 1)
    vs = []
    for i in range(60):
        for j in range(9):
            u = j / 4 - 1
            w = wide[i] * (1 - 0.20 * abs(u) * ((i * 0.2 + 0.4 * abs(u)) % 1))  # ふちの、さけた毛
            back = spine[max(0, i - 0)] - np.gradient(spine, axis=0)[i] * 2.6 * abs(u)
            vs.append(back + side[i] * u * w - out[i] * 0.050 * u * u)
    o = new_object("vane", vs, grid_faces(60, 9), mats["Felt"])
    sol = o.modifiers.new("t", "SOLIDIFY")
    sol.thickness, sol.offset = 0.010, 0
    apply_modifiers(o)
    outward(o)
    o.data.shade_smooth()
    at = lambda p: ts[int(np.argmin(np.linalg.norm(spine - np.array(p), axis=1)))]
    put("Plume", "Coat", paint(o, lambda p: mix(CREAM, RED, clamp((at(p) - 0.55) * 5))))
    put("Plume", "Shiny", tube("quill", O, spine[:-4] + out[:-4] * 0.006, np.linspace(0.014, 0.004, 56), mats["Shiny"], srgb(0xF3DDA8), nv=7))


LENGTH = 1.55
radius = lambda t: 0.128 * (1 - t) ** 0.72 + 0.022


def leg_color(p):
    back = clamp(0.5 - p[2] / (radius(clamp(p[1] / LENGTH)) * 1.1))
    c = mix(mix(SKIN, SPOT, 0.55), SKIN, clamp(back * 1.6))
    c = mix(c, DEEP, 0.55 * clamp(speckle(p, 7) * 2.2 - 0.3) * back)
    c = mix(c, SPOT, 0.75 * clamp((p[1] / LENGTH - 0.80) / 0.16))  # 先は うすい色
    for y, a, r in ((0.52, 2.5, 0.030), (0.70, -2.6, 0.024), (0.36, -2.3, 0.036), (0.88, 2.9, 0.020)):  # 背中がわの まだら
        q = radius(y / LENGTH)
        d = np.linalg.norm(np.array(p) - (math.sin(a) * q, y, math.cos(a) * q))
        c = mix(mix(c, DEEP, 0.5 * clamp(1 - abs(d - r - 0.014) / 0.014)), SPOT, clamp((r - d) / 0.016 + 0.5))
    return c


def cups(name, seat, t0, t1, n, path=None):
    """吸盤 2 列。path(t) → 中心, 前, 横, 半径"""
    out = []
    for i in range(n):
        t = t0 + (t1 - t0) * (i / (n - 1)) ** 0.92
        c, f, side, r = path(t)
        for s in (-1, 1):
            d = unit(f * 0.86 + side * s * 0.52)
            m = facing(c + d * r * 0.93, d)
            q = r * 0.40
            out.append(lathe("cup", lambda v, m=m: m(np.asarray(v)[:, [0, 2, 1]] * (1, -1, 1)), [(0.55 * q, -0.3 * q), (q, 0.0), (0.98 * q, 0.38 * q), (0.70 * q, 0.48 * q), (0.45 * q, 0.10 * q), (0.0, 0.02 * q)], 12, mats["Felt"], CUP, closed=True))
    for o in out:
        put(name, "Skin", o)


def make_leg():
    ts = np.linspace(0, 1, 60)
    cap = np.linspace(0.05, 1.45, 7)  # 付け根は丸くふさいで、体の中へ入れる
    o = tube("leg", O, [(0, -math.cos(a) * 0.120, 0) for a in cap] + [(0, t * LENGTH, 0) for t in ts], [math.sin(a) * radius(0) for a in cap] + [radius(t) for t in ts], mats["Felt"], SKIN, nv=20)
    box_uv(o, FELT_SIZE)
    put("Leg", "Skin", paint(o, leg_color))
    cups("Leg", O, 0.10, 0.94, 15, lambda t: (np.array((0, t * LENGTH, 0)), np.array((0, 0, 1.0)), np.array((1.0, 0, 0)), radius(t)))


def make_foot():
    """砂から出た足の先。くるんと まいた、ふめる こぶ"""
    n = 90
    ts = np.linspace(0, 1, n)
    a = -0.5 + ts * 7.6
    r = 0.30 * (1 - ts) ** 0.8 + 0.055
    path = np.stack([np.zeros(n) + 0.04 * np.sin(ts * 5), 0.42 - np.cos(a) * r, np.sin(a) * r], 1)
    path = np.vstack([[(0, -0.30, -0.52), (0, -0.05, -0.42)], path[6:]])
    path = spline(path[[0, 1, *range(2, len(path), 3)]], 80)
    ts = np.linspace(0, 1, 80)
    rad = 0.205 * (1 - ts) ** 0.55 + 0.035
    o = tube("foot", O, path, rad, mats["Felt"], SKIN, nv=20)
    box_uv(o, FELT_SIZE)
    near = lambda p: int(np.argmin(np.linalg.norm(path - np.array(p), axis=1)))
    put("Foot", "Skin", paint(o, lambda p: mix(SPOT, SKIN, clamp(0.8 - speckle(p, 5)) * (0.4 + 0.6 * (1 - ts[near(p)])))))
    # 金の輪。ふむ所の めじるし
    i = 22
    t = unit(path[i + 1] - path[i - 1])
    x = np.array((1.0, 0, 0))
    y = np.cross(t, x)
    for off, r2 in ((-0.045, 0.026), (0.0, 0.034), (0.045, 0.026)):
        put("Foot", "Gold", tube("ring", O, [path[i] + t * off + (x * math.cos(q) + y * math.sin(q)) * (rad[i] + 0.012) for q in np.linspace(0, 2 * math.pi, 36, endpoint=False)], r2, mats["Gold"], GOLD, nv=10, close=True))


def make_worn():
    """足に付ける物。原点は骨の場所、足は +y へのびる。+z が吸盤のがわ"""
    def ring(r, y, w, name, kind, color, flat=1.0, n=40, wave=0.0, nv=9, turn=0.0):
        return put(name, kind, tube("ring", O, [(math.sin(a) * r, y + wave * math.sin(a * 2 + turn), math.cos(a) * r + 0.010) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)], w, mats["Felt"], color, nv=nv, close=True, flat=flat, up=(0, 1, 0)))
    # ばんそうこう (ふまれた足に ふえていく)
    for i in range(4):
        ring(0.092 - 0.005 * i, -0.045 + 0.034 * i, 0.023, "Wrap", "Felt", srgb(0xFFF6E8) if i % 2 else srgb(0xF1E3CF), flat=1.0, n=20, wave=0.010, turn=i * 1.7, nv=6)
    k = np.array((0, 0.02, -0.100))
    put("Wrap", "Felt", ball("knot", O, k, (0.026, 0.020, 0.020), mats["Felt"], srgb(0xFFF6E8), 12, 8))
    for s in (-1, 1):
        put("Wrap", "Felt", tube("tail", O, spline([k, k + (s * 0.045, 0.030, -0.022), k + (s * 0.080, 0.018, -0.030)], 8), np.linspace(0.010, 0.026, 8), mats["Felt"], srgb(0xFFF6E8), nv=8, flat=0.3))
    # 金の うで輪
    ring(0.118, 0.0, 0.026, "Band", "Gold", GOLD)
    for y in (-0.030, 0.030):
        ring(0.120, y, 0.011, "Band", "Gold", srgb(0xE09A20), nv=6)
    put("Band", "Shiny", ball("gem", O, (0, 0, -0.122), (0.034, 0.034, 0.026), mats["Shiny"], srgb(0x27C7B4), 14, 9))
    # 太い ロープと、ほつれた はし
    for i in range(3):
        for q in (0, math.pi):
            put("Rope", "Hemp", tube("rope", O, [(math.sin(a) * (0.112 + 0.011 * math.cos(a * 11 + q)), (i - 1) * 0.040 + 0.011 * math.sin(a * 11 + q), math.cos(a) * (0.112 + 0.011 * math.cos(a * 11 + q)) + 0.010) for a in np.linspace(0, 2 * math.pi, 66, endpoint=False)], 0.0145, mats["Felt"], srgb(0xD9B06A) if q else srgb(0xC0914A), nv=6, close=True))
    put("Rope", "Hemp", tube("end", O, spline([(0.02, 0.0, -0.120), (0.055, -0.05, -0.150), (0.050, -0.13, -0.145)], 12), np.interp(np.linspace(0, 1, 12), [0, 0.8, 0.85, 1], [0.020, 0.020, 0.027, 0.032]), mats["Felt"], srgb(0xD9B06A), nv=8))
    put("Drop", "Shiny", ball("drop", O, (0, 0, 0), 1.0, mats["Shiny"], (1, 1, 1), 10, 7))  # 水と すみの つぶ


def grain(p):
    k = 0.5 + 0.5 * math.sin(p[0] * 60 + p[1] * 60 + 3 * speckle(p, 9))
    return tuple(np.array(WOOD) * (0.70 + 0.38 * k))


def make_goods():
    # かじ (z を正面に)
    ring = lambda r, w, c, kind, f=0.8: put("Wheel", kind, tube("rim", O, [(math.sin(a) * r, math.cos(a) * r, 0) for a in np.linspace(0, 2 * math.pi, 56, endpoint=False)], w, mats["Shiny"], c, nv=12, close=True, flat=f))
    paint(ring(0.245, 0.034, WOOD, "Shiny"), grain)
    ring(0.245, 0.014, GOLD, "Gold", 3.0)
    for i in range(8):
        d = np.array((math.sin(i * math.pi / 4), math.cos(i * math.pi / 4), 0))
        r = np.linspace(0.02, 0.385, 22)
        w = np.interp(r, [0.02, 0.10, 0.19, 0.24, 0.29, 0.34, 0.375, 0.385], [0.022, 0.016, 0.022, 0.024, 0.017, 0.028, 0.020, 0.004])
        put("Wheel", "Shiny", paint(tube("spoke", O, [d * q for q in r], w, mats["Shiny"], WOOD, nv=10), grain))
    put("Wheel", "Gold", ball("hub", O, (0, 0, 0), (0.070, 0.070, 0.050), mats["Gold"], GOLD, 20, 12))
    # 望遠鏡 (上へのびる)
    prof = [(0.0, -0.20), (0.052, -0.20), (0.060, -0.185), (0.052, -0.165), (0.046, -0.16), (0.046, 0.02)]
    put("Glass", "Gold", lathe("g1", O, prof + [(0.0, 0.02)], 28, mats["Gold"], GOLD, closed=True))
    put("Glass", "Leather", lathe("g2", O, [(0.0, -0.02), (0.060, -0.02), (0.060, 0.17), (0.0, 0.17)], 28, mats["Leather"], srgb(0x7A3F1C), closed=True))
    put("Glass", "Gold", lathe("g3", O, [(0.0, 0.15), (0.066, 0.15), (0.072, 0.165), (0.072, 0.19), (0.075, 0.30), (0.088, 0.36), (0.094, 0.375), (0.094, 0.40), (0.078, 0.405), (0.074, 0.385), (0.0, 0.38)], 32, mats["Gold"], GOLD, closed=True))
    put("Glass", "Shiny", lathe("lens", O, [(0.0, 0.392), (0.076, 0.388), (0.0, 0.384)], 28, mats["Shiny"], srgb(0x8FD8F0), closed=True))


start()
for n in ("Coat", "Stone", "Hemp"):
    mats[n] = material(n)
make_head()
make_hat()
make_leg()
make_foot()
make_goods()
make_worn()
finish({"Head": ("Head", "BrowL", "BrowR", "LidL", "LidR", "Hat", "Scarf"), "Hat": ("Hat", "Head"), "Scarf": ("Scarf", "Head"), "LidL": ("LidL", "Head"), "LidR": ("LidR", "Head"), "Body": ("Body", "Head")})
