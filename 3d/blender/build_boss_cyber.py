"""バグの おうさま (サイバーのボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_cyber.py -- src/models/boss_cyber.glb

機械じかけの、大きなカブトムシの王さま。角は金のかんむり、おなかは古いブラウン管。
光る線 (Lit〜) は骨と同じ場所を原点にして、uv.x に線の番号 (0〜7)、uv.y に線の中の位置を入れる。
手足・コード・電源タップ・羽と、道に出す物は、原点を付け根にして置く (骨ではない)。
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_kit import *  # noqa: E402,F403
from boss_kit import mats  # noqa: E402

SHELL, DARK, HEAD = srgb(0x5A2BC4), srgb(0x1B1236), srgb(0x7E48E6)
TEAL, TEAL_D, CYAN = srgb(0x17A79F), srgb(0x0C5560), srgb(0x2FF3E4)
GOLD, PINK, CREAM, STEEL = srgb(0xFFBE3A), srgb(0xFF3D96), srgb(0xEFE6CF), srgb(0xBCC6D4)
IVORY, YELLOW = srgb(0xFFFBEF), srgb(0xFFD21F)
mix = lambda a, c, t: tuple(np.array(a) * (1 - t) + np.array(c) * t)
clamp = lambda v: min(1.0, max(0.0, v))
D = math.pi / 180
CRT_Y = 0.690


def around(tree, az, y, out=0.0, z0=0.0):
    """まわりから軸へ向かって見た、表面の点。az: 正面から右まわり (度)"""
    d = np.array((math.sin(az * D), 0, math.cos(az * D)))
    c = np.array((0, y, z0))
    hit, n, _, _ = tree.ray_cast(b(c + d * 3), b(-d))
    if hit is None:
        hit, n, _, _ = tree.find_nearest(b(c + d * 0.5))
    n = g(n)
    return g(hit) + (n if n @ d >= 0 else -n) * out


def set_uv(o, fn):
    """fn(頂点の番号, ゲーム座標) → (u, v)。v は上が 1"""
    me = o.data
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    at = [fn(i, g(v.co)) for i, v in enumerate(me.vertices)]
    for l in me.loops:
        u, v = at[l.vertex_index]
        layer.data[l.index].uv = (u, 1 - v)
    return o


def lit(bn, path, i, r=0.0125, ends=(True, True), color=CYAN):
    """光る線 1 本と、両はしの丸"""
    path = np.array(path, float)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    u = (i + 0.5) / 8
    o = tube("lit", O, path, r, mats["Shiny"], color, nv=5)
    put(bn, "Shiny", set_uv(o, lambda _, p: (u, far[np.argmin(((path - p) ** 2).sum(1))] / far[-1])))
    for on_, p, v in ((ends[0], path[0], 0.0), (ends[1], path[-1], 1.0)):
        if on_:
            put(bn, "Shiny", set_uv(ball("node", O, p, r * 2.1, mats["Shiny"], color, 10, 6), lambda *_: (u, v)))


def circuit(bn, tree, corners, i, z0=0.0, out=0.006, r=0.0125, ends=(True, True)):
    """表面にそって、かくかく曲がる線。corners: [(向き, 高さ)]"""
    q = np.array(corners, float)
    pts = [q[k] * (1 - t) + q[k + 1] * t for k in range(len(q) - 1) for t in np.arange(0, 1, 0.25)] + [q[-1]]
    lit(bn, [around(tree, a, y, out, z0) for a, y in pts], i, r, ends)


def twin(name, p, *parts_):
    for q in parts_:
        bone(q, p)


def make_body():
    c = bone("Body", (0, 0.44, 0))
    bone("LitBody", c)
    torso = ball("torso", O, (0, 0.74, 0), (0.540, 0.440, 0.420), mats["Shiny"], TEAL, 40, 36)
    ring = lambda y: (y - 0.36) / 0.135
    reshape(torso, lambda p: np.array((p[0], p[1], p[2])) * (1 - 0.030 * math.exp(-((ring(p[1]) % 1 - 0.5) / 0.10) ** 2), 1, 1 - 0.030 * math.exp(-((ring(p[1]) % 1 - 0.5) / 0.10) ** 2)))
    tree = bvh_of([torso])

    def skin(p):
        front = clamp((66 - abs(math.degrees(math.atan2(p[0], p[2])))) / 3)
        groove = math.exp(-((ring(p[1]) % 1 - 0.5) / 0.10) ** 2)
        return mix(DARK, mix(TEAL, TEAL_D, groove), front)
    put("Body", "Shiny", paint(torso, skin))
    for s in (-1, 1):
        k = 0 if s < 0 else 1
        circuit("LitBody", tree, [(s * 40, 1.03), (s * 52, 0.95), (s * 52, 0.80), (s * 62, 0.72)], k)
        circuit("LitBody", tree, [(s * 42, 0.66), (s * 42, 0.55), (s * 56, 0.47), (s * 56, 0.42)], 4 + k)

    # おなかのブラウン管
    z = 0.400
    at = lambda v: np.asarray(v, float) + (0, CRT_Y, 0)
    put("Body", "Shiny", slab("case", lambda v: at(v) + (0, 0, z - 0.02), 0.640, 0.480, 0.200, CREAM, 0.055, seg=5))
    box = lambda w, h, zz, k=5: [np.array((math.copysign(abs(math.cos(a)) ** (2 / k), math.cos(a)) * w, CRT_Y + 0.030 + math.copysign(abs(math.sin(a)) ** (2 / k), math.sin(a)) * h, zz)) for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)]
    put("Body", "Leather", tube("bezel", O, box(0.262, 0.166, z + 0.080), 0.024, mats["Shiny"], DARK, nv=12, close=True))
    vs, n = [], 13
    for i in range(n):
        for j in range(n):
            u, v = i / (n - 1) * 2 - 1, j / (n - 1) * 2 - 1
            # 正方形を、角の丸い四角へ
            k = 1 - 0.055 * (u * v) ** 2
            vs.append((u * k * 0.258, CRT_Y + 0.030 + v * k * 0.162, z + 0.075 + 0.030 * (1 - u * u) * (1 - v * v)))
    o = new_object("screen", vs, grid_faces(n, n), mats["Shiny"])
    if sum(g(f.normal)[2] for f in o.data.polygons) < 0:
        o.data.flip_normals()
    bone("Screen", c)
    put("Screen", "Shiny", paint(set_uv(o, lambda _, p: (p[0] / 0.516 + 0.5, (p[1] - CRT_Y - 0.030) / 0.324 + 0.5)), (1, 1, 1)))
    for i, col in enumerate((PINK, YELLOW)):
        put("Body", "Shiny", ball("knob", O, (0.215 - i * 0.085, CRT_Y - 0.193, z + 0.080), (0.027, 0.027, 0.022), mats["Shiny"], col, 18, 10))
    for i in range(5):
        put("Body", "Leather", tube("slot", O, [(-0.245 + i * 0.030, CRT_Y - 0.207, z + 0.080), (-0.245 + i * 0.030, CRT_Y - 0.179, z + 0.080)], 0.0065, mats["Shiny"], DARK, nv=8))
    # コードの差しこみ口
    for s in (-1, 1):
        for y, zz in ((0.50, -0.10), (0.60, -0.24)):
            q = np.array((s * 0.42, y, zz))
            put("Body", "Steel", tube("port", O, [q - (s * 0.05, 0, 0), q + (s * 0.05, 0, 0), q + (s * 0.06, 0, 0)], [0.066, 0.066, 0.045], mats["Shiny"], STEEL, nv=20))
    # 羽のちょうつがい
    put("Body", "Gold", ball("hinge", O, (0, 1.105, -0.405), (0.105, 0.075, 0.060), mats["Shiny"], GOLD, 24, 14))


def make_shells():
    """背中のかたい羽 (左右)"""
    c, r = np.array((0, 0.76, -0.05)), np.array((0.660, 0.560, 0.520))
    for s, k in ((-1, "L"), (1, "R")):
        p = bone("Shell" + k, (s * 0.08, 1.105, -0.40))
        bone("LitShell" + k, p)
        nu, nv = 22, 22

        def at(u, v, grow=0.0):
            t = (46 + 122 * v) * D
            wide = 104 * (1 - 0.50 * clamp((v - 0.45) / 0.55) ** 2) * (0.80 + 0.20 * math.sin(min(1, v * 3) * math.pi / 2))
            a = (1.6 + (wide - 1.6) * u) * D
            return c + (r + grow) * (s * math.sin(t) * math.sin(a), math.cos(t), -math.sin(t) * math.cos(a))
        vs = [at(i / (nu - 1), j / (nv - 1)) for i in range(nu) for j in range(nv)]
        o = new_object("shell", vs, grid_faces(nu, nv), mats["Shiny"])
        if sum((g(f.center) - c) @ g(f.normal) for f in o.data.polygons) < 0:
            o.data.flip_normals()
        tree = bvh_of([o])
        m = o.modifiers.new("t", "SOLIDIFY")
        m.thickness, m.offset = 0.040, -1
        apply_modifiers(o)
        o.data.shade_smooth()
        box_uv(o, FELT_SIZE)
        inner = lambda q: np.linalg.norm((q - c) / r) < 0.975
        put("Shell" + k, "Leather", paint(o, lambda q: TEAL_D if inner(q) else mix(SHELL, DARK, clamp((0.62 - q[1]) / 0.5) * 0.75)))
        t = np.linspace(0, 1, 18)
        rim = [at(0, v, -0.012) for v in t] + [at(u, 1, -0.012) for u in np.linspace(0, 1, 10)[1:]] + [at(1, v, -0.012) for v in t[::-1][1:]] + [at(u, 0, -0.012) for u in np.linspace(1, 0, 20)[1:-1]]
        put("Shell" + k, "Gold", tube("rim", O, rim, 0.022, mats["Shiny"], GOLD, nv=7, close=True))
        n = 0 if s < 0 else 1
        w = lambda a: s * (180 - a)
        L = "LitShell" + k
        circuit(L, tree, [(w(22), 1.02), (w(22), 0.86), (w(44), 0.70), (w(44), 0.52)], 0 + n, z0=-0.05, r=0.0145)
        circuit(L, tree, [(w(48), 1.00), (w(48), 0.90), (w(70), 0.78), (w(70), 0.60)], 2 + n, z0=-0.05, r=0.0145)
        circuit(L, tree, [(w(9), 0.92), (w(9), 0.72), (w(24), 0.60), (w(24), 0.42)], 4 + n, z0=-0.05, r=0.0145)
        circuit(L, tree, [(w(74), 0.98), (w(84), 0.90), (w(84), 0.74)], 6 + n, z0=-0.05, r=0.0145)


def make_head():
    h = bone("Head", (0, 1.06, 0))
    bone("LitHead", h)
    head = ball("head", O, (0, 1.345, 0.04), (0.560, 0.410, 0.440), mats["Shiny"], HEAD, 48, 30)
    reshape(head, lambda p: p + (0, 0, 0.05 * math.exp(-((p[1] - 1.12) / 0.14) ** 2) * clamp(p[2] / 0.4)))  # ほおと あご
    tree = bvh_of([head])
    put("Head", "Shiny", paint(head, lambda p: mix(HEAD, SHELL, clamp((1.30 - p[1]) / 0.3 + 0.5 * (p[2] < 0)))))
    eyelids(tree, 0.212, 1.365, 0.160, srgb(0xA84DF0), DARK, "Shiny", DARK, sink=0.22, brow=0.072)
    grin(tree, "Head", 1.115, 0.250, 0.125, DARK, teeth=7, lift=0.040, gold=5)
    put("Head", "Leather", tube("lip", O, [on(tree, u * 0.252, 1.115 + 0.075 * u * u + 0.040 * u + 0.004, 0.012) for u in np.linspace(-1.03, 1.03, 24)], 0.023 * np.sin(np.linspace(0.5, math.pi - 0.5, 24)) ** 0.5, mats["Shiny"], DARK, nv=8))
    for s in (-1, 1):
        k = 0 if s < 0 else 1
        circuit("LitHead", tree, [(s * 62, 1.46), (s * 70, 1.38), (s * 70, 1.26), (s * 56, 1.18)], 2 + k, z0=0.04)
        circuit("LitHead", tree, [(s * 100, 1.50), (s * 100, 1.34), (s * 118, 1.24), (s * 118, 1.10)], 6 + k, z0=0.04)

    # 金のかんむり。帯と、カブトムシの角
    band = [around(tree, a, 1.632 + 0.018 * math.cos(a * D), 0.012, 0.04) for a in np.linspace(0, 360, 48, endpoint=False)]
    put("Head", "Gold", tube("band", O, band, 0.027, mats["Shiny"], GOLD, nv=10, close=True, flat=1.75, up=(0, 1, 0)))
    for dy in (-0.040, 0.040):
        put("Head", "Gold", tube("edge", O, [p * (1, 1, 1) + (0, dy, 0) for p in np.array(band)], 0.016, mats["Shiny"], GOLD, nv=6, close=True, up=(0, 1, 0)))
    gem = around(tree, 0, 1.650, 0.036, 0.04)
    put("Head", "Shiny", ball("gem", O, gem, (0.046, 0.040, 0.026), mats["Shiny"], PINK, 20, 12))
    for a in (-52, 52, 128, -128):
        put("Head", "Shiny", ball("gem", O, around(tree, a, 1.640, 0.034, 0.04), 0.026, mats["Shiny"], CYAN, 16, 10))

    def horn(pts, w0, w1, n=14):
        t = np.linspace(0, 1, n)
        put("Head", "Gold", tube("horn", O, spline(pts, n), w0 + (w1 - w0) * t ** 0.8, mats["Shiny"], GOLD, nv=14), ball("end", O, pts[-1], w1 * 1.02, mats["Shiny"], GOLD, 12, 8))
    # まん中の大きな角は、先が ふたまたに分かれ、もう一度 分かれる
    horn([(0, 1.66, 0.22), (0, 1.80, 0.315), (0, 1.92, 0.340), (0, 2.00, 0.310)], 0.105, 0.056)
    put("Head", "Gold", ball("fork", O, (0, 2.005, 0.309), 0.060, mats["Shiny"], GOLD, 18, 12))
    tip = lambda p, r, col: put("Head", "Shiny", ball("tip", O, p, r, mats["Shiny"], col, 14, 9))
    for s in (-1, 1):
        horn([(0, 2.00, 0.31), (s * 0.120, 2.035, 0.32), (s * 0.225, 2.110, 0.33), (s * 0.250, 2.205, 0.34)], 0.058, 0.018, 12)
        horn([(s * 0.115, 2.035, 0.32), (s * 0.105, 2.100, 0.33), (s * 0.075, 2.165, 0.335)], 0.042, 0.015, 7)
        horn([(s * 0.235, 1.645, 0.13), (s * 0.290, 1.750, 0.14), (s * 0.300, 1.855, 0.12), (s * 0.262, 1.945, 0.10)], 0.066, 0.024)
        horn([(s * 0.350, 1.625, -0.02), (s * 0.440, 1.700, -0.04), (s * 0.475, 1.790, -0.07), (s * 0.445, 1.870, -0.09)], 0.060, 0.022)
        tip((s * 0.262, 1.955, 0.10), 0.040, PINK)
        tip((s * 0.445, 1.880, -0.09), 0.036, PINK)
        # 触角の付け根
        put("Head", "Leather", ball("root", O, around(tree, s * 58, 1.565, 0.0, 0.04), 0.050, mats["Shiny"], DARK, 18, 12))
        # かむ あご
        k = "L" if s < 0 else "R"
        bone("Jaw" + k, (s * 0.365, 1.100, 0.30))
        path = spline([(s * 0.350, 1.110, 0.27), (s * 0.455, 1.050, 0.40), (s * 0.430, 0.985, 0.525), (s * 0.315, 0.965, 0.600), (s * 0.195, 1.010, 0.625)], 24)
        t = np.linspace(0, 1, 24)
        w = 0.004 + 0.080 * (1 - t ** 1.7) ** 0.8
        put("Jaw" + k, "Leather", tube("jaw", O, path[:15], w[:15], mats["Shiny"], SHELL, nv=14))
        put("Jaw" + k, "Gold", tube("tusk", O, path[13:], w[13:] + 0.006 * (1 - t[13:]), mats["Shiny"], GOLD, nv=14))


def segment(bn, L, r0, r1, col=SHELL):
    """うで・足の 1 節。上 (+y) へのびる"""
    t = np.linspace(0, 1, 9)
    put(bn, "Leather", tube("seg", O, [(0, y * L, 0) for y in t], r0 + (r1 - r0) * t + 0.020 * np.sin(t * math.pi), mats["Shiny"], col, nv=18))
    put(bn, "Leather", ball("joint", O, (0, 0, 0), r0 * 1.10, mats["Shiny"], DARK, 16, 10))
    put(bn, "Gold", tube("ring", O, [(math.sin(a) * (r1 + 0.010), L * 0.86, math.cos(a) * (r1 + 0.010)) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)], 0.013, mats["Shiny"], GOLD, nv=6, close=True, up=(0, 1, 0)))


def make_limbs():
    segment("Thigh", 0.25, 0.105, 0.084)
    segment("Shin", 0.25, 0.082, 0.098)
    put("Shin", "Gold", tube("thorn", O, [(0, 0.03, 0.05), (0, 0.045, 0.115), (0, 0.075, 0.155)], [0.050, 0.034, 0.010], mats["Shiny"], GOLD, nv=12))
    # ブーツ。原点は足首、底は -0.11
    boot = ball("boot", O, (0, -0.010, 0.055), (0.155, 0.125, 0.225), mats["Shiny"], SHELL, 24, 12)
    reshape(boot, lambda p: np.array((p[0], max(p[1], -0.085), p[2])))
    put("Boot", "Leather", boot)
    put("Boot", "Leather", lathe("sole", lambda v: np.asarray(v) * (0.142, 1, 0.208) + (0, 0, 0.060), [(0.0, -0.110), (0.96, -0.110), (1.0, -0.098), (1.0, -0.078), (0.94, -0.068), (0.0, -0.068)], 32, mats["Shiny"], DARK, closed=True))
    for x in (-0.085, 0, 0.085):
        put("Boot", "Gold", tube("toe", O, spline([(x, -0.035, 0.200), (x * 1.10, -0.030, 0.275), (x * 1.15, -0.082, 0.325)], 10), np.linspace(0.044, 0.014, 10), mats["Shiny"], GOLD, nv=12))
    segment("Arm", 0.27, 0.074, 0.060)
    segment("Fore", 0.27, 0.060, 0.074)
    put("Fore", "Gold", tube("thorn", O, [(0, 0.03, -0.035), (0, 0.030, -0.085), (0, 0.055, -0.120)], [0.040, 0.027, 0.008], mats["Shiny"], GOLD, nv=12))
    # ひらいた手 (上へのびる)
    put("Hand", "Leather", ball("palm", O, (0, 0.055, 0), (0.090, 0.085, 0.062), mats["Shiny"], DARK, 24, 16))
    for a in (-34, 0, 34):
        d, e = np.array((math.sin(a * D), math.cos(a * D), 0)), np.array((0, 0, 0.02))
        put("Hand", "Leather", tube("finger", O, spline([d * 0.09 + (0, 0.02, 0), d * 0.17 + (0, 0.02, 0) - e * 0.3, d * 0.235 + (0, 0.015, 0) + e], 7), np.linspace(0.038, 0.034, 7), mats["Shiny"], DARK, nv=12))
        put("Hand", "Gold", ball("nail", O, d * 0.240 + (0, 0.015, 0) + e, (0.036, 0.040, 0.036), mats["Shiny"], GOLD, 12, 8))
    # にぎった手。棒は y の向きに通る
    put("Fist", "Leather", ball("palm", O, (0, 0, -0.012), (0.080, 0.092, 0.074), mats["Shiny"], DARK, 24, 16))
    for y in (-0.052, 0, 0.052):
        put("Fist", "Leather", tube("finger", O, [(math.sin(a) * 0.066, y, 0.012 + math.cos(a) * 0.066) for a in np.linspace(-1.5, 1.5, 9)], 0.029, mats["Shiny"], DARK, nv=10))
        put("Fist", "Gold", ball("nail", O, (-0.064, y, 0.030), 0.029, mats["Shiny"], GOLD, 12, 8))
    # しゃく。先は大きなプラグ
    put("Scepter", "Gold", tube("rod", O, [(0, -0.42, 0), (0, 0.44, 0)], 0.026, mats["Shiny"], GOLD, nv=16))
    put("Scepter", "Shiny", ball("end", O, (0, -0.43, 0), 0.044, mats["Shiny"], PINK, 18, 12))
    plug("Scepter", O, 0.44, 1.0, PINK)
    # 触角
    t = np.linspace(0, 1, 14)
    put("Feeler", "Leather", tube("feeler", O, [(0, y * 0.56, 0) for y in t], 0.026 - 0.011 * t, mats["Shiny"], DARK, nv=12))
    put("LitTip", "Shiny", set_uv(ball("tip", O, (0, 0, 0), (0.050, 0.060, 0.050), mats["Shiny"], CYAN, 14, 10), lambda *_: (15.5 / 16, 1)))


def plug(bn, seat, y, k, col, prongs=True):
    """プラグ。y から上へのびる。k: 大きさ"""
    prof = [(0.0, 0.0), (0.030, 0.0), (0.050, 0.03), (0.092, 0.075), (0.105, 0.110), (0.105, 0.165), (0.092, 0.185), (0.0, 0.185)]
    put(bn, "Shiny", lathe("plug", lambda v: seat(np.asarray(v) * k + (0, y, 0)), prof, 32, mats["Shiny"], col, closed=True))
    put(bn, "Gold", tube("collar", seat, [(math.sin(a) * 0.107 * k, y + 0.140 * k, math.cos(a) * 0.107 * k) for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)], 0.013 * k, mats["Shiny"], GOLD, nv=8, close=True, up=(0, 1, 0)))
    if prongs:
        for x in (-0.044, 0.044):
            put(bn, "Steel", slab("prong", lambda v: seat(np.asarray(v) + (x * k, y + 0.235 * k, 0)), 0.024 * k, 0.130 * k, 0.050 * k, STEEL, 0.008 * k))


def make_power():
    """体からのびるコードと、車のついた電源タップ"""
    t = np.linspace(0, 1, 40)
    put("Cord", "Leather", tube("cord", O, [(0, y, 0) for y in t], 0.036 + 0.006 * (np.arange(40) % 4 == 0), mats["Shiny"], (1, 1, 1), nv=10))
    # 差さったプラグ。原点はコードの先、下へのびる
    prof = [(0.0, 0.01), (0.044, 0.01), (0.056, -0.03), (0.068, -0.06), (0.068, -0.120), (0.0, -0.120)]
    put("Plug", "Leather", lathe("plug", O, prof, 24, mats["Shiny"], (1, 1, 1), closed=True))
    for x in (-0.026, 0.026):
        put("Plug", "Steel", slab("prong", lambda v: np.asarray(v) + (x, -0.150, 0), 0.014, 0.070, 0.030, STEEL, 0.004))
    put("Tap", "Shiny", slab("box", lambda v: np.asarray(v) + (0, 0.095, 0), 0.380, 0.100, 0.180, CREAM, 0.028))
    for x in (-0.095, 0.095):
        put("Tap", "Leather", ball("hole", O, (x, 0.145, 0), (0.074, 0.008, 0.074), mats["Shiny"], DARK, 20, 6))
        for z in (-0.092, 0.092):
            put("Tap", "Leather", tube("wheel", O, [(x * 1.3, 0.044, z - 0.018), (x * 1.3, 0.044, z + 0.018)], 0.044, mats["Shiny"], DARK, nv=18))
    put("Tap", "Shiny", ball("lamp", O, (0, 0.105, 0.090), (0.024, 0.024, 0.014), mats["Shiny"], PINK, 14, 8))


def make_wing():
    """ホログラムの羽 (右)。色の明るさが、こさになる"""
    fore = lambda u: (np.array((0.02 + 0.98 * u, 0.02 + 0.62 * u + 0.10 * math.sin(u * math.pi), 0)), 0.020 + 0.185 * math.sin(math.pi * u ** 1.25) ** 0.8)
    hind = lambda u: (np.array((0.02 + 0.80 * u, -0.02 - 0.12 * u + 0.05 * math.sin(u * math.pi), -0.02)), 0.018 + 0.145 * math.sin(math.pi * u ** 1.25) ** 0.8)
    for wing in (fore, hind):
        nu, nv = 20, 4
        us = np.linspace(0, 1, nu)
        dirs = unit(np.gradient(np.array([wing(u)[0] for u in us]), axis=0))
        side = np.stack([-dirs[:, 1], dirs[:, 0], dirs[:, 2] * 0], 1)
        at = lambda i, v: wing(us[i])[0] + side[i] * wing(us[i])[1] * v
        o = new_object("membrane", [at(i, v) for i in range(nu) for v in np.linspace(-1, 1, nv)], grid_faces(nu, nv), mats["Shiny"])
        put("Wing", "Shiny", paint(o, lambda p: mix((0.02, 0.30, 0.34), (0.16, 0.10, 0.42), clamp(p[0] * 1.1))))
        lines = [[at(i, 1) for i in range(nu)] + [at(i, -1) for i in range(nu - 1, -1, -1)], [at(i, 0) for i in range(nu)]]
        for i in range(3, nu - 4, 4):
            for s in (-1, 1):
                lines.append([at(i, 0), at(i + 2, 0.45 * s), at(i + 2, 0.98 * s)])
        for k, l in enumerate(lines):
            put("Wing", "Shiny", tube("vein", O, l, 0.012 if k == 0 else 0.008, mats["Shiny"], (0.45, 1.0, 0.95), nv=3, close=k == 0))


def put_drop(name, kind, *objs):
    """道に出す物は、材質ごとに名前を分ける (CableGold など)。ゲーム側が、部品を名前だけで さがすため"""
    return put(name if name.endswith(("Glow", "Holo")) else name + kind, kind, *objs)


def make_drops():
    """道に出す物。大きさはゲームの当たりに合わせてある。〜Glow は光る所"""
    # くぐるケーブルの束 (下は 0.88、上は 3.4)
    for s in (-1, 1):
        put_drop("Cable", "Leather", tube("post", O, [(s * 1.10, 0.10, 0), (s * 1.10, 3.30, 0)], 0.085, mats["Shiny"], SHELL, nv=20))
        put_drop("Cable", "Leather", lathe("foot", lambda v: np.asarray(v) + (s * 1.10, 0, 0), [(0.0, 0.0), (0.20, 0.0), (0.21, 0.04), (0.17, 0.12), (0.09, 0.16), (0.0, 0.16)], 28, mats["Shiny"], DARK, closed=True))
        put_drop("Cable", "Gold", ball("cap", O, (s * 1.10, 3.32, 0), 0.115, mats["Shiny"], GOLD, 16, 10))
        put_drop("CableGlow", "Shiny", tube("strip", O, [(s * 1.10, 0.22, 0.082), (s * 1.10, 0.84, 0.082)], 0.024, mats["Shiny"], CYAN, nv=8))
        for y in (1.02, 2.42, 3.00):
            put_drop("Cable", "Gold", tube("clamp", O, [(s * 1.10 + math.sin(a) * 0.10, y, math.cos(a) * 0.10) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], 0.030, mats["Shiny"], GOLD, nv=6, close=True, up=(0, 1, 0)))
    cols = [srgb(0x6A3BE0), TEAL, YELLOW, srgb(0x2A7BFF), PINK]
    for i, (y, sag, r, z) in enumerate(((3.12, 0.05, 0.135, 0.02), (2.86, 0.05, 0.140, -0.03), (2.58, 0.05, 0.145, 0.03), (2.34, 0.02, 0.120, -0.09), (1.16, 0.03, 0.125, -0.06))):
        t = np.linspace(-1, 1, 19)
        put_drop("Cable", "Leather", tube("cable", O, [(x * 1.10, y - sag * (1 - x * x), z) for x in t], r + 0.010 * (np.arange(19) % 3 == 0), mats["Shiny"], cols[i], nv=12))
    # すきまの ふちを光らせる
    put_drop("CableGlow", "Shiny", tube("edge", O, [(-1.06, 0.945, 0.02), (1.06, 0.945, 0.02)], 0.052, mats["Shiny"], CYAN, nv=12))
    # 大きなコンセント (左) と、プラグ (右)。いまにも抜けそう
    y = 1.72
    put_drop("Cable", "Shiny", slab("socket", lambda v: np.asarray(v) + (-0.52, y, 0.08), 0.74, 0.84, 0.36, CREAM, 0.10, seg=5))
    put_drop("Cable", "Gold", slab("face", lambda v: np.asarray(v) + (-0.13, y, 0.08), 0.07, 0.66, 0.30, GOLD, 0.03))
    m = facing((-0.55, y, 0.262), (0, 0, 1))
    for x in (-0.13, 0.13):
        put_drop("Cable", "Leather", slab("hole", lambda v: m(np.asarray(v) + (x, 0.08, 0)), 0.075, 0.24, 0.020, DARK, 0.009))
    put_drop("Cable", "Leather", tube("mouth", m, [(math.sin(a) * 0.13, -0.20 - math.cos(a) * 0.045, 0.004) for a in np.linspace(-1.5, 1.5, 14)], 0.022, mats["Shiny"], DARK, nv=8))
    side = lambda v: np.stack([-np.asarray(v, float)[:, 1], np.asarray(v, float)[:, 0], np.asarray(v, float)[:, 2]], 1) + (1.02, y, 0.08)
    prof = [(0.0, 0.0), *spline([(0.13, 0.0), (0.17, 0.10), (0.29, 0.22), (0.345, 0.34), (0.350, 0.50), (0.350, 0.65)], 14), (0.335, 0.695), (0.29, 0.72), (0.0, 0.72)]
    put_drop("Cable", "Shiny", lathe("plug", side, prof, 40, mats["Shiny"], PINK, closed=True))
    put_drop("Cable", "Gold", tube("collar", side, [(math.sin(a) * 0.355, 0.56, math.cos(a) * 0.355) for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)], 0.040, mats["Shiny"], GOLD, nv=10, close=True, up=(0, 1, 0)))
    for h in (-0.15, 0.15):
        put_drop("Cable", "Steel", slab("prong", lambda v: np.asarray(v) + (0.12, y + h, 0.08), 0.44, 0.085, 0.16, STEEL, 0.02))
    bolt = [(0.06, 0.33), (-0.10, 0.02), (0.005, 0.02), (-0.06, -0.33), (0.12, 0.07), (0.015, 0.07), (0.10, 0.33)]
    put_drop("CableGlow", "Shiny", flat_shape(bolt, lambda v: np.asarray(v) * (0.75, 0.75, 1) + (0.72, y, 0.445), 0.05, YELLOW))

    # レーザーのさく (高さ 0.95)
    for s in (-1, 1):
        put_drop("Laser", "Leather", slab("base", lambda v: np.asarray(v) + (s * 0.86, 0.06, 0), 0.30, 0.12, 0.46, DARK, 0.04))
        put_drop("Laser", "Leather", tube("post", O, [(s * 0.86, 0.08, 0), (s * 0.86, 0.80, 0)], [0.105, 0.085], mats["Shiny"], SHELL, nv=22))
        put_drop("Laser", "Gold", ball("cap", O, (s * 0.86, 0.83, 0), (0.115, 0.095, 0.115), mats["Shiny"], GOLD, 16, 10))
        for y in (0.24, 0.47, 0.70):
            put_drop("Laser", "Steel", tube("lens", O, [(s * 0.80, y, 0), (s * 0.735, y, 0)], [0.070, 0.055], mats["Shiny"], STEEL, nv=18))
    for y in (0.24, 0.47, 0.70):
        put_drop("LaserGlow", "Shiny", tube("beam", O, [(-0.75, y, 0), (0.75, y, 0)], 0.034, mats["Shiny"], srgb(0xFF2A4A), nv=12))
    n = 4
    put_drop("LaserHolo", "Shiny", new_object("haze", [(x, y, 0) for x in np.linspace(-0.76, 0.76, n) for y in np.linspace(0.13, 0.80, n)], grid_faces(n, n), mats["Shiny"]))
    paint(parts[("LaserHolo", "Shiny")][0], (0.42, 0.02, 0.07))

    # 警告の窓。3 枚が ずれて重なる (高さ 3.55)
    for i, (dx, y0, w, h, z) in enumerate(((0.10, 0.75, 1.74, 2.80, -0.62), (-0.10, 0.40, 1.80, 2.90, -0.30), (0.0, 0.10, 1.96, 3.16, 0.06))):
        at = lambda v, dx=dx, y0=y0, h=h, z=z: np.asarray(v, float) + (dx, y0 + h / 2, z)
        put_drop("Window", "Shiny", slab("board", at, w, h, 0.16, srgb(0x2A1A66) if i == 2 else srgb(0x1E1450), 0.075, seg=3))
        edge = [(sx * (w / 2 - 0.07 + 0.07 * math.sin(a * D)), sy * (h / 2 - 0.07 + 0.07 * math.cos(a * D)), 0.085) for sx, sy, r in ((1, 1, 1), (1, -1, 0), (-1, -1, 1), (-1, 1, 0)) for a in (np.linspace(0, 90, 6) if r else np.linspace(90, 0, 6))]
        put_drop("WindowGlow", "Shiny", tube("frame", at, edge, 0.036, mats["Shiny"], PINK if i == 2 else CYAN if i == 1 else srgb(0x8A5BFF), nv=8, close=True))
    front = facing((0, 1.68, 0.145), (0, 0, 1))
    at = lambda x, y, z=0.0: (lambda v: front(np.asarray(v, float) + (x, y, z)))
    put_drop("Window", "Leather", slab("title", at(0, 1.33, 0.012), 1.80, 0.34, 0.05, PINK, 0.022))
    put_drop("WindowGlow", "Shiny", text("バグ はっせい", at(-0.22, 1.33), 0.185, 0.042, IVORY, 0.014))
    for k, x in enumerate((0.52, 0.72)):  # まるいボタン 2 つ (かざり)
        put_drop("WindowGlow", "Shiny", ball("dot", at(x, 1.33), (0, 0, 0.040), (0.066, 0.066, 0.030), mats["Shiny"], (CYAN, YELLOW)[k], 20, 10))
    tri = [np.array((math.sin(a * D), math.cos(a * D))) * 0.56 for a in (0, 120, 240)]
    rounded = [tri[k] * 0.80 + 0.11 * np.array((math.sin(q * D), math.cos(q * D))) for k, a in enumerate((0, 120, 240)) for q in np.linspace(a - 60, a + 60, 8)]
    put_drop("WindowGlow", "Shiny", flat_shape(rounded, at(0, 0.44, 0.03), 0.06, YELLOW))
    put_drop("Window", "Leather", tube("mark", at(0, 0.44), [(0, 0.26, 0.072), (0, -0.01, 0.072)], [0.062, 0.040], mats["Shiny"], DARK, nv=16, flat=0.5), ball("mark", at(0, 0.44), (0, -0.13, 0.072), (0.056, 0.056, 0.030), mats["Shiny"], DARK, 14, 8))
    put_drop("WindowGlow", "Shiny", text("エラー", at(0, -0.42), 0.68, 0.030, srgb(0xFF4A5E), 0.05))
    for x, s, c in ((-0.45, "ぎゃあ", CYAN), (0.45, "うわあ", YELLOW)):
        put_drop("Window", "Leather", slab("button", at(x, -1.12, 0.03), 0.76, 0.38, 0.09, c, 0.035))
        put_drop("Window", "Leather", text(s, at(x, -1.12), 0.185, 0.082, DARK, 0.012))


def flat_shape(pts, seat, depth, color):
    """平たい形の板。pts: まわりの点 (x, y)"""
    n = len(pts)
    vs = [(x, y, z) for z in (-depth / 2, depth / 2) for x, y in pts]
    o = new_object("flat", seat(vs), [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mats["Shiny"], smooth=False)
    m = o.modifiers.new("tri", "TRIANGULATE")
    m.ngon_method = "CLIP"
    apply_modifiers(o)
    outward(o)
    box_uv(o, FELT_SIZE)
    return paint(o, color)


start()
make_body()
make_shells()
make_head()
make_limbs()
make_power()
make_wing()
make_drops()
top = ("Head", "BrowL", "BrowR", "LidL", "LidR")
same = {n + k: tuple(n + q for q in ("Leather", "Shiny", "Gold", "Steel")) for n in ("Cable", "Laser", "Window") for k in ("Leather", "Shiny", "Gold", "Steel")}
finish({**same, "Head": top, "LidL": ("LidL", "Head"), "LidR": ("LidR", "Head"), "Body": ("Body", "ShellL", "ShellR"), "ShellL": ("ShellL", "Body"), "ShellR": ("ShellR", "Body"), "JawL": ("JawL", "Head"), "JawR": ("JawR", "Head")})
