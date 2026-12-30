"""パンやの クマ (パリのボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_paris.py -- src/models/boss_paris.glb

つやのあるチョコレート色の、いばったパン職人。背中のかごに、長いバゲットを 10 本さしている。
Upper・Fore・Fist・Leg (うで・足) と Loaf・Pin・Flag (持ち物)、道に出す Roll・Rack・Tower は、原点を付け根にして置く (骨ではない)。
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_kit import *  # noqa: E402,F403
from boss_kit import mats  # noqa: E402

CHOCO, CHOCO_D, CARAMEL, INK = srgb(0xA65C30), srgb(0x6A3218), srgb(0xEDB677), srgb(0x1C0E0A)
WHITE, NAVY, RED, GOLD = srgb(0xF7F4EC), srgb(0x24407F), srgb(0xD8262F), srgb(0xFFC44A)
WOOD, WICKER, WICKER_D, STRAP = srgb(0xD9A05C), srgb(0xC98C48), srgb(0x7C4A1E), srgb(0x6A3516)
BAKED, TOAST, BURNT, CRUMB, FLOUR = srgb(0xE39A3E), srgb(0xB0601E), srgb(0x64300F), srgb(0xFFE9BE), srgb(0xFFF6E4)
mix = lambda a, c, t: tuple(np.array(a) * (1 - t) + np.array(c) * t)
clamp = lambda v: min(1.0, max(0.0, v))


def around(tree, a, y, out=0.0):
    """まっすぐ上の軸から見て、向き a (0 = 正面、+ = 右)・高さ y の表面の点と、面の向き"""
    d = np.array((math.sin(a), 0, math.cos(a)))
    hit, n, _, _ = tree.ray_cast(b(d * 3 + (0, y, 0)), b(-d))
    n = g(n)
    n = n if n @ d >= 0 else -n
    return g(hit) + n * out, n


def drape(tree, fn, nu, nv, out, thick, color):
    """体にまきつく布。fn(u, v) → (向き, 高さ)"""
    vs = [around(tree, *fn(u, v), out)[0] for u in np.linspace(0, 1, nu) for v in np.linspace(0, 1, nv)]
    o = new_object("drape", vs, grid_faces(nu, nv), mats["Skin"])
    m = o.modifiers.new("t", "SOLIDIFY")
    m.thickness, m.offset = thick, 0
    e = o.modifiers.new("b", "BEVEL")
    e.width, e.segments, e.limit_method = thick * 0.4, 2, "ANGLE"
    apply_modifiers(o)
    outward(o)
    o.data.shade_smooth()
    box_uv(o, FELT_SIZE)
    return paint(o, color)


def band(pts, ns, w, h, color, close=False, nv=10):
    """面にそって寝かせた帯。ns: 面の向き"""
    pts, ns = np.array(pts, float), unit(np.array(ns, float))
    t = unit(np.roll(pts, -1, 0) - np.roll(pts, 1, 0)) if close else unit(np.gradient(pts, axis=0))
    s = unit(np.cross(t, ns))
    vs = [p + x * math.cos(q) * w + n * math.sin(q) * h for p, x, n in zip(pts, s, ns) for q in np.linspace(0, 2 * math.pi, nv, endpoint=False)]
    o = outward(new_object("band", vs, grid_faces(len(pts), nv, close_u=close, close_v=True), mats["Skin"]))
    o.data.shade_smooth()
    box_uv(o, FELT_SIZE)
    return paint(o, color)


# --- パン -------------------------------------------------------------------

def bread(bn, place, L, R, cuts, nu, nv, seed=0.0, faces=(0.0,), slant=0.55, cut_end=False, fine=1):
    """長いパン。x の向きにのび、上 (+y) に切れこみ。faces: 切れこみの列の向き (0 = 上、+ = 正面)。cut_end: 左のはしを平らに切る"""
    def rad(x):
        s = min(1.0, abs(2 * x / L))
        if cut_end and x < 0:
            return R * (1 - 0.10 * s)
        return R * (max(0.0, 1 - s ** 3.4) ** 0.52 + 0.002) * (1 + 0.025 * math.sin(x / R * 2.1 + seed))

    def crust(p):
        x, y, z = p
        s = abs(2 * x / L)
        q = np.array(p) / R
        k = clamp(0.42 + 0.75 * speckle(q, 0.9, seed) + 0.30 * speckle(q, 2.6, seed + 4) + (0 if cut_end and x < 0 else 0.55 * max(0, s - 0.80) / 0.2))
        c = mix(BAKED, TOAST, k)
        c = mix(c, BURNT, 0.75 * clamp(speckle(q, 1.5, seed + 9) * 2.6 - 0.45))
        f = clamp((speckle(q * (0.5, 1, 1), 1.9, seed + 15) - 0.08) * 3.2) * clamp(0.75 + 0.5 * y / R)
        return mix(c, FLOUR, 0.30 * f)
    xs = np.sin(np.linspace(-math.pi / 2, math.pi / 2, nu)) * 0.75 + np.linspace(-1, 1, nu) * 0.25
    xs *= L / 2
    out = [paint(tube("crust", O, [(x, 0, 0) for x in xs], [rad(x) for x in xs], mats["Skin"], BAKED, nv=nv), crust)]
    at = lambda x, f, h: np.array((x, (rad(x) + h * R) * math.cos(f), (rad(x) + h * R) * math.sin(f)))
    span = L * 0.86
    lo = -span / 2 + (0.05 * L if cut_end else 0)
    for row, face in enumerate(faces):
        for i in range(cuts):
            c = lo + (i + 0.5 + 0.5 * (row % 2) * (len(faces) > 1) * 0.6) * span / cuts
            half = span / cuts * 0.60
            ts = np.linspace(-1, 1, 6 + 5 * fine)
            wide = lambda t: 0.34 * max(0.0, 1 - t * t) ** 0.65
            us = np.linspace(-1, 1, 5)
            pt = lambda t, u, h: at(np.clip(c + t * half, -L * 0.492, L * 0.492), face + slant * t + u * wide(t), h)
            vs = [pt(t, u, -0.03 + 0.10 * (1 - u * u) * (1 - t ** 4) + 0.014 * math.sin(t * 17 + i)) for t in ts for u in us]
            o = outward(new_object("cut", vs, grid_faces(len(ts), len(us)), mats["Skin"]))
            mid = pt(0, 0, 0)
            f0 = max(o.data.polygons, key=lambda f: f.area)
            if g(f0.normal) @ (mid * (0, 1, 1)) < 0:
                o.data.flip_normals()
            o.data.shade_smooth()
            box_uv(o, FELT_SIZE)
            out.append(paint(o, lambda p: mix(CRUMB, BAKED, clamp(0.12 + 0.9 * speckle(np.array(p) / R, 3.2, seed + i)))))
            for u, w, col in ((-1, 0.075, BURNT), (1, 0.050, TOAST)):  # 立ちあがった皮
                tt = np.linspace(-0.98, 0.98, 6 + 3 * fine)
                out.append(tube("lip", O, [pt(t, u, 0.015) for t in tt], w * R * np.sqrt(1 - tt ** 2 * 0.9), mats["Skin"], col, nv=5))
    for o in out:
        reshape(o, lambda p: np.asarray(place(np.array([p], float))[0]))
    put(bn, "Skin", *out)


# --- 体 ---------------------------------------------------------------------

def make_body():
    bone("Body", (0, 0.34, 0))
    prof = spline([(0.0, 0.300), (0.36, 0.305), (0.53, 0.370), (0.635, 0.510), (0.650, 0.660), (0.585, 0.830), (0.470, 0.960), (0.320, 1.050), (0.0, 1.080)], 30)
    prof[:, 0] = np.maximum(prof[:, 0], 0)
    coat = lathe("coat", O, prof, 48, mats["Skin"], WHITE, closed=True)

    def belly(p):
        k = math.exp(-((p[1] - 0.60) / 0.24) ** 2)
        return p * (1, 1, 0.88) + (0, 0, 0.115 * k * clamp(p[2] / 0.5))
    reshape(coat, belly)
    coat.data.update()
    put("Body", "Skin", coat)
    tree = bvh_of([coat])
    at = lambda a, y, out=0.0: around(tree, a, y, out)

    # 前の合わせ目と、二列の金ボタン
    for s in (-1, 1):
        seam = [at(s * a, y, 0.002)[0] for a, y in spline([(0.66, 0.985), (0.47, 0.86), (0.42, 0.74), (0.40, 0.66)], 12)]
        put("Body", "Skin", tube("seam", O, seam, 0.0105, mats["Skin"], NAVY, nv=7))
        for y in (0.800, 0.722):
            p, n = at(s * 0.27, y, 0.006)
            m = facing(p, n)
            put("Body", "Gold", lathe("button", lambda v, m=m: m(np.asarray(v)[:, [0, 2, 1]] * (1, -1, 1)), [(0.0, -0.01), (0.036, -0.01), (0.040, 0.004), (0.034, 0.018), (0.022, 0.014), (0.0, 0.020)], 14, mats["Gold"], GOLD, closed=True))
    # 前かけ
    top = lambda a: 0.655 + 0.018 * math.cos(a)
    put("Body", "Skin", drape(tree, lambda u, v: ((u - 0.5) * 2.75, top((u - 0.5) * 2.75) * v + (0.360 + 0.05 * abs(u - 0.5) * 2) * (1 - v)), 28, 7, 0.016, 0.020, NAVY))
    ring = [at(a, top(a) if abs(a) < 1.4 else top(1.4), 0.022) for a in np.linspace(-math.pi, math.pi, 48, endpoint=False)]
    put("Body", "Skin", band(*zip(*ring), 0.030, 0.014, srgb(0x17295A), close=True, nv=8))
    hem = [at(a, 0.378 + 0.05 * abs(a) / 1.375, 0.028) for a in np.linspace(-1.31, 1.31, 28)]
    put("Body", "Skin", band(*zip(*hem), 0.011, 0.005, WHITE, nv=6))
    p, n = at(0, 0.540, 0.030)
    m = facing(p, n)
    put("Body", "Skin", text("パンや", m, 0.165, 0.004, WHITE, 0.012))
    for a, y, turn in ((-0.74, 0.545, 0.3), (0.78, 0.560, -0.35)):  # 粉の手がた
        p, n = at(a, y, 0.027)
        m = facing(p, n, up=(math.sin(turn), math.cos(turn), 0))
        put("Body", "Skin", ball("paw", m, (0, -0.012, 0), (0.055, 0.043, 0.008), mats["Skin"], FLOUR, 14, 6))
        for i in range(4):
            q = (i - 1.5) * 0.52
            put("Body", "Skin", ball("toe", m, (math.sin(q) * 0.081, math.cos(q) * 0.074 - 0.012, 0), (0.0175, 0.023, 0.007), mats["Skin"], FLOUR, 8, 5))
    # うしろの結び目
    p, n = at(math.pi, top(1.4), 0.035)
    m = facing(p, n)
    put("Body", "Skin", ball("knot", m, (0, 0, 0.01), (0.038, 0.034, 0.028), mats["Skin"], NAVY, 14, 8))
    for s in (-1, 1):
        put("Body", "Skin", tube("bow", m, spline([(0, 0, 0.012), (s * 0.09, 0.045, 0.035), (s * 0.165, 0.010, 0.02), (s * 0.09, -0.03, 0.02), (0, 0, 0.012)], 18), 0.018, mats["Skin"], NAVY, nv=8, flat=0.5))
        put("Body", "Skin", tube("tail", m, spline([(0, 0, 0.01), (s * 0.05, -0.09, 0.02), (s * 0.075, -0.19, 0.0)], 10), np.linspace(0.015, 0.032, 10), mats["Skin"], NAVY, nv=8, flat=0.3))
    # かごの肩ひも
    for s in (-1, 1):
        over = lambda a, y: 0.012 + 0.040 * clamp((1.9 - a) / 0.5) * clamp((y - 0.80) / 0.08)  # スカーフを こえる
        path = [at(s * a, y, over(a, y)) for a, y in spline([(2.95, 0.84), (2.55, 0.97), (1.57, 1.030), (1.02, 0.980), (0.92, 0.86), (1.08, 0.74), (1.57, 0.700), (2.30, 0.70), (2.95, 0.74)], 44)]
        put("Body", "Leather", band(*zip(*path), 0.036, 0.013, STRAP, nv=8))
        p, n = at(s * 0.925, 0.835, 0.050)
        m = facing(p, n, up=(s * 0.25, 1, 0))
        put("Body", "Gold", tube("buckle", m, [(x * 0.050, y * 0.036, 0) for x, y in ((-1, -1), (0, -1.06), (1, -1), (1.05, 0), (1, 1), (0, 1.06), (-1, 1), (-1.05, 0))], 0.0095, mats["Gold"], GOLD, nv=8, close=True))
    # 3 色のスカーフ
    for y, c in zip((0.966, 0.926, 0.886), (NAVY, WHITE, RED)):
        ring = [at(a, y + 0.030 * (1 - math.cos(a)) / 2 - 0.040 * max(0, math.cos(a)) ** 3, 0.012)[0] for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
        put("Body", "Skin", tube("scarf", O, ring, 0.039, mats["Skin"], c, nv=8, close=True))


def make_scarf_knot():
    """あごの下の結び目と、ゆれる 2 本の先"""
    k = bone("Knot", (0, 0.838, 0.545))
    put("Knot", "Skin", ball("knot", O, k, (0.072, 0.058, 0.052), mats["Skin"], RED, 14, 8))
    for s in (-1, 1):
        for j, c in enumerate((NAVY, WHITE, RED)):
            off = (j - 1) * 0.036
            q = np.linspace(0, 1, 10)
            path = spline([k + (s * 0.02, 0, 0.012), k + (s * 0.085 + off * 0.5, -0.045 + s * off * 0.4, 0.036), k + (s * 0.155 + off, -0.150 + s * off * 0.45, 0.030)], 10)
            put("Knot", "Skin", tube("end", O, path, 0.015 + 0.015 * q, mats["Skin"], c, nv=7, flat=0.7))


def make_head():
    bone("Head", (0, 0.98, 0.02))
    head = ball("head", O, (0, 1.300, 0.0), (0.500, 0.425, 0.435), mats["Skin"], CHOCO, 40, 26)
    reshape(head, lambda p: p * (1 + 0.10 * clamp((1.34 - p[1]) / 0.25), 1, 1))
    muzzle = ball("muzzle", O, (0, 1.115, 0.335), (0.300, 0.205, 0.235), mats["Skin"], CARAMEL, 32, 18)
    tree = bvh_of([head, muzzle])
    put("Head", "Leather", paint(head, lambda p: mix(CHOCO_D, CHOCO, clamp(0.45 + (p[1] - 0.95) * 1.1 + max(0, p[2]) * 0.6))))
    put("Head", "Leather", paint(muzzle, lambda p: mix(srgb(0xC98A4C), CARAMEL, clamp((p[1] - 0.93) / 0.2))))
    eyelids(tree, 0.190, 1.405, 0.140, CHOCO_D, INK, "Leather", INK, sink=0.18, brow=0.066)
    grin(tree, "Head", 1.012, 0.190, 0.092, CHOCO_D, teeth=6, lift=0.035, gold=4)
    parts.setdefault(("Head", "Leather"), []).extend(parts.pop(("Head", "Felt")))  # 口のふちも、つやのある面に
    for s, k in ((-1, "L"), (1, "R")):
        # 耳
        put("Head", "Leather", ball("ear", Seat((s * 0.435, 1.615, -0.03), roll=-s * 30), (0, 0, 0), (0.150, 0.150, 0.080), mats["Skin"], CHOCO, 22, 14))
        put("Head", "Leather", ball("inner", Seat((s * 0.440, 1.622, 0.028), roll=-s * 30), (0, 0, 0), (0.092, 0.092, 0.040), mats["Skin"], CARAMEL, 18, 9))
        # くるんと はねた 口ひげ
        c = bone("Mus" + k, (s * 0.025, 1.158, 0.575))
        path = spline([c + (-s * 0.015, 0.006, -0.012), c + (s * 0.095, -0.020, 0.012), c + (s * 0.215, -0.012, -0.020), c + (s * 0.325, 0.060, -0.050), c + (s * 0.355, 0.135, -0.055), c + (s * 0.300, 0.180, -0.045), c + (s * 0.248, 0.145, -0.036), c + (s * 0.272, 0.102, -0.032)], 34)
        put("Mus" + k, "Leather", tube("mustache", O, path, np.interp(np.linspace(0, 1, 34), [0, 0.06, 0.22, 0.45, 0.8, 1], [0.020, 0.036, 0.046, 0.030, 0.017, 0.012]), mats["Skin"], INK, nv=10))
    nose = ball("nose", O, (0, 1.232, 0.555), (0.088, 0.062, 0.058), mats["Skin"], INK, 22, 14)
    put("Head", "Leather", reshape(nose, lambda p: p * (1 - 0.45 * clamp((1.232 - p[1]) / 0.062), 1, 1)))


def make_hat():
    """高いコック帽。ひだのある、ふくらんだ頭"""
    c = bone("Hat", (0, 1.590, -0.02))
    seat = Seat(c, back=5, roll=-5)
    put("Hat", "Skin", lathe("band", seat, [(0.0, 0.02), (0.330, 0.0), (0.356, 0.004), (0.362, 0.020), (0.350, 0.170), (0.335, 0.185), (0.0, 0.185)], 48, mats["Skin"], WHITE, closed=True))
    prof = spline([(0.325, 0.160), (0.345, 0.215), (0.425, 0.330), (0.450, 0.430), (0.400, 0.530), (0.250, 0.585), (0.0, 0.595)], 18)
    prof[:, 0] = np.maximum(prof[:, 0], 0)
    puff = lathe("puff", O, prof, 70, mats["Skin"], WHITE, closed=True)

    def fold(p):
        a, r = math.atan2(p[0], p[2]), math.hypot(p[0], p[2])
        k = clamp((p[1] - 0.17) / 0.10) * clamp(r / 0.30)
        d = 0.050 * k * (abs(math.cos(a * 7)) - 0.55)
        return p * (1 + d / max(r, 0.05), 1, 1 + d / max(r, 0.05)) + (0, 0.020 * math.sin(a * 2 + 0.6) * k, 0)
    paint(reshape(puff, fold), lambda p: mix(srgb(0xDAD6CC), WHITE, clamp(0.5 + 6 * (abs(math.cos(math.atan2(p[0], p[2]) * 7)) - 0.3) * clamp((0.56 - p[1]) / 0.05))))
    put("Hat", "Skin", reshape(puff, lambda p: seat([p])[0]))
    stripe = lambda y, col: put("Hat", "Skin", tube("stripe", seat, [(math.sin(a) * 0.360, y, math.cos(a) * 0.360) for a in np.linspace(0, 2 * math.pi, 44, endpoint=False)], 0.013, mats["Skin"], col, nv=6, close=True))
    stripe(0.052, NAVY)
    stripe(0.086, RED)


def make_basket():
    """背中の、あんだ かご"""
    c = bone("Basket", (0, 0.62, -0.50))
    mid = np.array((0, 0, -0.745))
    size = lambda y: 0.285 + 0.115 * clamp((y - 0.44) / 0.52)
    oval = lambda a, r, y: np.array((math.sin(a) * r, y, math.cos(a) * r * 0.66)) + mid
    ribs = 20
    rows = np.linspace(0.475, 0.920, 8)
    for i, y in enumerate(rows):
        ring = [oval(a, size(y) + 0.013 * math.cos(a * ribs / 2 + math.pi * i), y) for a in np.linspace(0, 2 * math.pi, ribs * 2, endpoint=False)]
        put("Basket", "Skin", paint(tube("weave", O, ring, 0.0330, mats["Skin"], WICKER, nv=5, close=True), lambda p, i=i: mix(WICKER_D, WICKER, clamp(0.72 + 0.8 * speckle(p, 9, i)))))
    put("Basket", "Skin", lathe("lining", lambda v: np.asarray(v) * (1, 1, 0.66) + mid, [(0.0, 0.445), (size(0.45) - 0.01, 0.445), (size(0.93) - 0.014, 0.93), (size(0.93) - 0.034, 0.93), (size(0.70) - 0.03, 0.70), (0.0, 0.70)], 30, mats["Skin"], WICKER_D, closed=True))
    for ph in (0, math.pi):  # なわ編みのふち
        put("Basket", "Skin", tube("rim", O, [oval(a, size(0.95) + 0.016 * math.cos(a * 13 + ph), 0.950 + 0.016 * math.sin(a * 13 + ph)) for a in np.linspace(0, 2 * math.pi, 78, endpoint=False)], 0.026, mats["Skin"], WICKER, nv=6, close=True))
    put("Basket", "Skin", tube("foot", O, [oval(a, size(0.45) + 0.004, 0.452) for a in np.linspace(0, 2 * math.pi, 36, endpoint=False)], 0.030, mats["Skin"], WICKER_D, nv=6, close=True))


# --- うで・足・持ち物 (原点が付け根。うで・足は下へのびる) -----------------------

UPPER, FORE = 0.285, 0.265


def make_limbs():
    cap = lambda r: [(r * math.sin(q), r * math.cos(q)) for q in np.linspace(0, math.pi / 2, 5)]
    put("Upper", "Skin", lathe("upper", O, cap(0.170) + [(0.165, -0.10), (0.148, -UPPER)] + [(x, -UPPER - y) for x, y in cap(0.148)[::-1]], 22, mats["Skin"], WHITE, closed=True))
    put("Fore", "Skin", lathe("fore", O, cap(0.148) + [(0.146, -0.08), (0.140, -FORE + 0.07), (0.0, -FORE + 0.06)], 22, mats["Skin"], WHITE, closed=True))
    put("Fore", "Skin", lathe("cuff", O, [(0.10, -FORE + 0.10), (0.158, -FORE + 0.095), (0.168, -FORE + 0.080), (0.168, -FORE + 0.010), (0.158, -FORE - 0.005), (0.10, -FORE - 0.002)], 24, mats["Skin"], WHITE, closed=True))
    put("Fore", "Skin", tube("piping", O, [(math.sin(a) * 0.168, -FORE + 0.082, math.cos(a) * 0.168) for a in np.linspace(0, 2 * math.pi, 36, endpoint=False)], 0.010, mats["Skin"], NAVY, nv=6, close=True))
    put("Fore", "Leather", tube("wrist", O, [(0, -FORE + 0.06, 0), (0, -FORE - 0.05, 0)], [0.105, 0.100], mats["Skin"], CHOCO, nv=20))
    # にぎった手。z の向きの棒をにぎる
    hold = np.array((0, -0.115, 0))
    put("Fist", "Leather", ball("palm", O, hold + (-0.030, 0.020, 0), (0.115, 0.115, 0.135), mats["Skin"], CHOCO, 18, 12))
    for i in range(4):
        z = (i - 1.5) * 0.064
        r = 0.098 - 0.008 * abs(i - 1.3)
        q = np.linspace(-2.1, 1.15, 10)
        put("Fist", "Leather", tube("finger", O, [hold + (math.sin(a) * r, -math.cos(a) * r, z) for a in q], 0.044 * np.minimum(1, np.interp(q, [-2.1, 0.8, 1.15], [1, 1, 0.45])), mats["Skin"], CHOCO, nv=9))
    put("Fist", "Leather", tube("thumb", O, spline([hold + (0.02, 0.10, 0.075), hold + (0.090, 0.055, 0.100), hold + (0.118, -0.010, 0.060)], 9), [0.040, 0.044, 0.046, 0.046, 0.045, 0.043, 0.038, 0.028, 0.010], mats["Skin"], CHOCO, nv=12))
    # ズボン (長さ 0.30 で作り、ゲーム側でのばす)
    put("Leg", "Skin", lathe("leg", O, cap(0.165) + [(0.165, -0.10), (0.150, -0.24), (0.156, -0.285), (0.140, -0.300), (0.0, -0.300)], 28, mats["Skin"], srgb(0x47506B), closed=True))
    # 木ぐつ
    for s, k in ((-1, "L"), (1, "R")):
        c = bone("Foot" + k, (s * 0.275, 0.170, 0.0))
        shoe = ball("sabot", O, (0, 0, 0), (0.160, 0.115, 0.265), mats["Skin"], WOOD, 28, 18)

        def form(p, c=c, s=s):
            x, y, z = p
            t = clamp((z + 0.02) / 0.285)
            y = max(y, -0.085) * (1 - 0.30 * t) + 0.090 * t ** 3
            return np.array((x * (1 - 0.30 * t ** 2) + s * 0.02, y + 0.085, z + 0.085)) + (c[0], 0, c[2])
        reshape(shoe, form)
        put("Foot" + k, "Shiny", paint(shoe, lambda p: mix(srgb(0xA66A30), WOOD, clamp(0.55 + 0.42 * math.sin(p[1] * 120 + 3 * speckle(p, 5)) + p[1]))))
        put("Foot" + k, "Skin", tube("sock", O, [c + (0, y, 0) for y in (-0.06, 0.0, 0.05, 0.07)], [0.128, 0.128, 0.132, 0.118], mats["Skin"], WHITE, nv=24))
        put("Foot" + k, "Skin", tube("ring", O, [c + (math.sin(a) * 0.132, 0.030, math.cos(a) * 0.132) for a in np.linspace(0, 2 * math.pi, 30, endpoint=False)], 0.016, mats["Skin"], RED, nv=7, close=True))
        put("Foot" + k, "Shiny", tube("heel", O, [c + (s * 0.02, -0.170, -0.075), c + (s * 0.02, -0.100, -0.075)], [0.098, 0.106], mats["Skin"], srgb(0x8A5526), nv=24))


def make_goods():
    upright = lambda v: np.asarray(v, float)[:, [2, 0, 1]]  # x へのびたパンを、上へのびて 切れこみが正面の形に
    bread("Loaf", lambda v: upright(np.asarray(v) + (0.5, 0, 0)), 1.0, 0.070, 5, 20, 10, seed=2)
    # めん棒 (にぎる所が原点)
    put("Pin", "Shiny", paint(lathe("pin", O, spline([(0.0, -0.105), (0.034, -0.095), (0.044, -0.060), (0.034, 0.0), (0.034, 0.090), (0.036, 0.115)], 9).tolist() + [(0.095, 0.120), (0.108, 0.135), (0.108, 0.605), (0.095, 0.620)] + spline([(0.036, 0.625), (0.034, 0.660), (0.046, 0.740), (0.034, 0.775), (0.0, 0.785)], 9).tolist(), 20, mats["Shiny"], WOOD, closed=True),
                              lambda p: RED if p[1] < 0.112 or p[1] > 0.628 else mix(srgb(0xB57A3C), srgb(0xEDBE80), clamp(0.6 + 0.5 * speckle(np.array(p) * (6, 0.8, 6), 2.4)))))
    # 白い旗
    put("Flag", "Shiny", tube("stick", O, [(0, -0.14, 0), (0, 0.88, 0)], 0.022, mats["Shiny"], WOOD, nv=12))
    put("Flag", "Gold", ball("knob", O, (0, 0.90, 0), 0.040, mats["Gold"], GOLD, 12, 8))
    wave = lambda x: 0.030 * math.sin(x * 11)
    nu, nv = 18, 5
    o = new_object("flag", [(0.01 + 0.62 * u, 0.44 + 0.40 * v - 0.03 * u * u, wave(0.62 * u)) for u in np.linspace(0, 1, nu) for v in np.linspace(0, 1, nv)], grid_faces(nu, nv), mats["Skin"])
    m = o.modifiers.new("t", "SOLIDIFY")
    m.thickness, m.offset = 0.014, 0
    apply_modifiers(o)
    outward(o)
    o.data.shade_smooth()
    box_uv(o, FELT_SIZE)
    put("Flag", "Skin", paint(o, WHITE))
    word = text("まいった", O, 0.146, 0, NAVY, 0.008)
    put("Flag", "Skin", reshape(word, lambda p: p + (0.325, 0.625, wave(p[0] + 0.315) + 0.010)))


def make_drops():
    """道に出す物。大きさはゲームの当たりに合わせてある"""
    # ころがる 太いバゲット (半径 0.475。まん中が原点)
    bread("Roll", O, 2.36, 0.468, 4, 32, 22, seed=1, faces=(0.0, 2.1, 4.2), slant=0.42, fine=2)

    # くぐるパンのたな。パン職人の木べら 2 本で、太いバゲット 3 本を ささえる (下 0.87、上 3.4)
    for i in range(3):
        bread("Rack", lambda v, i=i: np.asarray(v) * (1, 1, 1) + (0, 1.268 + i * 0.780, 0.05), 2.36, 0.388, 4, 26, 16, seed=5 + i * 3, faces=(1.2,), slant=0.40, fine=2)
        for s in (-1, 1):
            for dx, c in ((-0.05, NAVY), (0.0, WHITE), (0.05, RED)):
                ring = [np.array((s * 0.507 + dx, 1.268 + i * 0.780 + math.cos(q) * 0.394, 0.05 + math.sin(q) * 0.394)) for q in np.linspace(0, 2 * math.pi, 22, endpoint=False)]
                put("Rack", "Skin", band(ring, [r - (r[0], 1.268 + i * 0.780, 0.05) for r in ring], 0.026, 0.026, c, close=True, nv=4))
    grain = lambda p: mix(srgb(0xA96E34), WOOD, clamp(0.6 + 0.5 * speckle(np.array(p) * (5, 0.6, 5), 2)))
    for s in (-1, 1):
        put("Rack", "Shiny", paint(tube("shaft", O, [(s * 0.86, y, -0.38) for y in np.linspace(0.02, 2.9, 24)], 0.058, mats["Shiny"], WOOD, nv=14), grain))
        put("Rack", "Shiny", paint(slab("blade", lambda v, s=s: np.asarray(v) + (s * 0.86, 3.02, -0.38), 0.56, 0.76, 0.06, WOOD, 0.028), grain))
        put("Rack", "Shiny", lathe("foot", lambda v, s=s: np.asarray(v) + (s * 0.86, 0, -0.38), [(0.0, 0.0), (0.150, 0.0), (0.155, 0.03), (0.075, 0.085), (0.0, 0.09)], 24, mats["Shiny"], srgb(0x8A5526), closed=True))

    # 道に突きささった、巨大なパン (高さ 3.6)
    lean = Seat((0, 0, 0), back=3, roll=-3)
    bread("Tower", lambda v: lean(np.asarray(v, float)[:, [2, 0, 1]] * (1, 1, 1) + (0, 1.79, 0)), 3.58, 0.86, 4, 34, 26, seed=8, faces=(0.0, 2.1, -2.1), slant=0.50, cut_end=True, fine=2)
    r = np.random.default_rng(4)
    for i in range(18):  # 根もとに ちった、パンのかけらと粉
        a = i / 18 * 2 * math.pi + r.uniform(-0.1, 0.1)
        q = r.uniform(0.07, 0.17)
        d = 0.80 + r.uniform(0, 0.10)
        o = ball("crumb", O, (math.sin(a) * d, q * 0.55, math.cos(a) * d), (q * 1.2, q * 0.8, q), mats["Skin"], BAKED, 8, 6)
        put("Tower", "Skin", paint(reshape(o, lambda p: p + (0.03 * speckle(p, 9), 0.03 * speckle(p, 9, 3), 0)), CRUMB if i % 3 else TOAST))


start()
make_body()
make_scarf_knot()
make_head()
make_hat()
make_basket()
make_limbs()
make_goods()
make_drops()
for objs in parts.values():  # 絵を貼らない材質だけなので、UV は持たせない (軽くなる)
    for o in objs:
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
head = ("Head", "Hat", "BrowL", "BrowR", "LidL", "LidR")
finish({"Head": head, "Hat": head, "LidL": ("LidL", "Head"), "LidR": ("LidR", "Head"), "Body": ("Body", "Head", "Knot", "Basket"), "Basket": ("Basket", "Body"), "Knot": ("Knot", "Body", "Head")})
