"""ヤドカリの おうさま (最後の海のボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_home.py -- src/models/boss_home.glb

らせんの巻き貝が、そのまま お城になっている。城は割れる部品ごとに骨を分けてある (Spire・TurL・TurR・MidF・MidL・MidR・Base)。
Thigh・Shin・Upper・Palm・Jaw・Cuff・Horns と、道に出す Spikes・Pillar・Roller は、原点を付け根にして置く (骨ではない)。
"""

import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_kit import *  # noqa: E402,F403
from boss_kit import mats  # noqa: E402

RED, RED_D, RED_L = srgb(0xC4481F), srgb(0x7C2214), srgb(0xF08A4A)
CREAM, TEAL, TEAL_D = srgb(0xFFEFD0), srgb(0x128C92), srgb(0x0B4C58)
GOLD, ROBE, INK, PEACH = srgb(0xFFC44A), srgb(0xB01030), srgb(0x35101A), srgb(0xF6B195)
mix = lambda a, c, t: tuple(np.array(a) * (1 - t) + np.array(c) * t)
clamp = lambda v: min(1.0, max(0.0, v))
D = math.pi / 180
TAU = 2 * math.pi


def zigzag(x, seed=0, loop=10 ** 6):
    """割れ口の ぎざぎざ (-1〜1)"""
    i = math.floor(x + 1e-6)
    h = lambda k: math.sin(k % loop * 12.9898 + seed * 4.1) * 43758.5453 % 1
    v = lambda k: (1 if k % 2 else -1) * (0.45 + 0.55 * h(k))
    return v(i) + (v(i + 1) - v(i)) * (x - i)


class Spiral:
    """巻き貝。env: (高さ, 半径) の輪かく、cuts: 正面から見た、巻きの さかい目の高さ"""
    # 1 巻きの中の段。しまの ふちは 2 本ならべて、くっきりさせる
    ROWS = (0, 0.06, 0.16, 0.272, 0.288, 0.43, 0.572, 0.588, 0.80, 0.94, 0.975)

    def __init__(self, c, env, cuts, dep=0.17, rows=None):
        self.c, self.cuts, self.dep, self.rows = np.array(c, float), cuts, dep, rows or self.ROWS
        self.env = spline(env, 200)

    turn = lambda self, y: float(np.interp(y, self.cuts, range(len(self.cuts))))
    high = lambda self, t: float(np.interp(t, range(len(self.cuts)), self.cuts))

    def frac(self, a, y):
        return (self.turn(y) - a / TAU) % 1

    def radius(self, a, y):
        k = np.interp(self.frac(a, y), [0, 0.05, 0.14, 0.42, 0.60, 0.87, 0.94, 0.975, 1], [0, 0.22, 0.52, 0.90, 1.0, 0.98, 0.93, 0.80, 0])
        return max(0.0, float(np.interp(y, self.env[:, 0], self.env[:, 1]))) * (1 - self.dep + self.dep * k)

    def at(self, a, y, out=0.0):
        r = self.radius(a, y) + out
        return self.c + (math.sin(a) * r, y, math.cos(a) * r)

    def normal(self, a, y, e=0.05):
        """巻きの でこぼこは ならした、おおまかな向き"""
        r = lambda q: float(np.interp(q, self.env[:, 0], self.env[:, 1]))
        return unit(np.array((math.sin(a), -(r(y + e) - r(y - e)) / (2 * e), math.cos(a))))

    def patch(self, a0, a1, lo, hi, nu, thick=0.0, jag=None, inner=PEACH):
        """a0〜a1 (度)、高さ lo(a)〜hi(a) の からの 1 枚。jag: 左右の割れ口 (種, 種)"""
        turns = range(-2, len(self.cuts) + 1)

        def sheet(rows, inside):
            out = []
            for i in range(nu):
                u = i / (nu - 1)
                base = (a0 + (a1 - a0) * u) * D
                for t in turns:
                    for s in rows:
                        a = base
                        if jag and u in (0, 1):
                            y = self.high(t + s + base / TAU)
                            a += 0.10 * zigzag(y * 13, jag[int(u)]) * math.sin(math.pi * clamp((y - 1.16) / 0.36))
                        y = min(hi(a), max(lo(a), self.high(t + s + a / TAU)))
                        out.append(self.at(a, y, -inside))
            return out, len(turns) * len(rows)
        vs, nv = sheet(self.rows, 0)
        faces = grid_faces(nu, nv)
        if thick:
            more, nw = sheet((0, 0.29, 0.59, 0.94), thick)
            k = len(vs)
            vs += more
            faces += [tuple(q + k for q in f) for f in grid_faces(nu, nw, flip=True)]
            faces += [f for i in range(nu - 1) for f in ((i * nv, k + i * nw, k + (i + 1) * nw, (i + 1) * nv), ((i + 1) * nv - 1, (i + 2) * nv - 1, k + (i + 2) * nw - 1, k + (i + 1) * nw - 1))]
            if a1 - a0 < 360:  # 左右の割れ口
                for i in (0, nu - 1):
                    rim = tuple(range(i * nv, i * nv + nv)) + tuple(range(k + i * nw + nw - 1, k + i * nw - 1, -1))
                    faces.append(rim if i == 0 else rim[::-1])
        o = new_object("shell", vs, faces, mats["Shiny"])
        activate = bpy.context.view_layer.objects
        weld = o.modifiers.new("w", "WELD")
        weld.merge_threshold = 1e-4
        apply_modifiers(o)
        outer = [f for f in o.data.polygons if f.area > 1e-6]
        k = sum(f.area * float(np.dot(g(f.normal), (g(f.center) - self.c) * (1, 0, 1))) for f in outer)
        if k < 0:
            o.data.flip_normals()
        o.data.shade_smooth()
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        activate.active = o
        bpy.ops.object.shade_auto_smooth(angle=50 * D)
        apply_modifiers(o)
        box_uv(o, FELT_SIZE)
        if thick:
            me, ns = o.data, []
            for f in me.polygons:
                for li in f.loop_indices:
                    n = me.corner_normals[li].vector.copy()
                    q = g(me.vertices[me.loops[li].vertex_index].co) - self.c
                    a, e = math.atan2(q[0], q[2]), 0.012
                    if math.hypot(q[0], q[2]) > self.radius(a, q[1]) - thick * 0.3:
                        m = np.cross(self.at(a, q[1] + e) - self.at(a, q[1] - e), self.at(a + e, q[1]) - self.at(a - e, q[1]))
                        m = unit(m if np.dot(m, q * (1, 0, 1)) > 0 else -m)
                        if f.area < 1e-6 or float(np.dot(m, g(f.normal))) > 0.45:  # 割れ口の面は そのまま
                            n = b(m)
                    ns.append(n)
            me.normals_split_custom_set(ns)

        def color(p):
            q = p - self.c
            a = math.atan2(q[0], q[2])
            if thick and math.hypot(q[0], q[2]) < self.radius(a, q[1]) - thick * 0.45:
                return inner
            return self.color(a, q[1])
        return paint(o, color)

    def color(self, a, y):
        return TEAL if 0.28 < self.frac(a, y) < 0.58 else CREAM


castle = Spiral((0, 0, -0.55), [(0.12, 0.34), (0.22, 0.56), (0.45, 0.73), (0.70, 0.765), (1.08, 0.62), (1.45, 0.47), (1.72, 0.345), (1.92, 0.23), (2.06, 0.0)], [0.12, 1.06, 1.52, 1.84, 2.06])
CUT1 = lambda a: 1.10 + 0.034 * zigzag(a / TAU * 30, 1, 30)
CUT2 = lambda a: 1.58 + 0.032 * zigzag(a / TAU * 30, 2, 30)
PIECES = {"MidF": (-60, 60), "MidL": (180, 300), "MidR": (60, 180)}  # L は x のマイナス側


def piece_of(a, y):
    if y < CUT1(a):
        return "Base"
    if y > CUT2(a):
        return "Spire"
    q = (a / D + 180) % 360 - 180
    return "MidF" if abs(q) < 60 else "MidR" if q > 0 else "MidL"


def window(bn, a, y, w, h, wood=False):
    """とがったアーチの窓。wood: うらの とびら"""
    n = castle.normal(a, y)
    m = facing(castle.at(a, y, 0.004) + n * 0.016, n)
    arch = [(-w, -h), (-w, h * 0.25), *((-w * math.cos(q), h * 0.25 + h * 0.85 * math.sin(q)) for q in np.linspace(0.3, math.pi - 0.3, 9)), (w, h * 0.25), (w, -h)]
    pane = outward(new_object("pane", m([(x, v, 0.014) for x, v in arch] + [(x, v, -0.05) for x, v in arch]), [tuple(range(len(arch))), tuple(range(len(arch), 2 * len(arch)))] + [(i, (i + 1) % len(arch), len(arch) + (i + 1) % len(arch), len(arch) + i) for i in range(len(arch))], mats["Shiny"], smooth=False))
    box_uv(pane, FELT_SIZE)
    put(bn, "Skin", paint(pane, srgb(0x9A5A2C) if wood else srgb(0xFFB92E)))
    put(bn, "Gold", tube("frame", m, [(x, v, 0.012) for x, v in arch], 0.017 if not wood else 0.026, mats["Gold"], GOLD, nv=8, close=True))
    if wood:
        for x in (-w * 0.5, 0, w * 0.5):
            put(bn, "Shiny", tube("plank", m, [(x, -h, 0.014), (x, h * 0.9, 0.014)], 0.005, mats["Shiny"], INK, nv=5))
        put(bn, "Gold", ball("knob", m, (w * 0.7, -0.02, 0.03), 0.020, mats["Gold"], GOLD, 12, 8))
    else:
        for q in (((0, -h, 0.014), (0, h * 1.05, 0.014)), ((-w, 0, 0.014), (w, 0, 0.014))):
            put(bn, "Skin", tube("bar", m, q, 0.008, mats["Shiny"], INK, nv=5))


def pennant(bn, p, h, way=1):
    """旗ざおと、三角の旗"""
    p = np.array(p, float)
    put(bn, "Gold", tube("pole", O, [p, p + (0, h, 0)], 0.011, mats["Gold"], GOLD, nv=6))
    put(bn, "Gold", ball("tip", O, p + (0, h, 0), 0.022, mats["Gold"], GOLD, 8, 5))
    vs = []
    for i in range(7):
        u = i / 6
        for v in (0, 0.5, 1):
            vs.append(p + (way * (0.008 + 0.21 * u), h * 0.93 - 0.065 - (v - 0.5) * 0.13 * (1 - u * 0.94), 0.022 * math.sin(u * 6)))
    o = new_object("flag", vs, grid_faces(7, 3), mats["Shiny"])
    sol = o.modifiers.new("t", "SOLIDIFY")
    sol.thickness, sol.offset = 0.010, 0
    apply_modifiers(o)
    outward(o)
    box_uv(o, FELT_SIZE)
    put(bn, "Shiny", paint(o, ROBE))


def roof(bn, c, r, y0, y1, n=20):
    """とんがり屋根。すこし反らせる"""
    prof = [(0.0, y0 - 0.005), (r, y0), (r * 1.04, y0 + 0.012), (r * 0.74, y0 + (y1 - y0) * 0.24), (r * 0.40, y0 + (y1 - y0) * 0.58), (r * 0.13, y0 + (y1 - y0) * 0.90), (0.0, y1)]
    put(bn, "Shiny", lathe("roof", lambda v: np.asarray(v) + c, prof, n, mats["Shiny"], TEAL, closed=True))
    put(bn, "Gold", tube("eaves", lambda v: np.asarray(v) + c, [(math.sin(q) * r * 1.02, y0 + 0.004, math.cos(q) * r * 1.02) for q in np.linspace(0, TAU, 24, endpoint=False)], 0.016, mats["Gold"], GOLD, nv=5, close=True))


def crack(bn, pts):
    """からの表面を走る ひび。pts: (向き 度, 高さ)"""
    pts = np.array(pts, float)
    fine = [p + (q - p) * t for p, q in zip(pts[:-1], pts[1:]) for t in (0, 0.25, 0.5, 0.75)] + [pts[-1]]
    path = [castle.at(a * D, y, 0.003) for a, y in fine]
    w = 0.021 * np.sin(np.linspace(0.35, math.pi - 0.12, len(path))) + 0.003
    put(bn, "Shiny", tube("crack", O, path, w, mats["Shiny"], INK, nv=4))


def make_castle():
    c = castle.c
    bone("House", (0, 0.25, -0.40))
    bone("Base", (0, 0.60, -0.55))
    put("Base", "Shiny", castle.patch(0, 360, lambda a: 0.12, CUT1, 61, 0.045))
    put("Base", "Shiny", lathe("floor", lambda v: np.asarray(v) + c, [(0.0, 0.10), (0.20, 0.105), (0.34, 0.13), (0.30, 0.16), (0.0, 0.16)], 36, mats["Shiny"], CREAM, closed=True))
    for n, (a0, a1) in PIECES.items():
        q = (a0 + a1) / 2 * D
        bone(n, c + (math.sin(q) * 0.42, 1.34, math.cos(q) * 0.42))
        put(n, "Shiny", castle.patch(a0, a1, CUT1, CUT2, 21, 0.045, jag=(3 if n != "MidR" else 5, 5 if n != "MidL" else 3) if n != "MidL" else (7, 3)))
    bone("Spire", c + (0, 1.80, 0))
    put("Spire", "Shiny", castle.patch(0, 360, CUT2, lambda a: 1.94, 61, 0.035))
    roof("Spire", c, 0.235, 1.885, 2.22, 24)
    pennant("Spire", c + (0, 2.20, 0), 0.20)

    # らせんの坂道。金のふちと、のこぎりの形の かべ
    capes = lambda a, y: abs((a / D + 180) % 360 - 180) < 74 and y < 1.04
    run, who = [], None

    def lay():
        if len(run) > 2:
            put(who, "Gold", tube("rail", O, run, 0.017, mats["Gold"], GOLD, nv=5))
    gone = 0.0
    last = None
    for t in np.arange(0.30, 2.93, 0.018):
        a, y = (t % 1) * TAU, castle.high(t)
        y -= 0.020 * (castle.high(t + 0.5) - castle.high(t - 0.5))
        bn = "Hidden" if capes(a, y) else piece_of(a, y)
        p = castle.at(a, y, 0.004)
        if bn != who:
            if who and who != "Hidden":
                lay()
            run, who = [], bn
        run.append(p)
        gone += np.linalg.norm(p - last) if last is not None else 0
        last = p
        size = 0.55 + 0.45 * clamp((1.95 - y) / 0.8)
        if gone > 0.170 * size and bn != "Hidden":
            gone = 0.0
            d = np.array((math.sin(a), 0, math.cos(a)))
            put(bn, "Shiny", slab("merlon", facing(p - d * 0.030 * size + (0, 0.036 * size, 0), d), 0.078 * size, 0.100 * size, 0.050 * size, CREAM, 0.010, seg=1))
    if who != "Hidden":
        lay()

    for bn, a, y, w, h in (("MidF", -40, 1.33, 0.050, 0.080), ("MidF", 40, 1.36, 0.050, 0.080), ("Spire", 8, 1.735, 0.038, 0.058), ("MidR", 120, 1.30, 0.050, 0.080), ("MidL", -120, 1.34, 0.050, 0.080), ("Base", 142, 0.86, 0.060, 0.095), ("Base", -140, 0.66, 0.060, 0.095)):
        window(bn, a * D, y, w, h)
    window("Base", math.pi, 0.47, 0.125, 0.17, wood=True)

    # わきの小さな塔
    for s, k in ((-1, "L"), (1, "R")):
        q = c + (s * 0.690, 0, 0.115)
        at = lambda v, q=q: np.asarray(v, float) + q
        n = "Tur" + k
        bone(n, q + (0, 1.10, 0))
        body = [(0.0, 0.66), (0.045, 0.70), (0.130, 0.88), (0.132, 1.30), (0.165, 1.345), (0.165, 1.40), (0.0, 1.40)]
        put(n, "Shiny", lathe("tower", at, body, 20, mats["Shiny"], CREAM, closed=True))
        for y, r in ((0.885, 0.137), (1.325, 0.150)):
            put(n, "Gold", tube("ring", at, [(math.sin(t) * r, y, math.cos(t) * r) for t in np.linspace(0, TAU, 20, endpoint=False)], 0.014, mats["Gold"], GOLD, nv=5, close=True))
        for i in range(9):
            t = i / 9 * TAU
            d = np.array((math.sin(t), 0, math.cos(t)))
            put(n, "Shiny", slab("merlon", facing(q + d * 0.142 + (0, 1.425, 0), d), 0.062, 0.075, 0.040, CREAM, 0.008, seg=1))
        roof(n, q, 0.120, 1.43, 1.80, 18)
        pennant(n, q + (0, 1.79, 0), 0.15, s)
        for t in (s * 20 * D, s * 150 * D):
            d = np.array((math.sin(t), 0, math.cos(t)))
            m = facing(q + d * 0.128 + (0, 1.13, 0), d)
            put(n, "Shiny", ball("slit", m, (0, 0, 0), (0.026, 0.070, 0.012), mats["Shiny"], srgb(0x3B1D4A), 10, 5))

    # ひび (はじめは かくしておく)
    bone("CrackF", c + (0, 1.34, 0.42))
    for p in ([(6, 1.56), (-3, 1.50), (8, 1.42), (-8, 1.32), (4, 1.24), (-6, 1.15)], [(8, 1.42), (24, 1.37), (30, 1.27), (46, 1.22)], [(-8, 1.32), (-22, 1.36), (-30, 1.45), (-50, 1.50)], [(24, 1.37), (30, 1.46), (26, 1.53)]):
        crack("CrackF", p)
    bone("CrackB", (0, 0.60, -0.55))
    for s in (-1, 1):
        for p in ([(84, 0.66), (96, 0.60), (90, 0.50), (106, 0.42), (98, 0.30)], [(125, 1.04), (133, 0.94), (122, 0.84), (136, 0.72), (128, 0.58), (142, 0.46)], [(136, 0.72), (152, 0.78), (160, 0.90)], [(96, 0.60), (110, 0.64), (118, 0.56)]):
            crack("CrackB", [(s * a, y) for a, y in p])


def make_tail():
    """からの中の、やわらかい おしり。水玉のパンツを はいている"""
    c = castle.c
    bone("Tail", c + (0, 0.95, 0))
    lumps = [ball("root", O, c + (0, 0.86, 0.02), (0.36, 0.36, 0.34), None, (1, 1, 1), 28, 18), ball("mid", O, c + (0, 1.20, 0.02), (0.29, 0.26, 0.26), None, (1, 1, 1), 28, 18)]
    lumps += [ball("hip", O, c + (s * 0.125, 1.375, 0.02), (0.180, 0.195, 0.215), None, (1, 1, 1), 24, 16) for s in (-1, 1)]
    o = thin(blend(lumps, 0.022, 5), 1700)
    dots = [unit(np.array(v, float)) for v in ((0.45, 0.4, 1), (-0.5, 0.25, 1), (0.05, -0.35, 1), (0.9, -0.3, 0.7), (-0.95, -0.35, 0.6), (0.5, 1.2, 0.5), (-0.5, 1.2, 0.35), (1, 0.4, 0.1), (-1, 0.5, 0), (0.6, 0.3, -1), (-0.5, 0.2, -1), (0, -0.3, -1), (0, 1, -0.7))]

    def color(p):
        if p[1] < 1.14:
            return PEACH
        return srgb(0xFFFBF2)
    put("Tail", "Skin", paint(o, color))
    tree = bvh_of([o])
    for d in dots:
        hit, n, _, _ = tree.ray_cast(b(c + (0, 1.34, 0) + d * 2), b(-d))
        if hit is not None and g(hit)[1] > 1.20:
            m = facing(g(hit), g(n), (0.1, 1, 0.2))
            put("Tail", "Skin", lathe("dot", lambda v, m=m: m(np.asarray(v)[:, [0, 2, 1]] * (1, -1, 1)), [(0.0, 0.013), (0.034, 0.011), (0.052, 0.004), (0.057, -0.010), (0.0, -0.012)], 18, mats["Shiny"], ROBE, closed=True))
    ring = []
    for a in np.linspace(0, TAU, 28, endpoint=False):
        d = np.array((math.sin(a), 0, math.cos(a)))
        ring.append(g(tree.ray_cast(b(c + d * 2 + (0, 1.14, 0)), b(-d))[0]) + d * 0.004)
    put("Tail", "Shiny", tube("rubber", O, ring, 0.026, mats["Shiny"], TEAL, nv=6, close=True))


def make_cape():
    bone("Cape", (0, 0.95, -0.10))
    c = castle.c
    env = lambda y: float(np.interp(y, castle.env[:, 0], castle.env[:, 1]))

    def at(a, y, out=0.0):
        k = clamp((1.02 - y) / 0.72)
        r = max(env(y), 0.70 * clamp((0.75 - y) * 6)) * 1.0 + 0.040 + out + 0.10 * k ** 2 + 0.032 * k * math.cos(a * 17)
        return c + (math.sin(a) * r, y, math.cos(a) * r)
    for s in (-1, 1):
        nu, nv = 25, 8
        low = lambda u: 0.30 + 0.05 * math.cos((12 + 62 * u) * D * 17)
        vs = [at(s * (12 + 62 * i / (nu - 1)) * D, 1.03 + (low(i / (nu - 1)) - 1.03) * j / (nv - 1)) for i in range(nu) for j in range(nv)]
        o = new_object("cape", vs, grid_faces(nu, nv), mats["Shiny"])
        sol = o.modifiers.new("t", "SOLIDIFY")
        sol.thickness, sol.offset = 0.020, 0
        apply_modifiers(o)
        outward(o)
        o.data.shade_smooth()
        box_uv(o, FELT_SIZE)
        put("Cape", "Skin", paint(o, lambda p: mix(ROBE, tuple(np.array(ROBE) * 0.45), clamp(0.9 - p[1]))))
        edge = [vs[i * nv + nv - 1] for i in range(nu)] + [vs[(nu - 1) * nv + j] for j in range(nv - 2, -1, -1)]
        put("Cape", "Gold", tube("hem", O, edge, 0.021, mats["Gold"], GOLD, nv=6))
    ring = [at(a * D, 1.03, 0.01) for a in np.linspace(-76, 76, 32)]
    w = 0.066 * np.minimum(1, np.sin(np.linspace(0.12, math.pi - 0.12, 32)) * 3.2)
    put("Cape", "Skin", tube("fur", O, ring, w, mats["Shiny"], srgb(0xFFFBF2), nv=11))
    for i in range(2, 31, 2):
        d = unit((ring[i] - c) * (1, 0, 1))
        put("Cape", "Shiny", ball("spot", facing(ring[i] + unit(d + (0, 0.35 * (-1) ** i, 0)) * w[i], unit(d + (0, 0.35 * (-1) ** i, 0))), (0, 0, -0.004), (0.014, 0.027, 0.012), mats["Shiny"], INK, 6, 4))


def shell_red(p, y0, y1):
    """上は明るい えび茶、下は こい色"""
    return mix(RED_D, RED, clamp((p[1] - y0) / (y1 - y0) + 0.22 * speckle(p, 5)))


def make_head():
    bone("Body", (0, 0.36, 0.15))
    bone("Head", (0, 0.50, 0.12))
    put("Body", "Skin", paint(thin(blend([ball("chest", O, (0, 0.40, 0.18), (0.42, 0.20, 0.40), None, (1, 1, 1), 28, 16), ball("rear", O, (0, 0.42, -0.10), (0.34, 0.18, 0.30), None, (1, 1, 1), 24, 14)], 0.026, 4), 800), lambda p: mix(RED_D, RED, 0.35 + 0.3 * speckle(p, 6))))
    lumps = [ball("dome", O, (0, 0.70, 0.30), (0.500, 0.335, 0.400), None, (1, 1, 1), 40, 26),
             ball("jaw", O, (0, 0.55, 0.40), (0.400, 0.210, 0.330), None, (1, 1, 1), 32, 18)]
    for s in (-1, 1):
        # 目の柄。顔から太く短く つき出す
        lumps.append(tube("stalk", O, [(s * 0.200, 0.72, 0.34), (s * 0.212, 0.86, 0.385), (s * 0.220, 1.00, 0.41), (s * 0.220, 1.09, 0.41), (s * 0.220, 1.145, 0.41)], [0.20, 0.200, 0.198, 0.165, 0.08], None, (1, 1, 1), nv=22))
        lumps.append(ball("cheek", O, (s * 0.335, 0.62, 0.40), (0.185, 0.165, 0.205), None, (1, 1, 1), 24, 14))
        # ほおの とげ
        for y, z, l in ((0.80, 0.30, 0.13), (0.68, 0.33, 0.15), (0.56, 0.34, 0.12)):
            q = np.linspace(0, 1, 6)
            lumps.append(tube("thorn", O, [(s * (0.42 + (l + 0.05) * t), y + 0.05 * t * t, z) for t in q], 0.062 * (1 - q) ** 0.8 + 0.010, None, (1, 1, 1), nv=12))
    head = thin(blend(lumps, 0.018, 5), 6200)
    tree = bvh_of([head])

    def color(p):
        c = shell_red(p, 0.36, 0.86)
        c = mix(c, RED_L, 0.55 * clamp((0.70 - p[1]) / 0.2) * clamp((p[2] - 0.45) / 0.15) * clamp((0.34 - abs(p[0])) / 0.1))
        return mix(c, CREAM, clamp((abs(p[0]) - 0.545) / 0.045))
    put("Head", "Skin", paint(head, color))
    eyelids(tree, 0.220, 0.985, 0.165, RED_D, INK, "Skin", INK, sink=0.16, brow=0.074)
    grin(tree, "Head", 0.600, 0.250, 0.150, INK, teeth=6, lift=0.040, gold=4)
    # 下から出る 2 本の牙
    for s in (-1, 1):
        r = on(tree, s * 0.165, 0.520, -0.01)
        q = np.linspace(0, 1, 8)
        put("Head", "Shiny", tube("fang", O, [r + (s * 0.020 * t, 0.115 * t, 0.040 * math.sin(t * 2.2)) for t in q], 0.034 * (1 - q) ** 0.65 + 0.002, mats["Shiny"], srgb(0xFFFBEF), nv=12))
    # 王さまの ひげ。先は くるりと上がる
    for s in (-1, 1):
        flat = [(-0.012, 0.744), (0.085, 0.748), (0.185, 0.712), (0.285, 0.708), (0.365, 0.755), (0.385, 0.825), (0.345, 0.858), (0.312, 0.828)]
        path = spline([on(tree, s * x, y, 0.030) for x, y in flat], 26)
        put("Head", "Shiny", tube("beard", O, path, 0.004 + 0.044 * np.sin(np.linspace(0.45, math.pi - 0.05, 26)) ** 0.9, mats["Shiny"], INK, nv=10, flat=0.8))
    # しょっかく
    for s, k in ((-1, "L"), (1, "R")):
        r = bone("Ant" + k, (s * 0.375, 0.905, 0.36))
        put("Ant" + k, "Skin", ball("knob", O, r, 0.046, mats["Shiny"], RED_D, 12, 7))
        put("Ant" + k, "Skin", tube("ant", O, spline([r, r + (s * 0.11, 0.16, 0.05), r + (s * 0.24, 0.35, 0.05), r + (s * 0.40, 0.43, 0.02), r + (s * 0.49, 0.36, 0.0)], 16), np.linspace(0.026, 0.008, 16), mats["Shiny"], RED_L, nv=7))


def make_crown():
    seat = Seat((0, 1.000, 0.205), back=4)
    bone("Crown", (0, 1.02, 0.205))
    n, m, tips = 56, 3, 7
    vs = []
    for i in range(n):
        a = i / n * TAU
        t = 1 - abs((a / TAU * tips) % 1 - 0.5) * 2  # とがりの まん中で 0
        top = 0.200 + 0.205 * (1 - t) ** 1.25
        for j in range(m):
            y = top * j / (m - 1)
            r = 0.178 + 0.12 * y + 0.10 * y * y
            vs.append((math.sin(a) * r, y, math.cos(a) * r))
    o = new_object("crown", seat(vs), grid_faces(n, m, close_u=True), mats["Gold"])
    sol = o.modifiers.new("t", "SOLIDIFY")
    sol.thickness, sol.offset = 0.022, 0
    apply_modifiers(o)
    outward(o)
    o.data.shade_smooth()
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_auto_smooth(angle=50 * D)
    apply_modifiers(o)
    box_uv(o, FELT_SIZE)
    put("Crown", "Gold", paint(o, GOLD))
    for y, r in ((0.030, 0.190), (0.135, 0.204)):
        put("Crown", "Gold", tube("band", seat, [(math.sin(a) * r, y, math.cos(a) * r) for a in np.linspace(0, TAU, 36, endpoint=False)], 0.017, mats["Gold"], GOLD, nv=8, close=True))
    for i in range(tips):
        a = i / tips * TAU
        p = seat([(math.sin(a) * 0.243, 0.415, math.cos(a) * 0.243)])[0]
        put("Crown", "Gold", ball("bead", O, p, 0.031, mats["Gold"], GOLD, 8, 5))
        d = unit(np.array((math.sin(a), 0, math.cos(a))))
        put("Crown", "Leather", ball("gem", facing(seat([d * 0.208 + (0, 0.215, 0)])[0], d), (0, 0, 0), (0.044, 0.056, 0.024) if i == 0 else (0.031, 0.044, 0.020), mats["Shiny"], srgb(0xE0183A) if i in (0, 2, 5) else srgb(0x18B0B4), 10, 6))
    put("Crown", "Skin", ball("velvet", seat, (0, 0.10, 0), (0.172, 0.150, 0.172), mats["Shiny"], ROBE, 20, 9))


def make_limbs():
    def seg(name, rad, L, tip):
        n = len(rad)
        o = tube(name, O, [(0, L * i / (n - 1), 0) for i in range(n)], rad, mats["Shiny"], RED, nv=20)
        put(name, "Skin", paint(o, lambda p: mix(RED_D, mix(RED, RED_L, 0.5 * clamp(1 - p[1] / L)), clamp(tip(p[1] / L) + 0.2 * speckle(p, 8)))))
    seg("Thigh", [0.060, 0.098, 0.112, 0.112, 0.106, 0.112, 0.118, 0.085, 0.03], 0.40, lambda t: 1.1 - 0.5 * t)
    # 足の先は とがっている。原点は ひざ
    seg("Shin", [0.030, 0.085, 0.108, 0.106, 0.096, 0.084, 0.071, 0.055, 0.036, 0.008], 0.46, lambda t: 1.25 - 1.3 * t)
    put("Shin", "Gold", tube("anklet", O, [(math.sin(a) * 0.090, 0.225, math.cos(a) * 0.090) for a in np.linspace(0, TAU, 28, endpoint=False)], 0.018, mats["Gold"], GOLD, nv=8, close=True))
    seg("Upper", [0.050, 0.108, 0.125, 0.118, 0.106, 0.112, 0.128, 0.130, 0.090, 0.03], 0.42, lambda t: 1.1 - 0.4 * t)


def claw_color(p):
    c = mix(RED_D, RED, clamp(0.35 + p[1] * 1.6 + 0.25 * speckle(p, 6)))
    c = mix(c, RED_L, 0.55 * clamp((p[1] - 0.42) / 0.25))
    return mix(c, CREAM, clamp((p[1] - 0.77) / 0.10))


def make_claw():
    """大きなハサミ。+y へ のび、x のマイナス側の指が開く"""
    lumps = [ball("wrist", O, (0, 0.06, 0), (0.125, 0.110, 0.115), None, (1, 1, 1), 22, 14),
             ball("palm", O, (0.015, 0.335, 0), (0.275, 0.270, 0.185), None, (1, 1, 1), 36, 22)]
    path = spline([(0.10, 0.36, 0), (0.205, 0.56, 0), (0.220, 0.74, 0), (0.145, 0.90, 0), (0.020, 0.985, 0)], 18)
    lumps.append(tube("finger", O, path, np.interp(np.linspace(0, 1, 18), [0, 0.35, 0.7, 0.92, 1], [0.165, 0.140, 0.098, 0.050, 0.022]), None, (1, 1, 1), nv=20, flat=0.95, up=(0, 0, 1)))
    for x, y, r in ((-0.10, 0.42, 0.045), (0.15, 0.42, 0.050), (0.02, 0.28, 0.055), (0.17, 0.25, 0.040), (-0.13, 0.27, 0.036)):
        for s in (-1, 1):
            lumps.append(ball("wart", O, (x, y, s * 0.152), (r, r, r * 0.9), None, (1, 1, 1), 14, 8))
    palm = thin(blend(lumps, 0.017, 4), 2500)
    put("Palm", "Skin", paint(palm, claw_color))
    tree = bvh_of([palm])
    jaw = spline([(-0.150, 0.44, 0), (-0.240, 0.60, 0), (-0.245, 0.74, 0), (-0.165, 0.87, 0), (-0.045, 0.935, 0)], 18)
    o = thin(blend([tube("jaw", O, jaw, np.interp(np.linspace(0, 1, 18), [0, 0.35, 0.7, 0.92, 1], [0.105, 0.108, 0.078, 0.042, 0.020]), None, (1, 1, 1), nv=20), ball("hinge", O, (-0.150, 0.44, 0), (0.115, 0.105, 0.125), None, (1, 1, 1), 20, 12)], 0.017, 3), 1400)
    put("Jaw", "Skin", paint(o, claw_color))
    jt = bvh_of([o])
    # 内がわの、とがった歯
    for bn, t, x, s in (("Palm", tree, 0.0, 1), ("Jaw", jt, -0.02, -1)):
        for y, l in ((0.60, 0.060), (0.685, 0.070), (0.765, 0.056), (0.835, 0.040)):
            hit = t.ray_cast(b((x if s > 0 else 0.02, y, 0)), b((s, 0, 0)))[0]
            if hit is None:
                continue
            r = g(hit) + (s * 0.012, 0, 0)
            q = np.linspace(0, 1, 6)
            put(bn, "Skin", tube("tooth", O, [r - (s * (l + 0.012) * v, -0.012 * v, 0) for v in q], 0.036 * (1 - q) ** 0.75 + 0.002, mats["Shiny"], srgb(0xFFFBEF), nv=7))
    # 金の指輪と、とげ (大きいほうだけ)
    for y, r, w in ((0.070, 0.138, 0.028), (0.120, 0.170, 0.034)):
        put("Cuff", "Gold", tube("cuff", O, [(math.sin(a) * r, y, math.cos(a) * r * 0.92) for a in np.linspace(0, TAU, 24, endpoint=False)], w, mats["Gold"], GOLD, nv=8, close=True))
    for z in (-1, 1):
        put("Cuff", "Leather", ball("gem", O, (0, 0.115, z * 0.185), (0.042, 0.042, 0.022), mats["Shiny"], srgb(0x18B0B4), 12, 6))
    i = 10
    t = unit(path[i + 1] - path[i - 1])
    x = np.cross(t, (0, 0, 1.0))
    for off in (-0.028, 0.028):
        put("Cuff", "Gold", tube("ring", O, [path[i] + t * off + (x * math.cos(a) + np.array((0, 0, math.sin(a)))) * 0.119 for a in np.linspace(0, TAU, 24, endpoint=False)], 0.024, mats["Gold"], GOLD, nv=7, close=True))
    for dx, dy, l in ((1.0, -0.25, 0.150), (1.0, 0.15, 0.170), (1.0, 0.55, 0.150)):
        d = unit(np.array((dx, dy, 0.0)))
        hit, n, _, _ = tree.ray_cast(b(np.array((0.02, 0.32, 0)) + d * 1.0), b(-d))
        q = np.linspace(0, 1, 7)
        r = g(hit) - d * 0.03
        put("Cuff", "Gold", tube("horn", O, [r + d * (l + 0.03) * v + (0, 0.035 * v * v, 0) for v in q], 0.058 * (1 - q) ** 0.8 + 0.003, mats["Gold"], GOLD, nv=10))


def make_mini():
    """負けたあとに せおう、小さな貝"""
    s = Spiral((0, 0, 0), [(0.0, 0.10), (0.06, 0.26), (0.20, 0.36), (0.34, 0.33), (0.52, 0.22), (0.68, 0.10), (0.78, 0.0)], [0.0, 0.40, 0.60, 0.72, 0.78], 0.20, rows=(0, 0.12, 0.27, 0.29, 0.57, 0.59, 0.80, 0.95))
    seat = Seat((0.0, 0.93, -0.24), back=14, roll=-10)
    bone("Mini", seat([(0, 0, 0)])[0])
    o = s.patch(0, 360, lambda a: 0.0, lambda a: 0.78, 23)
    put("Mini", "Shiny", reshape(o, lambda p: seat([p])[0]))
    put("Mini", "Shiny", ball("base", seat, (0, 0.03, 0), (0.20, 0.06, 0.20), mats["Shiny"], CREAM, 16, 6))


def horns(bn, s, turns, step, l, w, kind="Shiny", c=None, rise=0.35, frac=0.70):
    """巻きにそって ならぶ とげ"""
    gone, last = 9.0, None
    for t in np.arange(*turns, 0.01):
        a, y = (t % 1) * TAU, s.high(t + frac)
        p = s.at(a, y)
        gone += np.linalg.norm(p - last) if last is not None else 0
        last = p
        r = s.radius(a, y)
        k = clamp(r / s.env[:, 1].max()) ** 0.7
        if gone > step * k:
            gone = 0
            d = unit(np.array((math.sin(a), rise, math.cos(a))))
            q = np.linspace(0, 1, 4)
            put(bn, kind, tube("horn", O, [p + d * ((l * k + 0.04) * v - 0.04) + (0, 0.03 * v * v, 0) for v in q], w * k * (1 - q) ** 0.8 + 0.002, mats["Shiny"], c or srgb(0xFF9A5A), nv=6))


def make_drops():
    """道に出す物。大きさはゲームの当たりに合わせてある"""
    few = (0, 0.12, 0.27, 0.29, 0.57, 0.59, 0.80, 0.95)
    # とげとげの貝がらの列 (高さ 0.95)
    for x, z, k, teal in ((-0.66, 0.02, 0.86, 0), (0.0, 0.06, 1.0, 1), (0.66, 0.0, 0.86, 0)):
        s = Spiral((x, -0.02, z), [(0.0, 0.16 * k), (0.07 * k, 0.29 * k), (0.24 * k, 0.335 * k), (0.42 * k, 0.27 * k), (0.66 * k, 0.15 * k), (0.86 * k, 0.05 * k), (0.95 * k, 0.0)], [0.0, 0.42 * k, 0.66 * k, 0.82 * k, 0.95 * k], 0.20, rows=few)
        if teal:
            s.color = lambda a, y, s=s: srgb(0xF2643C) if 0.28 < s.frac(a, y) < 0.58 else CREAM
        put("Spikes", "Shiny", s.patch(0, 360, lambda a: 0.0, lambda a, k=k: 0.95 * k, 21))
        horns("Spikes", s, (-0.35, 2.4), 0.31, 0.13, 0.046, c=srgb(0xFFC44A), kind="Gold", rise=0.55)

    # 砂から つき出た、とがった巻き貝の柱 (高さ 3.7)
    s = Spiral((0, 0, 0), [(-0.05, 0.84), (0.30, 0.85), (0.9, 0.80), (1.6, 0.70), (2.3, 0.56), (3.0, 0.37), (3.5, 0.16), (3.75, 0.0)], [-0.05, 0.78, 1.45, 2.02, 2.50, 2.90, 3.25, 3.52, 3.75], 0.20, rows=few)
    put("Pillar", "Shiny", s.patch(0, 360, lambda a: -0.05, lambda a: 3.75, 27))
    horns("Pillar", s, (0.05, 6.2), 0.58, 0.24, 0.095, kind="Gold", c=GOLD, rise=0.5)
    # 根もとの さんご
    r = np.random.default_rng(5)
    for a, h in ((-50, 0.95), (35, 0.75), (75, 1.05), (-95, 0.70)):
        d = np.array((math.sin(a * D), 0, math.cos(a * D)))
        root = d * 0.79
        side = np.array((d[2], 0, -d[0]))
        trunk = spline([root + (0, -0.05, 0), root + d * 0.10 + (0, h * 0.5, 0), root + d * 0.13 + (0, h, 0)], 10)
        c = srgb(0xF2643C)
        put("Pillar", "Skin", tube("coral", O, trunk, np.linspace(0.085, 0.050, 10), mats["Shiny"], c, nv=7), ball("end", O, trunk[-1], 0.058, mats["Shiny"], RED_L, 9, 5))
        for i, w in ((3, 1), (5, -1)):
            e = trunk[i] + side * w * 0.20 + (0, h * r.uniform(0.28, 0.40), 0)
            put("Pillar", "Skin", tube("twig", O, spline([trunk[i], trunk[i] + side * w * 0.15 + (0, h * 0.10, 0), e], 8), np.linspace(0.060, 0.044, 8), mats["Shiny"], c, nv=7), ball("end", O, e, 0.050, mats["Shiny"], RED_L, 9, 5))

    # ころがる巻き貝 (半径 0.67。まん中が原点で、x が じく)
    # しまの ふちに点をならべて、うずを くっきりさせる
    R, H, arms, nv = 0.67, 0.62, 4, 21
    steps = [(0.0, 1), (0.10, 1), (0.25, 1), (0.40, 1), (0.50, 1), (0.505, 0), (0.60, 0), (0.75, 0), (0.90, 0), (0.995, 0)]
    vs, col = [], []
    for i in range(arms):
        for f, teal in steps:
            for q in np.linspace(0, math.pi, nv):
                x, r = -math.cos(q), math.sin(q)
                a = (i + f) / arms * TAU + 5.2 * abs(x) ** 1.5  # 横へ行くほど まきこむ
                k = 1 - 0.10 * (1 - abs(math.sin(TAU * f)) ** 0.6)
                vs.append((x * H * k, math.cos(a) * r ** 0.8 * R * k, math.sin(a) * r ** 0.8 * R * k))
                col.append(TEAL if teal else CREAM)
    o = new_object("roller", vs, grid_faces(arms * len(steps), nv, close_u=True), mats["Shiny"])
    box_uv(o, FELT_SIZE)
    paint(o, CREAM)
    for c, d in zip(col, o.data.color_attributes["Color"].data):
        d.color = (*c, 1)
    outward(o)
    put("Roller", "Shiny", o)
    for s in (-1, 1):
        put("Roller", "Gold", ball("hub", O, (s * H * 0.93, 0, 0), (0.085, 0.13, 0.13), mats["Gold"], GOLD, 20, 12))


start()
make_head()
make_crown()
make_castle()
make_tail()
make_cape()
make_limbs()
make_claw()
make_mini()
make_drops()
for (_, kind), objs in parts.items():
    if kind != "Felt":  # 絵を貼らない材質に UV は いらない
        for o in objs:
            while o.data.uv_layers:
                o.data.uv_layers.remove(o.data.uv_layers[0])
finish({"Head": ("Head", "BrowL", "BrowR", "LidL", "LidR", "Crown"), "LidL": ("LidL", "Head"), "LidR": ("LidR", "Head"), "Crown": ("Crown", "Head"), "Body": ("Body", "Head")})
