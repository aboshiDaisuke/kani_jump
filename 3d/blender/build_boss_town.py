"""おそうじロボ (町のボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_town.py -- src/models/boss_town.glb

町のおそうじロボが合体した、大きなロボ。おなかに、歯のならんだ吸いこみ口。
Hose・Nozzle・Mop・Lamp・Beam・Coil・Nut・Sign・Scrap・Puff と、道に出す Trash・Curtain・Ball は、原点を付け根にして置く (骨ではない)。
"""

import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_kit import *  # noqa: E402,F403
from boss_kit import mats  # noqa: E402
from build_mikuchan import activate  # noqa: E402

TEAL, TEAL_D, WHITE = srgb(0x1FA39A), srgb(0x0E5F62), srgb(0xF2F4EE)
BLACK, YELLOW, STEEL = srgb(0x20242C), srgb(0xFFC21E), srgb(0xB9C2CC)
RED, BAG, BAG_D = srgb(0xE0262C), srgb(0x3A4A6B), srgb(0x1A2440)
TEAL_L, TEAL_DD, STEEL_D, INK = srgb(0x3CC4B6), srgb(0x083C42), srgb(0x7C8794), srgb(0x181B24)
GRIME, RUST, SOOT = srgb(0x5F5A3E), srgb(0x9A4A1C), srgb(0x2A2628)
D = math.pi / 180
mix = lambda a, c, t: tuple(np.array(a) * (1 - t) + np.array(c) * t)
clamp = lambda v: min(1.0, max(0.0, v))
MOUTH_Y, MOUTH_R = 0.86, 0.300


def square(p, n=3.2):
    """丸い筒を、角の丸い四角い筒に近づける"""
    a = math.atan2(p[0], p[2])
    k = (abs(math.sin(a)) ** n + abs(math.cos(a)) ** n) ** (-1 / n)
    return p * (k * 0.98, 1, k * 0.80)


def hoop(bn, kind, c, r, w, color, n=48, flat=1.0, up=(0, 0, 1)):
    """正面を向いた輪"""
    return put(bn, kind, tube("hoop", O, [np.array(c) + (math.sin(a) * r, math.cos(a) * r, 0) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)], w, mats["Shiny"], color, nv=12, close=True, flat=flat, up=up))


def around(tree, az, y, out=0.0):
    """まわりから軸へ向かって見た、表面の点。az: 正面から右まわり (度)"""
    d = np.array((math.sin(az * D), 0, math.cos(az * D)))
    hit, n, _, _ = tree.ray_cast(b(d * 3 + (0, y, 0)), b(-d))
    n = g(n)
    return g(hit) + (n if n @ d >= 0 else -n) * out


def crisp(o, angle=35):
    """角の立った所だけ、くっきり見せる"""
    activate(o)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    apply_modifiers(o)
    return o


def sheet(vs, nu, nv, color, want=None, kind="Shiny"):
    """格子の 1 枚の面。want: 向くべき向き (点 → 向き)"""
    o = new_object("sheet", vs, grid_faces(nu, nv), mats[kind])
    want = want or (lambda c: c * (1, 0, 1))
    if sum(g(f.normal) @ want(g(f.center)) * f.area for f in o.data.polygons) < 0:
        o.data.flip_normals()
    box_uv(o, FELT_SIZE)
    return paint(o, color)


def plate(at, w, h, color, out=0.012, edge=0.009, nu=7, nv=5, kind="Paint"):
    """表面にそう、ふちの落ちた鉄板。at(x, y, 浮き) → 点。x・y は板のまん中から"""
    side = lambda L, n: [0, edge * 0.35, edge, *np.linspace(edge, L - edge, n)[1:-1], L - edge, L - edge * 0.35, L]
    us, vs_ = side(w, nu), side(h, nv)
    lift = lambda i, n: (-0.006, out * 0.75, out)[min(i, n - 1 - i, 2)]
    vs = []
    for i, x in enumerate(us):
        for j, y in enumerate(vs_):
            cut = edge * 1.2 if i in (0, len(us) - 1) and j in (0, len(vs_) - 1) else 0
            vs.append(at(x - w / 2 + cut * np.sign(w / 2 - x), y - h / 2 + cut * np.sign(h / 2 - y), min(lift(i, len(us)), lift(j, len(vs_)))))
    return crisp(sheet(vs, len(us), len(vs_), color, kind=kind))


def seam(tree_at, pts, r=0.0055):
    """パネルの合わせ目の、黒い すじ"""
    return tube("seam", O, [tree_at(*q) for q in pts], r, mats["Shiny"], BLACK, nv=4)


def bolt(m, r=0.020, color=None):
    """十字の みぞのある ねじ。m: 置き方 (z が外)"""
    turn = lambda v: m(np.asarray(v, float)[:, [0, 2, 1]] * (1, -1, 1))
    out = [lathe("bolt", turn, [(0, -r * 0.3), (r, -r * 0.3), (r, r * 0.22), (r * 0.72, r * 0.50), (0, r * 0.56)], 10, mats["Shiny"], color or STEEL, closed=True)]
    out += [slab("cross", lambda v: m(np.asarray(v) + (0, 0, r * 0.54)), w, h, r * 0.12, BLACK, 0.0005, seg=1) for w, h in ((r * 1.15, r * 0.26), (r * 0.26, r * 1.15))]
    return out


def on_face(tree, x, y, out=0.0, up=(0, 1, 0)):
    """正面から見た (x, y) の表面に、外向きに置く"""
    p = on(tree, x, y, out)
    return facing(p, on(tree, x, y, out + 0.1) - p, up)


def coil(r, L, turns, w, color=STEEL, r1=None):
    """ばね。上 (+y) へのびる"""
    t = np.linspace(0, 1, int(turns * 11) + 1)
    rr = r + ((r1 or r) - r) * t
    return tube("coil", O, [(math.sin(q * turns * 2 * math.pi) * k, q * L, math.cos(q * turns * 2 * math.pi) * k) for q, k in zip(t, rr)], w, mats["Shiny"], color, nv=5, up=(0, 1, 0))


def make_face(tree):
    """顔は、のびちぢみする大きなカメラのレンズ 1 つ。しぼりと おくの光 (ガラスの面) は、ゲーム側で作る"""
    c = np.array((0, 1.525, on(tree, 0, 1.525)[2]))
    turn = lambda v: np.asarray(v, float)[:, [0, 2, 1]] * (1, -1, 1) + c
    DARK, EDGE = srgb(0x1C2029), srgb(0x515B6C)
    # 体に ねじどめした台
    put("Head", "Steel", crisp(lathe("mount", turn, [(0.200, -0.22), (0.300, -0.22), (0.300, 0.026), (0.290, 0.042), (0.258, 0.046), (0.250, 0.034), (0.250, -0.05)], 64, mats["Shiny"], STEEL), 30))
    for i in range(12):
        a = (i + 0.5) / 12 * 2 * math.pi
        put("Head", "Steel", ball("bolt", O, c + (math.sin(a) * 0.275, math.cos(a) * 0.275, 0.044), (0.014, 0.014, 0.009), mats["Shiny"], STEEL_D, 8, 5))
    # 首をふる じゃばらの筒
    bone("Lens", c - (0, 0, 0.10))
    folds = [(0.246 if i % 2 else 0.226, -0.10 + i * 0.0135) for i in range(13)]
    put("Lens", "Leather", lathe("bellows", turn, [(0.10, -0.10), *folds, (0.228, 0.066), (0.15, 0.066)], 56, mats["Shiny"], BLACK))
    # 黄色い ピントの輪。ぎざぎざの すべりどめ
    bone("Focus", c + (0, 0, 0.09))
    ring = lathe("focus", turn, [(0.216, 0.062), (0.240, 0.064), (0.250, 0.072), (0.250, 0.112), (0.240, 0.120), (0.216, 0.122)], 144, mats["Shiny"], YELLOW)

    def knurl(p):
        q = p - c
        r = math.hypot(q[0], q[1])
        k = 1 + 0.030 * (math.cos(math.atan2(q[0], q[1]) * 36) > 0.1) * (r > 0.245)
        return c + q * (k, k, 1)
    ring = reshape(ring, knurl)
    put("Focus", "Paint", crisp(paint(ring, lambda p: mix(srgb(0xB87A10), YELLOW, clamp((math.hypot(p[0] - c[0], p[1] - c[1]) - 0.247) / 0.008))), 30))
    put("Focus", "Shiny", ball("mark", O, c + (0, 0.257, 0.092), (0.013, 0.007, 0.018), mats["Shiny"], RED, 8, 5))
    # 前へ のびる筒と、ひらいた前わく
    bone("Tube", c)
    put("Tube", "Paint", crisp(paint(lathe("barrel", turn, [(0.214, -0.12), (0.214, 0.138), (0.250, 0.160), (0.268, 0.172), (0.272, 0.182), (0.272, 0.226), (0.264, 0.236), (0.252, 0.236), (0.246, 0.226), (0.244, 0.186), (0.198, 0.176), (0.194, 0.150), (0.190, 0.10)], 72, mats["Shiny"], DARK), lambda p: mix(DARK, EDGE, clamp((p[2] - c[2] - 0.226) / 0.008))), 30))
    put("Tube", "Steel", *[tube("line", O, [c + (math.sin(a) * 0.2145, math.cos(a) * 0.2145, z) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], 0.0045, mats["Shiny"], STEEL, nv=5, close=True) for z in (0.02, 0.06, 0.10)])
    put("Tube", "Shiny", tube("red", O, [c + (math.sin(a) * 0.272, math.cos(a) * 0.272, 0.204) for a in np.linspace(0, 2 * math.pi, 56, endpoint=False)], 0.0085, mats["Shiny"], RED, nv=6, close=True))
    # 前わくの内がわの字
    for chars, up in (("ゴミさがしレンズ", 1), ("にがさないぞ", -1)):  # 下の字も、正面から正しい向きで読める
        for i, ch in enumerate(chars):
            a = (i - (len(chars) - 1) / 2) * 15 * D * up
            seat = lambda v, a=a, up=up: np.stack([c[0] + np.asarray(v)[:, 0] * math.cos(a) + (np.asarray(v)[:, 1] + 0.221 * up) * math.sin(a), c[1] - np.asarray(v)[:, 0] * math.sin(a) + (np.asarray(v)[:, 1] + 0.221 * up) * math.cos(a), c[2] + 0.1835 + np.asarray(v)[:, 2]], 1)
            put("Tube", "Shiny", text(ch, seat, 0.034, 0.0, WHITE, depth=0.0012))
    # 両わきの小さなランプ。上に ひさし
    for s, k in ((-1, "L"), (1, "R")):
        m = on_face(tree, s * 0.392, 1.500, 0.0)
        bone("Wink" + k, m(np.array([(0, 0, 0.022)]))[0])
        lay = lambda v, m=m: m(np.asarray(v, float)[:, [0, 2, 1]] * (1, -1, 1))
        put("Head", "Steel", crisp(lathe("seat", lay, [(0.0, -0.03), (0.066, -0.03), (0.066, 0.012), (0.058, 0.022), (0.046, 0.022), (0.044, 0.008), (0.0, 0.008)], 28, mats["Shiny"], STEEL_D), 30))
        nu, vs = 15, []
        for a in np.linspace(-1.25, 1.25, nu):
            for r, z in ((0.056, 0.012), (0.056, 0.074 - 0.030 * abs(a) ** 1.5), (0.063, 0.074 - 0.030 * abs(a) ** 1.5), (0.065, 0.012)):
                vs.append((math.sin(a) * r, math.cos(a) * r, z))
        put("Head", "Paint", crisp(sheet(m(np.array(vs)), nu, 4, TEAL_D, want=lambda q, m=m: q - m(np.array([(0, 0.058, 0.04)]))[0], kind="Paint"), 30))


def make_body():
    bone("Body", (0, 0.34, 0))
    bone("Head", (0, 0.40, 0))
    prof = spline([(0.0, 0.36), (0.40, 0.365), (0.545, 0.43), (0.585, 0.62), (0.590, 0.95), (0.570, 1.30), (0.520, 1.60), (0.400, 1.80), (0.200, 1.885), (0.0, 1.90)], 200)
    prof[:, 0] = np.maximum(prof[:, 0], 0)
    band = prof[(prof[:, 1] > 0.385) & (prof[:, 1] < 0.592)][::7]
    keep = sorted({*range(0, 200, 5), 199, *(int(np.argmin(abs(prof[:, 1] - y))) for y in (0.575, 0.600, 1.226, 1.252))})
    prof = prof[keep]

    def dent(p):
        """ぶつけた へこみ"""
        p = square(p)
        for c, r, d in (((0.40, 1.74, 0.22), 0.105, 0.040), ((-0.52, 0.72, 0.30), 0.13, 0.055), ((-0.30, 1.80, 0.18), 0.07, 0.020), ((0.52, 1.36, -0.24), 0.12, 0.034)):
            q = p - c
            p = p - unit(np.array(c) * (1, 0.15, 1)) * d * math.exp(-(q @ q) / (r * r) * 1.6)
        return p
    shell = reshape(lathe("shell", O, prof, 88, mats["Felt"], TEAL, closed=True), dent)
    tree = bvh_of([shell])
    z = on(tree, 0, MOUTH_Y)[2]
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=MOUTH_R, depth=0.6, location=b((0, MOUTH_Y, z + 0.06)), rotation=(math.pi / 2, 0, 0))
    hole = bpy.context.active_object
    cut = shell.modifiers.new("c", "BOOLEAN")
    cut.operation, cut.object, cut.solver = "DIFFERENCE", hole, "EXACT"
    apply_modifiers(shell)
    bpy.data.objects.remove(hole)
    crisp(shell, 40)
    box_uv(shell, FELT_SIZE)

    def color(p):
        x, y, d = p
        if math.hypot(x, y - MOUTH_Y) < MOUTH_R + 0.004 and d > 0 and d < on(tree, x, y)[2] - 0.012:
            return srgb(0x120C14)
        if y < 0.585:
            return BLACK
        base = mix(TEAL, WHITE, clamp((y - 1.235) / 0.012))
        dirt = 0.42 * math.exp(-((y - 0.60) / 0.07) ** 2) + 0.22 * math.exp(-((y - 1.27) / 0.045) ** 2) + 0.16 * clamp(speckle(p, 3.5) * 2)
        return mix(base, GRIME, clamp(dirt))
    put("Head", "Paint", paint(shell, color))
    front = lambda x, y, out=0.0: on(tree, x, y, out)
    ring_at = lambda az0, y0: (lambda x, y, out=0.0: around(tree, az0 + x, y0 + y, out))
    face_at = lambda x0, y0, turn=0.0: (lambda x, y, out=0.0: on(tree, x0 + x * math.cos(turn) - y * math.sin(turn), y0 + x * math.sin(turn) + y * math.cos(turn), out))
    base_of = lambda p: mix(TEAL, WHITE, clamp((p[1] - 1.235) / 0.012))

    # 黒と黄色の、ななめのしま。縦の列ごとに色を決めてから ねじるので、ふちが まっすぐになる
    hazard = lathe("hazard", O, [(r + 0.007, y) for r, y in band], 240, mats["Shiny"], YELLOW)
    paint(hazard, lambda p: YELLOW if int(((math.atan2(p[0], p[2]) / (2 * math.pi)) % 1) * 240 + 0.5) % 240 % 12 < 6 else BLACK)

    def twist(p):
        a = (p[1] - 0.4) * 1.5
        return square(np.array((p[0] * math.cos(a) + p[2] * math.sin(a), p[1], p[2] * math.cos(a) - p[0] * math.sin(a))))
    put("Head", "Paint", reshape(hazard, twist))

    # つぎ目の帯と、びょう
    for y, w in ((0.590, 0.020), (1.240, 0.019)):
        put("Head", "Steel", tube("belt", O, [around(tree, a, y) for a in np.linspace(0, 360, 72, endpoint=False)], w, mats["Shiny"], STEEL, nv=7, close=True))
        for a in range(0, 360, 18):
            if not (y < 1 and (a < 42 or a > 318)) and not 140 < a < 220:
                put("Head", "Steel", ball("rivet", O, around(tree, a, y, w * 0.9), 0.0125, mats["Shiny"], WHITE, 8, 5))
    for x in (-0.47, 0.47):
        for y in (0.68, 0.80):
            put("Head", "Steel", *bolt(on_face(tree, x, y, 0.004), 0.027))

    # パネルの合わせ目: 前の左右と、頭のてっぺん
    for s in (-1, 1):
        put("Head", "Shiny", seam(lambda a, y: around(tree, a, y), [(s * 124, q) for q in np.linspace(0.61, 1.78, 18)]))
        put("Head", "Shiny", seam(lambda a, y: around(tree, a, y), [(s * 57, q) for q in np.linspace(1.265, 1.79, 15)]))
    top_ring = [around(tree, a, 1.790) for a in np.linspace(0, 360, 48, endpoint=False)]
    put("Head", "Shiny", tube("seam", O, top_ring, 0.0055, mats["Shiny"], BLACK, nv=4, close=True))
    # おでこの つぎあて
    at = face_at(-0.335, 1.735, 0.30)
    put("Head", "Steel", plate(at, 0.170, 0.080, lambda p: mix(STEEL_D, STEEL, clamp(0.6 + speckle(p, 14))), 0.011, kind="Steel"))
    for x, y in ((-0.066, -0.024), (0.066, -0.024), (-0.066, 0.024), (0.066, 0.024)):
        put("Head", "Steel", ball("rivet", O, at(x, y, 0.012), 0.0105, mats["Shiny"], WHITE, 8, 5))
    # さびの たれ
    def rust(at, w, h):
        nu, nv = 5, 7
        vs = [at((u - 0.5) * w * (1 - 0.65 * v), -v * h, 0.0030) for u in np.linspace(0, 1, nu) for v in np.linspace(0, 1, nv)]
        o = sheet(vs, nu, nv, WHITE, kind="Paint")
        for i, c in enumerate(o.data.color_attributes["Color"].data):
            u, v = (i // nv) / (nu - 1), (i % nv) / (nv - 1)
            k = max(0.0, 1 - (abs(u - 0.5) * 2) ** 1.5) * (1 - v) ** 0.8 * (0 if u in (0, 1) or v == 1 else 1)
            c.color = (*mix(base_of(g(o.data.vertices[i].co)), RUST, min(1, 1.5 * k)), 1)
        put("Head", "Paint", o)
    for x, y, w, h in ((0.470, 0.668, 0.060, 0.070), (-0.470, 0.785, 0.070, 0.100), (0.345, 1.745, 0.055, 0.13), (-0.420, 1.425, 0.045, 0.10), (0.470, 0.785, 0.055, 0.09)):
        rust(face_at(x, y), w, h)
    for az, y, w, h in ((66, 1.222, 7, 0.17), (-50, 1.222, 6, 0.10), (-112, 1.222, 9, 0.22), (112, 1.222, 7, 0.15), (-84, 1.40, 6, 0.13), (50, 1.79, 5, 0.12), (-128, 1.78, 6, 0.2)):
        rust(ring_at(az, y), w, h)

    make_face(tree)

    # 吸いこみ口
    c = np.array((0, MOUTH_Y, z))
    hoop("Head", "Steel", c + (0, 0, 0.004), MOUTH_R + 0.022, 0.044, STEEL)
    hoop("Head", "Leather", c + (0, 0, 0.034), MOUTH_R - 0.004, 0.020, BLACK)
    for i in range(10):
        a = (i + 0.5) / 10 * 2 * math.pi
        put("Head", "Steel", *bolt(facing(c + (math.sin(a) * (MOUTH_R + 0.028), math.cos(a) * (MOUTH_R + 0.028), 0.046), (math.sin(a) * 0.3, math.cos(a) * 0.3, 1), (math.cos(a * 3), math.sin(a * 3), 0)), 0.019, STEEL_D))
    for i in range(14):
        a = (i + 0.5) / 14 * 2 * math.pi
        d = np.array((math.sin(a), math.cos(a), 0))
        s = 0.120 if i % 2 else 0.090
        steel, chip = i in (2, 9), i == 12  # さし歯と、かけた歯
        n = 5 if chip else 7
        q = np.linspace(0, 1, 7)[:n]
        path = [c + d * (MOUTH_R + 0.004 - s * v) + (0, 0, 0.026) for v in q]
        put("Head", "Steel" if steel else "Shiny", paint(tube("tooth", O, path, 0.052 * (1 - q) ** 0.8 + 0.002, mats["Shiny"], WHITE, nv=10, flat=0.5, up=(0, 0, 1)), lambda p, st=steel: STEEL if st else mix(srgb(0xFFFBEF), srgb(0xE0B45C), clamp((math.hypot(p[0], p[1] - MOUTH_Y) / MOUTH_R - 0.82) / 0.2))))
    # 口の おく。つやが出ない布の黒で ふさぐ
    put("Head", "Felt", sheet([c + (math.sin(a) * r_, math.cos(a) * r_, -0.225) for r_ in (0.0, 0.297) for a in np.linspace(0, 2 * math.pi, 25)], 2, 25, srgb(0x0A070B), want=lambda q: np.array((0, 0, 1.0))))
    # 中で回る羽根
    f = bone("Fan", c + (0, 0, -0.115))
    for i in range(5):
        a = i / 5 * 2 * math.pi
        d, e = np.array((math.sin(a), math.cos(a), 0)), np.array((math.cos(a), -math.sin(a), 0))
        col = RED if i % 2 else srgb(0xF07A2A)
        put("Fan", "Paint", paint(tube("blade", O, [f + d * r + e * 0.05 * math.sin(r * 9) for r in np.linspace(0.03, 0.262, 10)], np.interp(np.linspace(0, 1, 10), [0, 0.3, 0.8, 1], [0.022, 0.050, 0.070, 0.030]), mats["Shiny"], col, nv=10, flat=0.22, up=tuple(np.array((0, 0, 1.0)) + e * 0.5)), lambda p, col=col: mix(col, GRIME, clamp((0.12 - math.hypot(p[0], p[1] - MOUTH_Y)) / 0.09) * 0.7)))
    put("Fan", "Steel", ball("hub", O, f + (0, 0, 0.012), (0.056, 0.056, 0.050), mats["Shiny"], STEEL, 18, 9), *bolt(facing(f + (0, 0, 0.060), (0, 0, 1)), 0.024, STEEL_D))
    # 詰まる けいとだま
    p = bone("Plug", c + (0, 0, 0.055))
    put("Plug", "Felt", ball("yarn", O, p, 0.235, mats["Felt"], srgb(0xFF7A1F), 24, 14))
    r = np.random.default_rng(3)
    for i in range(9):
        q = unit(r.normal(size=3))
        u = unit(np.cross(q, r.normal(size=3)))
        w = np.cross(q, u)
        put("Plug", "Felt", tube("strand", O, [p + (u * math.cos(t) + w * math.sin(t)) * 0.232 + q * 0.055 for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)], 0.018, mats["Felt"], srgb(0xFFA94A) if i % 2 else srgb(0xF0640C), nv=6, close=True))

    make_head_gear(tree, front, face_at, ring_at)
    make_bag()


def make_head_gear(tree, front, face_at, ring_at):
    # 頭の上の回転灯。ガラス (Lamp) は ゲーム側で光らせる
    put("Head", "Steel", lathe("base", O, [(0.0, 1.87), (0.155, 1.875), (0.165, 1.90), (0.150, 1.935), (0.0, 1.935)], 32, mats["Shiny"], STEEL, closed=True))
    for a in range(0, 360, 60):
        put("Head", "Steel", ball("rivet", O, (math.sin(a * D) * 0.158, 1.918, math.cos(a * D) * 0.158), 0.012, mats["Shiny"], WHITE, 8, 5))
    put("Lamp", "Shiny", lathe("lamp", O, [(0.128, 1.93), *((0.123 * math.cos(q) * (1.03 if i % 2 else 1), 2.0 + 0.125 * math.sin(q)) for i, q in enumerate(np.linspace(-0.3, math.pi / 2, 13)))], 32, mats["Shiny"], RED))
    for a in (45, 135):  # 守りの金あみ
        put("Head", "Steel", tube("cage", O, [(math.sin(a * D) * math.cos(q) * 0.140, 1.99 + 0.152 * math.sin(q), math.cos(a * D) * math.cos(q) * 0.140) for q in np.linspace(-0.40, math.pi + 0.40, 20)], 0.0085, mats["Shiny"], STEEL, nv=6, up=(math.cos(a * D), 0, -math.sin(a * D))))
    s = bone("Siren", (0, 2.01, 0))
    put("Siren", "Steel", tube("axis", O, [s - (0, 0.08, 0), s + (0, 0.05, 0)], 0.022, mats["Shiny"], STEEL, nv=8))
    put("Siren", "Gold", ball("beam", O, s + (0, 0, 0.018), (0.062, 0.062, 0.026), mats["Shiny"], srgb(0xFFE58A), 16, 8))
    # 回る光 (うすい円すい。明るさが こさになる)
    for t in (1, -1):
        n, vs = 18, []
        for i in range(n + 1):
            a = i / n * 2 * math.pi
            for q in (0, 0.35, 1):
                k = 0.045 + 0.185 * q
                vs.append((math.sin(a) * k, math.cos(a) * k * 0.7, t * (0.10 + 0.72 * q)))
        put("Beam", "Shiny", paint(new_object("beam", vs, grid_faces(n + 1, 3), mats["Shiny"]), lambda p: tuple(np.array((1.0, 0.20, 0.08)) * 0.55 * clamp(1 - (abs(p[2]) - 0.10) / 0.72) ** 1.4)))

    # わきの、ホースの付け根
    for t in (-1, 1):
        q = np.array((t * 0.555, 1.10, 0.02))
        put("Head", "Steel", tube("socket", O, [q - (t * 0.03, 0, 0), q + (t * 0.035, 0, 0), q + (t * 0.050, 0, 0), q + (t * 0.055, 0, 0), q + (t * 0.085, 0, 0)], [0.132, 0.130, 0.120, 0.096, 0.090], mats["Shiny"], STEEL, nv=24))
        for a in range(30, 390, 60):
            put("Head", "Steel", ball("bolt", O, q + (t * 0.047, math.sin(a * D) * 0.110, math.cos(a * D) * 0.110), (0.010, 0.014, 0.014), mats["Shiny"], STEEL_D, 6, 5))
        # わき腹の よろい戸
        at = ring_at(t * 88, 0.775)
        put("Head", "Paint", plate(at, 36, 0.250, TEAL_D, 0.012, edge=0.010, nu=8, nv=4))
        for i in range(5):
            put("Head", "Steel", tube("slat", O, [at(x, -0.088 + i * 0.044, 0.017) for x in np.linspace(-14, 14, 7)], [0.006, 0.013, 0.014, 0.014, 0.014, 0.013, 0.006], mats["Shiny"], STEEL_D if i % 2 else STEEL, nv=6, flat=0.8, up=(0, 1, 0)))
        # うしろへ ぬける、はい気の えんとつ
        path = spline([(t * 0.40, 1.44, -0.26), (t * 0.485, 1.52, -0.32), (t * 0.490, 1.70, -0.33), (t * 0.505, 1.90, -0.345)], 14)
        put("Head", "Steel", paint(tube("pipe", O, path, 0.046, mats["Shiny"], STEEL, nv=14), lambda p: mix(STEEL, SOOT, clamp((p[1] - 1.72) / 0.16))))
        tip, d = path[-1], unit(path[-1] - path[-2])
        put("Head", "Steel", tube("cap", O, [tip - d * 0.055, tip + d * 0.012], 0.057, mats["Shiny"], STEEL_D, nv=16))
        put("Head", "Shiny", tube("dark", O, [tip, tip + d * 0.0145], 0.043, mats["Shiny"], srgb(0x08070A), nv=14))
        put("Head", "Steel", tube("clamp", O, [path[5] + (math.sin(a) * 0.052, 0, math.cos(a) * 0.052) for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)], 0.012, mats["Shiny"], STEEL_D, nv=6, close=True, up=(0, 1, 0)))

    # ボタン
    for i, col in enumerate((RED, YELLOW, srgb(0x59D36A))):
        q = on(tree, 0.325 + i * 0.062, 1.180, 0.002)
        put("Head", "Steel", ball("seat", O, q, (0.0275, 0.0275, 0.012), mats["Shiny"], STEEL_D, 12, 6))
        put("Head", "Shiny", ball("lamp", O, q + (0, 0, 0.008), (0.020, 0.020, 0.015), mats["Shiny"], col, 12, 7))
    # 名ふだ
    p = on(tree, -0.400, 1.168)
    m = facing(p + (0, 0, 0.012), unit(on(tree, -0.400, 1.168, 0.1) - p) + (0, 0, 0.4))
    put("Head", "Paint", slab("tag", m, 0.255, 0.084, 0.018, YELLOW))
    put("Head", "Shiny", text("おそうじ", m, 0.052, 0.0095, BLACK, depth=0.002))
    for x in (-0.113, 0.113):
        put("Head", "Steel", ball("pin", m, (x, 0, 0.009), (0.008, 0.008, 0.005), mats["Shiny"], STEEL_D, 8, 5))

    def sticker(at, w, h, color, *lines):
        put("Head", "Shiny", plate(at, w, h, color, 0.0055, edge=0.003, nu=6, nv=5, kind="Shiny"))
        for s_, size, y, col in lines:
            put("Head", "Shiny", text(s_, lambda vs: [at(x, y + yy, 0.0075 + zz) for x, yy, zz in vs], size, 0.0, col, depth=0.0015))
    # 注意シール (左) と、おなかのメーター (右)
    at = face_at(-0.445, 0.985, 0.07)
    sticker(at, 0.150, 0.205, YELLOW, ("すいこみ", 0.031, -0.048, BLACK), ("ちゅうい", 0.031, -0.082, BLACK))
    tri = [(math.sin(a * D) * 0.052, 0.030 + math.cos(a * D) * 0.052) for a in (0, 120, 240)]
    put("Head", "Shiny", tube("tri", O, [at(*(np.array(tri[i]) * (1 - t) + np.array(tri[(i + 1) % 3]) * t), 0.009) for i in range(3) for t in (0.08, 0.36, 0.64, 0.92)], 0.0070, mats["Shiny"], BLACK, nv=5, close=True, flat=0.5))
    put("Head", "Shiny", tube("mark", O, [at(0, 0.052, 0.009), at(0, 0.022, 0.009)], [0.0085, 0.0045], mats["Shiny"], BLACK, nv=6, flat=0.5), ball("mark", O, at(0, 0.008, 0.009), 0.0060, mats["Shiny"], BLACK, 6, 4))
    q = on(tree, 0.445, 1.050)
    c = np.array((0.445, 1.050, q[2] + 0.022))
    turn = lambda v: np.asarray(v, float)[:, [0, 2, 1]] * (1, -1, 1) + c
    put("Head", "Steel", lathe("gauge", turn, [(0.0, -0.14), (0.086, -0.14), (0.088, 0.004), (0.080, 0.018), (0.070, 0.014), (0.068, 0.0)], 32, mats["Shiny"], STEEL))
    put("Head", "Shiny", lathe("dial", turn, [(0.069, 0.001), (0.0, 0.001)], 24, mats["Shiny"], srgb(0xFFFCF0)))
    o = parts[("Head", "Shiny")][-1]
    if sum(g(f_.normal)[2] for f_ in o.data.polygons) < 0:
        o.data.flip_normals()
    for a0, a1, col in ((-125, -45, srgb(0x3DB85A)), (-38, 38, YELLOW), (45, 125, RED)):
        put("Head", "Shiny", tube("arc", O, [c + (math.sin(a * D) * 0.053, math.cos(a * D) * 0.053, 0.004) for a in np.linspace(a0, a1, 9)], 0.0085, mats["Shiny"], col, nv=5, flat=0.4))
    n = bone("Needle", c + (0, 0, 0.012))
    put("Needle", "Shiny", tube("needle", O, [n - (0, 0.016, 0), n + (0, 0.050, 0)], [0.0080, 0.0025], mats["Shiny"], BLACK, nv=6, flat=0.5), ball("hub", O, n, 0.012, mats["Shiny"], BLACK, 10, 6))
    sticker(face_at(0.440, 0.925), 0.135, 0.045, WHITE, ("おなか", 0.034, 0.0, BLACK))

    # 右のこめかみの ふた。こわれると ひらいて、バネが出る
    at = ring_at(80, 1.515)
    put("Head", "Shiny", plate(at, 30, 0.190, srgb(0x15131C), 0.006, edge=0.006, kind="Shiny"))
    for (x, y), k, teeth in (((-6, 0.030), 0.050, 9), ((7, -0.035), 0.040, 8)):
        m = facing(at(x, y, 0.004), at(x, y, 0.1) - at(x, y, 0.0))
        gear = tube("gear", m, [(0, 0, 0), (0, 0, 0.012)], k * 0.78, mats["Shiny"], srgb(0xD09A3A), nv=18)
        put("Head", "Gold", gear, *[slab("cog", lambda v, a=a: m(np.stack([np.asarray(v)[:, 0] * math.cos(a) - (np.asarray(v)[:, 1] + k * 0.82) * math.sin(a), np.asarray(v)[:, 0] * math.sin(a) + (np.asarray(v)[:, 1] + k * 0.82) * math.cos(a), np.asarray(v)[:, 2] + 0.006], 1)), k * 0.28, k * 0.36, 0.011, srgb(0xD09A3A), 0.002, seg=1) for a in np.linspace(0, 2 * math.pi, teeth, endpoint=False)])
    bone("Hatch", at(0, -0.100, 0.010))
    lid = lambda x, y, out=0.0: at(x, y, out + 0.010)
    put("Hatch", "Paint", plate(lid, 32, 0.205, lambda p: mix(WHITE, GRIME, 0.25 * clamp((1.46 - p[1]) / 0.06)), 0.012))
    for x in (-12.5, 12.5):
        for y in (-0.078, 0.078):
            put("Hatch", "Steel", ball("pin", O, lid(x, y, 0.012), 0.011, mats["Shiny"], STEEL, 8, 5))
    put("Hatch", "Leather", tube("grip", O, [lid(-5, 0.055, 0.010), lid(-4, 0.055, 0.030), lid(4, 0.055, 0.030), lid(5, 0.055, 0.010)], 0.009, mats["Shiny"], BLACK, nv=6))
    # 左のこめかみは、丸あなの はい気口
    at = ring_at(-80, 1.500)
    put("Head", "Steel", plate(at, 30, 0.190, STEEL, 0.010, kind="Steel"))
    for i in range(4):
        for j in range(3):
            q = at(-9.6 + i * 6.4, -0.055 + j * 0.055, 0.010)
            put("Head", "Shiny", ball("hole", facing(q, at(0, 0, 1.0) - at(0, 0, 0.0)), (0, 0, 0), (0.016, 0.016, 0.003), mats["Shiny"], srgb(0x100E16), 10, 4))


def make_bag():
    # 背中のゴミぶくろ
    bone("Bag", (0, 1.05, -0.40))
    bag = ball("bag", O, (0, 1.02, -0.70), (0.500, 0.560, 0.400), mats["Felt"], BAG, 60, 38)
    reshape(bag, lambda p: p * (1 + 0.030 * math.sin(p[1] * 21 + 4 * math.sin(p[0] * 7)), 1, 1) + (0, 0, -0.030 * abs(math.sin(math.atan2(p[0], p[1] - 1.6) * 9)) * clamp((p[1] - 0.9) / 0.5)))
    put("Bag", "Leather", paint(bag, lambda p: mix(BAG_D, BAG, clamp(0.5 + (p[1] - 0.6) * 0.6 + 0.3 * speckle(p, 4) + 0.5 * math.sin(p[1] * 21 + 4 * math.sin(p[0] * 7)) * 0.35))))
    tree = bvh_of([bag])

    def back(x, y, out=0.0):
        hit, n, _, _ = tree.ray_cast(b((x, y, -4)), b((0, 0, 1)))
        n = g(n)
        return g(hit) + (n if n[2] < 0 else -n) * out
    # うしろの大きな字。うしろから見て正しく読めるように、左右を返して置く
    put("Bag", "Shiny", text("ゴミ", lambda vs: [back(-x, 0.99 + y, 0.006 + z) for x, y, z in vs], 0.300, 0.0, WHITE, depth=0.004))
    put("Bag", "Shiny", tube("ring", O, [back(math.sin(a) * 0.300, 0.985 + math.cos(a) * 0.255, 0.004) for a in np.linspace(0, 2 * math.pi, 44, endpoint=False)], 0.014, mats["Shiny"], WHITE, nv=6, close=True, flat=0.5))
    # やぶれを とめたテープ
    for a in (0.7, -0.7):
        put("Bag", "Shiny", tube("tape", O, [back(0.250 + math.cos(a) * q, 0.690 + math.sin(a) * q, 0.004) for q in np.linspace(-0.085, 0.085, 5)], 0.022, mats["Shiny"], srgb(0xE8C98A), nv=5, flat=0.25, up=(0, 0, 1)))
    top = np.array((0, 1.585, -0.690))
    put("Bag", "Felt", tube("tie", O, [top + (math.sin(a) * 0.105, -0.02, math.cos(a) * 0.105) for a in np.linspace(0, 2 * math.pi, 30, endpoint=False)], 0.030, mats["Felt"], YELLOW, nv=10, close=True))
    for s in (-1, 1):
        put("Bag", "Leather", tube("ear", O, spline([top, top + (s * 0.09, 0.11, 0), top + (s * 0.24, 0.17, -0.02)], 12), np.linspace(0.055, 0.105, 12), mats["Shiny"], BAG, nv=14, flat=0.4, up=(0, 0, 1)))
    # 吸った物が、ふくろの口から はみ出す: 魚の骨と、空きかん
    q0, q1 = np.array((0.36, 1.30, -0.76)), np.array((0.600, 1.72, -0.80))
    d = unit(q1 - q0)
    e = np.array((d[1], -d[0], 0))
    put("Bag", "Shiny", tube("spine", O, [q0, q1], 0.016, mats["Shiny"], WHITE, nv=8))
    for i, k in enumerate((0.45, 0.60, 0.75)):
        q = q0 + (q1 - q0) * k
        w = 0.095 - 0.014 * i
        put("Bag", "Shiny", tube("rib", O, [q - e * w - d * 0.035, q, q + e * w - d * 0.035], [0.006, 0.013, 0.006], mats["Shiny"], WHITE, nv=6))
    head = q1 + d * 0.030
    put("Bag", "Shiny", ball("skull", O, head, (0.068, 0.062, 0.036), mats["Shiny"], WHITE, 14, 9), ball("eye", O, head + (0.008, 0.012, 0.030), 0.014, mats["Shiny"], BLACK, 8, 5))
    seat = Seat((-0.36, 1.42, -0.80), back=20, roll=28)
    put("Bag", "Steel", lathe("can", seat, [(0.0, -0.10), (0.085, -0.10), (0.090, -0.085), (0.090, 0.085), (0.085, 0.10), (0.078, 0.096), (0.0, 0.094)], 22, mats["Shiny"], STEEL, closed=True))
    put("Bag", "Shiny", lathe("label", seat, [(0.0905, -0.060), (0.0920, -0.060), (0.0920, 0.060), (0.0905, 0.060)], 22, mats["Shiny"], RED, closed=True))


def make_feet():
    """足は、床の丸いおそうじロボ 2 台。どちらも おこっている"""
    for s, k in ((-1, "L"), (1, "R")):
        c = bone("Foot" + k, (s * 0.345, 0.13, 0.10))
        at = lambda v, c=c: np.asarray(v, float) + (c[0], 0, c[2])
        disc = lathe("disc", at, [(0.0, 0.045), (0.300, 0.045), (0.325, 0.070), (0.330, 0.150), (0.316, 0.186), (0.300, 0.203), (0.285, 0.206), (0.280, 0.214), (0.200, 0.234), (0.0, 0.242)], 48, mats["Shiny"], WHITE, closed=True)
        put("Foot" + k, "Paint", crisp(paint(disc, lambda p, c=c: mix(TEAL_L, TEAL, clamp(math.hypot(p[0] - c[0], p[2] - c[2]) / 0.25)) if p[1] > 0.2115 else mix(WHITE, GRIME, clamp((0.12 - p[1]) / 0.07) * 0.5)), 30))
        put("Foot" + k, "Leather", tube("bumper", at, [(math.sin(a) * 0.335, 0.105, math.cos(a) * 0.335) for a in np.linspace(-1.7, 1.7, 34)], 0.036, mats["Shiny"], BLACK, nv=10))
        for a in (-1.35, -0.45, 0.45, 1.35):
            put("Foot" + k, "Steel", ball("bolt", at, (math.sin(a) * 0.371, 0.105, math.cos(a) * 0.371), 0.013, mats["Shiny"], STEEL, 8, 5))
        for t in (-1, 1):
            put("Foot" + k, "Shiny", tube("led", at, [(t * 0.046, 0.178, 0.318), (t * 0.140, 0.213, 0.277)], [0.024, 0.015], mats["Shiny"], srgb(0xFF2A22), nv=8, flat=0.7))
            put("Foot" + k, "Leather", tube("lash", at, [(t * 0.030, 0.203, 0.306), (t * 0.150, 0.244, 0.258)], [0.013, 0.010], mats["Shiny"], BLACK, nv=6))
            put("Foot" + k, "Leather", tube("wheel", at, [(t * 0.20, 0.062, -0.02), (t * 0.25, 0.062, -0.02)], 0.060, mats["Shiny"], BLACK, nv=20))
        put("Foot" + k, "Steel", tube("leg", O, [(s * 0.345, 0.20, 0.06), (s * 0.30, 0.44, 0.0)], 0.062, mats["Shiny"], STEEL_D, nv=16))
        spring = coil(0.083, 0.215, 4.5, 0.0145, YELLOW)
        d = np.array((-s * 0.045, 0.24, -0.06))
        put("Foot" + k, "Steel", reshape(spring, lambda p, d=d: np.array((s * 0.343, 0.215, 0.057)) + (p[0], 0, p[2]) + d * (p[1] / 0.24)))
        put("Foot" + k, "Steel", tube("cuff", at, [(0, 0.225, -0.04), (0, 0.250, -0.045)], 0.105, mats["Shiny"], STEEL, nv=20))
        # 前で回るブラシ
        w = bone("Spin" + k, c + (s * 0.190, -0.055, 0.265))
        put("Spin" + k, "Shiny", ball("hub", O, w, (0.040, 0.028, 0.040), mats["Shiny"], YELLOW, 16, 8))
        for i in range(9):
            a = i / 9 * 2 * math.pi
            d = np.array((math.sin(a), 0, math.cos(a)))
            put("Spin" + k, "Felt", tube("bristle", O, [w, w + d * 0.10 + (0, -0.02, 0), w + d * 0.185 + (0, -0.055, 0)], [0.012, 0.014, 0.022], mats["Felt"], YELLOW if i % 3 else RED, nv=7))


def make_arms():
    n, L = 96, 1.02
    ts = np.linspace(0, 1, n)
    put("Hose", "Leather", paint(tube("hose", O, [(0, t * L, 0) for t in ts], 0.074 + 0.013 * np.sin(ts * L * 118), mats["Shiny"], BLACK, nv=14), lambda p: mix(srgb(0x4A5364), BLACK, 0.5 - 0.5 * math.sin(p[1] * 118))))
    # 吸いこみノズル (上へのびる)
    put("Nozzle", "Paint", tube("neck", O, [(0, -0.05, 0), (0, 0.10, 0), (0, 0.20, 0)], [0.092, 0.086, 0.070], mats["Shiny"], YELLOW, nv=24))
    put("Nozzle", "Steel", *[tube("ring", O, [(math.sin(a) * k, y, math.cos(a) * k) for a in np.linspace(0, 2 * math.pi, 22, endpoint=False)], 0.013, mats["Shiny"], STEEL, nv=6, close=True, up=(0, 1, 0)) for y, k in ((-0.045, 0.092), (0.125, 0.084))])
    head = tube("head", O, [(0, y, 0) for y in (0.17, 0.20, 0.27, 0.36, 0.42, 0.425)], [0.09, 0.13, 0.23, 0.30, 0.31, 0.29], mats["Shiny"], TEAL, nv=40, flat=0.42, up=(0, 0, 1))
    put("Nozzle", "Paint", paint(head, lambda p: mix(TEAL_L, TEAL_D, clamp((0.40 - p[1]) / 0.2) * 0.8)))
    put("Nozzle", "Leather", tube("lip", O, [(math.sin(a) * 0.300, 0.425, math.cos(a) * 0.126) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], 0.024, mats["Shiny"], BLACK, nv=10, close=True))
    put("Nozzle", "Shiny", ball("throat", O, (0, 0.424, 0), (0.285, 0.006, 0.115), mats["Shiny"], srgb(0x0E0B12), 24, 4))
    for i in range(6):
        x = -0.22 + i * 0.088
        put("Nozzle", "Shiny", tube("tooth", O, [(x, 0.41, 0.115), (x, 0.52, 0.10)], [0.036, 0.003], mats["Shiny"], srgb(0xFFFBEF), nv=10, flat=0.5))
    for x in (-0.115, 0.115):  # ノズルにも、おこった目
        put("Nozzle", "Shiny", tube("eye", O, [(x * 0.45, 0.300, 0.112), (x * 1.25, 0.338, 0.112)], [0.024, 0.014], mats["Shiny"], srgb(0xFF2A22), nv=8, flat=0.7, up=(0, 0, 1)))
    # モップ
    put("Mop", "Gold", tube("stick", O, [(0, -0.22, 0), (0, 0.52, 0)], 0.030, mats["Shiny"], YELLOW, nv=14))
    put("Mop", "Leather", tube("grip", O, [(0, y, 0) for y in np.linspace(-0.06, 0.16, 12)], 0.039 + 0.006 * (np.arange(12) % 2), mats["Shiny"], BLACK, nv=12))
    put("Mop", "Paint", slab("bar", lambda v: np.asarray(v) + (0, 0.54, 0), 0.40, 0.075, 0.095, RED, 0.02))
    for x in (-0.15, 0.15):
        put("Mop", "Steel", *bolt(facing((x, 0.54, 0.049), (0, 0, 1)), 0.020))
    strands("Mop", 0.19, 0.565, 0.40, 11, 0.030, 1)


def make_extras():
    """こわれると出るバネ・ふだと、吸いこむゴミ・けむり・火花の もと"""
    put("Coil", "Steel", coil(0.052, 0.34, 6, 0.0115, STEEL, 0.040))
    put("Nut", "Gold", crisp(lathe("nut", Seat((0, 0.030, 0), back=90), [(0.028, -0.026), (0.070, -0.026), (0.078, -0.018), (0.078, 0.018), (0.070, 0.026), (0.028, 0.026), (0.028, -0.026)], 6, mats["Shiny"], YELLOW, closed=True)))
    m = facing((0, 0.105, 0), (0, 0, 1))
    put("Sign", "Paint", slab("board", m, 0.330, 0.150, 0.024, WHITE, 0.010), slab("edge", lambda v: m(np.asarray(v) - (0, 0, 0.004)), 0.352, 0.172, 0.018, RED, 0.008))
    put("Sign", "Shiny", text("ピンチ！", m, 0.080, 0.0135, RED, depth=0.002))
    put("Scrap", "Shiny", reshape(ball("scrap", O, (0, 0, 0), 1.0, mats["Shiny"], (1, 1, 1), 6, 4), lambda p: p * (1 + 0.35 * speckle(p, 2.3, 4)) * (1, 0.55, 1)))
    put("Puff", "Shiny", ball("puff", O, (0, 0, 0), 1.0, mats["Shiny"], (1, 1, 1), 14, 9))


def strands(bn, half, y, length, n, w, way):
    """モップの毛。way: 1 = 上へのびて たれる / -1 = 下へ たれる"""
    r = np.random.default_rng(8)
    for row in (-1, 0, 1):
        for i in range(n):
            x = -half + 2 * half * i / (n - 1) + row * half / n * 0.6
            p = np.array((x, y, row * w * 1.35))
            if way > 0:
                a = x / half * 0.9 + r.uniform(-0.15, 0.15)
                q = [p, p + (math.sin(a) * length * 0.4, math.cos(a) * length * 0.42, row * 0.05), p + (math.sin(a) * length * 0.95, math.cos(a) * length * 0.45, row * 0.12)]
            else:
                j = r.uniform(-1, 1, 2) * 0.5 * w
                q = [p, p + (j[0], -length * 0.5, j[1]), p + (-j[0], -length * r.uniform(0.95, 1.03), row * w * 0.6)]
            c = RED if i % 4 == 1 else srgb(0x6FC7E8) if i % 4 == 3 else srgb(0xFBF6E8)
            put(bn, "Felt", tube("yarn", O, spline(q, 8), np.interp(np.linspace(0, 1, 8), [0, 0.8, 1], [w, w * 1.1, w * 0.55]), mats["Felt"], c, nv=6))


def make_drops():
    """道に出す物。大きさはゲームの当たりに合わせてある"""
    # ゴミぶくろ 2 つと、空きかん (高さ 0.95)
    for x, z, r, h, c in ((-0.42, 0.0, 0.50, 0.40, BAG), (0.46, 0.04, 0.44, 0.34, srgb(0x2F8F6A))):
        o = ball("bag", O, (x, h, z), (r, h * 1.02, 0.42), mats["Felt"], c, 38, 24)
        reshape(o, lambda p, x=x, h=h: p + (0.035 * math.sin(p[1] * 24 + 5 * math.sin(p[0] * 6)), 0, 0.030 * math.sin(math.atan2(p[0] - x, p[1] - h * 2.4) * 16)))
        put("Trash", "Leather", paint(o, lambda p, c=c: mix(tuple(np.array(c) * 0.55), c, clamp(0.55 + 0.6 * speckle(p, 5) + (p[1] - 0.4) * 0.5))))
        t = np.array((x, h * 2 - 0.01, z))
        put("Trash", "Felt", tube("tie", O, [t + (math.sin(a) * 0.075, 0, math.cos(a) * 0.075) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)], 0.024, mats["Felt"], YELLOW, nv=8, close=True))
        for s in (-1, 1):
            put("Trash", "Leather", tube("ear", O, spline([t, t + (s * 0.07, 0.09, 0), t + (s * 0.17, 0.12, 0)], 10), np.linspace(0.04, 0.075, 10), mats["Shiny"], c, nv=12, flat=0.4))
    put("Trash", "Steel", lathe("can", Seat((0.04, 0.115, 0.42), roll=90), [(0.0, -0.17), (0.105, -0.17), (0.113, -0.15), (0.113, 0.15), (0.105, 0.17), (0.0, 0.16)], 30, mats["Shiny"], STEEL, closed=True))
    put("Trash", "Shiny", lathe("label", Seat((0.04, 0.115, 0.42), roll=90), [(0.1145, -0.10), (0.1165, -0.10), (0.1165, 0.10), (0.1145, 0.10)], 30, mats["Shiny"], RED, closed=True))

    # くぐるモップの のれん (下は 0.95、上は 3.1)
    for s in (-1, 1):
        put("Curtain", "Steel", tube("post", O, [(s * 1.12, 0.10, 0), (s * 1.12, 3.06, 0)], 0.055, mats["Shiny"], STEEL, nv=18))
        put("Curtain", "Leather", tube("wheel", O, [(s * 1.05, 0.12, 0), (s * 1.19, 0.12, 0)], 0.12, mats["Shiny"], BLACK, nv=28))
        put("Curtain", "Shiny", ball("knob", O, (s * 1.12, 3.10, 0), 0.10, mats["Shiny"], YELLOW, 20, 12))
    put("Curtain", "Paint", paint(slab("beam", lambda v: np.asarray(v) + (0, 2.92, 0), 2.24, 0.24, 0.20, YELLOW, 0.04), YELLOW))
    m = facing((0, 2.92, 0.102), (0, 0, 1))
    put("Curtain", "Shiny", text("くぐれるかな？", m, 0.190, 0.004, BLACK))
    strands("Curtain", 0.96, 2.82, 1.80, 15, 0.066, -1)

    # ころがる ゴミ玉 (半径 0.70。まん中が原点)
    R = 0.62
    core = ball("core", O, (0, 0, 0), R, mats["Felt"], BAG, 46, 30)
    reshape(core, lambda p: p * (1 + 0.075 * speckle(p, 4)))
    pal = [srgb(0x54607A), srgb(0x7A5C40), srgb(0x3F6B5A), srgb(0x6A4A6E)]
    put("Ball", "Leather", paint(core, lambda p: pal[int(clamp(0.5 + speckle(p, 2.6, 7)) * 3.99)]))
    r = np.random.default_rng(12)
    k = np.arange(26) + 0.5
    for i, (h, a) in enumerate(zip(1 - 2 * k / 26, k * 2.39996)):
        n = np.array((math.sqrt(1 - h * h) * math.cos(a), h, math.sqrt(1 - h * h) * math.sin(a)))
        m = facing(n * R * 0.98, n, up=unit(r.normal(size=3)))
        kind = i % 5
        if kind == 0:
            put("Ball", "Steel", lathe("can", lambda v, m=m: m(np.asarray(v)[:, [1, 0, 2]] + (0, 0, 0.03)), [(0.0, -0.13), (0.078, -0.13), (0.085, -0.11), (0.085, 0.11), (0.078, 0.13), (0.0, 0.12)], 20, mats["Shiny"], STEEL, closed=True))
        elif kind == 1:
            put("Ball", "Paint", slab("box", lambda v, m=m: m(np.asarray(v) + (0, 0, 0.02)), 0.24, 0.18, 0.13, srgb(0xC99A5E), 0.012))
        elif kind == 2:
            put("Ball", "Shiny", tube("bone", m, [(-0.13, 0, 0.055), (0.13, 0, 0.055)], 0.032, mats["Shiny"], WHITE, nv=10), *[ball("knob", m, (x, y, 0.055), 0.044, mats["Shiny"], WHITE, 12, 8) for x in (-0.14, 0.14) for y in (-0.034, 0.034)])
        elif kind == 3:
            put("Ball", "Skin", tube("peel", m, spline([(-0.16, 0.05, 0.01), (0, 0, 0.09), (0.16, 0.06, 0.01)], 12), np.linspace(0.055, 0.035, 12), mats["Shiny"], YELLOW, nv=10, flat=0.5))
        else:
            put("Ball", "Leather", ball("lump", m, (0, 0, 0), (0.17, 0.15, 0.10), mats["Shiny"], [RED, TEAL, srgb(0xF07A2A)][i // 5 % 3], 18, 12))


start()
mats["Paint"] = material("Paint")  # ぬった鉄。歯やランプのような つるつるの物 (Shiny) と分ける
make_body()
make_feet()
make_arms()
make_extras()
make_drops()
for (_, kind), objs in parts.items():  # 布のほかは、貼る絵がないので UV を外して軽くする
    for o in objs:
        while kind != "Felt" and o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
head = ("Head", "Lens", "Focus", "Hatch")
finish({"Head": head, "Lens": ("Lens", "Focus", "Head"), "Focus": ("Focus", "Lens", "Tube"), "Tube": ("Tube",), "Hatch": ("Hatch",), "Fan": ("Fan", "Head"), "Bag": ("Bag", "Head"), "FootL": ("FootL", "Head"), "FootR": ("FootR", "Head"), "Beam": ("Lamp",), "Scrap": ("Lamp",), "Puff": ("Lamp",)})
