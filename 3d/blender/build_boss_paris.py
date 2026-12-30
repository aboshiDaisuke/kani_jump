"""パンやの クマ (パリのボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_paris.py -- src/models/boss_paris.glb

つやのあるチョコレート色の、いばったパン職人。背中のかごに、長いバゲットを 10 本さしている。
Upper・Fore・Fist・Leg (うで・足) と Loaf・Pin・Flag (持ち物)、道に出す Roll・Rack・Tower は、原点を付け根にして置く (骨ではない)。

材質: Coat 短い毛 / Skin 白い布 / Crust パン / Leather ひも・鼻・ひげ / Wood 木 / Wicker かご / Flour 粉 / Dust まう粉
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_kit import *  # noqa: E402,F403
from boss_kit import mats, pivots  # noqa: E402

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


def fuzz(p, base, seed=0.0):
    """毛なみの色。束ごとに 濃さがちがい、先は明るい"""
    p = np.array(p, float)
    k = 0.60 * speckle(p * (1, 0.42, 1), 17, seed) + 0.55 * speckle(p * (1, 0.5, 1), 38, seed + 3)
    dark, light = mix(base, CHOCO_D, 0.55), mix(base, srgb(0xE0A068), 0.42)
    return mix(base, light, clamp(k * 1.6)) if k > 0 else mix(base, dark, clamp(-k * 1.6))


def lock(bn, p, n, d, length, w, c0, c1, kind="Coat", tip=0.010, curl=0.0, nv=5):
    """ねかせた毛の束。p から d の向きへ、面 (n) にそって のびる"""
    p, n = np.array(p, float), unit(np.array(n, float))
    d = unit(np.array(d, float) - n * (np.array(d, float) @ n))
    x = np.cross(n, d)
    ts = np.linspace(0, 1, 6)
    path = [p + d * length * t + n * (0.004 + 0.5 * w * math.sin(math.pi * t) + (tip - 0.004) * t * t) + x * curl * t * t for t in ts]
    o = tube("lock", O, path, w * np.array((0.45, 0.92, 1.0, 0.78, 0.42, 0.04)), mats["Skin"], c0, nv=nv, flat=0.42, up=n)
    return put(bn, kind, paint(o, lambda q: mix(c0, c1, clamp(((q - p) @ d) / length) ** 1.5)))


def blob(bn, at, a, y, r, color, seed=0, wide=1.0, kind="Flour", n=18):
    """面に はりついた、うすい汚れ。at(向き, 高さ, うき) → (点, 面の向き)"""
    size = lambda q: r * (1 + 0.16 * math.sin(2 * q + seed) + 0.12 * math.sin(3 * q + seed * 2.1)) * 0.8
    d = max(0.2, np.linalg.norm(at(a, y)[0] * (1, 0, 1)))
    spot = lambda q, t, h: at(a + math.sin(q) * size(q) * t * wide / d, y + math.cos(q) * size(q) * t, h)[0]
    qs = np.linspace(0, 2 * math.pi, n, endpoint=False)
    vs = [spot(0, 0, 0.0045)] + [spot(q, 0.6, 0.0040) for q in qs] + [spot(q, 1, -0.002) for q in qs]
    fs = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n) for i in range(n)]
    o = new_object("blob", vs, fs, mats["Skin"])
    if sum(g(f.normal) @ at(a, y)[1] for f in o.data.polygons) < 0:
        o.data.flip_normals()
    return put(bn, kind, paint(o, color))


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
        c = mix(mix(srgb(0xF2B45C), BAKED, clamp(k * 2.5)), TOAST, clamp(k * 1.25 - 0.15))  # うすい所・きつね色・こげ茶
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
            out.append(paint(o, lambda p, f1=face, c=c, half=half: mix(mix(CRUMB, srgb(0xF6C877), clamp(0.25 + 1.0 * speckle(np.array(p) / R, 3.2, seed + i))), TOAST, 0.8 * clamp((abs(p[0] - c) / half - 0.62) / 0.34))))
            for u, w, col in ((-1, 0.088, BURNT), (1, 0.055, TOAST)):  # 立ちあがった皮
                tt = np.linspace(-0.98, 0.98, 6 + 3 * fine)
                out.append(tube("lip", O, [pt(t, u * 1.04, 0.045 if u < 0 else 0.012) for t in tt], w * R * (1 - tt ** 2) ** 0.75 + 0.02 * R, mats["Skin"], col, nv=5))
    for o in out:
        reshape(o, lambda p: np.asarray(place(np.array([p], float))[0]))
    put(bn, "Crust", *out)


# --- 体 ---------------------------------------------------------------------

def make_body():
    bone("Body", (0, 0.34, 0))
    prof = spline([(0.0, 0.300), (0.36, 0.305), (0.53, 0.370), (0.635, 0.510), (0.650, 0.660), (0.585, 0.830), (0.470, 0.960), (0.320, 1.050), (0.0, 1.080)], 32)
    prof[:, 0] = np.maximum(prof[:, 0], 0)
    coat = lathe("coat", O, prof, 56, mats["Skin"], WHITE, closed=True)

    def belly(p):
        k = math.exp(-((p[1] - 0.60) / 0.24) ** 2)
        return p * (1, 1, 0.88) + (0, 0, 0.115 * k * clamp(p[2] / 0.5))
    reshape(coat, belly)

    def wrinkle(p):  # ボタンに引っぱられる しわと、わきの たるみ
        a, r = math.atan2(p[0], p[2]), math.hypot(p[0], p[2])
        q = math.atan2(p[1] - 0.76, abs(a) - 0.27)
        d = math.hypot((p[1] - 0.76) * 1.4, (abs(a) - 0.27) * 0.55)
        k = 0.014 * math.exp(-((d - 0.15) / 0.09) ** 2) * math.cos(q * 6) if abs(a) < 1.2 else 0
        k += 0.016 * math.exp(-((abs(a) - 1.75) / 0.55) ** 2) * math.sin(p[1] * 62 + 2.5 * math.sin(a * 3)) * clamp((p[1] - 0.62) / 0.08)
        k += 0.012 * math.exp(-((abs(a) - math.pi) / 0.7) ** 2) * math.sin(a * 16) * clamp((0.95 - p[1]) / 0.2)
        return p * (1 + k / max(r, 0.2), 1, 1 + k / max(r, 0.2))
    reshape(coat, wrinkle)
    paint(coat, lambda p: mix(WHITE, srgb(0xDCCDB0), 0.55 * clamp(0.9 * speckle(p, 5, 2) + 1.1 * (0.78 - p[1]))))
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
    # むねのポケットに、温度計と 麦の穂
    put("Body", "Skin", drape(tree, lambda u, v: (-0.50 - 0.27 * u, 0.695 + 0.072 * v - 0.010 * math.sin(math.pi * u) * (1 - v)), 9, 6, 0.014, 0.014, WHITE))
    put("Body", "Skin", tube("welt", O, [at(-0.49 - 0.29 * u, 0.767, 0.022)[0] for u in np.linspace(0, 1, 8)], 0.0085, mats["Skin"], NAVY, nv=6))
    p, n = at(-0.57, 0.758, 0.014)
    m = facing(p, n, up=(0.12, 1, 0))
    put("Body", "Steel", tube("thermo", m, [(0, -0.03, 0), (0, 0.050, 0.006)], 0.0065, mats["Skin"], srgb(0xD5DBE4), nv=7))
    put("Body", "Steel", ball("dial", m, (0, 0.066, 0.008), (0.024, 0.024, 0.010), mats["Skin"], srgb(0xD5DBE4), 14, 7))
    put("Body", "Flour", ball("face", m, (0, 0.066, 0.013), (0.018, 0.018, 0.008), mats["Skin"], WHITE, 12, 6))
    put("Body", "Leather", tube("hand", m, [(0, 0.066, 0.022), (0.008, 0.077, 0.021)], 0.0028, mats["Skin"], RED, nv=5))
    p, n = at(-0.70, 0.762, 0.014)
    wheat("Body", facing(p, n, up=(-0.35, 1, 0)), 0.062, srgb(0xE6B24C))
    # 前かけ。粉をかぶっている
    dusty = lambda p: mix(mix(srgb(0x182C60), NAVY, clamp(0.6 + speckle(p, 7))), FLOUR, 0.50 * clamp(2.2 * speckle(p, 5.5, 9) + 1.6 * speckle(p, 19, 4) - 0.35 + 1.2 * max(0, 0.45 - p[1])))
    top = lambda a: 0.655 + 0.018 * math.cos(a)
    put("Body", "Skin", drape(tree, lambda u, v: ((u - 0.5) * 2.75, top((u - 0.5) * 2.75) * v + (0.360 + 0.05 * abs(u - 0.5) * 2) * (1 - v)), 34, 9, 0.016, 0.020, dusty))
    ring = [at(a, top(a) if abs(a) < 1.4 else top(1.4), 0.031) for a in np.linspace(-math.pi, math.pi, 48, endpoint=False)]
    put("Body", "Skin", band(*zip(*ring), 0.030, 0.014, srgb(0x17295A), close=True, nv=8))
    hem = [at(a, 0.378 + 0.05 * abs(a) / 1.375, 0.028) for a in np.linspace(-1.31, 1.31, 28)]
    put("Body", "Skin", band(*zip(*hem), 0.011, 0.005, WHITE, nv=6))
    p, n = at(0, 0.540, 0.030)
    m = facing(p, n)
    put("Body", "Flour", text("パンや", m, 0.165, 0.004, WHITE, 0.012))
    for a, y, turn in ((-0.74, 0.545, 0.3), (0.78, 0.560, -0.35)):  # 粉の手がた
        p, n = at(a, y, 0.027)
        m = facing(p, n, up=(math.sin(turn), math.cos(turn), 0))
        put("Body", "Flour", ball("paw", m, (0, -0.012, 0), (0.055, 0.043, 0.008), mats["Skin"], FLOUR, 14, 6))
        for i in range(4):
            q = (i - 1.5) * 0.52
            put("Body", "Flour", ball("toe", m, (math.sin(q) * 0.081, math.cos(q) * 0.074 - 0.012, 0), (0.0175, 0.023, 0.007), mats["Skin"], FLOUR, 8, 5))
    # しみ: 粉・バター・チョコ
    skirt = lambda a, y, out=0.0: at(a, y, out + 0.0265)
    for a, y, r, c, seed, w in ((-0.36, 0.445, 0.040, FLOUR, 1, 1.6), (0.40, 0.435, 0.026, srgb(0xE8B84A), 2, 1.0), (0.47, 0.462, 0.012, srgb(0xE8B84A), 4, 1.0), (-0.47, 0.608, 0.020, srgb(0x5A2E16), 3, 1.3), (0.52, 0.610, 0.030, FLOUR, 5, 1.8), (-1.02, 0.47, 0.034, FLOUR, 6, 1.2)):
        blob("Body", skirt, a, y, r, c, seed, w)
    # すその ぬい目
    put("Body", "Flour", *stitches([at(a, 0.400 + 0.05 * abs(a) / 1.375, 0.027)[0] for a in np.linspace(-1.28, 1.28, 40)], 0.026, 0.030, 0.0045, srgb(0xC9D3EA)))
    # 右のポケットに、あわだて器と へら
    put("Body", "Skin", drape(tree, lambda u, v: (0.98 + 0.42 * u, 0.435 + 0.135 * v - 0.014 * math.sin(math.pi * u) * (1 - v)), 11, 7, 0.038, 0.018, lambda p: mix(srgb(0x1B316A), srgb(0x30509A), clamp((p[1] - 0.44) / 0.12))))
    put("Body", "Flour", *stitches([at(0.99 + 0.40 * u, 0.557, 0.049)[0] for u in np.linspace(0, 1, 14)], 0.020, 0.018, 0.0042, srgb(0xC9D3EA)))
    p, n = at(1.09, 0.560, 0.040)
    m = facing(p, n, up=(0.10, 1, -0.05))
    put("Body", "Wood", tube("grip", m, [(0, -0.06, 0), (0, 0.045, 0.004), (0, 0.055, 0.004)], [0.013, 0.015, 0.010], mats["Skin"], WOOD, nv=8))
    for q in np.linspace(0, math.pi, 4, endpoint=False):
        put("Body", "Steel", tube("wire", m, [(math.cos(q) * 0.036 * math.sin(e) ** 0.8, 0.050 + 0.075 * (1 - math.cos(e)), 0.004 + math.sin(q) * 0.030 * math.sin(e) ** 0.8) for e in np.linspace(0.001, math.pi - 0.001, 11)] + [(-math.cos(q) * 0.036 * math.sin(e) ** 0.8, 0.050 + 0.075 * (1 - math.cos(e)), 0.004 - math.sin(q) * 0.030 * math.sin(e) ** 0.8) for e in np.linspace(math.pi - 0.3, 0.001, 9)], 0.0036, mats["Skin"], srgb(0xD5DBE4), nv=4))
    p, n = at(1.29, 0.560, 0.040)
    m = facing(p, n, up=(-0.12, 1, 0))
    put("Body", "Wood", tube("grip", m, [(0, -0.06, 0), (0, 0.060, 0.004)], 0.012, mats["Skin"], RED, nv=8))
    put("Body", "Steel", slab("blade", lambda v: m(np.asarray(v) + (0, 0.115, 0.004)), 0.058, 0.110, 0.010, srgb(0xD5DBE4), 0.004))
    # 左の こしに はさんだ、チェックの ふきん
    check = lambda p: mix(FLOUR, RED, 0.5 * (math.sin(math.atan2(p[0], p[2]) * 62) > 0) + 0.5 * (math.sin(p[1] * 95) > 0))
    for k, (a0, a1, y0) in enumerate(((-1.03, -1.27, 0.400), (-1.17, -1.40, 0.450))):
        put("Body", "Skin", drape(tree, lambda u, v: (a0 + (a1 - a0) * u + 0.02 * math.sin(v * 5), y0 + (0.672 - y0) * v + 0.012 * math.cos(u * 7) * (1 - v)), 11, 12, 0.052 - 0.012 * k, 0.012, check))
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
        for q in range(3, 41, 4):  # ひもの ぬい目と あな
            hole = 9 < q < 20
            c = np.array(path[q][0]) + np.array(path[q][1]) * 0.0125
            put("Body", "Leather", ball("hole", O, c, 0.0075 if hole else 0.0055, mats["Skin"], INK if hole else srgb(0xD9A86A), 7, 4))
        p, n = at(s * 0.925, 0.835, 0.050)
        m = facing(p, n, up=(s * 0.25, 1, 0))
        put("Body", "Gold", tube("buckle", m, [(x * 0.050, y * 0.036, 0) for x, y in ((-1, -1), (0, -1.06), (1, -1), (1.05, 0), (1, 1), (0, 1.06), (-1, 1), (-1.05, 0))], 0.0095, mats["Gold"], GOLD, nv=8, close=True))
    # 3 色のスカーフ
    for y, c in zip((0.966, 0.926, 0.886), (NAVY, WHITE, RED)):
        ring = [at(a, y + 0.030 * (1 - math.cos(a)) / 2 - 0.040 * max(0, math.cos(a)) ** 3, 0.012)[0] for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
        put("Body", "Skin", tube("scarf", O, ring, 0.038 * (1 + 0.10 * np.sin(np.arange(40) * 1.7 + y * 90)), mats["Skin"], c, nv=8, close=True))


def wheat(bn, m, h, color, kind="Leather"):
    """麦の穂"""
    put(bn, kind, tube("stem", m, [(0, -h * 0.5, 0), (0, h * 0.9, 0.006)], h * 0.030, mats["Skin"], color, nv=5))
    for i in range(4):
        for s in (-1, 1):
            y = h * (0.28 + 0.17 * i)
            put(bn, kind, tube("grain", m, [(0, y, 0.004), (s * h * 0.10, y + h * 0.10, 0.012), (s * h * 0.13, y + h * 0.24, 0.008)], h * np.array((0.02, 0.070, 0.008)), mats["Skin"], color, nv=6))
    put(bn, kind, tube("grain", m, [(0, h * 0.92, 0.004), (0, h * 1.04, 0.010), (0, h * 1.20, 0.006)], h * np.array((0.02, 0.070, 0.008)), mats["Skin"], color, nv=6))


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
    head = ball("head", O, (0, 1.300, 0.0), (0.500, 0.425, 0.435), mats["Skin"], CHOCO, 56, 38)
    reshape(head, lambda p: p * (1 + 0.10 * clamp((1.34 - p[1]) / 0.25), 1, 1) * (1 + 0.010 * speckle(p * (1, 0.42, 1), 15)))
    muzzle = ball("muzzle", O, (0, 1.115, 0.335), (0.300, 0.205, 0.235), mats["Skin"], CARAMEL, 34, 20)
    # まん中の みぞと、ひげの はえる ふくらみ
    reshape(muzzle, lambda p: p + (0, 0, 0.018 * math.exp(-((abs(p[0]) - 0.12) / 0.07) ** 2) - 0.012 * math.exp(-(p[0] / 0.022) ** 2)) * np.array(clamp((p[2] - 0.42) / 0.1)))
    tree, skull = bvh_of([head, muzzle]), bvh_of([head])

    def pelt(p):
        near = math.sqrt((p[0] / 0.40) ** 2 + ((p[1] - 1.10) / 0.27) ** 2)  # 口のまわりは うすい茶
        c = mix(CHOCO, srgb(0xD9965A), 0.75 * clamp((1.25 - near) / 0.45) * clamp(p[2] / 0.15))
        c = mix(c, CHOCO_D, 0.75 * clamp((p[1] - 1.42) / 0.20 - 0.4 * max(0, p[2])))
        c = mix(c, CHOCO_D, 0.55 * clamp(0.2 - p[2] * 2.2))
        return fuzz(p, c)
    put("Head", "Coat", paint(head, pelt))
    put("Head", "Coat", paint(muzzle, lambda p: fuzz(p, mix(srgb(0xC98A4C), srgb(0xF2C48C), clamp((p[1] - 0.96) / 0.2)), 5)))
    for s in (-1, 1):
        for x, y in ((0.10, 1.095), (0.15, 1.075), (0.135, 1.120), (0.19, 1.105)):  # ひげの はえる 点
            put("Head", "Leather", ball("dot", O, on(tree, s * x, y - 0.035, -0.001), 0.0085, mats["Skin"], CHOCO_D, 7, 5))
    eyelids(tree, 0.190, 1.405, 0.140, CHOCO_D, INK, "Leather", INK, sink=0.18)
    r = 0.140
    for s, k in ((-1, "L"), (1, "R")):
        parts.pop(("Brow" + k, "Leather"))
        e = pivots["Lid" + k]
        lid, lash = parts.pop(("Lid" + k, "Leather"))
        d = lid.modifiers.new("d", "DECIMATE")
        d.ratio = 0.5
        apply_modifiers(lid)
        put("Lid" + k, "Coat", paint(lid, lambda p: fuzz(p, mix(CHOCO_D, srgb(0xB06C3C), clamp((p[1] - e[1]) / r)), 7)))
        put("Lid" + k, "Leather", lash)
        shell = lambda a, q, h: e + r * h * np.array((-math.cos(a), math.sin(a) * math.sin(q), math.sin(a) * math.cos(q)))
        A = np.linspace(0.42, math.pi - 0.42, 15)
        for q, w in ((0.34, 0.011), (0.66, 0.009)):  # おもたい まぶたの しわ
            put("Lid" + k, "Coat", tube("fold", O, [shell(a, q, 1.085) for a in A], w * np.sin(np.linspace(0.3, math.pi - 0.3, 15)), mats["Skin"], srgb(0x4A2212), nv=6))
        for q, w, c in ((-0.74, 0.024, srgb(0xA06A48)), (-0.98, 0.017, srgb(0x7A4630)), (-1.20, 0.010, srgb(0x5A2E1C))):  # 早おきの パンやの、目の下の くま
            put("Head", "Coat", tube("bag", O, [shell(a, q, 1.05) for a in A], w * np.sin(np.linspace(0.3, math.pi - 0.3, 15)), mats["Skin"], c, nv=7))
        # 毛の束を かさねた、はねあがる まゆ
        c = pivots["Brow" + k]
        z = lambda dx: max(0.045, on(tree, c[0] + dx, c[1])[2] - c[2])
        put("Brow" + k, "Coat", tube("core", O, spline([c + (-s * 0.13, -0.030, z(-s * 0.13) + 0.018), c + (0, 0.012, z(0) + 0.022), c + (s * 0.12, 0.012, z(s * 0.12) + 0.006)], 10), 0.040 * np.sin(np.linspace(0.6, 2.8, 10)) + 0.004, mats["Skin"], INK, nv=8, flat=0.6))
        for i in range(8):
            t = i / 7
            x = -0.150 + 0.24 * t
            p = c + (s * x, -0.040 + 0.055 * math.sin(math.pi * min(1, t * 0.9 + 0.12)) - 0.012 * (i % 2), z(s * x) + 0.018)
            lock("Brow" + k, p, (s * (0.1 + 0.4 * t), 0.15, 1), (s * (0.35 + 0.8 * t), 1.0 - 0.75 * t, 0), 0.115 + 0.030 * (i % 2) + 0.025 * t, 0.034 - 0.006 * t, INK, srgb(0x5C3420), tip=0.030, curl=-s * 0.02)
        # 耳
        ear = ball("ear", Seat((s * 0.435, 1.615, -0.03), roll=-s * 30), (0, 0, 0), (0.150, 0.150, 0.080), mats["Skin"], CHOCO, 24, 16)
        put("Head", "Coat", paint(ear, lambda p: fuzz(p, mix(CHOCO, CHOCO_D, clamp((p[1] - 1.62) / 0.12)))))
        inner = ball("inner", Seat((s * 0.440, 1.622, 0.028), roll=-s * 30), (0, 0, 0), (0.092, 0.092, 0.040), mats["Skin"], CARAMEL, 18, 9)
        put("Head", "Coat", paint(inner, lambda p: fuzz(p, mix(srgb(0xB4703E), CARAMEL, clamp((p[1] - 1.56) / 0.12)))))
        for dx, dy in ((-0.045, -0.050), (0.0, -0.065), (0.045, -0.050)):
            lock("Head", (s * 0.440 + dx, 1.622 + dy, 0.055), (0, 0, 1), (dx * 3 + s * 0.2, 1, 0), 0.085, 0.022, srgb(0xD9965A), srgb(0xFFDDAE))
        # くるんと はねた 口ひげ。毛の束が ねじれて まとまる
        c = bone("Mus" + k, (s * 0.025, 1.158, 0.590))
        path = spline([c + (-s * 0.015, 0.006, -0.012), c + (s * 0.095, -0.020, 0.012), c + (s * 0.215, -0.012, -0.020), c + (s * 0.325, 0.060, -0.050), c + (s * 0.355, 0.135, -0.055), c + (s * 0.300, 0.180, -0.045), c + (s * 0.248, 0.145, -0.036), c + (s * 0.272, 0.102, -0.032)], 34)
        rad = np.interp(np.linspace(0, 1, 34), [0, 0.06, 0.22, 0.45, 0.8, 1], [0.022, 0.040, 0.052, 0.034, 0.019, 0.010])
        strands("Mus" + k, path, rad, s)
    grin(tree, "Head", 1.030, 0.190, 0.092, CHOCO_D, teeth=6, lift=0.035, gold=4)
    parts.setdefault(("Head", "Leather"), []).extend(parts.pop(("Head", "Felt")))  # 口のふちも、つやのある面に
    k = 0
    for o in parts[("Head", "Shiny")] + parts[("Head", "Gold")]:  # きば 2 本だけ長く、ほかは まるい前歯
        if o.name.startswith("tooth"):
            top = max(v.co.z for v in o.data.vertices)
            long = 1.40 if k == 1 or o in parts[("Head", "Gold")] else 0.95
            reshape(o, lambda p: np.array((p[0], top + (p[1] - top) * long, p[2] + 0.12 * (top - p[1]) * (long > 1))))
            k += 1
    for s in (-1, 1):  # 口もとの しわ
        put("Head", "Coat", tube("smirk", O, [on(tree, s * 0.205 + s * 0.022 * math.cos(q), 1.030 + (0.035 if s > 0 else 0) + 0.040 * math.sin(q), 0.002) for q in np.linspace(-1.2, 1.2, 9)], 0.010 * np.sin(np.linspace(0.3, 2.85, 9)), mats["Skin"], CHOCO_D, nv=6))
    face = lambda a, y, out=0.0: around(tree, a, y, out)
    blob("Head", face, 0.86, 1.235, 0.042, FLOUR, 2, 1.3)  # ほおに ついた粉
    nose = ball("nose", O, (0, 1.232, 0.555), (0.088, 0.062, 0.058), mats["Skin"], INK, 22, 14)
    put("Head", "Leather", reshape(nose, lambda p: p * (1 - 0.45 * clamp((1.232 - p[1]) / 0.062), 1, 1)))
    for s in (-1, 1):  # 鼻のあなと、すじ
        put("Head", "Leather", ball("nostril", O, (s * 0.034, 1.212, 0.598), (0.017, 0.011, 0.010), mats["Skin"], srgb(0x050302), 10, 6))
    put("Head", "Leather", tube("line", O, [(0, 1.180, 0.590), (0, 1.150, 0.572), (0, 1.110, 0.566)], 0.008, mats["Skin"], INK, nv=6))
    put("Head", "Flour", ball("dab", O, (0.030, 1.268, 0.592), (0.030, 0.014, 0.016), mats["Skin"], FLOUR, 12, 7))


def strands(bn, path, rad, s, lobes=6, nv=18):
    """ねじれた毛の束。みぞは黒く、山は茶色に光る"""
    n = len(path)
    t = unit(np.gradient(path, axis=0))
    vs, cs = [], []
    for i in range(n):
        x = unit(np.cross(t[i], (0, 0, 1)))
        y = np.cross(x, t[i])
        for q in np.linspace(0, 2 * math.pi, nv, endpoint=False):
            k = abs(math.cos(lobes / 2 * q + s * i * 0.13))
            r = rad[i] * (0.74 + 0.32 * k)
            vs.append(path[i] + (x * math.cos(q) + y * math.sin(q)) * r)
            cs.append(mix(srgb(0x0C0605), srgb(0x51301F), k ** 2))
    o = new_object("strands", vs, grid_faces(n, nv, close_v=True) + [tuple(range(nv)), tuple(range((n - 1) * nv, n * nv))], mats["Skin"])
    paint(o, INK)
    for c, v in zip(cs, o.data.color_attributes["Color"].data):
        v.color = (*c, 1)
    return put(bn, "Leather", outward(o))


def make_hat():
    """高いコック帽。ひだのある、ふくらんだ頭"""
    c = bone("Hat", (0, 1.590, -0.02))
    seat = Seat(c, back=5, roll=-5)
    put("Hat", "Skin", lathe("band", seat, [(0.0, 0.02), (0.330, 0.0), (0.356, 0.004), (0.362, 0.020), (0.350, 0.170), (0.335, 0.185), (0.0, 0.185)], 48, mats["Skin"], WHITE, closed=True))
    prof = spline([(0.325, 0.160), (0.345, 0.215), (0.425, 0.330), (0.450, 0.430), (0.400, 0.530), (0.250, 0.585), (0.0, 0.595)], 18)
    prof[:, 0] = np.maximum(prof[:, 0], 0)
    puff = lathe("puff", O, prof, 98, mats["Skin"], WHITE, closed=True)

    def fold(p):
        a, r = math.atan2(p[0], p[2]), math.hypot(p[0], p[2])
        k = clamp((p[1] - 0.17) / 0.10) * clamp(r / 0.30)
        d = 0.078 * k * (abs(math.cos(a * 7 + 0.35 * math.sin(p[1] * 6))) ** 0.8 - 0.62)
        return p * (1 + d / max(r, 0.05), 1, 1 + d / max(r, 0.05)) + (0, (0.026 * math.sin(a * 2 + 0.6) + 0.020 * math.sin(a * 3)) * k, 0)
    paint(reshape(puff, fold), lambda p: mix(mix(srgb(0xB9B2A6), WHITE, clamp(0.25 + 2.2 * abs(math.cos(math.atan2(p[0], p[2]) * 7 + 0.35 * math.sin(p[1] * 6))) + 3 * max(0, p[1] - 0.50))), srgb(0xD8B27C), 0.45 * clamp(3 * speckle(p, 4.2, 6) - 0.9)))
    put("Hat", "Skin", reshape(puff, lambda p: seat([p])[0]))
    stripe = lambda y, col: put("Hat", "Skin", tube("stripe", seat, [(math.sin(a) * 0.360, y, math.cos(a) * 0.360) for a in np.linspace(0, 2 * math.pi, 44, endpoint=False)], 0.013, mats["Skin"], col, nv=6, close=True))
    front = seat([(0, 0.128, 0.352)])[0]  # 金の 麦のしるし
    wheat("Hat", facing(front + (0, -0.012, 0.004), seat([(0, 0.128, 1.352)])[0] - front, up=(0.25, 1, 0)), 0.105, GOLD, "Gold")
    for q in np.linspace(0, 2 * math.pi, 28, endpoint=False):  # 帯の たてひだ
        put("Hat", "Skin", tube("tuck", seat, [(math.sin(q) * 0.352, y, math.cos(q) * 0.352) for y in (0.105, 0.168)] if abs(q - math.pi) < 2.9 else [(0, 0.1, 0), (0, 0.12, 0)], 0.0065, mats["Skin"], srgb(0xD8D2C6), nv=4))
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
        put("Basket", "Wicker", paint(tube("weave", O, ring, 0.0330, mats["Skin"], WICKER, nv=5, close=True), lambda p, i=i: mix(WICKER_D, WICKER, clamp(0.72 + 0.8 * speckle(p, 9, i)))))
    put("Basket", "Wicker", lathe("lining", lambda v: np.asarray(v) * (1, 1, 0.66) + mid, [(0.0, 0.445), (size(0.45) - 0.01, 0.445), (size(0.93) - 0.014, 0.93), (size(0.93) - 0.034, 0.93), (size(0.70) - 0.03, 0.70), (0.0, 0.70)], 30, mats["Skin"], WICKER_D, closed=True))
    for ph in (0, math.pi):  # なわ編みのふち
        put("Basket", "Wicker", tube("rim", O, [oval(a, size(0.95) + 0.016 * math.cos(a * 13 + ph), 0.950 + 0.016 * math.sin(a * 13 + ph)) for a in np.linspace(0, 2 * math.pi, 78, endpoint=False)], 0.026, mats["Skin"], WICKER, nv=6, close=True))
    put("Basket", "Wicker", tube("foot", O, [oval(a, size(0.45) + 0.004, 0.452) for a in np.linspace(0, 2 * math.pi, 36, endpoint=False)], 0.030, mats["Skin"], WICKER_D, nv=6, close=True))
    # ふちから はみだした、チェックの布と、うしろの ふだ
    wave = lambda a: 0.030 * math.sin(a * 4 + 1) + 0.022 * math.sin(a * 7)
    vs = []
    A = np.linspace(0, 2 * math.pi, 56, endpoint=False)
    for a in A:
        for r, y in ((-0.045, 0.930), (-0.020, 0.985), (0.028, 0.988), (0.050, 0.955), (0.054, 0.915), (0.052, 0.872)):
            low = clamp((0.96 - y) / 0.09)
            vs.append(oval(a, size(0.95) + r + 0.012 * low * math.sin(a * 9), y + wave(a) * low * (r > 0)))
    o = new_object("napkin", vs, grid_faces(56, 6, close_u=True), mats["Skin"])
    m = o.modifiers.new("t", "SOLIDIFY")
    m.thickness, m.offset = 0.010, 0
    apply_modifiers(o)
    outward(o)
    put("Basket", "Skin", paint(o, lambda p: mix(FLOUR, RED, 0.5 * (math.sin(math.atan2(p[0], (p[2] - mid[2]) / 0.66) * 36) > 0) + 0.5 * (math.sin(p[1] * 150) > 0))))
    m = facing(oval(math.pi, size(0.68) + 0.045, 0.66), (0, -0.12, -1), up=(0.06, 1, 0))
    put("Basket", "Wood", slab("board", m, 0.330, 0.150, 0.022, WOOD, 0.010))
    put("Basket", "Leather", text("やきたて", m, 0.074, 0.013, srgb(0x5A2A12), 0.006))
    for s in (-1, 1):
        put("Basket", "Wicker", tube("cord", O, [m([(s * 0.13, 0.055, 0.012)])[0], m([(s * 0.13, 0.12, 0.004)])[0], oval(math.pi - s * 0.40, size(0.90) + 0.03, 0.90)], 0.008, mats["Skin"], WICKER_D, nv=5))


# --- うで・足・持ち物 (原点が付け根。うで・足は下へのびる) -----------------------

UPPER, FORE = 0.285, 0.265


def crumple(name, prof, seed):
    """そでの しわ。ひじの うちがわに よる"""
    o = lathe(name, O, prof, 28, mats["Skin"], WHITE, closed=True)
    fold = lambda p: math.sin(p[1] * 58 + 1.5 * math.sin(math.atan2(p[0], p[2]) * 2 + seed)) * clamp(math.hypot(p[0], p[2]) / 0.12)
    reshape(o, lambda p: p * (1 + 0.055 * fold(p), 1, 1 + 0.055 * fold(p)))
    return paint(o, lambda p: mix(srgb(0xCFC8BA), WHITE, clamp(0.62 + 0.5 * fold(p))))


def bvh_ray(o, p):
    """真上から見て p の所にある、面の点"""
    hit = bvh_of([o]).ray_cast(b((p[0], 2, p[2])), b((0, -1, 0)))[0]
    return g(hit) if hit is not None else np.array((p[0], 0.1, p[2]))


def make_limbs():
    cap = lambda r: [(r * math.sin(q), r * math.cos(q)) for q in np.linspace(0, math.pi / 2, 5)]
    put("Upper", "Skin", crumple("upper", cap(0.170) + [(0.168 - 0.020 * t, -0.02 - (UPPER - 0.02) * t) for t in np.linspace(0, 1, 10)] + [(x, -UPPER - y) for x, y in cap(0.148)[::-1]], 1))
    put("Fore", "Skin", crumple("fore", cap(0.148) + [(0.147 - 0.006 * t, -0.01 - (FORE - 0.08) * t) for t in np.linspace(0, 1, 9)] + [(0.0, -FORE + 0.06)], 4))
    put("Fore", "Skin", lathe("cuff", O, [(0.10, -FORE + 0.10), (0.158, -FORE + 0.095), (0.168, -FORE + 0.080), (0.168, -FORE + 0.010), (0.158, -FORE - 0.005), (0.10, -FORE - 0.002)], 24, mats["Skin"], WHITE, closed=True))
    put("Fore", "Skin", tube("piping", O, [(math.sin(a) * 0.168, -FORE + 0.082, math.cos(a) * 0.168) for a in np.linspace(0, 2 * math.pi, 36, endpoint=False)], 0.010, mats["Skin"], NAVY, nv=6, close=True))
    put("Fore", "Coat", paint(tube("wrist", O, [(0, -FORE + 0.06, 0), (0, -FORE, 0), (0, -FORE - 0.05, 0)], [0.105, 0.105, 0.100], mats["Skin"], CHOCO, nv=20), lambda p: fuzz(p, CHOCO)))
    for a in np.linspace(0, 2 * math.pi, 11, endpoint=False):  # そで口の毛
        d = np.array((math.sin(a), 0, math.cos(a)))
        lock("Fore", d * 0.104 + (0, -FORE + 0.012, 0), d, (0, -1, 0), 0.070, 0.026, CHOCO, srgb(0xD08A50), tip=0.012)
    # にぎった手。z の向きの棒をにぎる
    hold = np.array((0, -0.115, 0))
    put("Fist", "Coat", paint(ball("palm", O, hold + (-0.030, 0.020, 0), (0.115, 0.115, 0.135), mats["Skin"], CHOCO, 24, 16), lambda p: fuzz(p, CHOCO, 2)))
    for i in range(4):
        z = (i - 1.5) * 0.064
        r = 0.098 - 0.008 * abs(i - 1.3)
        q = np.linspace(-2.1, 1.15, 10)
        c = hold + (math.sin(1.22) * r, -math.cos(1.22) * r, z)
        put("Fist", "Leather", tube("claw", O, [c + (-0.010, -0.012, 0), c + (-0.004, 0.016, 0), c + (-0.022, 0.040, 0)], [0.017, 0.015, 0.003], mats["Skin"], INK, nv=7))
        lock("Fist", hold + (math.sin(-1.2) * (r + 0.040), -math.cos(-1.2) * (r + 0.040), z), (-1, -0.4, 0), (0.35, -1, 0), 0.075, 0.024, CHOCO, srgb(0xC98450))
        put("Fist", "Coat", tube("finger", O, [hold + (math.sin(a) * r, -math.cos(a) * r, z) for a in q], 0.044 * np.minimum(1, np.interp(q, [-2.1, 0.8, 1.15], [1, 1, 0.45])), mats["Skin"], CHOCO, nv=9))
    put("Fist", "Coat", tube("thumb", O, spline([hold + (0.02, 0.10, 0.075), hold + (0.090, 0.055, 0.100), hold + (0.118, -0.010, 0.060)], 9), [0.040, 0.044, 0.046, 0.046, 0.045, 0.043, 0.038, 0.028, 0.010], mats["Skin"], CHOCO, nv=12))
    for o in parts[("Fist", "Coat")]:
        if o.name.startswith(("finger", "thumb")):  # 指は 関節が明るく、先は粉まみれ
            paint(o, lambda p: mix(fuzz(p, CHOCO, 6), FLOUR, 0.55 * clamp(2.2 * speckle(p, 14, 3) - 0.25)))
    # ズボン (長さ 0.30 で作り、ゲーム側でのばす)
    put("Leg", "Skin", lathe("leg", O, cap(0.165) + [(0.166, -0.05), (0.158, -0.09), (0.166, -0.13), (0.152, -0.17), (0.162, -0.21), (0.148, -0.25), (0.158, -0.285), (0.140, -0.300), (0.0, -0.300)], 28, mats["Skin"], srgb(0x47506B), closed=True))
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
        put("Foot" + k, "Wood", paint(shoe, lambda p: mix(srgb(0xA66A30), WOOD, clamp(0.55 + 0.42 * math.sin(p[1] * 120 + 3 * speckle(p, 5)) + p[1]))))
        for q, zz in ((0.62, 0.155), (0.78, 0.185)):  # 甲の ほりこみ
            put("Foot" + k, "Leather", tube("carve", O, [bvh_ray(shoe, c + (x + s * 0.02, 0, zz - 0.35 * x * x / 0.1)) for x in np.linspace(-0.085, 0.085, 9)], 0.0065, mats["Skin"], srgb(0x7A4418), nv=5))
        blob("Foot" + k, lambda a, y, out=0.0: ((lambda p: (p + (0, out, 0), np.array((0, 1.0, 0))))(bvh_ray(shoe, c + (s * 0.02 + a * 0.2, 0, 0.13 + y)))), 0.10, 0.015, 0.045, FLOUR, 3)
        put("Foot" + k, "Skin", tube("sock", O, [c + (0, y, 0) for y in (-0.06, 0.0, 0.05, 0.07)], [0.128, 0.128, 0.132, 0.118], mats["Skin"], WHITE, nv=24))
        put("Foot" + k, "Skin", tube("ring", O, [c + (math.sin(a) * 0.132, 0.030, math.cos(a) * 0.132) for a in np.linspace(0, 2 * math.pi, 30, endpoint=False)], 0.016, mats["Skin"], RED, nv=7, close=True))
        put("Foot" + k, "Wood", tube("heel", O, [c + (s * 0.02, -0.170, -0.075), c + (s * 0.02, -0.100, -0.075)], [0.098, 0.106], mats["Skin"], srgb(0x8A5526), nv=24))


def make_goods():
    upright = lambda v: np.asarray(v, float)[:, [2, 0, 1]]  # x へのびたパンを、上へのびて 切れこみが正面の形に
    bread("Loaf", lambda v: upright(np.asarray(v) + (0.5, 0, 0)), 1.0, 0.080, 5, 20, 10, seed=2)
    # めん棒 (にぎる所が原点)
    put("Pin", "Wood", paint(lathe("pin", O, spline([(0.0, -0.105), (0.034, -0.095), (0.044, -0.060), (0.034, 0.0), (0.034, 0.090), (0.036, 0.115)], 9).tolist() + [(0.090, 0.118), (0.104, 0.124), (0.110, 0.138)] + [(0.110 - 0.003 * math.sin(math.pi * t), 0.138 + 0.464 * t) for t in np.linspace(0.05, 0.95, 14)] + [(0.110, 0.602), (0.104, 0.616), (0.090, 0.622)] + spline([(0.036, 0.625), (0.034, 0.660), (0.046, 0.740), (0.034, 0.775), (0.0, 0.785)], 9).tolist(), 20, mats["Shiny"], WOOD, closed=True),
                              lambda p: mix(RED, WOOD, 0.8 * clamp(3 * speckle(p, 14) - 1.0)) if p[1] < 0.114 or p[1] > 0.628 else mix(mix(srgb(0x9A6230), srgb(0xF0C488), clamp(0.55 + 0.9 * speckle(np.array(p) * (6, 0.5, 6), 3.4))), FLOUR, 0.7 * clamp(2.4 * speckle(p, 7, 8) - 0.45))))
    for y, w in ((0.150, 0.0045), (0.590, 0.0045)):  # 焼き入れた 2 本の輪
        put("Pin", "Leather", tube("mark", O, [(math.sin(a) * 0.1085, y, math.cos(a) * 0.1085) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)], w, mats["Skin"], srgb(0x5A2E14), nv=5, close=True))
    drum = lambda a, y, out=0.0: (np.array((math.sin(a) * (0.110 + out), y, math.cos(a) * (0.110 + out))), np.array((math.sin(a), 0, math.cos(a))))
    for a, y, w in ((0.3, 0.27, 0.042), (0.8, 0.34, 0.022), (-0.8, 0.47, 0.034), (2.8, 0.40, 0.040)):  # こびりついた 生地
        blob("Pin", drum, a, y, w, srgb(0xFBE9C6), a * 3, 0.8)
    # まう粉・パンくず・あせ
    put("Puff", "Dust", ball("puff", O, (0, 0, 0), 0.05, mats["Skin"], srgb(0xFFFDF8), 10, 7))
    put("Crumb", "Crust", reshape(ball("crumb", O, (0, 0, 0), (0.030, 0.022, 0.026), mats["Skin"], srgb(0xF0B860), 7, 5), lambda p: p * (1 + 0.3 * speckle(p, 60))))
    put("Sweat", "Shiny", lathe("sweat", O, [(0.0, -0.034), (0.022, -0.026), (0.030, -0.006), (0.022, 0.020), (0.008, 0.048), (0.0, 0.062)], 12, mats["Skin"], srgb(0x9FDCFF), closed=True))
    # 白い旗
    put("Flag", "Wood", tube("stick", O, [(0, -0.14, 0), (0, 0.88, 0)], 0.022, mats["Shiny"], WOOD, nv=12))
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
    put("Flag", "Leather", reshape(word, lambda p: p + (0.325, 0.625, wave(p[0] + 0.315) + 0.010)))


def make_drops():
    """道に出す物。大きさはゲームの当たりに合わせてある"""
    # ころがる 太いバゲット (半径 0.475。まん中が原点)
    bread("Roll", O, 2.36, 0.468, 4, 28, 20, seed=1, faces=(0.0, 2.1, 4.2), slant=0.42, fine=2)

    # くぐるパンのたな。パン職人の木べら 2 本で、太いバゲット 3 本を ささえる (下 0.87、上 3.4)
    for i in range(3):
        bread("Rack", lambda v, i=i: np.asarray(v) * (1, 1, 1) + (0, 1.268 + i * 0.780, 0.05), 2.36, 0.388, 4, 22, 15, seed=5 + i * 3, faces=(1.2,), slant=0.40, fine=2)
        for s in (-1, 1):
            for dx, c in ((-0.05, NAVY), (0.0, WHITE), (0.05, RED)):
                ring = [np.array((s * 0.507 + dx, 1.268 + i * 0.780 + math.cos(q) * 0.394, 0.05 + math.sin(q) * 0.394)) for q in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
                put("Rack", "Skin", band(ring, [r - (r[0], 1.268 + i * 0.780, 0.05) for r in ring], 0.026, 0.026, c, close=True, nv=4))
    grain = lambda p: mix(srgb(0xA96E34), WOOD, clamp(0.6 + 0.5 * speckle(np.array(p) * (5, 0.6, 5), 2)))
    for s in (-1, 1):
        put("Rack", "Wood", paint(tube("shaft", O, [(s * 0.86, y, -0.38) for y in np.linspace(0.02, 2.9, 24)], 0.058, mats["Shiny"], WOOD, nv=14), grain))
        put("Rack", "Wood", paint(slab("blade", lambda v, s=s: np.asarray(v) + (s * 0.86, 3.02, -0.38), 0.56, 0.76, 0.06, WOOD, 0.028), grain))
        put("Rack", "Wood", lathe("foot", lambda v, s=s: np.asarray(v) + (s * 0.86, 0, -0.38), [(0.0, 0.0), (0.150, 0.0), (0.155, 0.03), (0.075, 0.085), (0.0, 0.09)], 24, mats["Shiny"], srgb(0x8A5526), closed=True))

    # 道に突きささった、巨大なパン (高さ 3.6)
    lean = Seat((0, 0, 0), back=3, roll=-3)
    bread("Tower", lambda v: lean(np.asarray(v, float)[:, [2, 0, 1]] * (1, 1, 1) + (0, 1.79, 0)), 3.58, 0.86, 4, 30, 24, seed=8, faces=(0.0, 2.1, -2.1), slant=0.50, cut_end=True, fine=1)
    r = np.random.default_rng(4)
    for i in range(18):  # 根もとに ちった、パンのかけらと粉
        a = i / 18 * 2 * math.pi + r.uniform(-0.1, 0.1)
        q = r.uniform(0.07, 0.17)
        d = 0.80 + r.uniform(0, 0.10)
        o = ball("crumb", O, (math.sin(a) * d, q * 0.55, math.cos(a) * d), (q * 1.2, q * 0.8, q), mats["Skin"], BAKED, 8, 6)
        put("Tower", "Crust", paint(reshape(o, lambda p: p + (0.03 * speckle(p, 9), 0.03 * speckle(p, 9, 3), 0)), CRUMB if i % 3 else TOAST))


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
