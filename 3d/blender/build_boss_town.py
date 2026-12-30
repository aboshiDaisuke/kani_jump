"""おそうじロボ (町のボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_town.py -- src/models/boss_town.glb

町のおそうじロボが合体した、大きなロボ。おなかに、歯のならんだ吸いこみ口。
Hose・Nozzle・Mop と、道に出す Trash・Curtain・Ball は、原点を付け根にして置く (骨ではない)。
"""

import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_kit import *  # noqa: E402,F403
from boss_kit import mats  # noqa: E402

TEAL, TEAL_D, WHITE = srgb(0x1FA39A), srgb(0x0E5F62), srgb(0xF2F4EE)
BLACK, YELLOW, STEEL = srgb(0x20242C), srgb(0xFFC21E), srgb(0xB9C2CC)
RED, BAG, BAG_D = srgb(0xE0262C), srgb(0x3A4A6B), srgb(0x232E48)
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


def make_body():
    bone("Body", (0, 0.34, 0))
    bone("Head", (0, 0.40, 0))
    prof = spline([(0.0, 0.36), (0.40, 0.365), (0.545, 0.43), (0.585, 0.62), (0.590, 0.95), (0.570, 1.30), (0.520, 1.60), (0.400, 1.80), (0.200, 1.885), (0.0, 1.90)], 100)
    prof[:, 0] = np.maximum(prof[:, 0], 0)
    shell = reshape(lathe("shell", O, prof, 128, mats["Felt"], TEAL, closed=True), square)
    front = bvh_of([shell])
    z = on(front, 0, MOUTH_Y)[2]
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=MOUTH_R, depth=0.6, location=b((0, MOUTH_Y, z + 0.06)), rotation=(math.pi / 2, 0, 0))
    hole = bpy.context.active_object
    cut = shell.modifiers.new("c", "BOOLEAN")
    cut.operation, cut.object, cut.solver = "DIFFERENCE", hole, "EXACT"
    apply_modifiers(shell)
    bpy.data.objects.remove(hole)
    shell.data.shade_smooth()
    box_uv(shell, FELT_SIZE)

    def color(p):
        x, y, d = p
        if math.hypot(x, y - MOUTH_Y) < MOUTH_R + 0.004 and d > 0 and d < on(front, x, y)[2] - 0.012:
            return srgb(0x120C14)
        if y < 0.585:
            return BLACK
        return mix(TEAL, WHITE, clamp((y - 1.235) / 0.012))
    put("Head", "Shiny", paint(shell, color))
    tree = front

    # 黒と黄色の、ななめのしま。縦の列ごとに色を決めてから ねじるので、ふちが まっすぐになる
    low = prof[(prof[:, 1] > 0.385) & (prof[:, 1] < 0.592)]
    band = lathe("hazard", O, [(r + 0.004, y) for r, y in low], 240, mats["Shiny"], YELLOW)
    paint(band, lambda p: YELLOW if int(((math.atan2(p[0], p[2]) / (2 * math.pi)) % 1) * 240 + 0.5) % 240 % 12 < 6 else BLACK)

    def twist(p):
        a = (p[1] - 0.4) * 1.5
        return square(np.array((p[0] * math.cos(a) + p[2] * math.sin(a), p[1], p[2] * math.cos(a) - p[0] * math.sin(a))))
    put("Head", "Shiny", reshape(band, twist))

    # つぎ目の帯とねじ
    def belt(y, w, c, kind, lift=0.0):
        ring = []
        for a in np.linspace(0, 2 * math.pi, 96, endpoint=False):
            d = np.array((math.sin(a), 0, math.cos(a)))
            hit = tree.ray_cast(b(d * 3 + (0, y, 0)), b(-d))[0]
            ring.append(g(hit) + d * lift)
        put("Head", kind, tube("belt", O, ring, w, mats["Shiny"], c, nv=8, close=True))
        return ring
    belt(0.590, 0.020, STEEL, "Steel")
    belt(1.240, 0.018, STEEL, "Steel")
    for x in (-0.47, 0.47):
        for y in (0.68, 0.80):
            p = on(tree, x, y, 0.004)
            put("Head", "Steel", ball("screw", O, p, (0.026, 0.026, 0.016), mats["Shiny"], STEEL, 14, 8))

    eyelids(tree, 0.215, 1.475, 0.165, TEAL_D, BLACK, "Shiny", BLACK, sink=0.22, brow=0.070)

    # 吸いこみ口
    c = np.array((0, MOUTH_Y, z))
    hoop("Head", "Steel", c + (0, 0, 0.004), MOUTH_R + 0.022, 0.044, STEEL)
    hoop("Head", "Leather", c + (0, 0, 0.034), MOUTH_R - 0.004, 0.020, BLACK)
    for i in range(14):
        a = (i + 0.5) / 14 * 2 * math.pi
        d = np.array((math.sin(a), math.cos(a), 0))
        s = 0.120 if i % 2 else 0.090
        path = [c + d * (MOUTH_R + 0.004 - s * q) + (0, 0, 0.026) for q in np.linspace(0, 1, 7)]
        put("Head", "Shiny", tube("tooth", O, path, 0.052 * (1 - np.linspace(0, 1, 7)) ** 0.8 + 0.002, mats["Shiny"], srgb(0xFFFBEF), nv=12, flat=0.5, up=(0, 0, 1)))
    # 中で回る羽根
    f = bone("Fan", c + (0, 0, -0.115))
    for i in range(5):
        a = i / 5 * 2 * math.pi
        d, e = np.array((math.sin(a), math.cos(a), 0)), np.array((math.cos(a), -math.sin(a), 0))
        put("Fan", "Shiny", tube("blade", O, [f + d * r + e * 0.05 * math.sin(r * 9) for r in np.linspace(0.03, 0.262, 10)], np.interp(np.linspace(0, 1, 10), [0, 0.3, 0.8, 1], [0.022, 0.050, 0.070, 0.030]), mats["Shiny"], RED if i % 2 else srgb(0xF07A2A), nv=12, flat=0.22, up=tuple(np.array((0, 0, 1.0)) + e * 0.5)))
    put("Fan", "Steel", ball("hub", O, f + (0, 0, 0.012), (0.056, 0.056, 0.050), mats["Shiny"], STEEL, 20, 12))
    # 詰まる けいとだま
    p = bone("Plug", c + (0, 0, 0.055))
    put("Plug", "Felt", ball("yarn", O, p, 0.235, mats["Felt"], srgb(0xFF7A1F), 32, 20))
    r = np.random.default_rng(3)
    for i in range(9):
        q = unit(r.normal(size=3))
        u = unit(np.cross(q, r.normal(size=3)))
        w = np.cross(q, u)
        put("Plug", "Felt", tube("strand", O, [p + (u * math.cos(t) + w * math.sin(t)) * 0.232 + q * 0.055 for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)], 0.018, mats["Felt"], srgb(0xFFA94A) if i % 2 else srgb(0xF0640C), nv=7, close=True))

    # 頭の上の赤い回転灯
    put("Head", "Steel", lathe("base", O, [(0.0, 1.87), (0.155, 1.875), (0.165, 1.90), (0.150, 1.935), (0.0, 1.935)], 40, mats["Shiny"], STEEL, closed=True))
    put("Head", "Shiny", lathe("lamp", O, [(0.0, 1.93), *((0.123 * math.cos(q), 2.0 + 0.125 * math.sin(q)) for q in np.linspace(-0.3, math.pi / 2, 14))], 40, mats["Shiny"], RED, closed=True))
    s = bone("Siren", (0, 2.02, 0))
    for t in (0, math.pi):
        d = np.array((math.sin(t), 0, math.cos(t)))
        put("Siren", "Gold", ball("beam", O, s + d * 0.112, (0.048, 0.058, 0.048), mats["Shiny"], srgb(0xFFE58A), 16, 10))
    # わきの、ホースの付け根
    for t in (-1, 1):
        q = np.array((t * 0.555, 1.10, 0.02))
        put("Head", "Steel", tube("socket", O, [q - (t * 0.03, 0, 0), q + (t * 0.05, 0, 0), q + (t * 0.07, 0, 0)], [0.125, 0.120, 0.085], mats["Shiny"], STEEL, nv=28))
    # むねの札とボタン
    for i, col in enumerate((RED, YELLOW, srgb(0x59D36A))):
        put("Head", "Shiny", ball("lamp", O, on(tree, 0.335 + i * 0.058, 1.182, 0.004), (0.021, 0.021, 0.014), mats["Shiny"], col, 14, 8))
    p = on(tree, -0.375, 1.165)
    m = facing(p + (0, 0, 0.012), unit(on(tree, -0.375, 1.165, 0.1) - p) + (0, 0, 0.4))
    put("Head", "Shiny", slab("tag", m, 0.235, 0.072, 0.016, YELLOW))
    put("Head", "Shiny", text("おそうじ", m, 0.049, 0.0085, BLACK))

    # 背中のゴミぶくろ
    k = bone("Bag", (0, 1.05, -0.40))
    bag = ball("bag", O, (0, 1.02, -0.70), (0.500, 0.560, 0.400), mats["Felt"], BAG, 72, 48)
    reshape(bag, lambda p: p * (1 + 0.030 * math.sin(p[1] * 21 + 4 * math.sin(p[0] * 7)), 1, 1) + (0, 0, -0.030 * abs(math.sin(math.atan2(p[0], p[1] - 1.6) * 9)) * clamp((p[1] - 0.9) / 0.5)))
    put("Bag", "Leather", paint(bag, lambda p: mix(BAG_D, BAG, clamp(0.5 + (p[1] - 0.6) * 0.6 + 0.3 * speckle(p, 4)))))
    top = np.array((0, 1.585, -0.690))
    put("Bag", "Felt", tube("tie", O, [top + (math.sin(a) * 0.105, -0.02, math.cos(a) * 0.105) for a in np.linspace(0, 2 * math.pi, 30, endpoint=False)], 0.030, mats["Felt"], YELLOW, nv=10, close=True))
    for s in (-1, 1):
        put("Bag", "Leather", tube("ear", O, spline([top, top + (s * 0.09, 0.11, 0), top + (s * 0.24, 0.17, -0.02)], 12), np.linspace(0.055, 0.105, 12), mats["Shiny"], BAG, nv=14, flat=0.4, up=(0, 0, 1)))
    # 吸った物が、ふくろの口から はみ出す
    put("Bag", "Shiny", tube("bone", O, [(0.34, 1.36, -0.78), (0.52, 1.60, -0.82)], 0.030, mats["Shiny"], WHITE, nv=10))
    put("Bag", "Steel", lathe("can", Seat((-0.36, 1.42, -0.80), back=20, roll=28), [(0.0, -0.10), (0.085, -0.10), (0.090, -0.085), (0.090, 0.085), (0.085, 0.10), (0.0, 0.095)], 26, mats["Shiny"], STEEL, closed=True))


def make_feet():
    """足は、床の丸いおそうじロボ 2 台。どちらも おこっている"""
    for s, k in ((-1, "L"), (1, "R")):
        c = bone("Foot" + k, (s * 0.345, 0.13, 0.10))
        at = lambda v, c=c: np.asarray(v, float) + (c[0], 0, c[2])
        put("Foot" + k, "Shiny", paint(lathe("disc", at, [(0.0, 0.045), (0.300, 0.045), (0.325, 0.070), (0.330, 0.150), (0.300, 0.205), (0.200, 0.232), (0.0, 0.240)], 72, mats["Shiny"], WHITE, closed=True), lambda p: TEAL if p[1] > 0.190 else WHITE))
        put("Foot" + k, "Leather", tube("bumper", at, [(math.sin(a) * 0.335, 0.105, math.cos(a) * 0.335) for a in np.linspace(-1.7, 1.7, 40)], 0.036, mats["Shiny"], BLACK, nv=12))
        for t in (-1, 1):
            put("Foot" + k, "Shiny", tube("led", at, [(t * 0.050, 0.186, 0.312), (t * 0.135, 0.213, 0.276)], [0.022, 0.016], mats["Shiny"], RED, nv=10, flat=0.7))
            put("Foot" + k, "Leather", tube("wheel", at, [(t * 0.20, 0.062, -0.02), (t * 0.25, 0.062, -0.02)], 0.060, mats["Shiny"], BLACK, nv=24))
        put("Foot" + k, "Steel", tube("leg", O, [(s * 0.345, 0.20, 0.06), (s * 0.30, 0.44, 0.0)], 0.085, mats["Shiny"], STEEL, nv=24))
        # 前で回るブラシ
        w = bone("Spin" + k, c + (s * 0.190, -0.055, 0.265))
        put("Spin" + k, "Shiny", ball("hub", O, w, (0.040, 0.028, 0.040), mats["Shiny"], YELLOW, 16, 8))
        for i in range(9):
            a = i / 9 * 2 * math.pi
            d = np.array((math.sin(a), 0, math.cos(a)))
            put("Spin" + k, "Felt", tube("bristle", O, [w, w + d * 0.10 + (0, -0.02, 0), w + d * 0.185 + (0, -0.055, 0)], [0.012, 0.014, 0.022], mats["Felt"], YELLOW if i % 3 else RED, nv=7))


def make_arms():
    n, L = 110, 1.02
    ts = np.linspace(0, 1, n)
    put("Hose", "Leather", paint(tube("hose", O, [(0, t * L, 0) for t in ts], 0.074 + 0.013 * np.sin(ts * L * 118), mats["Shiny"], BLACK, nv=16), lambda p: mix(srgb(0x3B424F), BLACK, 0.5 - 0.5 * math.sin(p[1] * 118))))
    # 吸いこみノズル (上へのびる)
    put("Nozzle", "Shiny", tube("neck", O, [(0, -0.05, 0), (0, 0.10, 0), (0, 0.20, 0)], [0.092, 0.086, 0.070], mats["Shiny"], YELLOW, nv=24))
    head = tube("head", O, [(0, y, 0) for y in (0.17, 0.20, 0.27, 0.36, 0.42, 0.425)], [0.09, 0.13, 0.23, 0.30, 0.31, 0.29], mats["Shiny"], TEAL, nv=40, flat=0.42, up=(0, 0, 1))
    put("Nozzle", "Shiny", head)
    put("Nozzle", "Leather", tube("lip", O, [(math.sin(a) * 0.300, 0.425, math.cos(a) * 0.126) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], 0.024, mats["Shiny"], BLACK, nv=10, close=True))
    for i in range(6):
        x = -0.22 + i * 0.088
        put("Nozzle", "Shiny", tube("tooth", O, [(x, 0.41, 0.115), (x, 0.52, 0.10)], [0.036, 0.003], mats["Shiny"], srgb(0xFFFBEF), nv=10, flat=0.5))
    # モップ
    put("Mop", "Gold", tube("stick", O, [(0, -0.22, 0), (0, 0.52, 0)], 0.030, mats["Shiny"], YELLOW, nv=14))
    put("Mop", "Shiny", slab("bar", lambda v: np.asarray(v) + (0, 0.54, 0), 0.40, 0.075, 0.095, RED, 0.02))
    strands("Mop", 0.19, 0.565, 0.40, 11, 0.030, 1)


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
        o = ball("bag", O, (x, h, z), (r, h * 1.02, 0.42), mats["Felt"], c, 48, 30)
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
    put("Curtain", "Shiny", paint(slab("beam", lambda v: np.asarray(v) + (0, 2.92, 0), 2.24, 0.24, 0.20, YELLOW, 0.04), YELLOW))
    m = facing((0, 2.92, 0.102), (0, 0, 1))
    put("Curtain", "Shiny", text("くぐれるかな？", m, 0.190, 0.004, BLACK))
    strands("Curtain", 0.96, 2.82, 1.80, 15, 0.066, -1)

    # ころがる ゴミ玉 (半径 0.70。まん中が原点)
    R = 0.62
    core = ball("core", O, (0, 0, 0), R, mats["Felt"], BAG, 56, 40)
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
            put("Ball", "Shiny", slab("box", lambda v, m=m: m(np.asarray(v) + (0, 0, 0.02)), 0.24, 0.18, 0.13, srgb(0xC99A5E), 0.012))
        elif kind == 2:
            put("Ball", "Shiny", tube("bone", m, [(-0.13, 0, 0.055), (0.13, 0, 0.055)], 0.032, mats["Shiny"], WHITE, nv=10), *[ball("knob", m, (x, y, 0.055), 0.044, mats["Shiny"], WHITE, 12, 8) for x in (-0.14, 0.14) for y in (-0.034, 0.034)])
        elif kind == 3:
            put("Ball", "Skin", tube("peel", m, spline([(-0.16, 0.05, 0.01), (0, 0, 0.09), (0.16, 0.06, 0.01)], 12), np.linspace(0.055, 0.035, 12), mats["Shiny"], YELLOW, nv=10, flat=0.5))
        else:
            put("Ball", "Leather", ball("lump", m, (0, 0, 0), (0.17, 0.15, 0.10), mats["Shiny"], [RED, TEAL, srgb(0xF07A2A)][i // 5 % 3], 18, 12))


start()
make_body()
make_feet()
make_arms()
make_drops()
finish({"Head": ("Head", "BrowL", "BrowR", "LidL", "LidR"), "LidL": ("LidL", "Head"), "LidR": ("LidR", "Head"), "Fan": ("Fan", "Head"), "Bag": ("Bag", "Head"), "FootL": ("FootL", "Head"), "FootR": ("FootR", "Head")})
