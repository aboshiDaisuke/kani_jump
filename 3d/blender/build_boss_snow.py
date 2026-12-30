"""ゆきだるま だいおう (雪のボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_snow.py -- src/models/boss_snow.glb

固めた雪と氷の、王さまの雪だるま。いちばん下の雪玉 (Ball) は、ころがって進む。
Cape・Arm・Fore・Scepter・Drop と、道に出す Roll・Spikes・Arch は、原点を付け根にして置く (骨ではない)。
Mini は、まけたあとの小さな雪だるま。

目は、くぼみ (EyeL・EyeR) の中で もえる火 (FlameO・FlameM・FlameC)。火は原点が根もとで、高さ 1。

材質: Skin 雪 / Leather 氷 / Iceglass すける氷 / Icelight 氷の中の光 / Bark 枝 / Carrot / Coal 炭 / Fur 王さまの毛皮 / Silk マントの布 / Knit 毛糸 / Leaf 葉 / Glow 光る物・くぼみの やみ
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_kit import *  # noqa: E402,F403
import boss_kit  # noqa: E402
from boss_kit import mats  # noqa: E402

SNOW, SHADE, ICE, DEEP = srgb(0xF6FAFF), srgb(0xA9CDF0), srgb(0x5CB4F0), srgb(0x1D5FB8)
NAVY, PURPLE, PLUM = srgb(0x323A8C), srgb(0x6B35AE), srgb(0x42207A)
COAL, BARK, BARK_L, CARROT, CARROT_D, GOLD = srgb(0x1E2029), srgb(0x4E2F1E), srgb(0x8A5C3A), srgb(0xFF7A1C), srgb(0xD24E0C), srgb(0xFFC44A)
mix = lambda a, c, t: tuple(np.array(a) * (1 - t) + np.array(c) * t)
clamp = lambda v: min(1.0, max(0.0, v))
rand = np.random.default_rng(5)
BALL_R, BALL_Y = 0.52, 0.51
TORSO, HEAD = np.array((0, 0.94, 0)), np.array((0, 1.50, 0))
circle = lambda n: np.linspace(0, 2 * math.pi, n, endpoint=False)


def ice(t):
    """根元の こい青から、すきとおった先の白へ"""
    return mix(mix(DEEP, ICE, clamp(t * 2.2)), srgb(0xE4F7FF), clamp((t - 0.40) / 0.60))


def crystal(bn, seat, p, d, length, r, color=ice, n=6, kind="Leather", prof=((0, 0.45), (0.20, 1.0), (0.66, 0.74), (1, 0.0)), spin=None, core=False):
    """面の立った氷。面ごとに青さを変え、かどを白く光らせる。core: 中に、光る芯と ひびを入れる"""
    p, d = np.array(p, float), unit(np.array(d, float))
    x = unit(np.cross(d, (0.31, 0.12, 0.94)))
    y = np.cross(d, x)
    ts = [0, 0.10, 0.20, 0.43, 0.66, 0.83, 1.0]
    q = np.interp(ts, [a for a, _ in prof], [c for _, c in prof]) * r
    a0 = rand.uniform(0, 6) if spin is None else spin
    vs, fs, cs = [], [], []
    us = (0, 0.10, 0.90, 1) if core else (0, 1)  # 大きい氷だけ、かどを光らせる
    w_ = len(us)
    for i in range(n):
        tint = rand.uniform(-0.18, 0.18)
        k = len(vs)
        e0, e1 = (x * math.cos(a) + y * math.sin(a) for a in (a0 + i / n * 2 * math.pi, a0 + (i + 1) / n * 2 * math.pi))
        for t, w in zip(ts, q):
            for u in us:
                vs.append(p + d * t * length + (e0 * (1 - u) + e1 * u) * w)
                cs.append(mix(color(clamp(t + tint)), srgb(0xF2FBFF), 0.75 if core and u in (0, 1) else 0.0))
        for j in range(len(ts) - 1):
            for m in range(w_ - 1):
                fs.append((k + w_ * j + m, k + w_ * j + m + 1, k + w_ * j + m + w_ + 1, k + w_ * j + m + w_))
    o = new_object("crystal", seat(vs), fs, mats["Leather"], smooth=False)
    paint(o, SNOW)
    for c, v in zip(cs, o.data.color_attributes["Color"].data):
        v.color = (*c, 1)
    mid = np.mean([g(v.co) for v in o.data.vertices], 0)
    f = max(o.data.polygons, key=lambda f: f.area)
    if np.dot(g(f.normal), g(f.center) - mid) < 0:
        o.data.flip_normals()
    if core:
        put(bn, "Icelight", tube("core", seat, [p + d * length * t for t in (0.10, 0.22, 0.52, 0.74)], r * np.array((0.10, 0.34, 0.24, 0.02)), mats["Skin"], srgb(0x9FE6FF), nv=5))
        for turn in (0.5, 2.3):  # 中を走る ひび
            e = x * math.cos(a0 + turn) + y * math.sin(a0 + turn)
            rows = [p + d * length * t + e * r * w for t, w in ((0.16, 0.80), (0.30, 0.28), (0.40, 0.52), (0.55, -0.05), (0.62, 0.22), (0.76, -0.38))]
            put(bn, "Icelight", tube("crack", seat, rows, r * np.array((0.050, 0.036, 0.042, 0.032, 0.030, 0.008)), mats["Skin"], srgb(0xE9FAFF), nv=3))
    return put(bn, kind, o)


def icicle(bn, seat, p, length, r, lean=(0, 0), color=ice, n=9, nv=8):
    """下へ のびる、まるい つらら"""
    p = np.array(p, float)
    ts = np.linspace(0, 1, n)
    path = [p + (lean[0] * t, -t * length, lean[1] * t) for t in ts]
    rad = r * (1 - ts) ** 0.72 * (1 + 0.10 * np.sin(ts * 19 + p[0] * 30)) + 0.003
    o = tube("icicle", O, path, rad, mats["Leather"], ICE, nv=nv)
    paint(o, lambda v: color(clamp((p[1] - v[1]) / length)))
    if seat is not O:
        at = seat([g(v.co) for v in o.data.vertices])
        for v, q in zip(o.data.vertices, at):
            v.co = b(q)
    return put(bn, "Leather", o)


def lump(name, c, r, seed, segs=44, rings=30, amp=0.022, shape=None):
    """手で固めた、少し いびつな雪"""
    o = ball(name, O, (0, 0, 0), r, mats["Skin"], SNOW, segs, rings)
    reshape(o, lambda p: (shape(p) if shape else p) * (1 + amp * speckle(p / max(r), 2.3, seed) + amp * 0.35 * speckle(p / max(r), 5.5, seed)) + c)
    box_uv(o, FELT_SIZE)
    return o


def frost(c, h, seed):
    """上は白い雪、下は青い氷。さかい目は ゆらぐ"""
    def color(p):
        t = (p[1] - c[1]) / h + 0.30 * speckle(p, 5, seed)
        k = mix(SHADE, SNOW, clamp((t + 0.42) / 0.55))
        return mix(ICE, k, clamp((t + 0.88) / 0.50))
    return color


def dent(p, spots):
    return min(np.linalg.norm(np.array(p) - q) / r for q, r in spots)


def coal(bn, c, n, r, seed=0, rim=None):
    """面の立った炭。rim: まわりに もりあがった雪を付ける骨"""
    m = facing(np.array(c, float), n)
    o = ball("coal", O, (0, 0, 0), (r, r, r * 0.7), mats["Skin"], COAL, 9, 6)
    tone = lambda p: mix(COAL, srgb(0x4A5068), clamp(0.5 + 1.4 * speckle(p, 40, seed)))
    paint(o, tone)
    reshape(o, lambda p: m([p * (1 + 0.22 * speckle(p, 14, seed))])[0])
    o.data.shade_flat()
    if rim:
        put(rim, "Skin", tube("rim", m, [(math.cos(a) * r * (1.10 + 0.10 * math.sin(3 * a + seed)), math.sin(a) * r * 1.10, 0.0) for a in circle(18)], r * 0.24 * (1 + 0.25 * np.sin(circle(18) * 4 + seed)), mats["Skin"], SNOW, nv=6, close=True))
    return put(bn, "Coal", o)


def carrot(bn, pts, r0, n=22):
    """横じわと、土のすじのある にんじん"""
    path = spline(pts, n)
    ts = np.linspace(0, 1, n)
    ring = np.array([0.5 + 0.5 * math.sin(t * 46 + 1.3 * math.sin(t * 17)) for t in ts])
    rad = r0 * (1 - ts) ** 0.62 * (1 - 0.13 * (1 - ring) ** 3) + 0.004
    o = tube("carrot", O, path, rad, mats["Skin"], CARROT, nv=14)
    near = lambda p: int(np.argmin(np.linalg.norm(path - np.array(p), axis=1)))

    def color(p):
        i = near(p)
        c = mix(CARROT, srgb(0xFFA04A), 0.5 * ring[i])
        c = mix(c, srgb(0x9A3A0C), 0.85 * (1 - ring[i]) ** 3 * clamp(0.6 + 1.5 * speckle(p, 16)))
        return mix(c, srgb(0xC8480C), 0.7 * clamp((ts[i] - 0.65) / 0.35))
    return put(bn, "Carrot", paint(o, color))


def snowflake(bn, m, r, w, color=SNOW, kind="Shiny", nv=8):
    for i in range(6):
        a = i * math.pi / 3
        d, e = np.array((math.sin(a), math.cos(a), 0)), np.array((math.cos(a), -math.sin(a), 0))
        put(bn, kind, tube("arm", m, [d * r * 0.02, d * r], w, mats["Shiny"], color, nv=nv, flat=0.6))
        for s in (-1, 1):
            put(bn, kind, tube("twig", m, [d * r * 0.52, d * r * 0.80 + e * s * r * 0.26], w * 0.8, mats["Shiny"], color, nv=nv, flat=0.6))


def make_crown(bn, seat, k=1.0, n=10, shed=None):
    """とがった氷の王冠。k: 大きさ。shed: {何本目: 骨} … 折れて落ちる氷"""
    ring = lambda y, r, w, c, kind: put(bn, kind, tube("ring", seat, [(math.sin(a) * r * k, y * k, math.cos(a) * r * k) for a in circle(36 if k > 0.8 else 24)], w * k, mats["Shiny"], c, nv=7 if k > 0.8 else 5, close=True))
    band = lathe("band", seat, [(0.300 * k, 0.0), (0.352 * k, 0.0), (0.360 * k, 0.04 * k), (0.366 * k, 0.08 * k), (0.372 * k, 0.12 * k), (0.312 * k, 0.12 * k), (0.300 * k, 0.0)], 40, mats["Leather"], ICE, closed=True)
    put(bn, "Leather", paint(band, lambda p: mix(DEEP, ICE, clamp(0.45 + 1.1 * speckle(p, 9 / k, 3)))))
    ring(0.004, 0.340, 0.028, GOLD, "Gold")
    ring(0.122, 0.352, 0.022, GOLD, "Gold")
    for i, a in enumerate(circle(n)):
        d = np.array((math.sin(a), 0, math.cos(a)))
        tall = i % 2 == 0
        front = 0.5 + 0.5 * math.cos(a)
        foot, way, size = (d * 0.336 + (0, 0.090, 0)) * k, d * 0.26 + (0, 1, 0), ((0.31 + 0.09 * front) if tall else 0.20) * k
        to = bn
        if shed and i in shed:
            to = shed[i]
            bone(to, seat([foot + way * size * 0.3])[0])
            for t in (-0.9, 0.1, 1.0):  # 折れた あとの、ぎざぎざ
                crystal(bn, seat, foot + np.array((d[2], 0, -d[0])) * 0.045 * t, way + np.array((d[2], 0, -d[0])) * 0.3 * t, 0.085 + 0.03 * (t < 0.5), 0.040, n=5)
        crystal(to, seat, foot, way, size, (0.108 if tall else 0.088) * k, spin=a, kind="Iceglass", core=k > 0.8)
        if tall:
            c = (d * 0.366 + (0, 0.062, 0)) * k
            put(bn, "Shiny", ball("gem", seat, c, 0.036 * k, mats["Shiny"], srgb(0xB04BE8), 12, 8))
            if k > 0.8:  # 宝石の 台
                e = np.array((d[2], 0, -d[0]))
                put(bn, "Gold", tube("claw", seat, [c + (e * math.cos(q) + (0, math.sin(q), 0)) * 0.040 for q in circle(14)], 0.0095, mats["Gold"], GOLD, nv=5, close=True))
        elif k > 0.8:  # 氷のあいだに つもった雪
            put(bn, "Skin", ball("snow", seat, d * 0.338 + (0, 0.137, 0), (0.078, 0.026 + 0.012 * (i % 3), 0.050), mats["Skin"], SNOW, 11, 6))


# 目のくぼみ [まん中, 半分の幅と高さ, かたむき, ゆがみ]。左右で大きさも形もちがう
PITS = {"L": ((-0.182, 1.552), (0.148, 0.150), 0.35, 1), "R": ((0.178, 1.562), (0.108, 0.116), -0.5, 4)}


def rim_at(k, a, t=1.0):
    """くぼみの ふちの (x, y)。t: 0 = まん中"""
    (cx, cy), (rx, ry), turn, seed = PITS[k]
    q = t * (1 + 0.075 * math.sin(3 * a + seed) + 0.040 * math.sin(5 * a + seed * 2))
    x, y = math.cos(a) * rx * q, math.sin(a) * ry * q
    return cx + x * math.cos(turn) - y * math.sin(turn), cy + x * math.sin(turn) + y * math.cos(turn)


def carve(head, tree):
    """頭の雪を、くぼみの形に くりぬく"""
    n = 40
    for k in PITS:
        ring = [rim_at(k, a, 1.0) for a in circle(n)]
        z = min(on(tree, x, y)[2] for x, y in ring)
        vs = [(x, y, 0.75) for x, y in ring] + [(x, y, z - 0.19) for x, y in ring]
        c = new_object("cut", vs, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mats["Skin"])
        outward(c)
        m = head.modifiers.new("cut", "BOOLEAN")
        m.operation, m.object, m.solver = "DIFFERENCE", c, "EXACT"
        apply_modifiers(head)
        boss_kit.bpy.data.objects.remove(c)
    head.data.shade_smooth()


def make_eyes(tree):
    """雪の くぼみの おくで もえる、青白い火"""
    for k, ((cx, cy), (rx, ry), _, seed) in PITS.items():
        A = circle(40)
        edge = [on(tree, *rim_at(k, a)) for a in A]
        bone("Eye" + k, np.array((cx, cy - ry * 0.70, on(tree, cx, cy - ry * 0.70)[2] - 0.075)))
        # やみの おわん。下は 火の光で青い
        T = np.linspace(0, 1.03, 9)
        vs = [on(tree, *rim_at(k, a, q)) - (0, 0, 0.165 * (1 - min(1, q) ** 3) + 0.004) for q in T for a in A]
        o = new_object("pit", vs, grid_faces(9, 40, close_v=True), mats["Skin"])
        if sum(g(f.normal)[2] for f in o.data.polygons) < 0:
            o.data.flip_normals()
        foot = np.array((cx, cy - ry * 0.45))
        put("Eye" + k, "Glow", paint(o, lambda p: mix(srgb(0x2C7BEA), srgb(0x101F58), clamp(np.linalg.norm((np.array(p)[:2] - foot) / (rx, ry)) / 0.95) ** 0.7)))
        # もりあがった雪の ふち。上は おもく かぶさる
        up = np.array([max(0, p[1] - cy) / ry for p in edge])
        put("Head", "Skin", paint(tube("rim", O, [p + (0, 0.010 * u, 0.004 + 0.020 * u) for p, u in zip(edge, up)], (0.019 + 0.024 * up) * (1 + 0.20 * np.sin(A * 7 + seed)), mats["Skin"], SNOW, nv=8, close=True), lambda p: mix(srgb(0x9CC8F4), SNOW, clamp((p[2] - on(tree, p[0], p[1])[2] + 0.012) / 0.030))))
        for a, long in (((1.05, 0.075), (1.55, 0.050), (2.15, 0.090)) if k == "L" else ((1.2, 0.050), (2.35, 0.065))):  # ほらあなの つらら
            icicle("Head", O, on(tree, *rim_at(k, a, 0.94), 0.012), long, 0.018, n=6, nv=7)
    # かた目を ふさぐ、石炭の かけら
    for a, q, r in ((-0.50, 0.86, 0.064), (0.12, 1.12, 0.034)):
        p = on(tree, *rim_at("R", a, q))
        coal("Head", p + (0, 0, 0.012), (0.35, 0.1 * q, 1), r, int(r * 900))
    # 火。3 つの色を重ねる
    def tongue(bn, foot, tip, r, z, c0, c1, bend=0.0):
        ts = np.linspace(0, 1, 13)
        foot, tip = np.array((*foot, z)), np.array((*tip, z * 0.6))
        path = [foot + (tip - foot) * q + (bend * math.sin(math.pi * q), 0, 0) for q in ts]
        o = tube("flame", O, path, r * np.interp(ts, [0, 0.10, 0.28, 0.5, 0.75, 1], [0.35, 0.80, 1.0, 0.76, 0.36, 0.01]), mats["Skin"], ICE, nv=12, flat=0.55)
        put(bn, "Glow", paint(o, lambda p: mix(c0, c1, clamp((p[1] - foot[1]) / (tip[1] - foot[1])))))
    blue, deep, sky, pale, white = srgb(0x2F9BFF), srgb(0x1A4FF0), srgb(0x5CD2FF), srgb(0xB8F2FF), srgb(0xFFFFFF)
    tongue("FlameO", (0, 0), (0.05, 1.0), 0.34, 0.0, blue, deep, -0.07)
    tongue("FlameO", (-0.16, 0.02), (-0.40, 0.66), 0.20, 0.0, blue, deep, -0.05)
    tongue("FlameO", (0.16, 0.02), (0.42, 0.55), 0.19, 0.0, blue, deep, 0.05)
    tongue("FlameM", (0, 0.03), (0.03, 0.72), 0.245, 0.16, pale, sky, -0.04)
    tongue("FlameC", (0, 0.07), (0.01, 0.46), 0.150, 0.27, white, pale)
    put("Wisp", "Glow", ball("wisp", O, (0, 0, 0), 1.0, mats["Skin"], srgb(0x9CEBFF), 8, 6))


PATS = [((0.30, 1.72, 0.26), 0.11), ((-0.42, 1.44, 0.18), 0.10), ((0.44, 1.40, 0.10), 0.09), ((0.10, 1.60, -0.45), 0.15), ((-0.25, 1.38, -0.38), 0.13), ((0.34, 1.62, -0.26), 0.10), ((-0.36, 1.66, -0.10), 0.12)]


def pats(o, c, spots, deep=0.022):
    """手で たたいて固めた、くぼみ"""
    def push(p):
        k = sum(math.exp(-(np.linalg.norm(p - np.array(q)) / r) ** 4) for q, r in spots)
        return p - unit(p - c) * deep * min(1, k)
    return reshape(o, push)


def make_head():
    bone("Head", (0, 1.17, 0))
    # 下ぶくれの、ふてぶてしい顔
    shape = lambda p: p * (1 + 0.10 * clamp(0.3 - p[1] / 0.38) - 0.05 * clamp(p[1] / 0.38), 1, 0.96)
    head = pats(lump("head", HEAD, np.array((0.465, 0.385, 0.455)), 3, 50, 32, 0.024, shape), HEAD, PATS)
    tree = bvh_of([head])
    carve(head, tree)
    base = frost(HEAD, 0.385, 2)
    put("Head", "Skin", paint(head, lambda p: mix(base(p), srgb(0x86B8EA), 0.55 * clamp(1.5 - dent(p, PATS) * 1.5))))
    make_eyes(tree)
    # 石炭の つぶを ならべた、ぎざぎざの口。かた方だけ上がる
    for i, u in enumerate(np.linspace(-1, 1, 9)):
        x, y = u * 0.270, 1.262 + 0.050 * u * u + 0.026 * u + (0.024 if i % 2 else -0.022)
        p = on(tree, x, y)
        coal("Head", p + (0, 0, 0.010), on(tree, x, y, 0.1) - p, (0.043, 0.037, 0.046, 0.039)[i % 4], i)
    # つららの あごひげ。まん中は短く、マントの とめ金を かくさない
    for i, u in enumerate(np.linspace(-1.06, 1.06, 11)):
        x = u * 0.245
        y = 1.272 + 0.0735 * u * u + 0.045 * u - 0.095 * max(0, 1 - u * u) ** 0.6 - 0.012
        p = on(tree, x, y, 0.006)
        length = (0.13, 0.20, 0.15, 0.18, 0.125, 0.105, 0.12, 0.18, 0.15, 0.21, 0.13)[i]
        icicle("Head", O, p, length, 0.031 if i % 2 else 0.025, (x * 0.35, 0.165 - 0.10 * abs(u)), lambda t: ice(0.10 + 0.85 * t), n=9, nv=8)
        put("Head", "Skin", ball("root", O, p + (0, 0.004, 0), (0.034, 0.022, 0.026), mats["Skin"], SNOW, 9, 6))
    z = on(tree, 0, 1.405)[2]
    nose = bone("Nose", (0, 1.405, z))
    carrot("Nose", [(0, 1.405, z - 0.05), (0.005, 1.412, z + 0.10), (-0.050, 1.422, z + 0.22), (-0.135, 1.408, z + 0.31), (-0.215, 1.355, z + 0.34)], 0.074, 40)
    put("Head", "Skin", tube("socket", O, [nose + (math.cos(a) * 0.076, math.sin(a) * 0.076 + 0.003, 0.010 + 0.006 * math.sin(3 * a)) for a in circle(22)], 0.021 * (1 + 0.3 * np.sin(circle(22) * 5)), mats["Skin"], SNOW, nv=7, close=True))
    # とけて たれる しずく。はじめは頭の中に かくれている
    bone("HeadDrip", HEAD)
    drips("HeadDrip", tree, HEAD, [(0.98, 1.56, 0.22), (-1.02, 1.55, 0.25), (1.45, 1.57, 0.30), (-1.50, 1.55, 0.24), (2.2, 1.62, 0.30), (-2.3, 1.62, 0.26), (3.1, 1.59, 0.32)])
    bone("Crown", (0, 1.780, -0.01))
    make_crown("Crown", Seat((0, 1.780, -0.01), back=7, roll=-5), shed={2: "ShardA", 8: "ShardB"})


def drips(bn, tree, c, rows):
    """表面をつたう しずく。(向き, 上の高さ, 長さ)"""
    for a, y, length in rows:
        d = np.array((math.sin(a), 0, math.cos(a)))
        path = []
        for q in np.linspace(0, 1, 11):
            hit = tree.ray_cast(b(d * 3 + (0, y - q * length, 0)), b(-d))[0]
            path.append(g(hit) + d * 0.006)
        w = np.interp(np.linspace(0, 1, 11), [0, 0.12, 0.55, 0.85, 1], [0.010, 0.040, 0.030, 0.050, 0.022])
        o = tube("drip", O, path, w, mats["Leather"], ICE, nv=6)
        put(bn, "Leather", paint(o, lambda p, y=y, n=length: mix(srgb(0xD5EEFF), ICE, clamp((y - p[1]) / n))))


def make_torso():
    bone("Body", (0, 0, 0))
    bone("Torso", (0, 0.68, 0))
    spots = [((0.30, 0.86, 0.38), 0.10), ((-0.34, 0.84, 0.34), 0.09), ((0.0, 0.90, -0.46), 0.15), ((-0.46, 0.92, -0.05), 0.11), ((0.47, 0.90, -0.05), 0.11)]
    torso = pats(lump("torso", TORSO, np.array((0.485, 0.335, 0.470)), 8, 48, 28, 0.026), TORSO, spots)
    tree = bvh_of([torso])
    base = frost(TORSO, 0.335, 6)
    put("Torso", "Skin", paint(torso, lambda p: mix(base(p), srgb(0x86B8EA), 0.5 * clamp(1.5 - dent(p, spots) * 1.5))))
    for i, y in enumerate((0.915, 0.815)):
        p = on(tree, 0.0, y)
        coal("Torso", p + (0, 0, 0.012), on(tree, 0.0, y, 0.1) - p, 0.050 - 0.006 * i, i, rim="Torso")
    # 腕の付け根の、固めた雪
    for s in (-1, 1):
        put("Torso", "Skin", lump("socket", np.array((s * 0.445, 1.005, 0.13)), np.array((0.088, 0.098, 0.098)), 2 + s, 20, 12, 0.10))
    # 雪玉と雪玉のあいだに つめた、雪のかたまり
    rr = np.random.default_rng(12)
    for i, a in enumerate(circle(16)):
        q = rr.uniform(0.045, 0.080)
        c = np.array((math.sin(a) * 0.335, 0.668 + rr.uniform(-0.012, 0.012), math.cos(a) * 0.330))
        o = lump("clod", c, np.array((q * 1.15, q * 0.72, q)), i, 8, 5, 0.16)
        put("Torso", "Skin", paint(o, lambda p, c=c, q=q: mix(srgb(0x8FC0EE), SNOW, clamp(0.55 + (p[1] - c[1]) / q))))
    bone("TorsoDrip", TORSO)
    drips("TorsoDrip", tree, TORSO, [(0.42, 1.02, 0.30), (-0.50, 0.98, 0.26), (0.95, 0.98, 0.30), (-1.02, 1.00, 0.32), (0.0, 0.76, 0.09), (0.70, 0.94, 0.16), (-0.75, 0.91, 0.20)])
    # えり: 白い毛皮と、うしろに立つ とがったえり
    C = circle(66)
    fur("Torso", [(math.sin(a) * 0.418, 1.105 - 0.030 * math.cos(a), math.cos(a) * 0.418 * 0.97) for a in C], 0.058, True, lambda p: unit(p * (1, 0, 1)) + (0, 0.25, 0), 5)
    for i, a in enumerate(np.linspace(-1.12, 1.12, 11)):  # えりから さがる つらら
        if i != 5:
            icicle("Torso", O, (math.sin(a) * 0.440, 1.065 - 0.03 * math.cos(a), math.cos(a) * 0.440 * 0.97), 0.175 if i % 2 else 0.115, 0.034, (math.sin(a) * 0.055, math.cos(a) * 0.055), lambda t: ice(0.12 + 0.80 * t))
    c = np.array((0, 1.045, 0.476))  # マントの とめ金
    put("Torso", "Gold", ball("clasp", O, c, (0.086, 0.074, 0.030), mats["Gold"], GOLD, 24, 10))
    put("Torso", "Shiny", ball("gem", O, c + (0, 0, 0.018), (0.052, 0.043, 0.034), mats["Shiny"], srgb(0xB04BE8), 18, 10))
    put("Torso", "Gold", tube("bezel", O, [c + (math.cos(a) * 0.057, math.sin(a) * 0.048, 0.026) for a in circle(22)], 0.0075, mats["Gold"], GOLD, nv=6, close=True))
    for a in circle(10):
        put("Torso", "Gold", ball("bead", O, c + (math.cos(a) * 0.074, math.sin(a) * 0.063, 0.018), 0.0095, mats["Gold"], GOLD, 8, 5))
    m = 40
    A = np.linspace(1.15, 2 * math.pi - 1.15, m)
    tall = lambda a: 0.28 + 0.19 * math.exp(-((abs(a - math.pi) - 1.45) / 0.42) ** 2)  # 左右の角が とがる
    at = lambda a, v, out: np.array((math.sin(a) * (0.415 + out + 0.205 * v ** 0.8), 1.090 + tall(a) * v, math.cos(a) * (0.385 + out + 0.170 * v ** 0.8)))
    sheet("Torso", lambda i, j: at(A[i], j / 6, 0.012), m, 7, NAVY, 1, "Silk")
    sheet("Torso", lambda i, j: at(A[i], j / 6, -0.012), m, 7, lambda p: mix(PLUM, PURPLE, clamp((p[1] - 1.10) / 0.22)), -1, "Silk")
    for out in (0.016, -0.018):  # えりの 金のぬいとり
        put("Torso", "Gold", tube("sew", O, [at(a, 0.76, out) for a in A[2:-2]], 0.0065, mats["Gold"], GOLD, nv=4))
    edge = [at(A[0], v, 0) for v in np.linspace(0, 0.9, 5)] + [at(a, 1, 0) for a in A] + [at(A[-1], v, 0) for v in np.linspace(0.9, 0, 5)]
    fur("Torso", spline(edge, 80), 0.026, False, lambda p: unit(p * (1, 0, 1)) * (1 if p[2] < 0.1 else -1), 7)
    # いちばん下の、ころがる雪玉
    bone("Base", (0, 0, 0))
    bone("Ball", (0, BALL_Y, 0))
    base = np.array((0, BALL_Y, 0))
    rollball("Ball", base, BALL_R, 21)
    bury("Ball", base, BALL_R, 20, 0.70, 4)


def fur(bn, pts, r, close, side, every):
    """王さまの毛皮。くしを通した白い毛に、黒いしっぽの先が ならぶ。side: おもての向き"""
    pts = np.array(pts, float)
    n = len(pts)
    i = np.arange(n)
    rad = r * (1 + 0.10 * np.sin(i * 2.1) + 0.06 * np.sin(i * 0.9))
    if not close:
        rad = rad * np.minimum(1, 0.55 + np.minimum(i, n - 1 - i) * 0.2)
    put(bn, "Fur", paint(tube("fur", O, pts, rad, mats["Skin"], SNOW, nv=6, close=close), lambda p: mix(srgb(0xD9DCEB), srgb(0xFFFDF6), clamp(0.6 + 1.2 * speckle(p, 24)))))
    run = unit(np.roll(pts, -1, 0) - np.roll(pts, 1, 0))
    for k in range(every // 2 + 1, n - 2, every):
        d = unit(np.array(side(pts[k]), float))
        d = unit(d - run[k] * (d @ run[k]))
        w = np.cross(d, run[k])
        a = pts[k] + d * rad[k] * 0.93
        put(bn, "Fur", tube("spot", O, [a - w * r * 0.55, a - w * r * 0.1 + d * r * 0.10, a + w * r * 0.50], np.array((0.05, 0.30, 0.10)) * r, mats["Skin"], COAL, nv=5))


def rollball(bn, c, r, seed, tone=lambda k: k, segs=56, rings=40):
    """ころがして まきとった雪玉。雪の層が うずになって重なり、はしが めくれている"""
    c = np.array(c, float)
    layer = lambda q: (3.6 * math.acos(max(-1, min(1, q[0]))) / math.pi + math.atan2(q[2], q[1]) / (2 * math.pi) + 0.42 * speckle(q, 1.9, seed) + 0.10 * speckle(q, 6, seed)) % 1
    lift = lambda u: u / 0.88 if u < 0.88 else (1 - u) / 0.12
    vs = []
    for t in np.linspace(0.02, math.pi - 0.02, rings):
        for a in circle(segs):
            q = np.array((math.cos(t), math.sin(t) * math.cos(a), math.sin(t) * math.sin(a)))
            pole = clamp(math.sin(t) * 2.5)
            vs.append(c + q * r * (1 + (0.085 * (lift(layer(q)) - 0.55)) * pole + 0.018 * speckle(q, 4.5, seed + 3)))
    o = new_object("ball", vs, grid_faces(rings, segs, close_v=True) + [tuple(range(segs)), tuple(range((rings - 1) * segs, rings * segs))], mats["Skin"])
    outward(o)
    wide = rolled(c, seed)

    def color(p):
        q = unit(np.array(p) - c)
        u = layer(q)
        k = clamp(lift(u) * 2.6 - 0.15)  # 層の すきまは 青い
        return tone(mix(mix(srgb(0x4C94E0), wide(p), 0.35), mix(wide(p), SNOW, 0.55), k))
    return put(bn, "Skin", paint(o, color))


def rolled(c, seed):
    """ころがして まきとった雪。青い すじが うずになる"""
    def color(p):
        q = np.array(p) - c
        a = math.atan2(q[1], q[2])
        k = 0.5 + 0.5 * math.sin(a * 2 + q[0] * 13 / np.linalg.norm(q) * 0.5 + 3.4 * speckle(q, 2.2, seed))
        return mix(mix(ICE, SHADE, 0.55), SNOW, clamp((k - 0.02) / 0.66))
    return color


def leaf(bn, m, size, color):
    """5 つに さけた、はりついた もみじ。うらも作る"""
    n = 25
    out = lambda a: size * (0.30 + 0.70 * (1 - abs(math.sin(2.5 * a))) ** 0.75) * (0.62 + 0.38 * math.cos(a / 2) ** 2)
    ring = lambda t, dz: [(math.sin(a) * out(a) * t, math.cos(a) * out(a) * t, 0.030 + 0.05 * size * math.cos(5 * a) * t + 0.13 * size * t * t + dz) for a in circle(n)]
    for dz, way in ((0.004, 1), (-0.004, -1)):
        vs = [(0, 0, 0.030 + dz)] + ring(0.5, dz) + ring(1.0, dz)
        fs = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)] + [(1 + i, 1 + (i + 1) % n, 1 + n + (i + 1) % n, 1 + n + i) for i in range(n)]
        at = m(vs)
        o = new_object("leaf", at, fs, mats["Skin"])
        f = o.data.polygons[0]
        if g(f.normal) @ (m([(0, 0, 1)])[0] - m([(0, 0, 0)])[0]) * way < 0:
            o.data.flip_normals()
        far = max(np.linalg.norm(q - at[0]) for q in at)
        put(bn, "Leaf", paint(o, lambda p: mix(srgb(0xFFC65A), color, clamp(0.25 + 1.3 * np.linalg.norm(p - at[0]) / far))))
    put(bn, "Leaf", tube("stalk", m, [(0, 0.02, 0.036), (0.01, -size * 0.5, 0.036), (0.03, -size * 1.05, 0.05)], 0.010, mats["Skin"], BARK_L, nv=5))
    for a in (-1.26, 0, 1.26):
        put(bn, "Leaf", tube("vein", m, [(0, 0, 0.038), (math.sin(a) * out(a) * 0.8, math.cos(a) * out(a) * 0.8, 0.046 + 0.13 * size * 0.64)], [0.007, 0.003], mats["Skin"], srgb(0xFFD98A), nv=4))


def bury(bn, c, r, n, k, seed):
    """雪玉に うまった、枝・葉・炭・足あと"""
    rr = np.random.default_rng(seed)
    q = np.arange(n) + 0.5
    for i, (h, a) in enumerate(zip(1 - 2 * q / n, q * 2.39996)):
        d = np.array((h, math.sqrt(1 - h * h) * math.cos(a), math.sqrt(1 - h * h) * math.sin(a)))  # 軸 (x) のまわりに ちらす
        m0 = facing(np.array(c) + d * r * 0.985, d, up=unit(rr.normal(size=3)))
        m = lambda v, m0=m0: m0(np.asarray(v, float) * k)
        kind = i % 5
        if kind == 0:  # 枝
            put(bn, "Bark", tube("twig", m, [(-0.14, -0.05, -0.03), (-0.04, 0, 0.035), (0.15, 0.03, 0.050)], [0.030, 0.026, 0.014], mats["Skin"], BARK, nv=8))
            put(bn, "Bark", tube("twig", m, [(0.02, 0.01, 0.035), (0.09, 0.10, 0.075)], [0.018, 0.009], mats["Skin"], BARK, nv=7))
            put(bn, "Skin", lump("clod", m([(-0.10, -0.03, -0.005)])[0], np.array((0.050, 0.045, 0.045)) * k, i, 9, 6, 0.15))
        elif kind == 1:  # 赤い葉
            col = srgb(0xE2502A) if i % 2 else srgb(0xF29A22)
            leaf(bn, m, 0.17, col)
        elif kind == 2:  # 炭
            coal(bn, m([(0, 0, -0.012)])[0], d, 0.075 * k, i, rim=bn)
        elif kind == 3:  # 小石と、はりついた雪
            for x, y, w in ((0, 0, 0.062), (0.085, -0.03, 0.040)):
                o = lump("stone", m([(x, y, 0)])[0], np.array((w, w * 0.85, w * 0.8)) * k, i + int(x * 50), 10, 7, 0.10)
                put(bn, "Coal", paint(o, lambda p, i=i: mix(srgb(0x7E8AA3), srgb(0xAEB8CC), clamp(0.5 + 2 * speckle(p, 18, i)))))
            put(bn, "Skin", lump("clod", m([(-0.06, 0.05, -0.01)])[0], np.array((0.06, 0.05, 0.045)) * k, i, 9, 6, 0.15))
        else:  # もみの小枝
            put(bn, "Bark", tube("stem", m, [(0, -0.13, 0.02), (0, 0.12, 0.045)], 0.012, mats["Skin"], BARK_L, nv=6))
            for y in np.linspace(-0.09, 0.10, 5):
                for s in (-1, 1):
                    put(bn, "Leaf", tube("needle", m, [(0, y, 0.03), (s * 0.065, y + 0.05, 0.045)], [0.016, 0.005], mats["Skin"], srgb(0x2F8A5C), nv=4))


def sheet(bn, fn, nu, nv, color, way, kind="Skin"):
    """1 枚の布。way: 1 = 外むき / -1 = 内むき (y 軸から見て)"""
    vs = [fn(i, j) for i in range(nu) for j in range(nv)]
    o = new_object("sheet", vs, grid_faces(nu, nv), mats["Skin"])
    if sum(np.dot(g(f.normal), g(f.center) * (1, 0, 1)) for f in o.data.polygons) * way < 0:
        o.data.flip_normals()
    box_uv(o, FELT_SIZE)
    return put(bn, kind, paint(o, color))


NECK, ROWS = 1.125, 17


def make_cape():
    """マント。首を原点に、下へ のびる形を さかさ (x 軸で半回転) にして書き出し、ゲーム側で しなわせる"""
    prof = spline([(0.415, 1.125), (0.510, 1.04), (0.560, 0.93), (0.590, 0.76), (0.640, 0.46), (0.760, 0.085)], ROWS)
    n = 65
    turn = lambda p: np.array((p[0], NECK - p[1], -p[2]))
    gap = np.interp(np.linspace(0, 1, ROWS), [0, 0.12, 0.30, 0.6, 1.0], [0.75, 1.50, 1.88, 1.80, 1.42])  # 前の あき (腕のうしろを通る)

    def at(i, j, out):
        r, y = prof[j]
        a = gap[j] + (2 * math.pi - 2 * gap[j]) * i / (n - 1)
        k = clamp((1.10 - y) / 0.95)
        w = r + 0.050 * k * (1 + math.cos(i / (n - 1) * 2 * math.pi * 8)) - 0.01 + out
        return turn((math.sin(a) * w, y, math.cos(a) * w))
    cloth = lambda dark, light: lambda p: mix(mix(dark, light, clamp(0.55 + 0.9 * speckle(p, 3.2))), srgb(0x9CC4F2), 0.8 * clamp((p[1] - 0.86) / 0.16 + 0.55 * speckle(p, 12)))  # すそは こおりついて白い
    back = sheet("Cape", lambda i, j: at(i, j, 0.010), n, ROWS, cloth(srgb(0x232A6E), srgb(0x3D49A8)), 1, "Silk")
    sheet("Cape", lambda i, j: at(i, j, -0.010), n, ROWS, cloth(PLUM, PURPLE), -1, "Silk")
    edge = [at(0, j, 0) for j in range(0, ROWS - 1)] + [at(i, ROWS - 1, 0) for i in range(n)] + [at(n - 1, j, 0) for j in range(ROWS - 2, -1, -1)]
    fur("CapeFur", edge, 0.042, False, lambda p: p * (1, 0, 1) if p[1] > 0.96 else np.array((p[0] * 0.5, 0, -1)), 6)
    # すその つらら
    for i in range(5, n - 4, 6):
        p = at(i, ROWS - 1, 0.012)
        long = 0.075 if i % 4 else 0.055
        o = icicle("CapeIce", O, (0, 0, 0), long, 0.017, n=6, nv=6)
        reshape(o, lambda v, p=p: np.array((p[0] + v[0], p[1] + 0.020 - v[1], p[2] + v[2])))
        o.data.flip_normals()
    # ししゅう: すそに そった 金の 2 本と、あいだの ひし形
    def sewn(i, j, out=0.016):
        a, b_ = int(min(ROWS - 2, j)), int(min(n - 2, i))
        f, h = j - a, i - b_
        return (at(b_, a, out) * (1 - h) + at(b_ + 1, a, out) * h) * (1 - f) + (at(b_, a + 1, out) * (1 - h) + at(b_ + 1, a + 1, out) * h) * f
    for j, w in ((14.7, 0.0075), (13.0, 0.0055)):
        put("CapeSew", "Gold", tube("sew", O, [sewn(i, j) for i in np.linspace(2, n - 3, 84)], w, mats["Gold"], GOLD, nv=4))
    put("CapeSew", "Gold", tube("zig", O, [sewn(i, 13.85 + 0.55 * (1 if k % 2 else -1)) for k, i in enumerate(np.linspace(2, n - 3, 61))], 0.0055, mats["Gold"], GOLD, nv=4))
    # 背中の、雪の結しょうの もん
    # 布の面に そわせる
    tree = bvh_of([back])
    hang = lambda p, x, y: g(tree.ray_cast(b((x, y, 3)), b((0, 0, -1)))[0])[2]
    snowflake("CapeStar", facing((0, 0.40, 1.0), (0, 0, 1)), 0.225, 0.021, srgb(0xBFE4FF), "Leaf", 6)
    for x, y, r in ((0.33, 0.30, 0.085), (-0.33, 0.30, 0.085), (0.36, 0.60, 0.090), (-0.36, 0.60, 0.090)):
        snowflake("CapeStar", facing((x, y, 1.0), (0, 0, 1)), r, 0.0095, srgb(0x9CCBF5), "Leaf", 4)
    for o in parts[("CapeStar", "Leaf")]:
        reshape(o, lambda p: np.array((p[0], p[1], hang(p, p[0], p[1]) + p[2] - 1.0 + 0.012)))



def bark(p):
    k = 0.5 + 0.5 * math.sin(math.atan2(p[0], p[2]) * 5 + 4 * speckle(p, 6))
    return mix(BARK, BARK_L, 0.55 * k)


def branch(bn, pts, r, nv=10, n=14):
    path = spline(pts, n)
    rad = np.linspace(r[0], r[1], n) * (1 + 0.10 * np.sin(np.arange(n) * 1.9))
    return put(bn, "Bark", paint(tube("branch", O, path, rad, mats["Skin"], BARK, nv=nv), bark))


def make_arms():
    """太い枝の腕 (上へのびる)。Arm の先に Fore が つく"""
    branch("Arm", [(0, -0.10, 0), (0.015, 0.10, 0.01), (-0.01, 0.22, 0), (0, 0.36, 0)], (0.074, 0.060), 14)
    branch("Arm", [(0.02, 0.17, 0), (0.09, 0.25, 0.02), (0.11, 0.34, 0.02)], (0.032, 0.012), 8, 8)
    put("Arm", "Bark", ball("knot", O, (0, 0.36, 0), 0.070, mats["Skin"], BARK, 14, 10))
    branch("Fore", [(0, 0, 0), (-0.012, 0.13, 0.01), (0.008, 0.25, 0), (0, 0.34, 0)], (0.062, 0.050), 14)
    put("Fore", "Bark", ball("palm", O, (0, 0.34, 0), 0.060, mats["Skin"], BARK, 14, 10))
    for a, n in ((-0.95, 0.17), (-0.28, 0.24), (0.32, 0.23), (1.05, 0.16)):
        d = np.array((math.sin(a), math.cos(a), 0))
        branch("Fore", [(0, 0.34, 0), (0, 0.34, 0) + d * n * 0.55, (0, 0.34, 0) + d * n + (-0.03 * a, 0.02, 0.03)], (0.036, 0.012), 8, 8)

    # 枝につもった雪と、のこった葉。左右は ゲーム側で鏡にする (-x が上)
    for x, y, r in ((-0.050, 0.10, 0.052), (-0.052, 0.17, 0.044), (-0.050, 0.27, 0.050)):
        put("ArmSnow", "Skin", lump("snow", np.array((x, y, 0.0)), np.array((0.030, r, 0.046)), int(y * 90), 12, 8, 0.12))
    icicle("ArmSnow", lambda v: np.asarray(v)[:, [1, 0, 2]] * (-1, 1, 1), (0.13, -0.045, 0.0), 0.085, 0.017, n=6, nv=6)
    icicle("ArmSnow", lambda v: np.asarray(v)[:, [1, 0, 2]] * (-1, 1, 1), (0.21, -0.045, 0.01), 0.055, 0.014, n=6, nv=6)
    leaf("ArmSnow", facing((0.10, 0.36, 0.035), (0.2, 0, 1), up=(1, -0.5, 0)), 0.085, srgb(0xE2502A))
    for x, y, r in ((-0.042, 0.10, 0.050), (-0.040, 0.20, 0.040)):
        put("ForeSnow", "Skin", lump("snow", np.array((x, y, 0.0)), np.array((0.026, r, 0.040)), int(y * 70), 12, 8, 0.12))

    # つららの王しゃく。原点は にぎる所
    n = 28
    ts = np.linspace(0, 1, n)
    shaft = tube("shaft", O, [(0, 0.40 - 0.86 * t, 0) for t in ts], np.interp(ts, [0, 0.6, 1], [0.040, 0.034, 0.004]) * (1 + 0.10 * np.sin(ts * 44)), mats["Leather"], ICE, nv=12)
    put("Scepter", "Iceglass", paint(shaft, lambda p: ice(clamp((0.40 - p[1]) / 0.86) * 0.9 + 0.1)))
    q = np.linspace(0, 1, 40)  # 中を うずまく光
    put("Scepter", "Icelight", tube("spiral", O, [(math.sin(t * 22) * 0.015 * (1 - t), 0.38 - 0.66 * t, math.cos(t * 22) * 0.015 * (1 - t)) for t in q], 0.0085 * (1 - 0.7 * q), mats["Skin"], srgb(0x9FE6FF), nv=4))
    for y in (0.36, 0.42):
        put("Scepter", "Gold", tube("ring", O, [(math.sin(a) * 0.050, y, math.cos(a) * 0.050) for a in circle(18)], 0.018, mats["Gold"], GOLD, nv=7, close=True))
    crystal("Scepter", O, (0, 0.42, 0), (0, 1, 0), 0.40, 0.095, spin=0.3, kind="Iceglass", core=True)
    for a in circle(5):
        d = np.array((math.sin(a), 0, math.cos(a)))
        crystal("Scepter", O, d * 0.03 + (0, 0.42, 0), d * 0.85 + (0, 1, 0), 0.215, 0.055, kind="Iceglass")
    for y in (-0.035, 0.030):  # にぎった指
        put("Scepter", "Bark", tube("grip", O, [(math.sin(a) * 0.056, y + 0.012 * math.sin(a), math.cos(a) * 0.056) for a in circle(20)], 0.022, mats["Skin"], BARK, nv=8, close=True))


def make_melt():
    """足もとの水たまりと、とけて くずれた雪。落ちる しずく"""
    bone("Puddle", (0, 0, 0))
    wave = lambda a: 1 + 0.10 * math.sin(3 * a + 1) + 0.07 * math.sin(5 * a) + 0.05 * math.sin(8 * a + 2)
    o = lathe("puddle", O, [(0.0, 0.020), (0.55, 0.020), (0.80, 0.022), (0.88, 0.034), (0.935, 0.030), (0.960, 0.0), (0.0, -0.005)], 44, mats["Leather"], ICE, closed=True)
    reshape(o, lambda p: p * (wave(math.atan2(p[0], p[2])), 1, wave(math.atan2(p[0], p[2]))))
    put("Puddle", "Leather", paint(o, lambda p: mix(srgb(0x3E97E0), srgb(0xBDE8FF), clamp((math.hypot(p[0], p[2]) / wave(math.atan2(p[0], p[2])) - 0.72) / 0.16))))
    for x, z, r in ((1.08, 0.42, 0.10), (-1.05, 0.55, 0.08), (0.62, 0.98, 0.07)):
        put("Puddle", "Leather", ball("bead", O, (x, 0.008, z), (r, 0.030, r * 0.8), mats["Leather"], srgb(0x6BB9EE), 20, 8))
    # とけるたびに ふえる、小さな水たまり
    o = lathe("pool", O, [(0.0, 0.016), (0.15, 0.016), (0.19, 0.024), (0.215, 0.018), (0.225, 0.0), (0.0, -0.004)], 30, mats["Leather"], ICE, closed=True)
    reshape(o, lambda p: p * (1.25 + 0.14 * math.sin(3 * math.atan2(p[0], p[2])), 1, 0.95 + 0.10 * math.sin(2 * math.atan2(p[0], p[2]) + 1)))
    put("Pool", "Leather", paint(o, lambda p: mix(srgb(0x3E97E0), srgb(0xBDE8FF), clamp((math.hypot(p[0], p[2]) - 0.16) / 0.04))))
    # まう粉雪 (両面)
    for dz, way in ((0.0016, 1), (-0.0016, -1)):
        vs = [(0, 0, dz)] + [(math.sin(a) * (0.030 if i % 2 == 0 else 0.009), math.cos(a) * (0.030 if i % 2 == 0 else 0.009), dz) for i, a in enumerate(circle(12))]
        o = new_object("flake", vs, [(0, 1 + (i + 1) % 12, 1 + i)[::-way] for i in range(12)], mats["Skin"], smooth=False)
        if g(o.data.polygons[0].normal)[2] * way < 0:
            o.data.flip_normals()
        put("Flake", "Icelight", paint(o, srgb(0xF4FBFF)))
    bone("Slush", (0, 0, 0))
    o = lathe("slush", O, spline([(0.40, 0.27), (0.52, 0.235), (0.58, 0.15), (0.66, 0.075), (0.76, 0.040), (0.80, 0.0)], 13), 44, mats["Skin"], SNOW)
    reshape(o, lambda p: p * (1 + 0.10 * math.sin(math.atan2(p[0], p[2]) * 7) * clamp(1.2 - p[1] * 2.5), 1 + 0.16 * math.sin(math.atan2(p[0], p[2]) * 5 + 0.5), 1 + 0.10 * math.sin(math.atan2(p[0], p[2]) * 7) * clamp(1.2 - p[1] * 2.5)))
    if sum(np.dot(g(f.normal), g(f.center)) for f in o.data.polygons) < 0:
        o.data.flip_normals()
    put("Slush", "Leather", paint(o, lambda p: mix(srgb(0x7CC2F2), SNOW, clamp((p[1] - 0.02) / 0.24))))
    put("Drop", "Leather", paint(lathe("drop", O, [(0.0, -0.050), (0.030, -0.040), (0.042, -0.012), (0.034, 0.020), (0.012, 0.060), (0.0, 0.085)], 14, mats["Leather"], ICE, closed=True), lambda p: mix(ICE, srgb(0xE4F7FF), clamp((p[1] + 0.05) / 0.10))))


def make_mini():
    """まけたあとの、小さな雪だるま"""
    bone("Mini", (0, 0, 0))
    low, top = np.array((0, 0.33, 0)), np.array((0, 0.86, 0))
    body = lump("mini", low, np.array((0.40, 0.345, 0.38)), 31, 26, 16, 0.012)
    head = lump("mini", top, np.array((0.345, 0.315, 0.33)), 33, 28, 18, 0.010)
    put("Mini", "Skin", paint(body, frost(low, 0.42, 4)))
    put("Mini", "Skin", paint(head, frost(top, 0.42, 5)))
    tree, chest = bvh_of([head]), bvh_of([body])
    for s in (-1, 1):  # まるい石炭の目と ほっぺ
        put("Mini", "Shiny", ball("eye", O, on(tree, s * 0.125, 0.905, 0.004), (0.045, 0.050, 0.030), mats["Shiny"], COAL, 16, 10))
        p = on(tree, s * 0.215, 0.800)
        m = facing(p, on(tree, s * 0.215, 0.800, 0.1) - p)
        put("Mini", "Leaf", ball("cheek", m, (0, 0, 0), (0.048, 0.034, 0.010), mats["Skin"], srgb(0xFF9DB4), 18, 8))
    for i, a in enumerate(np.linspace(-1.25, 1.25, 6)):  # 石炭の にっこり
        p = on(tree, 0.115 * math.sin(a), 0.800 - 0.066 * math.cos(a))
        put("Mini", "Shiny", ball("smile", O, p + (0, 0, 0.004), (0.0175, 0.0175, 0.013), mats["Shiny"], COAL, 10, 6))
    z = on(tree, 0, 0.845)[2]
    carrot("Mini", [(0, 0.840, z - 0.03), (0.0, 0.850, z + 0.09), (-0.015, 0.865, z + 0.20)], 0.046, 18)
    for i, y in enumerate((0.40, 0.27)):
        p = on(chest, 0, y)
        coal("Mini", p + (0, 0, 0.006), on(chest, 0, y, 0.1) - p, 0.040, i + 5)
    # マントは まくらぬ、むらさきの マフラーに
    put("Mini", "Knit", tube("scarf", O, [(math.sin(a) * 0.245, 0.605 - 0.02 * math.cos(a), math.cos(a) * 0.240) for a in circle(34)], 0.062, mats["Skin"], PURPLE, nv=10, close=True))
    put("Mini", "Knit", tube("end", O, spline([(0.13, 0.60, 0.25), (0.17, 0.49, 0.345), (0.185, 0.34, 0.385)], 12), np.linspace(0.045, 0.066, 12), mats["Skin"], PURPLE, nv=10, flat=0.35))
    put("Mini", "Skin", tube("hem", O, [(0.120, 0.335, 0.392), (0.250, 0.335, 0.375)], 0.024, mats["Skin"], SNOW, nv=10))
    make_crown("Mini", Seat((0.055, 1.120, -0.01), back=4, roll=-13), 0.50, 10)
    for s, k in ((-1, "L"), (1, "R")):
        c = bone("Mini" + k, (s * 0.35, 0.46, 0.05))
        d = np.array((s, 0.35, 0)) / 1.06
        branch("Mini" + k, [c - d * 0.05, c + d * 0.16, c + d * 0.34 + (0, 0.02, 0)], (0.034, 0.024), 9, 9)
        for t in (-0.7, 0.0, 0.7):
            e = np.array((d[0] * math.cos(t) - d[1] * math.sin(t), d[0] * math.sin(t) + d[1] * math.cos(t), 0))
            branch("Mini" + k, [c + d * 0.33, c + d * 0.33 + e * 0.07, c + d * 0.33 + e * 0.13], (0.021, 0.010), 7, 6)


def make_drops():
    """道に出す物。大きさはゲームの当たりに合わせてある。白い道の上なので、青を こくする"""
    # ころがる雪玉 (まん中が原点)
    R = 0.635
    rollball("Roll", np.zeros(3), R, 9, lambda k: mix(srgb(0x4E9BE2), k, clamp(0.30 + 0.70 * (k[0] - 0.12) / 0.5)))
    bury("Roll", np.zeros(3), R, 25, 1.25, 6)

    # 氷のとげ (高さ 0.95)
    r = np.random.default_rng(3)
    for i, x in enumerate(np.linspace(-0.82, 0.82, 7)):
        h = (0.90, 0.70)[i % 2]
        crystal("Spikes", O, (x, 0.02, 0.0), (r.uniform(-0.10, 0.10) + x * 0.12, 1, r.uniform(-0.05, 0.10)), h, 0.165 if i % 2 == 0 else 0.135)
    for i, x in enumerate(np.linspace(-0.72, 0.72, 6)):
        crystal("Spikes", O, (x, 0.0, 0.20), (x * 0.25, 1, 0.55), r.uniform(0.36, 0.48), 0.105)
        crystal("Spikes", O, (x, 0.0, -0.18), (x * 0.25, 1, -0.45), r.uniform(0.34, 0.46), 0.105)
    berm = tube("berm", O, [(x, 0.03, 0.02 * math.sin(x * 7)) for x in np.linspace(-0.98, 0.98, 30)], 0.26 * np.sin(np.linspace(0.35, math.pi - 0.35, 30)) ** 0.5, mats["Skin"], SNOW, nv=18, flat=0.55, up=(0, 1, 0))
    reshape(berm, lambda p: np.array((p[0], max(0.0, p[1]), p[2] * 1.45)))
    put("Spikes", "Skin", paint(berm, lambda p: mix(srgb(0x4E9BE2), srgb(0xD8ECFF), clamp((p[1] - 0.01) / 0.10))))

    # つららの門 (下のすきまは 0.90 まで)
    for s in (-1, 1):
        put("Arch", "Bark", paint(tube("post", O, [(s * 1.13, y, 0) for y in np.linspace(0, 3.12, 16)], 0.085 * (1 + 0.05 * np.sin(np.arange(16) * 2.1)), mats["Skin"], BARK, nv=11), bark))
        put("Arch", "Skin", lump("cap", np.array((s * 1.13, 3.36, 0)), np.array((0.17, 0.10, 0.17)), 4, 16, 10, 0.02))
        put("Arch", "Skin", lump("foot", np.array((s * 1.13, 0.05, 0)), np.array((0.22, 0.13, 0.22)), 6, 16, 10, 0.02))
        for y in (0.62, 0.80):
            put("Arch", "Knit", tube("wrap", O, [(s * 1.13 + math.sin(a) * 0.092, y, math.cos(a) * 0.092) for a in circle(16)], 0.030, mats["Skin"], srgb(0xE2502A), nv=8, close=True))
    put("Arch", "Leaf", slab("beam", lambda v: np.asarray(v) + (0, 3.12, 0), 2.44, 0.36, 0.22, PURPLE, 0.05))
    put("Arch", "Skin", tube("snow", O, [(x, 3.315 + 0.018 * math.sin(x * 9), 0) for x in np.linspace(-1.2, 1.2, 26)], 0.085 * np.sin(np.linspace(0.3, math.pi - 0.3, 26)) ** 0.4, mats["Skin"], SNOW, nv=12, flat=1.4, up=(0, 0, 1)))
    put("Arch", "Shiny", text("つらら ちゅうい", facing((0, 3.11, 0.112), (0, 0, 1)), 0.225, 0.004, SNOW))
    for row, z in ((0, 0.055), (1, -0.075)):
        xs = np.linspace(-0.93, 0.93, 9) if row == 0 else np.linspace(-0.82, 0.82, 8)
        for i, x in enumerate(xs):
            icicle("Arch", O, (x, 2.99, z), 2.09 - (0.17 if i % 2 else 0) - 0.10 * row, 0.150 if i % 2 == 0 else 0.125, color=lambda t: ice(t * 0.80), n=11, nv=8)


def lean(name, objs, join=boss_kit.join):
    """布の絵を貼らない部品は、UV を捨てて 軽くする"""
    o = join(name, objs)
    if not name.endswith("_Felt"):
        for layer in list(o.data.uv_layers):
            o.data.uv_layers.remove(layer)
    return o


boss_kit.join = lean
start()
make_torso()
make_head()
make_cape()
make_arms()
make_melt()
make_mini()
make_drops()
finish({"Head": ("Head", "Crown"), "Crown": ("Crown",), "Torso": ("Torso", "Head"), "Puddle": ("Puddle",)})
