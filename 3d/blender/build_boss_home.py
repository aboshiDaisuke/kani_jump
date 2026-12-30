"""ヤドカリの おうさま (最後の海のボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_home.py -- src/models/boss_home.glb

らせんの巻き貝が、そのまま お城になっている。城は割れる部品ごとに骨を分けてある (Spire・TurL・TurR・MidF・MidL・MidR・Base)。
Glass は手ざわりを付けない つるつるの所、Lamp は窓あかり。Crack〜 は、勝ち方の段が進むと見えるひび。
Thigh・Shin・Upper・Palm・PalmT・Jaw・JawT・Cuff・Knob・Flag・Rubble・Stalk・EyeCup・LidUp・LidLow と、道に出す Spikes・Pillar・Roller は、原点を付け根にして置く (骨ではない)。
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
PEARL, STONE, VINE, CORAL = srgb(0xFFF8EA), srgb(0xC9A676), srgb(0x2F7D4C), srgb(0xF2643C)
mix = lambda a, c, t: tuple(np.array(a) * (1 - t) + np.array(c) * t)
clamp = lambda v: min(1.0, max(0.0, v))
D = math.pi / 180
TAU = 2 * math.pi
tube_ = tube


def tube(name, seat, path, *a, up=None, close=False, **k):
    """輪は、輪の面に そろえて、ねじれないようにする"""
    if up is None:
        q = np.array(path, float)
        up = np.linalg.svd(q - q.mean(0))[2][2] if close else (0, 0, 1)
    return tube_(name, seat, path, *a, up=tuple(up), close=close, **k)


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
        """巻きの みぞは こく、ふくらみは明るい"""
        f = self.frac(a, y)
        c = mix(TEAL, TEAL_D, 0.45 * clamp((0.44 - f) / 0.16)) if 0.28 < f < 0.58 else CREAM
        c = mix(c, tuple(np.array(c) * (0.52, 0.42, 0.34)), 0.75 * clamp(1 - f / 0.15))
        return mix(c, PEARL, 0.5 * clamp((f - 0.60) / 0.25) * clamp((1 - f) / 0.05))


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


def block(seat, w, h, d, color):
    """石 1 つ。おもて (+z) へ 少しすぼむ"""
    vs = [(x * w / 2 * k, y * h / 2 * k, z * d / 2) for z, k in ((-1, 1), (0.4, 1), (1, 0.84)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    fs = [(8, 9, 10, 11)] + [(i + q, (i + 1) % 4 + q, (i + 1) % 4 + q + 4, i + q + 4) for q in (0, 4) for i in range(4)]
    return paint(new_object("block", seat(vs), fs, mats["Shiny"], smooth=False), color)


def barnacle(bn, p, n, r):
    """フジツボ"""
    m = facing(np.array(p) - unit(np.array(n, float)) * r * 0.15, n, (0.2, 1, 0.1))
    at = lambda v: m(np.asarray(v)[:, [0, 2, 1]] * (1, -1, 1))
    o = lathe("barnacle", at, [(r, 0), (r * 0.80, r * 0.50), (r * 0.52, r * 0.95), (r * 0.34, r * 0.90), (r * 0.26, r * 0.45), (0, r * 0.42)], 9, mats["Shiny"], CREAM, closed=True)
    c = np.array(p)
    put(bn, "Glass", paint(o, lambda q: mix(srgb(0x9A7458), srgb(0xF2DDBE), clamp(float((q - c) @ unit(np.array(n, float))) / r * 1.5)) if np.linalg.norm(np.cross(q - c, unit(np.array(n, float)))) > r * 0.30 else srgb(0x8C6650)))


def starfish(bn, p, n, r, color, turn=0.0):
    m = facing(p, n, (0.1, 1, 0.1))
    ring = [(math.sin(i * math.pi / 5 + turn) * r * k, math.cos(i * math.pi / 5 + turn) * r * k) for i in range(10) for k in ((1.0 if i % 2 == 0 else 0.42),)]
    vs = [(x, y, 0.0) for x, y in ring] + [(x * 0.72, y * 0.72, r * 0.20) for x, y in ring] + [(0, 0, r * 0.32)]
    fs = [(i, i + 10, (i + 1) % 10 + 10, (i + 1) % 10) for i in range(10)] + [(i + 10, 20, (i + 1) % 10 + 10) for i in range(10)]
    o = new_object("starfish", m(vs), fs, mats["Shiny"])
    if sum(g(f.normal) @ unit(np.array(n, float)) for f in o.data.polygons) < 0:
        o.data.flip_normals()
    put(bn, "Glass", paint(o, lambda q: mix(tuple(np.array(color) * 0.6), color, clamp(float((q - p) @ unit(np.array(n, float))) / r * 6))))


def scallop(bn, kind, p, n, r, c0, c1, up=(0, 1, 0)):
    """ほたて貝。みぞが おうぎに走る"""
    m = facing(p, n, up)
    vs, nu, nv = [], 21 if r > 0.05 else 11, 5 if r > 0.05 else 4
    for i in range(nu):
        a = (i / (nu - 1) - 0.5) * 2.5
        for j in range(nv):
            v = 0.12 + 0.88 * j / (nv - 1)
            q = r * 1.7 * v * (1 - 0.05 * (i % 2))
            vs.append((math.sin(a) * q * 0.72, math.cos(a) * q - r * 0.85, r * (0.42 * math.sin(math.pi * min(0.97, v * 0.9)) * math.cos(a * 0.9) + 0.05 * (i % 2) * v)))
    o = new_object("scallop", m(vs), grid_faces(nu, nv), mats["Shiny"])
    if sum(g(f.normal) @ unit(np.array(n, float)) for f in o.data.polygons) < 0:
        o.data.flip_normals()
    k = iter(range(nu * nv))
    put(bn, kind, paint(o, lambda q: (lambda i: mix(c0, c1, (i % nv) / (nv - 1) * (0.6 + 0.4 * (i // nv % 2))))(next(k))))
    put(bn, kind, ball("hinge", m, (0, -r * 0.72, r * 0.05), (r * 0.36, r * 0.15, r * 0.12), mats["Shiny"], c0, 9, 5))


def leaf(bn, p, d, n, l):
    """つるの葉。まん中が 少しへこむ"""
    p, d, n = np.array(p, float), unit(np.array(d, float)), unit(np.array(n, float))
    x = unit(np.cross(n, d))
    vs = [p, p + d * l * 0.45 + x * l * 0.36 + n * l * 0.30, p + d * l + n * l * 0.16, p + d * l * 0.45 - x * l * 0.36 + n * l * 0.30, p + d * l * 0.5 + n * l * 0.12]
    o = new_object("leaf", vs, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], mats["Shiny"])
    if sum(g(f.normal) @ n for f in o.data.polygons) < 0:
        o.data.flip_normals()
    put(bn, "Glass", paint(o, lambda q: mix(VINE, srgb(0x9CCB62), clamp(np.linalg.norm(q - p) / l * 0.9))))


def vine(path, normals, owner, step=0.075):
    """つる。owner(i) → その点が付いている部品"""
    path, i = np.array(path, float), 0
    while i < len(path) - 1:
        j = i
        while j < len(path) - 1 and owner(j + 1) == owner(i):
            j += 1
        if j - i > 1:
            put(owner(i), "Glass", tube("vine", O, path[i:j + 1], 0.0095, mats["Shiny"], srgb(0x5B4A24), nv=5))
            far, side = 0.0, 1
            for k in range(i + 1, j):
                far += np.linalg.norm(path[k] - path[k - 1])
                if far > step:
                    far, side = 0.0, -side
                    t = unit(path[k + 1] - path[k - 1])
                    leaf(owner(i), path[k], t * 0.5 + unit(np.cross(normals[k], t)) * side, normals[k], 0.078)
        i = j + 1


def window(bn, a, y, w, h, wood=False):
    """とがったアーチの窓。wood: うらの とびら"""
    n = castle.normal(a, y)
    m = facing(castle.at(a, y, 0.004) + n * 0.016, n)
    arch = [(-w, -h), (-w, h * 0.25), *((-w * math.cos(q), h * 0.25 + h * 0.85 * math.sin(q)) for q in np.linspace(0.3, math.pi - 0.3, 9)), (w, h * 0.25), (w, -h)]
    pane = outward(new_object("pane", m([(x, v, 0.014) for x, v in arch] + [(x, v, -0.05) for x, v in arch]), [tuple(range(len(arch))), tuple(range(len(arch), 2 * len(arch)))] + [(i, (i + 1) % len(arch), len(arch) + (i + 1) % len(arch), len(arch) + i) for i in range(len(arch))], mats["Shiny"], smooth=False))
    box_uv(pane, FELT_SIZE)
    put(bn, "Glass" if wood else "Lamp", paint(pane, srgb(0x9A5A2C) if wood else lambda p: mix(srgb(0xFF8A1E), srgb(0xFFE08A), clamp(0.75 - np.linalg.norm(p - m([(0, -h * 0.2, 0)])[0]) / h * 0.7))))
    put(bn, "Shiny", slab("sill", lambda v: m(np.asarray(v) + (0, -h - 0.014, 0.012)), w * 2.9, 0.026, 0.055, STONE, 0.006, seg=1))
    put(bn, "Gold", tube("frame", m, [(x, v, 0.012) for x, v in arch], 0.017 if not wood else 0.026, mats["Gold"], GOLD, nv=8, close=True))
    if wood:
        for x in (-w * 0.5, 0, w * 0.5):
            put(bn, "Shiny", tube("plank", m, [(x, -h, 0.014), (x, h * 0.9, 0.014)], 0.005, mats["Shiny"], INK, nv=5))
        put(bn, "Gold", ball("knob", m, (w * 0.7, -0.02, 0.03), 0.020, mats["Gold"], GOLD, 12, 8))
    else:
        for q in (((0, -h, 0.014), (0, h * 1.05, 0.014)), ((-w, 0, 0.014), (w, 0, 0.014))):
            put(bn, "Glass", tube("bar", m, q, 0.008, mats["Shiny"], INK, nv=5))


def pennant(bn, p, h):
    """旗ざお。旗 (Flag) は ゲーム側で付けて、はためかせる"""
    p = np.array(p, float)
    put(bn, "Gold", tube("pole", O, [p, p + (0, h, 0)], 0.011, mats["Gold"], GOLD, nv=6))
    put(bn, "Gold", ball("tip", O, p + (0, h, 0), 0.026, mats["Gold"], GOLD, 9, 6))


def crisp(o, angle=38):
    """角を くっきりさせる"""
    o.data.shade_smooth()
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_auto_smooth(angle=angle * D)
    apply_modifiers(o)
    return o


def roof(bn, c, r, y0, y1, n=20):
    """とんがり屋根。すこし反らせる"""
    rows = 6
    R_ = lambda t: r * float(np.interp(t, [0, 0.24, 0.58, 0.90, 1], [1.04, 0.74, 0.40, 0.13, 0.03]))
    prof = [(0.0, y0 - 0.005)]
    for i in range(rows):  # かわらの段。下の段に 少しかぶさる
        t0, t1 = i / rows, (i + 1) / rows
        prof += [(R_(t0) + 0.012 * (i > 0), y0 + (y1 - y0) * t0), (R_(t0) + 0.010 * (i > 0), y0 + (y1 - y0) * (t0 + 0.03)), (R_(t1) - 0.002, y0 + (y1 - y0) * t1)]
    prof.append((0.0, y1))

    def tile(p):
        t = (p[1] - y0) / (y1 - y0) * rows
        i = round(math.atan2(p[0] - c[0], p[2] - c[2]) / TAU * n)
        base = mix(TEAL, TEAL_D, 0.45 * ((i + int(t + 0.02)) % 2))
        return mix(mix(base, srgb(0x5FD0C8), 0.35 * (1 - (t + 0.02) % 1)), TEAL_D, 0.6 * ((t + 0.02) % 1 > 0.93))
    put(bn, "Shiny", crisp(paint(lathe("roof", lambda v: np.asarray(v) + c, prof, n, mats["Shiny"], TEAL, closed=True), tile), 28))
    put(bn, "Gold", tube("eaves", lambda v: np.asarray(v) + c, [(math.sin(q) * r * 1.02, y0 + 0.004, math.cos(q) * r * 1.02) for q in np.linspace(0, TAU, 24, endpoint=False)], 0.016, mats["Gold"], GOLD, nv=5, close=True))


def crack(bn, pts):
    """からの表面を走る ひび。pts: (向き 度, 高さ)"""
    pts = np.array(pts, float)
    fine = [p + (q - p) * t for p, q in zip(pts[:-1], pts[1:]) for t in (0, 0.25, 0.5, 0.75)] + [pts[-1]]
    path = [castle.at(a * D, y, 0.003) for a, y in fine]
    w = 0.030 * np.sin(np.linspace(0.35, math.pi - 0.12, len(path))) + 0.003
    lit = [castle.at(a * D, y - 0.016, 0.004) for a, y in fine]  # われ目の ふちは、欠けて白い
    put(bn, "Glass", tube("chip", O, lit, w * 0.95, mats["Shiny"], PEARL, nv=4), tube("crack", O, np.array(path) + (np.array(path) - castle.c) * (0.012, 0, 0.012), w, mats["Shiny"], srgb(0x2A0E18), nv=4))
    for a, y in pts[1:-1]:  # 石が ぬけた あな
        n = castle.normal(a * D, y)
        put(bn, "Glass", block(facing(castle.at(a * D, y, 0.004), n, (0.5, 1, 0)), 0.062, 0.046, 0.022, srgb(0x3A1824)))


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
    roof("Spire", c, 0.235, 1.885, 2.22, 20)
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
            put(bn, "Shiny", block(facing(p - d * 0.030 * size + (0, 0.036 * size, 0), d), 0.078 * size, 0.100 * size, 0.050 * size, CREAM))
    if who != "Hidden":
        lay()

    for bn, a, y, w, h in (("MidF", -40, 1.33, 0.050, 0.080), ("MidF", 40, 1.36, 0.050, 0.080), ("Spire", 8, 1.735, 0.038, 0.058), ("MidR", 120, 1.30, 0.050, 0.080), ("MidL", -120, 1.34, 0.050, 0.080), ("Base", 142, 0.86, 0.060, 0.095), ("Base", -140, 0.66, 0.060, 0.095)):
        window(bn, a * D, y, w, h)
    window("Base", math.pi, 0.47, 0.125, 0.17, wood=True)

    # 石積み。しっくいが はがれて、ところどころに 石が見える
    r = np.random.default_rng(12)
    spots = [(-118, 0.92), (118, 0.90), (-98, 0.62), (100, 0.72), (160, 0.95), (-165, 0.90), (-30, 1.46), (22, 1.22), (56, 1.48), (-52, 1.20), (95, 1.44), (-88, 1.22), (150, 1.22), (-150, 1.46), (-25, 1.66), (40, 1.70), (100, 1.68), (-100, 1.72), (175, 1.68), (-128, 0.40), (120, 0.38), (-12, 1.80)]
    for a0, y0 in spots:
        for row in range(3):
            for i in range(2 if row % 2 else 3):
                k = 0.7 + 0.3 * clamp((1.9 - y0) / 0.8)
                y = y0 + (row - 1) * 0.056 * k
                rr = max(0.12, castle.radius(a0 * D, y))
                a = a0 * D + (i - (0.5 if row % 2 else 1)) * 0.105 * k / rr
                bn = piece_of(a, y)
                q = (a / D + 180) % 360 - 180
                edge = min(abs(y - CUT1(a)), abs(y - CUT2(a))) < 0.055 or (CUT1(a) < y < CUT2(a) and min(abs(abs(q) - 60), 180 - abs(q)) < 9)
                if edge or r.random() < 0.16:
                    continue
                n = castle.normal(a, y)
                put(bn, "Shiny", block(facing(castle.at(a, y, -0.004) , n, (r.normal(0, 0.05), 1, 0)), 0.094 * k * r.uniform(0.85, 1), 0.047 * k, 0.042, mix(mix(CREAM, STONE, r.uniform(0.25, 0.85)), srgb(0xB98A8A), r.uniform(0, 0.3))))

    # つる・貝・ヒトデ・フジツボ
    for pts in ([(-72, 1.12), (-56, 1.26), (-34, 1.22), (-14, 1.26), (4, 1.20), (20, 1.30)], [(62, 1.14), (48, 1.24), (60, 1.40), (44, 1.52), (54, 1.62), (34, 1.68), (20, 1.65)], [(-150, 0.16), (-140, 0.44), (-116, 0.62), (-122, 0.86), (-100, 1.02), (-108, 1.18), (-84, 1.30), (-92, 1.48), (-70, 1.62)], [(150, 0.16), (128, 0.40), (136, 0.62), (108, 0.82), (116, 1.04), (98, 1.18), (108, 1.38)]):
        f = spline([(a, y, 0) for a, y in pts], len(pts) * 6)
        vine([castle.at(a * D, y, 0.008) for a, y, _ in f], [castle.normal(a * D, y) for a, y, _ in f], lambda i, f=f: piece_of(f[i][0] * D, f[i][1]))
    n = castle.normal(0, 1.45)
    scallop("MidF", "Gold", castle.at(0, 1.45, 0.012), n, 0.080, srgb(0xE09A20), srgb(0xFFDC78))  # 王家の もん章
    for a, y, r_, c0, c1 in ((76, 0.86, 0.062, CORAL, srgb(0xFFD2B0)), (-84, 0.78, 0.070, srgb(0xF08AA0), srgb(0xFFE8E8)), (78, 1.24, 0.045, srgb(0xF08AA0), srgb(0xFFE8E8)), (-165, 1.22, 0.055, CORAL, srgb(0xFFD2B0)), (-60, 1.74, 0.036, CORAL, srgb(0xFFD2B0))):
        scallop(piece_of(a * D, y), "Glass", castle.at(a * D, y, 0.006), castle.normal(a * D, y), r_, c0, c1, (0.3, 1, 0))
    for a, y, r_, t in ((-22, 1.40, 0.052, 0.3), (92, 0.52, 0.075, 0.1), (-104, 0.90, 0.070, 0.5), (14, 1.60 + 0.06, 0.036, 0.2), (170, 0.98, 0.060, 0.4)):
        starfish(piece_of(a * D, y), castle.at(a * D, y, 0.006), castle.normal(a * D, y), r_, CORAL if t < 0.35 else GOLD, t)
    for a, y, r_ in ((82, 0.40, 0.050), (90, 0.36, 0.034), (86, 0.48, 0.030), (-80, 0.44, 0.052), (-88, 0.38, 0.036), (-90, 0.50, 0.030), (112, 0.98, 0.036), (-128, 0.98, 0.034), (30, 1.42, 0.026), (35, 1.45, 0.019), (-48, 1.44, 0.028), (-54, 1.42, 0.020), (70, 1.46, 0.030), (-76, 1.46, 0.030), (0, 1.70, 0.022), (-8, 1.68, 0.016), (165, 0.70, 0.050), (172, 0.76, 0.034)):
        barnacle(piece_of(a * D, y), castle.at(a * D, y), castle.normal(a * D, y), r_)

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
            put(n, "Shiny", block(facing(q + d * 0.142 + (0, 1.425, 0), d), 0.062, 0.075, 0.040, CREAM))
        for j, y in enumerate((0.955, 1.010, 1.065, 1.175, 1.230)):  # 石積み
            for i in range(7):
                if (i * 3 + j * 5) % 7 < 3:
                    t = (i + 0.5 * (j % 2)) / 7 * TAU
                    d = np.array((math.sin(t), 0, math.cos(t)))
                    put(n, "Shiny", block(facing(q + d * 0.128 + (0, y, 0), d), 0.092, 0.046, 0.020, mix(CREAM, STONE, 0.3 + 0.5 * ((i * 5 + j * 3) % 7) / 7)))
        f = [(s * (0.3 + 4.6 * u), 0.76 + 0.60 * u) for u in np.linspace(0, 1, 26)]
        rad = lambda y: float(np.interp(y, [0.70, 0.88, 1.30], [0.045, 0.130, 0.132])) + 0.008
        vine([q + (math.sin(t) * rad(y), y, math.cos(t) * rad(y)) for t, y in f], [(math.sin(t), 0, math.cos(t)) for t, y in f], lambda i, n=n: n, 0.085)
        barnacle(n, q + (0, 0.86, 0.118), (0, -0.3, 1), 0.030)
        roof(n, q, 0.120, 1.43, 1.80, 14)
        pennant(n, q + (0, 1.79, 0), 0.15)
        for t in (s * 20 * D, s * 150 * D):
            d = np.array((math.sin(t), 0, math.cos(t)))
            m = facing(q + d * 0.128 + (0, 1.13, 0), d)
            put(n, "Lamp", ball("slit", m, (0, 0, 0), (0.026, 0.066, 0.012), mats["Shiny"], srgb(0xFFC23A), 10, 6))
            put(n, "Gold", tube("frame", m, [(math.sin(v) * 0.031, math.cos(v) * 0.072, 0.006) for v in np.linspace(0, TAU, 14, endpoint=False)], 0.009, mats["Gold"], GOLD, nv=5, close=True))

    # ひび (はじめは かくしておく)
    bone("CrackF", c + (0, 1.34, 0.42))
    for p in ([(6, 1.56), (-3, 1.50), (8, 1.42), (-8, 1.32), (4, 1.24), (-6, 1.15)], [(8, 1.42), (24, 1.37), (30, 1.27), (46, 1.22)], [(-8, 1.32), (-22, 1.36), (-30, 1.45), (-50, 1.50)], [(24, 1.37), (30, 1.46), (26, 1.53)]):
        crack("CrackF", p)
    # 先に くずれる所の ひび
    bone("CrackS", c + (0, 1.80, 0))
    for p in ([(-34, 1.60), (-22, 1.68), (-32, 1.76), (-16, 1.86)], [(-22, 1.68), (-6, 1.66), (4, 1.72)], [(26, 1.88), (34, 1.78), (22, 1.70), (36, 1.62)]):
        crack("CrackS", p)
    for n, s in (("L", -1), ("R", 1)):
        bone("Crack" + n, pivots["Mid" + n])
        for p in ([(74, 1.54), (86, 1.44), (76, 1.34), (92, 1.24), (84, 1.15)], [(86, 1.44), (104, 1.42), (112, 1.32), (126, 1.36)]):
            crack("Crack" + n, [(s * a, y) for a, y in p])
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
    o = thin(blend(lumps, 0.022, 5), 1300)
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
            put("Tail", "Skin", lathe("dot", lambda v, m=m: m(np.asarray(v)[:, [0, 2, 1]] * (1, -1, 1)), [(0.0, 0.013), (0.034, 0.011), (0.052, 0.004), (0.057, -0.010), (0.0, -0.012)], 11, mats["Shiny"], ROBE, closed=True))
    # パンツの つぎあて
    at = lambda u, v: on(tree, -0.115 + (u - 0.5) * 0.120 + (v - 0.5) * 0.02, 1.335 + (v - 0.5) * 0.105 - (u - 0.5) * 0.02, 0.016)
    o = new_object("patch", [at(u, v) for u in np.linspace(0, 1, 6) for v in np.linspace(0, 1, 6)], grid_faces(6, 6), mats["Shiny"])
    if sum(g(f.normal)[2] for f in o.data.polygons) < 0:
        o.data.flip_normals()
    put("Tail", "Glass", paint(o, TEAL))
    for i in range(12):
        u, v = [(i / 3 + 0.17, 0), (1, i / 3 % 1 + 0.17), (i / 3 % 1 + 0.17, 1), (0, i / 3 % 1 + 0.17)][i // 3]
        u = u % 1 if i // 3 in (0, 2) else u
        d = (0, 0.12) if i // 3 in (0, 2) else (0.12, 0)
        put("Tail", "Glass", tube("st", O, [at(u - d[0], v - d[1]) + (0, 0, 0.004), at(u, v) + (0, 0, 0.010), at(u + d[0], v + d[1]) + (0, 0, 0.004)], 0.005, mats["Shiny"], GOLD, nv=5))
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
        put("Cape", "Skin", paint(o, lambda p: (lambda k: mix(mix(srgb(0x5A0820), ROBE, k), srgb(0xE8405C), 0.35 * clamp(k * 3 - 2)))(clamp(0.5 + 0.5 * math.cos(math.atan2(p[0] - c[0], p[2] - c[2]) * 17) + 0.35 * clamp((p[1] - 0.6) / 0.4)))))
        for i in range(7):  # すその、金の ししゅう
            a = s * (17 + 8.6 * i) * D
            y = 0.425 + 0.05 * math.cos(a * 17)
            p, d = at(a, y, 0.014), np.array((math.sin(a), 0.1, math.cos(a)))
            if i % 2:
                put("Cape", "Gold", ball("dot", facing(p, d), (0, 0, 0), (0.016, 0.016, 0.006), mats["Gold"], GOLD, 8, 5))
            else:
                scallop("Cape", "Gold", p, d, 0.038, srgb(0xE09A20), srgb(0xFFDC78))
        edge = [vs[i * nv + nv - 1] for i in range(nu)] + [vs[(nu - 1) * nv + j] for j in range(nv - 2, -1, -1)]
        put("Cape", "Gold", tube("hem", O, edge, 0.021, mats["Gold"], GOLD, nv=6))
    ring = [at(a * D, 1.03, 0.01) for a in np.linspace(-76, 76, 32)]
    w = 0.066 * np.minimum(1, np.sin(np.linspace(0.12, math.pi - 0.12, 32)) * 3.2)
    put("Cape", "Skin", tube("fur", O, ring, w, mats["Shiny"], srgb(0xFFFBF2), nv=11))
    for i in range(2, 31, 2):
        d = unit((ring[i] - c) * (1, 0, 1))
        put("Cape", "Shiny", ball("spot", facing(ring[i] + unit(d + (0, 0.35 * (-1) ** i, 0)) * w[i], unit(d + (0, 0.35 * (-1) ** i, 0))), (0, 0, -0.004), (0.014, 0.027, 0.012), mats["Shiny"], INK, 6, 4))


def shell_red(p, y0, y1):
    """上は明るい えび茶、下は むらさきに しずむ。大きな まだらと、こまかい そばかす"""
    k = clamp((p[1] - y0) / (y1 - y0) + 0.22 * speckle(p, 5))
    c = mix(srgb(0x4E1024), mix(RED_D, RED, k), clamp(k * 2.2))
    c = mix(c, srgb(0xE8662C), 0.55 * clamp(speckle(p, 3.1, 7) * 2.2) * k)
    return mix(c, srgb(0xFFC08A), 0.75 * clamp((speckle(p, 16, 3) - 0.38) * 8) * k)


EYE = 0.160  # 目玉の半径 (home.js の EYE と同じ)


def make_eyes():
    """頭より高くのびる、目の柄。Stalk は付け根が原点で上へのびる。EyeCup・LidUp・LidLow は、目玉のまん中が原点"""
    n, L = 25, 0.44
    ts = np.linspace(0, 1, n)
    rad = np.interp(ts, [0, 0.15, 0.55, 0.9, 1], [0.088, 0.078, 0.062, 0.064, 0.058]) + 0.0065 * np.cos(ts * TAU * 6)
    o = tube("stalk", O, [(0, L * t, 0) for t in ts], rad, mats["Shiny"], RED, nv=13)
    put("Stalk", "Skin", paint(o, lambda p: mix(mix(srgb(0x6A1A18), RED, 0.5 + 0.5 * math.cos(p[1] / L * TAU * 6)), RED_L, 0.55 * clamp(p[1] / L))))
    # 目玉を うける 皿と、金の わ
    r = EYE
    prof = [(0.0, -r * 1.30), (0.058, -r * 1.28), (0.075, -r * 1.16), (0.100, -r * 1.02), (r * 0.76, -r * 0.84), (r * 0.70, -r * 0.76)]
    cup = lathe("cup", O, prof, 20, mats["Shiny"], RED, closed=False)
    put("EyeCup", "Skin", paint(cup, lambda p: mix(srgb(0x7C2214), RED_L, clamp((p[1] + r * 1.2) / (r * 0.9)))))
    put("EyeCup", "Gold", tube("collar", O, [(math.sin(a) * 0.080, -r * 1.22, math.cos(a) * 0.080) for a in np.linspace(0, TAU, 22, endpoint=False)], 0.020, mats["Gold"], GOLD, nv=8, close=True))
    for s in (-1, 1):  # まぶたの じく
        put("LidUp", "Gold", ball("pin", O, (s * r * 1.15, 0, 0), (0.022, 0.032, 0.032), mats["Gold"], GOLD, 12, 8))
    cap = lambda a, q, o1: r * o1 * np.array((-math.cos(a), math.sin(a) * math.sin(q), math.sin(a) * math.cos(q)))
    for bn, plates in (("LidUp", ((0, 0.27, 1.125, 19, 4), (0.22, 0.52, 1.095, 18, 4), (0.47, 0.80, 1.065, 16, 4))), ("LidLow", ((-0.02, -0.30, 1.110, 19, 4), (-0.26, -0.56, 1.080, 17, 4)))):
        for q0, q1, o1, nu, nv in plates:
            vs = [cap(math.pi * i / (nu - 1), math.pi * (q0 + (q1 - q0) * j / (nv - 1)), o1) for i in range(nu) for j in range(nv)]
            o = new_object("lid", vs, grid_faces(nu, nv), mats["Felt"])
            sol = o.modifiers.new("t", "SOLIDIFY")
            sol.thickness, sol.offset = 0.018, 0
            apply_modifiers(o)
            outward(o)
            o.data.shade_smooth()

            def color(p, q0=q0, q1=q1):
                t = clamp((math.atan2(p[1], p[2]) / math.pi - q0) / (q1 - q0))
                return mix(srgb(0xD9602C), srgb(0x6E1C1C), clamp(t * 1.25))
            put(bn, "Glass", paint(o, color))
    A = np.linspace(0.03, math.pi - 0.03, 22)
    put("LidUp", "Glass", tube("edge", O, [cap(a, 0, 1.130) for a in A], 0.0165, mats["Felt"], srgb(0x5C1420), nv=8))
    put("LidLow", "Glass", tube("edge", O, [cap(a, -0.02 * math.pi, 1.112) for a in A], 0.012, mats["Felt"], srgb(0x5C1420), nv=7))


def make_mouth(tree):
    """左右に ひらく、小さなハサミの口。おくは暗い"""
    y0 = 0.605
    vs = [on(tree, math.sin(a) * 0.118 * q, y0 + math.cos(a) * 0.070 * q, 0.006) for a in np.linspace(0, TAU, 24, endpoint=False) for q in (0.02, 0.5, 1)]
    o = new_object("mouth", vs, grid_faces(24, 3, close_u=True), mats["Felt"])
    if sum(g(f.normal)[2] for f in o.data.polygons) < 0:
        o.data.flip_normals()
    put("Head", "Shiny", paint(o, lambda p: srgb(0xC8405A) if p[1] < y0 - 0.030 else srgb(0x3A0A18)))
    put("Head", "Glass", tube("lips", O, [on(tree, math.sin(a) * 0.120, y0 + math.cos(a) * 0.072, 0.006) for a in np.linspace(0, TAU, 28, endpoint=False)], 0.016, mats["Felt"], srgb(0x6E1C1C), nv=8, close=True))
    for s, k in ((-1, "L"), (1, "R")):
        h = bone("Mand" + k, on(tree, s * 0.150, y0 + 0.030, 0.012))
        # 太い つめを 1 本ずつ。まん中で かみ合い、先は下を向く
        path = spline([h + np.array(v) for v in ((s * 0.020, -0.004, -0.010), (-s * 0.040, 0.012, 0.040), (-s * 0.100, -0.012, 0.056), (-s * 0.138, -0.082, 0.050))], 13)
        q = np.linspace(0, 1, 13)
        c = tube("mandible", O, path, np.interp(q, [0, 0.35, 0.7, 1], [0.050, 0.060, 0.044, 0.004]), mats["Shiny"], RED, nv=13, flat=0.75)
        put("Mand" + k, "Glass", paint(c, lambda p, h=h: mix(mix(RED, RED_L, 0.5), PEARL, clamp((h[1] - 0.018 - p[1]) / 0.035) * clamp((abs(p[0] - h[0]) - 0.05) / 0.03))))


def strands(bn, path, thick, c0, c1, turns=10.0, n=3):
    """よりあわせた ひげ"""
    m = len(path)
    put(bn, "Glass", tube("beard", O, path, thick * 0.92, mats["Shiny"], c0, nv=9, flat=0.8))
    for k in range(n):
        turn = np.linspace(0, turns, m) + k * TAU / n
        put(bn, "Glass", tube("strand", O, path + np.stack([0.5 * np.cos(turn), np.cos(turn), 0.8 * np.sin(turn)], 1) * (thick * 0.62)[:, None], thick * 0.55, mats["Shiny"], c1 if k else c0, nv=5))


def make_head():
    bone("Body", (0, 0.36, 0.15))
    bone("Head", (0, 0.50, 0.12))
    put("Body", "Skin", paint(thin(blend([ball("chest", O, (0, 0.40, 0.18), (0.42, 0.20, 0.40), None, (1, 1, 1), 28, 16), ball("rear", O, (0, 0.42, -0.10), (0.34, 0.18, 0.30), None, (1, 1, 1), 24, 14)], 0.026, 4), 800), lambda p: mix(RED_D, RED, 0.35 + 0.3 * speckle(p, 6))))
    lumps = [ball("dome", O, (0, 0.70, 0.30), (0.500, 0.335, 0.400), None, (1, 1, 1), 40, 26),
             ball("jaw", O, (0, 0.55, 0.40), (0.400, 0.210, 0.330), None, (1, 1, 1), 32, 18)]
    for s in (-1, 1):
        # 目の柄が出る、もり上がった穴
        lumps.append(ball("socket", O, (s * 0.205, 0.915, 0.470), (0.135, 0.085, 0.130), None, (1, 1, 1), 22, 12))
        lumps.append(ball("cheek", O, (s * 0.335, 0.62, 0.40), (0.185, 0.165, 0.205), None, (1, 1, 1), 24, 14))
        # ほおの とげ
        for y, z, l in ((0.80, 0.30, 0.13), (0.68, 0.33, 0.15), (0.56, 0.34, 0.12)):
            q = np.linspace(0, 1, 6)
            lumps.append(tube("thorn", O, [(s * (0.42 + (l + 0.05) * t), y + 0.05 * t * t, z) for t in q], 0.062 * (1 - q) ** 0.8 + 0.010, None, (1, 1, 1), nv=12))
    head = thin(blend(lumps, 0.018, 5), 5100)
    tree = bvh_of([head])

    def color(p):
        c = shell_red(p, 0.36, 0.86)
        c = mix(c, RED_L, 0.55 * clamp((0.70 - p[1]) / 0.2) * clamp((p[2] - 0.45) / 0.15) * clamp((0.34 - abs(p[0])) / 0.1))
        return mix(c, CREAM, clamp((abs(p[0]) - 0.545) / 0.045))
    put("Head", "Skin", paint(head, color))
    for s, k in ((-1, "L"), (1, "R")):
        e = bone("Eye" + k, (s * 0.205, 0.945, 0.485))
        put("Head", "Glass", tube("socket", O, [e + (math.sin(a) * 0.092, 0.040 + 0.010 * math.cos(a * 5), math.cos(a) * 0.092) for a in np.linspace(0, TAU, 30, endpoint=False)], 0.024, mats["Felt"], srgb(0x6E1C1C), nv=9, close=True))
    make_eyes()
    make_mouth(tree)
    # 金で つないだ、古い傷
    for pts in ([(-0.470, 0.760), (-0.425, 0.715), (-0.455, 0.665), (-0.405, 0.620), (-0.425, 0.565)], [(-0.425, 0.715), (-0.375, 0.725)], [(-0.405, 0.620), (-0.360, 0.600)]):
        put("Head", "Gold", tube("mend", O, [on(tree, x, y, 0.002) for x, y in spline([(x, y, 0) for x, y in pts], len(pts) * 3)[:, :2]], 0.0095, mats["Gold"], GOLD, nv=6))
    # ほおの フジツボと、ひたいの つぶ
    for x, y, r in ((0.440, 0.605, 0.034), (0.405, 0.555, 0.024), (0.470, 0.660, 0.022), (-0.350, 0.505, 0.026)):
        barnacle("Head", on(tree, x, y), on(tree, x, y, 1) - on(tree, x, y), r)
    for x, y in ((-0.035, 0.925), (0.040, 0.940), (0.005, 0.895), (-0.200, 0.835), (0.225, 0.842), (-0.255, 0.815), (0.290, 0.820)):
        put("Head", "Skin", ball("wart", O, on(tree, x, y), (0.017, 0.017, 0.012), mats["Shiny"], RED_L, 8, 6))
    # 王さまの 長いひげ。両わきへ たれて、先が くるりと上がる
    W0, W1 = srgb(0xFFF3DA), srgb(0xE3C99E)
    for s in (-1, 1):
        flat = [(-0.014, 0.768), (0.080, 0.792), (0.180, 0.770), (0.275, 0.690), (0.365, 0.625), (0.455, 0.640), (0.480, 0.715), (0.435, 0.752), (0.405, 0.715)]
        path = spline([on(tree, s * min(x, 0.44), y, 0.034) + (s * max(0, x - 0.44), 0, 0) for x, y in flat], 24)
        strands("Head", path, 0.004 + 0.052 * np.sin(np.linspace(0.45, math.pi - 0.05, 24)) ** 0.9, W0, W1, 11)
    # あごひげ。5 つの ふさを、金の わで たばねる
    r = bone("Goat", on(tree, 0, 0.485, -0.02))
    t = np.linspace(0, 1, 12)
    for x, l, w in ((-0.105, 0.24, 0.042), (0.105, 0.24, 0.042), (-0.055, 0.32, 0.050), (0.055, 0.32, 0.050), (0.0, 0.40, 0.056)):
        path = np.stack([x * (1 - 0.45 * t ** 1.5) + 0.012 * np.sin(t * 7 + x * 30), -l * t, 0.030 + 0.045 * np.sin(t * 2.4) + 0.020 * (x == 0)], 1) + r
        strands("Goat", path, w * np.interp(t, [0, 0.25, 0.7, 1], [0.7, 1.0, 0.75, 0.06]), W0, W1, 6 + 4 * abs(x), 2)
    put("Goat", "Gold", tube("ring", O, [r + (math.cos(a) * 0.092, -0.205 - 0.012 * math.sin(a), math.sin(a) * 0.062 + 0.076) for a in np.linspace(0, TAU, 24, endpoint=False)], 0.017, mats["Gold"], GOLD, nv=8, close=True))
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
    # 足もとの 毛皮のふち (なめらか) と、真珠
    put("Crown", "Glass", tube("ermine", seat, [(math.sin(a) * 0.196, -0.004, math.cos(a) * 0.196) for a in np.linspace(0, TAU, 28, endpoint=False)], 0.030, mats["Shiny"], PEARL, nv=9, close=True))
    for i in range(21):
        a = (i + 0.5) / 21 * TAU
        put("Crown", "Glass", ball("pearl", seat, (math.sin(a) * 0.207, 0.083, math.cos(a) * 0.207), 0.019, mats["Shiny"], PEARL, 8, 6))
        if i % 2:
            put("Crown", "Glass", ball("spot", seat, (math.sin(a) * 0.222, 0.004, math.cos(a) * 0.222), (0.010, 0.014, 0.010), mats["Shiny"], INK, 6, 4))
    for i in range(tips):  # とがりの間の、つる草の もよう
        a = (i + 0.5) / tips * TAU
        for w in (-1, 1):
            put("Crown", "Gold", tube("scroll", seat, [(math.sin(a + w * u) * (0.196 + 0.12 * y + 0.10 * y * y), y, math.cos(a + w * u) * (0.196 + 0.12 * y + 0.10 * y * y)) for u, y in ((0.0, 0.150), (0.12, 0.165), (0.20, 0.205), (0.17, 0.240), (0.10, 0.225))], [0.010, 0.010, 0.009, 0.008, 0.006], mats["Gold"], GOLD, nv=5))
    put("Crown", "Skin", ball("velvet", seat, (0, 0.10, 0), (0.172, 0.150, 0.172), mats["Shiny"], ROBE, 20, 9))


def make_limbs():
    def seg(name, rad, L, tip):
        n = len(rad)
        o = tube(name, O, [(0, L * i / (n - 1), 0) for i in range(n)], rad, mats["Shiny"], RED, nv=20)
        ring = lambda t: math.exp(-((t - 0.60) / 0.07) ** 2)  # 明るい わの もよう
        put(name, "Skin", paint(o, lambda p: mix(mix(srgb(0x5C1420), mix(RED, RED_L, 0.5 * clamp(1 - p[1] / L)), clamp(tip(p[1] / L) + 0.2 * speckle(p, 8))), srgb(0xF6B070), 0.6 * ring(p[1] / L + 0.04 * speckle(p, 9)))))
        for i in range(6):
            a = i / 6 * TAU
            k = rad[2] * 0.97
            put(name, "Skin", ball("wart", O, (math.sin(a) * k, L * (0.20 + 0.05 * (i % 2)), math.cos(a) * k), (0.018, 0.016, 0.018), mats["Shiny"], RED_L, 7, 5))
    seg("Thigh", [0.060, 0.098, 0.112, 0.112, 0.106, 0.112, 0.118, 0.085, 0.03], 0.40, lambda t: 1.1 - 0.5 * t)
    # 足の先は とがっている。原点は ひざ
    seg("Shin", [0.030, 0.085, 0.108, 0.106, 0.096, 0.084, 0.071, 0.055, 0.036, 0.008], 0.46, lambda t: 1.25 - 1.3 * t)
    put("Shin", "Gold", tube("anklet", O, [(math.sin(a) * 0.090, 0.225, math.cos(a) * 0.090) for a in np.linspace(0, TAU, 28, endpoint=False)], 0.018, mats["Gold"], GOLD, nv=8, close=True))
    seg("Upper", [0.050, 0.108, 0.125, 0.118, 0.106, 0.112, 0.128, 0.130, 0.090, 0.03], 0.42, lambda t: 1.1 - 0.4 * t)


def claw_color(p):
    c = mix(srgb(0x5C1420), RED, clamp(0.15 + p[1] * 2.4 + 0.25 * speckle(p, 6)))
    c = mix(c, srgb(0xE8662C), 0.6 * clamp(speckle(p, 4, 2) * 2))
    c = mix(c, srgb(0xFFC08A), 0.7 * clamp((speckle(p, 15, 3) - 0.38) * 8))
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
            put(bn + "T", "Glass", tube("tooth", O, [r - (s * (l + 0.012) * v, -0.012 * v, 0) for v in q], 0.036 * (1 - q) ** 0.75 + 0.002, mats["Shiny"], srgb(0xFFFBEF), nv=7))
    # 大きいほうの、戦いの傷と フジツボ (Knob)
    for x, y, r in ((-0.050, 0.47, 0.044), (-0.108, 0.435, 0.027), (-0.040, 0.405, 0.024), (-0.098, 0.385, 0.018)):
        for s in (-1, 1):
            hit, n, _, _ = tree.ray_cast(b((x, y, s * 2)), b((0, 0, -s)))
            if hit is not None:
                barnacle("Knob", g(hit), g(n), r)
    for x0, y0, x1, y1 in ((0.06, 0.44, 0.17, 0.52), (0.09, 0.40, 0.20, 0.47)):
        for s in (-1, 1):
            pts = [tree.ray_cast(b((x0 + (x1 - x0) * v, y0 + (y1 - y0) * v, s * 2)), b((0, 0, -s)))[0] for v in np.linspace(0, 1, 7)]
            if all(p is not None for p in pts):
                put("Knob", "Glass", tube("scar", O, [g(p) for p in pts], 0.011 * np.sin(np.linspace(0.2, math.pi - 0.2, 7)) + 0.001, mats["Shiny"], srgb(0xFFD0A8), nv=5))
    # 金の指輪と、とげ (大きいほうだけ)
    for y, r, w in ((0.070, 0.138, 0.028), (0.120, 0.170, 0.034)):
        put("Cuff", "Gold", tube("cuff", O, [(math.sin(a) * r, y, math.cos(a) * r * 0.92) for a in np.linspace(0, TAU, 20, endpoint=False)], w, mats["Gold"], GOLD, nv=8, close=True))
    for z in (-1, 1):
        put("Cuff", "Leather", ball("gem", O, (0, 0.115, z * 0.185), (0.042, 0.042, 0.022), mats["Shiny"], srgb(0x18B0B4), 12, 6))
    i = 10
    t = unit(path[i + 1] - path[i - 1])
    x = np.cross(t, (0, 0, 1.0))
    for off in (-0.028, 0.028):
        put("Cuff", "Gold", tube("ring", O, [path[i] + t * off + (x * math.cos(a) + np.array((0, 0, math.sin(a)))) * 0.119 for a in np.linspace(0, TAU, 18, endpoint=False)], 0.024, mats["Gold"], GOLD, nv=7, close=True))
    for dx, dy, l in ((1.0, -0.25, 0.150), (1.0, 0.15, 0.170), (1.0, 0.55, 0.150)):
        d = unit(np.array((dx, dy, 0.0)))
        hit, n, _, _ = tree.ray_cast(b(np.array((0.02, 0.32, 0)) + d * 1.0), b(-d))
        q = np.linspace(0, 1, 7)
        r = g(hit) - d * 0.03
        put("Cuff", "Gold", tube("horn", O, [r + d * (l + 0.03) * v + (0, 0.035 * v * v, 0) for v in q], 0.058 * (1 - q) ** 0.8 + 0.003, mats["Gold"], GOLD, nv=10))


def make_bits():
    """はためく旗 (+y が先) と、くずれ落ちる石"""
    nu, nv, L = 9, 5, 0.30
    vs = []
    for i in range(nu):
        u = i / (nu - 1)
        for j in range(nv):
            v = j / (nv - 1) * 2 - 1
            vs.append((v * (0.085 - 0.022 * u), L * u * (1 - 0.30 * (1 - abs(v)) * u), 0))
    o = new_object("flag", vs, grid_faces(nu, nv), mats["Shiny"])
    sol = o.modifiers.new("t", "SOLIDIFY")
    sol.thickness, sol.offset = 0.012, 0
    apply_modifiers(o)
    outward(o)
    put("Flag", "Satin", paint(o, lambda p: mix(ROBE, srgb(0xE8405C), clamp(p[1] / L)) if abs(p[0]) < 0.058 or p[1] > L * 0.92 else GOLD))
    for s in (-1, 1):
        ring = [(math.sin(i * math.pi / 5) * (0.040 if i % 2 == 0 else 0.018), 0.105 + math.cos(i * math.pi / 5) * (0.040 if i % 2 == 0 else 0.018), s * 0.008) for i in range(10)]
        o = new_object("mark", ring + [(0, 0.105, s * 0.016)], [(i, (i + 1) % 10, 10) for i in range(10)], mats["Shiny"])
        if sum(g(f.normal)[2] for f in o.data.polygons) * s < 0:
            o.data.flip_normals()
        put("Flag", "Satin", paint(o, GOLD))
    r = np.random.default_rng(3)
    o = slab("rubble", O, 0.110, 0.075, 0.080, CREAM, 0.018, seg=1)
    put("Rubble", "Shiny", reshape(o, lambda p: p * (1 + 0.25 * speckle(p, 14)) + (0.10 * p[1], 0, 0)))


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
            put(bn, kind, tube("horn", O, [p + d * ((l * k + 0.04) * v - 0.04) + (0, 0.03 * v * v, 0) for v in q], w * k * (1 - q) ** 0.8 + 0.002, mats["Shiny"], c or srgb(0xFF9A5A), nv=5))


def make_drops():
    """道に出す物。大きさはゲームの当たりに合わせてある"""
    few = (0, 0.12, 0.27, 0.29, 0.57, 0.59, 0.80, 0.95)
    # とげとげの貝がらの列 (高さ 0.95)
    for x, z, k, teal in ((-0.66, 0.02, 0.86, 0), (0.0, 0.06, 1.0, 1), (0.66, 0.0, 0.86, 0)):
        s = Spiral((x, -0.02, z), [(0.0, 0.16 * k), (0.07 * k, 0.29 * k), (0.24 * k, 0.335 * k), (0.42 * k, 0.27 * k), (0.66 * k, 0.15 * k), (0.86 * k, 0.05 * k), (0.95 * k, 0.0)], [0.0, 0.42 * k, 0.66 * k, 0.82 * k, 0.95 * k], 0.20, rows=few)
        if teal:
            s.color = lambda a, y, s=s: srgb(0xF2643C) if 0.28 < s.frac(a, y) < 0.58 else CREAM
        put("Spikes", "Shiny", s.patch(0, 360, lambda a: 0.0, lambda a, k=k: 0.95 * k, 15))
        horns("Spikes", s, (-0.35, 2.4), 0.31, 0.13, 0.046, c=srgb(0xFFC44A), kind="Gold", rise=0.55)

    # 砂から つき出た、とがった巻き貝の柱 (高さ 3.7)
    s = Spiral((0, 0, 0), [(-0.05, 0.84), (0.30, 0.85), (0.9, 0.80), (1.6, 0.70), (2.3, 0.56), (3.0, 0.37), (3.5, 0.16), (3.75, 0.0)], [-0.05, 0.78, 1.45, 2.02, 2.50, 2.90, 3.25, 3.52, 3.75], 0.20, rows=few)
    put("Pillar", "Shiny", s.patch(0, 360, lambda a: -0.05, lambda a: 3.75, 20))
    horns("Pillar", s, (0.05, 6.2), 0.58, 0.24, 0.095, kind="Gold", c=GOLD, rise=0.5)
    # 根もとの さんご
    r = np.random.default_rng(5)
    for a, h in ((-50, 0.95), (35, 0.75), (75, 1.05), (-95, 0.70)):
        d = np.array((math.sin(a * D), 0, math.cos(a * D)))
        root = d * 0.79
        side = np.array((d[2], 0, -d[0]))
        trunk = spline([root + (0, -0.05, 0), root + d * 0.10 + (0, h * 0.5, 0), root + d * 0.13 + (0, h, 0)], 10)
        c = srgb(0xF2643C)
        put("Pillar", "Skin", tube("coral", O, trunk, np.linspace(0.085, 0.050, 10), mats["Shiny"], c, nv=6), ball("end", O, trunk[-1], 0.058, mats["Shiny"], RED_L, 9, 5))
        for i, w in ((3, 1), (5, -1)):
            e = trunk[i] + side * w * 0.20 + (0, h * r.uniform(0.28, 0.40), 0)
            put("Pillar", "Skin", tube("twig", O, spline([trunk[i], trunk[i] + side * w * 0.15 + (0, h * 0.10, 0), e], 8), np.linspace(0.060, 0.044, 8), mats["Shiny"], c, nv=5), ball("end", O, e, 0.050, mats["Shiny"], RED_L, 9, 5))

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
make_bits()
make_mini()
make_drops()
for (_, kind), objs in parts.items():
    if kind != "Felt":  # 絵を貼らない材質に UV は いらない
        for o in objs:
            while o.data.uv_layers:
                o.data.uv_layers.remove(o.data.uv_layers[0])
finish({"Head": ("Head", "Crown"), "Goat": ("Goat", "Head"), "MandL": ("MandL", "Head"), "MandR": ("MandR", "Head"), "Crown": ("Crown", "Head"), "Body": ("Body", "Head")})
