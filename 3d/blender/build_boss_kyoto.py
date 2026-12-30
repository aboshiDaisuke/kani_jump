"""きゅうびの キツネ (京都のボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_kyoto.py -- src/models/boss_kyoto.glb

お面のような つるんとした顔に、朱の狩衣と紺のはかま。しっぽ (Tail) は まっすぐな 1 本だけ作り、ゲーム側で 9 本に増やして曲げる。
Tail・Flame と、道に出す Mini・MiniLeg・MiniTail・Lantern は、原点を付け根にして置く (骨ではない)。
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_kit import *  # noqa: E402,F403
from boss_kit import mats  # noqa: E402

WHITE, YELLOW, RED = srgb(0xFFF6E6), srgb(0xF5A623), srgb(0xD92B1E)
NAVY, GOLD, BLACK = srgb(0x25356B), srgb(0xFFC44A), srgb(0x1B1822)
AMBER, RED_D = srgb(0xD97F10), srgb(0xA31A14)
CREAM, RUST, PINK = srgb(0xFFE6B8), srgb(0x9A4A0E), srgb(0xF58C78)
mix = lambda a, c, t: tuple(np.array(a) * (1 - t) + np.array(c) * t)
clamp = lambda v: min(1.0, max(0.0, v))
TURN = np.linspace(0, 2 * math.pi, 49)[:-1]


def sheet(vs, nu, nv, color, center):
    """面にはりつく うすい 1 枚。center から見て外を向く"""
    o = outward(new_object("sheet", vs, grid_faces(nu, nv), mats["Shiny"]))
    if sum(float(np.dot(g(f.normal), g(f.center) - center)) for f in o.data.polygons) < 0:
        o.data.flip_normals()
    o.data.shade_smooth()
    box_uv(o, FELT_SIZE)
    return paint(o, color)


def stroke(bn, tree, pts, width, color, center, n=16, nv=5, out=0.006, kind="Shiny"):
    """正面から見た線にそって、筆で書いたような もようを はる。width: 線の半分の太さ (点ごと)"""
    path = spline([(*p, 0) for p in pts], n)[:, :2]
    d = unit(np.gradient(path, axis=0))
    w = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(width)), width) + 0.001
    vs = []
    for i in range(n):
        for v in np.linspace(-1, 1, nv):
            q = path[i] + np.array((-d[i][1], d[i][0])) * w[i] * v
            vs.append(on(tree, q[0], q[1], out * (1 - 0.75 * v * v)))
    return put(bn, kind, sheet(vs, n, nv, color, center))


def soften(fn, r=0.010):
    """色の さかい目を ならす"""
    k = np.arange(10)
    z = (k + 0.5) / 5 - 1
    around = np.stack([np.cos(k * 2.4) * np.sqrt(1 - z * z), np.sin(k * 2.4) * np.sqrt(1 - z * z), z], 1) * r
    return lambda p: tuple(np.mean([fn(p + q) for q in around], 0))


def ribbon(bn, kind, pts, normals, width, color, nv=2):
    """面にそった、うすい帯。pts: 通る点、normals: 面の向き、width: 半分の幅 (点ごと)"""
    pts, normals = np.array(pts, float), np.array(normals, float)
    side = unit(np.cross(np.gradient(pts, axis=0), normals))
    w = np.broadcast_to(width, (len(pts),))
    vs = [p + q * r * v for p, q, r in zip(pts, side, w) for v in np.linspace(-1, 1, nv)]
    o = new_object("ribbon", vs, grid_faces(len(pts), nv), mats["Shiny"])
    if sum(float(np.dot(g(f.normal), normals.mean(0) if len(pts) < 24 else normals[min(len(pts) - 1, f.index // (nv - 1))])) for f in o.data.polygons) < 0:
        o.data.flip_normals()
    box_uv(o, FELT_SIZE)
    return put(bn, kind, paint(o, color))


def tassel(bn, p, size, color, cap=GOLD):
    """ふさ。p から下へたれる"""
    p = np.array(p, float)
    put(bn, "Gold", ball("cap", O, p - (0, 0.016 * size, 0), 0.024 * size, mats["Gold"], cap, 12, 8))
    o = lathe("tassel", O, [(0.0, 0.0), (0.020, -0.004), (0.026, -0.040), (0.036, -0.115), (0.030, -0.128), (0.0, -0.118)], 20, mats["Shiny"], color, closed=True)
    paint(o, lambda q: mix(color, tuple(np.array(color) * 0.45), 0.5 + 0.5 * math.cos(10 * math.atan2(q[0], q[2]))))
    put(bn, "Skin", reshape(o, lambda q: q * size + p - (0, 0.026 * size, 0)))


def make_eyes(tree, x=0.222, y=1.445, r=0.142):
    """紅をさした切れ長の目。上まぶたは 目じりが はね上がり、下まぶたも上がって、細く見える。まゆは 公家の丸まゆ"""
    for s, k in ((-1, "L"), (1, "R")):
        e = on(tree, s * x, y) * (1, 0, 1) + (0, y, -r * 0.30)
        bone("Lid" + k, e)
        bone("Low" + k, e)
        c = bone("Brow" + k, e + (0, r * 1.30, r * 0.2))
        for name, way, big, nv in (("Lid", 1, 1.075, 13), ("Low", -1, 1.055, 8)):
            nu = 28
            vs = []
            for i in range(nu):
                for j in range(nv):
                    a, q = math.pi * i / (nu - 1), way * math.pi * 0.62 * j / (nv - 1)
                    vs.append(e + r * big * np.array((-math.cos(a), math.sin(a) * math.sin(q), math.sin(a) * math.cos(q))))
            o = new_object("lid", vs, grid_faces(nu, nv), mats["Shiny"])
            t = o.modifiers.new("t", "SOLIDIFY")
            t.thickness, t.offset = 0.016, 0
            apply_modifiers(o)
            outward(o)
            o.data.shade_smooth()
            box_uv(o, FELT_SIZE)
            # 紅は、まつげの きわが こく、上へ ぼける
            put(name + k, "Shiny", paint(o, (lambda p: mix(RED_D, mix(RED, PINK, clamp((p[1] - e[1]) / r - 0.62)), clamp((p[1] - e[1]) / r * 2.6))) if way > 0 else (lambda p: mix(RED, WHITE, clamp((e[1] - p[1]) / r * 3.0 - 0.10)))))
        ang = np.linspace(0.04, math.pi - 0.50, 20)
        line = [e + r * 1.09 * np.array((-s * math.cos(a), 0, math.sin(a))) for a in ang]
        wing = [e + r * np.array((s * 1.18, 0.07, 0.44)), e + r * np.array((s * 1.44, 0.24, 0.30)), e + r * np.array((s * 1.66, 0.50, 0.12))]
        path = spline(line[::3] + wing, 34)
        put("Lid" + k, "Shiny", tube("lash", O, path, np.interp(np.linspace(0, 1, 34), [0, 0.15, 0.6, 0.78, 1], [0.008, 0.017, 0.021, 0.020, 0.001]), mats["Shiny"], BLACK, nv=8))
        put("Lid" + k, "Gold", tube("line", O, [e + r * 1.092 * np.array((-math.cos(a), math.sin(a) * math.sin(0.78), math.sin(a) * math.cos(0.78))) for a in np.linspace(0.35, math.pi - 0.35, 18)], 0.0055, mats["Gold"], GOLD, nv=5))
        put("Low" + k, "Shiny", tube("lash", O, [e + r * 1.065 * np.array((-math.cos(a), 0, math.sin(a))) for a in np.linspace(0.05, math.pi - 0.05, 20)], 0.0105 * np.sin(np.linspace(0.12, math.pi - 0.12, 20)) ** 0.5, mats["Shiny"], BLACK, nv=6))
        z = lambda dx: on(tree, c[0] + dx, c[1])[2] - c[2]
        path = spline([c + (-s * 0.105, 0.012, max(0.05, z(-s * 0.105) + 0.018)), c + (-s * 0.020, 0.034, max(0.05, z(-s * 0.02) + 0.020)), c + (s * 0.090, 0.032, z(s * 0.09) + 0.012)], 14)
        put("Brow" + k, "Shiny", tube("brow", O, path, 0.053 * np.sin(np.linspace(0.25, 2.98, 14)) ** 0.7 + 0.001, mats["Shiny"], BLACK, nv=16, flat=0.36, up=(0, 0, 1)))


# --- 顔 ---------------------------------------------------------------------

HC = np.array((0, 1.36, 0.0))


def make_head():
    bone("Body", (0, 0.50, 0))
    bone("Head", (0, 1.05, 0))
    t = np.linspace(0, 1, 9)
    lumps = [ball("skull", O, (0, 1.42, -0.02), (0.480, 0.375, 0.375), None, WHITE, 36, 24),
             ball("jaw", O, (0, 1.22, 0.10), (0.350, 0.185, 0.290), None, WHITE, 28, 18),
             ball("chin", O, (0, 1.145, 0.46), (0.098, 0.066, 0.150), None, WHITE, 20, 14),
             tube("muzzle", O, [(0, 1.300 - 0.045 * q, 0.10 + 0.54 * q) for q in t], np.interp(t, [0, 0.35, 0.8, 1], [0.315, 0.235, 0.138, 0.100]), None, WHITE, nv=24, flat=0.92, up=(0, 1, 0)),
             ball("tip", O, (0, 1.255, 0.640), (0.098, 0.090, 0.060), None, WHITE, 20, 12)]
    for s in (-1, 1):
        # 横へ とがった ほお
        lumps.append(tube("cheek", O, [(s * (0.26 + 0.40 * q), 1.285 - 0.020 * q + 0.05 * q * q, 0.10 - 0.10 * q) for q in t], 0.225 * (1 - t) ** 0.75 + 0.016, None, WHITE, nv=18, flat=0.85, up=(0, 0, 1)))
        for x1, y0, y1, w in ((0.300, 1.225, 1.150, 0.150), (0.315, 1.380, 1.415, 0.130)):  # ほおの毛の束
            lumps.append(tube("lock", O, [(s * (0.24 + x1 * q), y0 + (y1 - y0) * q * q, 0.06 - 0.13 * q) for q in t], w * (1 - t) ** 0.8 + 0.010, None, WHITE, nv=14, flat=0.8, up=(0, 0, 1)))
        root, tip = np.array((s * 0.315, 1.60, -0.05)), np.array((s * 0.475, 2.125, -0.03))
        lumps.append(tube("ear", O, [root + (tip - root) * q + (s * 0.035 * math.sin(q * math.pi), 0, 0) for q in t], 0.172 * (1 - t) ** 0.62 + 0.024, None, WHITE, nv=20, flat=0.46, up=(0, 0, 1)))
    head = thin(blend(lumps, 0.0155, 16), 7400)
    tree = bvh_of([head])

    def coat(p):
        x, y, z = abs(p[0]), p[1], p[2]
        jag = 0.045 * (abs((y * 7.5 + 0.2) % 1 - 0.5) * 2 - 0.5) * clamp((1.62 - y) * 8)  # 毛の束の、ぎざぎざ
        if z < 0.070 - 0.30 * max(0, x - 0.36) + (0.10 if y > 1.62 else 0) - 0.55 * max(0, 1.24 - y) + jag:
            c = mix(YELLOW, AMBER, 0.75 * clamp(0.5 - z * 2.0) * clamp(1.3 - abs(y - 1.4) * 2))
            return mix(c, srgb(0x3A1A10), clamp((y - 1.915 - 0.02 * math.sin(p[0] * 90)) / 0.09)) if y > 1.75 else c
        blush = 0.42 * math.exp(-((x - 0.345) / 0.085) ** 2 - ((y - 1.300) / 0.070) ** 2)
        edge = 0.55 * clamp(1 - (z - 0.07) / 0.13)
        return mix(mix(WHITE, CREAM, edge), PINK, blush)
    put("Head", "Skin", paint(head, soften(coat)))

    make_eyes(tree)
    S = lambda pts, w, c=RED, out=0.006, **k: stroke("Head", tree, pts, w, c, HC, out=out, **k)
    for s in (-1, 1):
        # 目じりから はね上がる くまどりと、目の下の ふちどり
        S([(s * 0.330, 1.405), (s * 0.405, 1.470), (s * 0.440, 1.560)], [0.010, 0.032, 0.033, 0.026, 0.014, 0.0])
        S([(s * 0.100, 1.335), (s * 0.215, 1.285), (s * 0.330, 1.330), (s * 0.392, 1.400)], [0.0, 0.020, 0.022, 0.0], n=22)
        # ほおの ひげもよう
        S([(s * 0.375, 1.300), (s * 0.470, 1.312), (s * 0.560, 1.338)], [0.0, 0.017, 0.019, 0.015, 0.008, 0.0])
        S([(s * 0.350, 1.232), (s * 0.440, 1.235), (s * 0.525, 1.258)], [0.0, 0.017, 0.019, 0.015, 0.008, 0.0])
        # 耳の内がわ
        S([(s * 0.345, 1.700), (s * 0.420, 1.830), (s * 0.462, 1.985)], [0.0, 0.045, 0.064, 0.074, 0.076, 0.070, 0.058, 0.044, 0.028, 0.0], out=0.007, nv=7, n=24)
        for k, (x0, lean) in enumerate(((0.352, 0.050), (0.378, 0.055), (0.402, 0.045))):  # 耳の中の毛
            S([(s * x0, 1.680 - 0.004 * k), (s * (x0 + lean * 0.4), 1.745), (s * (x0 + lean), 1.830 + 0.025 * (k == 1))], [0.004, 0.017, 0.013, 0.0], CREAM, 0.012, n=9, nv=3)
        # 紅に そえた金の線と、目の下の金の つぶ
        S([(s * 0.120, 1.318), (s * 0.215, 1.262), (s * 0.345, 1.305)], [0.0, 0.006, 0.006, 0.0], GOLD, 0.007, n=16, nv=3, kind="Gold")
        S([(s * 0.365, 1.430), (s * 0.440, 1.492), (s * 0.478, 1.590)], [0.0, 0.006, 0.006, 0.0], GOLD, 0.007, n=14, nv=3, kind="Gold")
        for x, y, q in ((0.255, 1.232, 0.0125), (0.300, 1.246, 0.0105), (0.338, 1.266, 0.0085)):
            put("Head", "Gold", ball("dot", O, on(tree, s * x, y, 0.002), q, mats["Gold"], GOLD, 10, 6))
    # ひたいの、ほのおの もよう
    S([(0, 1.500), (0, 1.560), (0, 1.660)], [0.0, 0.032, 0.0], n=18)
    for s in (-1, 1):
        S([(s * 0.030, 1.495), (s * 0.068, 1.555), (s * 0.070, 1.625)], [0.0, 0.021, 0.0])
        S([(s * 0.014, 1.480), (s * 0.052, 1.482), (s * 0.098, 1.530), (s * 0.104, 1.590)], [0.0, 0.0065, 0.0065, 0.0], GOLD, 0.007, n=14, nv=3, kind="Gold")

    put("Head", "Shiny", ball("nose", O, on(tree, 0, 1.302) + (0, 0.004, 0.006), (0.056, 0.040, 0.038), mats["Shiny"], BLACK, 24, 14))
    for s in (-1, 1):  # 鼻のあなと、ひげの ねもとの点
        put("Head", "Shiny", ball("hole", O, on(tree, s * 0.024, 1.292) + (0, 0.004, 0.032), (0.012, 0.008, 0.008), mats["Shiny"], srgb(0x4A4450), 10, 6))
        for x, y in ((0.090, 1.275), (0.118, 1.292), (0.112, 1.258)):
            put("Head", "Shiny", ball("dot", O, on(tree, s * x, y), 0.0065, mats["Shiny"], BLACK, 8, 5))
    make_mouth(tree)
    make_hat(tree)
    # 耳かざり: 金の輪と、赤いふさ
    p = np.array((0.535, 1.800, -0.030))
    put("Head", "Gold", tube("ring", O, [p + (math.sin(a) * 0.030, math.cos(a) * 0.036, math.sin(a) * 0.022) for a in TURN[::3]], 0.0095, mats["Gold"], GOLD, nv=7, close=True))
    p = bone("Tas", p - (0, 0.036, 0))
    put("Tas", "Gold", ball("bead", O, p - (0, 0.022, 0), 0.024, mats["Gold"], GOLD, 12, 8))
    tassel("Tas", p - (0, 0.042, 0), 1.15, RED)


def make_mouth(tree):
    """長い鼻先に そって、ほおまで さけた ニヤリの口"""
    axis = np.array((0, 0, 0.16))

    def hit(a, y, out=0.0):
        d = np.array((math.sin(a), 0, math.cos(a)))
        h, n, _, _ = tree.ray_cast(b(axis + (0, y, 0) + d * 2), b(-d))
        return g(h) + g(n) * out
    ang = np.linspace(-1.36, 1.36, 121)
    base = np.array([hit(a, 1.200) for a in ang])
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(base, axis=0), axis=1))])
    at = lambda u: float(np.interp((u + 1) / 2 * arc[-1], arc, ang))
    top = lambda u: 1.200 + 0.095 * abs(u) ** 2.0
    low = lambda u: top(u) - (0.056 + 0.050 * math.sin(math.pi * min(1, abs(u) * 1.2)) ** 2) * max(0.0, 1 - abs(u) ** 3.0) ** 0.8
    us, rows = np.linspace(-1, 1, 81), np.linspace(-0.6, 1, 9)  # 0 = 下くちびる、1 = 上くちびる、マイナスは きばの分
    grid = np.array([[hit(at(u), low(u) + (top(u) - low(u)) * v) for v in rows] for u in us])
    for _ in range(14):  # 面のでこぼこを ならす。鼻先とほおの さかいで 折れないように
        grid[1:-1] = (grid[:-2] + grid[1:-1] * 2 + grid[2:]) / 4
    grid = (grid + grid[::-1] * (-1, 1, 1)) / 2
    face = unit(np.cross(np.gradient(grid, axis=0), np.gradient(grid, axis=1)))
    face[(face * (grid - (0, 1.2, 0.1))).sum(2) < 0] *= -1

    def P(u, v, out):
        i, j = (u + 1) / 2 * 80, (v + 0.6) / 1.6 * 8
        a, c = min(79, max(0, int(i))), min(7, max(0, int(j)))
        x, y = i - a, j - c
        f = lambda q: (q[a, c] * (1 - x) + q[a + 1, c] * x) * (1 - y) + (q[a, c + 1] * (1 - x) + q[a + 1, c + 1] * x) * y
        return f(grid) + unit(f(face)) * out
    uu = np.linspace(-1, 1, 41)
    put("Head", "Shiny", sheet([P(u, v, 0.010) for u in uu for v in np.linspace(0, 1, 4)], 41, 4, srgb(0x5A0C1C), np.array((0, 1.2, 0.2))))
    ring = [P(u, 1, 0.012) for u in uu] + [P(u, 0, 0.012) for u in uu[::-1][1:-1]]
    put("Head", "Shiny", tube("lips", O, ring, 0.0125, mats["Shiny"], BLACK, nv=7, close=True))
    n = 11
    for i in range(n):
        u = -0.70 + 1.40 * i / (n - 1)
        big = i in (2, 8)  # きば
        w = 0.062
        a, c, tip = P(u - w, 1, 0.016), P(u + w, 1, 0.016), P(u, -0.12 if big else 0.34, 0.046 if big else 0.026)
        mid, k = (a + c) / 2, np.linspace(0, 1, 7)
        put("Head", "Shiny", tube("tooth", O, [mid + (tip - mid) * q for q in np.linspace(0.0, 1, 7)], np.linalg.norm(c - a) / 2 * (1 - k ** 1.6) ** 0.9 + 0.002, mats["Shiny"], srgb(0xFFFDF4), nv=10, flat=0.42, up=tuple(P(u, 0.7, 1) - P(u, 0.7, 0))))


def jewel(bn, m):
    """金の紋 (ほうじゅ)"""
    put(bn, "Gold", tube("ring", m, [(math.sin(a) * 0.060, math.cos(a) * 0.060, 0.002) for a in TURN[::2]], 0.008, mats["Gold"], GOLD, nv=6, close=True))
    put(bn, "Gold", tube("drop", m, [(0, -0.036, 0.0), (0, -0.022, 0.002), (0, 0.0, 0.002), (0, 0.022, 0.002), (0, 0.044, 0.0)], [0.006, 0.027, 0.029, 0.014, 0.001], mats["Gold"], GOLD, nv=12, flat=0.4))


def make_hat(tree):
    """かたむけて かぶった、小さな えぼし"""
    bone("Hat", (0.015, 1.735, 0.045))
    seat = Seat((0.015, 1.735, 0.045), back=8, roll=-7)
    prof = spline([(0.150, 0.0), (0.150, 0.05), (0.146, 0.15), (0.140, 0.25), (0.112, 0.335), (0.050, 0.372), (0.0, 0.376)], 17)
    prof[:, 0] = np.maximum(prof[:, 0], 0)
    hat = lathe("hat", O, np.vstack([[(0.0, 0.0)], prof]), 48, mats["Shiny"], BLACK, closed=True)
    crush = lambda p: 1 + 0.045 * clamp((p[1] - 0.05) / 0.08) * clamp((0.37 - p[1]) / 0.06) * (abs((math.atan2(p[0], p[2]) * 5 / math.pi + 7 * p[1]) % 2 - 1) + abs((math.atan2(p[0], p[2]) * 5 / math.pi - 7 * p[1]) % 2 - 1) - 1)  # えぼしの さびじわ
    reshape(hat, lambda p: p * (crush(p), 1, crush(p)))
    reshape(hat, lambda p: np.array((p[0], p[1] - 0.05 * clamp(p[1] / 0.3) * p[2] / 0.15 * 0.6, p[2] * 0.80 - 0.10 * clamp(p[1] - 0.20) * 2)))
    for v, p in zip(hat.data.vertices, seat([g(v.co) for v in hat.data.vertices])):
        v.co = b(p)
    put("Hat", "Leather", hat)
    put("Hat", "Gold", tube("band", seat, [(math.sin(a) * 0.156, 0.030, math.cos(a) * 0.126) for a in TURN], 0.020, mats["Gold"], GOLD, nv=10, close=True))
    jewel("Hat", lambda v: seat(np.asarray(v, float) * 1.35 + (0, 0.165, 0.112)))


# --- 着物 -------------------------------------------------------------------

def make_robe():
    prof = spline([(0.150, 1.075), (0.235, 1.045), (0.325, 0.960), (0.350, 0.850), (0.360, 0.740), (0.385, 0.640), (0.440, 0.520), (0.500, 0.415)], 24)
    inner = [(0.470, 0.412), (0.400, 0.520), (0.0, 0.560)]

    def fold(p):
        a = math.atan2(p[0], p[2])
        k = 0.044 * clamp((0.66 - p[1]) / 0.2) * (math.cos(12 * a) + 0.35 * math.cos(7 * a + 1))  # すその ひだ
        k += 0.020 * math.exp(-((p[1] - 0.785) / 0.045) ** 2) * (1 + math.cos(13 * a + 0.6 * math.sin(3 * a)))  # おびの上の たるみ
        k += 0.014 * math.exp(-((p[1] - 0.90) / 0.07) ** 2) * math.sin(5 * a + 26 * p[1])
        return np.array((p[0] * (1 + k), p[1], p[2] * 0.84 * (1 + k)))
    robe = reshape(lathe("robe", O, np.vstack([[(0.0, 1.08)], prof, inner]), 72, mats["Shiny"], RED, closed=True), fold)
    paint(robe, lambda p: mix(mix(RED, RED_D, 0.75 * clamp((0.60 - p[1]) / 0.20)), RED_D, clamp(0.55 - (math.hypot(p[0], p[2] / 0.84) - 0.36) * 9) * 0.5 * clamp((0.66 - p[1]) / 0.1)))
    put("Body", "Skin", robe)
    # 下に重ねた、白と金の着物。すそだけ のぞく
    for y, r, c in ((0.392, 0.478, GOLD), (0.366, 0.466, WHITE)):
        put("Body", "Skin", reshape(lathe("layer", O, [(0.36, y + 0.10), (r - 0.022, y + 0.045), (r, y), (r - 0.012, y - 0.008), (r - 0.05, y + 0.02), (0.36, y + 0.09)], 72, mats["Shiny"], c, closed=True), fold))
    tree = bvh_of([robe])
    C = np.array((0, 0.75, 0))

    def hoop(y, r, color, kind, lift=0.0, flat=1.0, bn="Body"):
        ring = []
        for a in np.linspace(0, 2 * math.pi, 60, endpoint=False):
            d = np.array((math.sin(a), 0, math.cos(a)))
            ring.append(g(tree.ray_cast(b(d * 3 + (0, y, 0)), b(-d))[0]) + d * lift)
        return put(bn, kind, tube("hoop", O, ring, r, mats["Shiny"], color, nv=7, close=True, flat=flat, up=(0, 1, 0)))
    hoop(0.422, 0.022, NAVY, "Skin")
    hoop(0.462, 0.0075, GOLD, "Gold", 0.002)
    def skirt(a, y, out):
        """まわりから見た、着物の表面の点と向き。a: 正面からの角 (rad)"""
        d = np.array((math.sin(a), 0, math.cos(a)))
        return g(tree.ray_cast(b(d * 3 + (0, y, 0)), b(-d))[0]) + d * out, d
    # おび: ひし形をちらした紺の帯と、金の組みひも
    rows = [(0.630, 0.004), (0.638, 0.024), (0.664, 0.034), (0.690, 0.036), (0.716, 0.034), (0.742, 0.024), (0.750, 0.004)]
    belt = [np.mean([skirt(a + q, 0.690, 0.0)[0] for q in (-0.12, 0, 0.12)], 0) * (1, 0, 1) for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)]
    vs = [p + unit(p) * k + (0, y, 0) for p in belt for y, k in rows]
    o = outward(new_object("obi", vs, grid_faces(64, 7, close_u=True), mats["Shiny"]))
    if sum(float(np.dot(g(f.normal), g(f.center) * (1, 0, 1))) for f in o.data.polygons) < 0:
        o.data.flip_normals()
    box_uv(o, FELT_SIZE)
    put("Body", "Skin", paint(o, lambda p: mix(NAVY, srgb(0x0F1840), clamp(abs(p[1] - 0.690) / 0.05 - 0.45))))
    for y in (0.643, 0.737):
        put("Body", "Gold", tube("edge", O, [p + unit(p) * 0.029 + (0, y, 0) for p in belt], 0.0065, mats["Gold"], GOLD, nv=4, close=True))
    for z in (-1, 1):  # より合わせた 組みひも
        put("Body", "Gold", tube("braid", O, [p + unit(p) * (0.043 + 0.006 * z * math.cos(i * math.pi / 2)) + (0, 0.690 + 0.006 * z * math.sin(i * math.pi / 2), 0) for i, p in enumerate(belt)], 0.0105, mats["Gold"], GOLD, nv=6, close=True))
    for i in range(0, 64, 2):
        for y in (0.666, 0.714):
            p, d = belt[i] + unit(belt[i]) * 0.036 + (0, y, 0), unit(belt[i])
            x = np.array((d[2], 0, -d[0]))
            put("Body", "Gold", paint(outward(new_object("lozenge", [p + x * 0.013, p + (0, 0.010, 0), p - x * 0.013, p - (0, 0.010, 0), p + d * 0.006, p - d * 0.006], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)], mats["Gold"], uv=[(0, 0)] * 6)), GOLD))
    # すその 青海波 (せいがいは)
    many = 22
    for row in range(2):
        for i in range(many):
            a0, y0 = (i + 0.5 * row) / many * 2 * math.pi, 0.482 + 0.040 * row
            for r in (0.062, 0.036):
                q = [skirt(a0 + math.cos(t) * r / 0.46, y0 + math.sin(t) * r * 0.92, 0.0055) for t in np.linspace(0.12, math.pi - 0.12, 9)]
                ribbon("Body", "Gold", [v[0] for v in q], [v[1] for v in q], 0.0042, GOLD)
    # 背中の 大きな紋
    k = g(tree.ray_cast(b((0, 0.915, -3)), b((0, 0, 1)))[0])
    m = facing(k + (0, 0, -0.004), (0, 0.10, -1))
    jewel("Body", lambda v: m(np.asarray(v, float) * 1.7))
    # むねの合わせ (向かって右のえりが上)
    T = lambda pts, w, c, out, n=22: stroke("Body", tree, pts, w, c, C, n=n, out=out, kind="Skin")
    T([(0.0, 1.035), (0.0, 0.960), (0.0, 0.860)], [0.130, 0.090, 0.0], WHITE, 0.006)
    for q, c in ((0.052, GOLD), (0.030, srgb(0xFFF6E6))):  # 重ねたえり
        T([(-0.205 + q, 1.034), (-0.105 + q, 0.940), (0.045, 0.790)], [0.034, 0.034, 0.020], c, 0.010 + (0.052 - q) * 0.12)
        T([(0.205 - q, 1.034), (0.105 - q, 0.940), (-0.055, 0.790)], [0.034, 0.034, 0.020], c, 0.021 + (0.052 - q) * 0.12)
    T([(-0.205, 1.030), (-0.105, 0.930), (0.045, 0.765)], [0.036, 0.036, 0.034], NAVY, 0.018)
    T([(0.205, 1.030), (0.105, 0.930), (-0.075, 0.755)], [0.036, 0.036, 0.034], NAVY, 0.030)
    T([(0.178, 0.945), (0.132, 0.898), (-0.030, 0.748)], [0.006, 0.006, 0.006], GOLD, 0.034)
    # 前のすそに たれる おびの はし
    for s in (-1, 1):
        k = on(tree, 0.0, 0.690, 0.045)
        q = on(tree, s * 0.105, 0.450, 0.030)
        put("Body", "Gold", tube("cord", O, spline([k, (k + q) / 2 + (s * 0.022, 0.0, 0.020), q], 14), 0.012, mats["Gold"], GOLD, nv=8))
        put("Body", "Gold", tube("tassel", O, [q + (0, 0.015, 0), q - (0, 0.012, 0), q - (0, 0.075, -0.004)], [0.012, 0.022, 0.030], mats["Gold"], GOLD, nv=12))
    put("Body", "Gold", ball("knot", O, on(tree, 0, 0.690, 0.040), (0.034, 0.030, 0.026), mats["Gold"], GOLD, 16, 10))
    # しっぽの付け根を まとめる 輪
    c = np.array((0, 0.560, -0.385))
    put("Body", "Skin", ball("seat", O, c + (0, 0, 0.03), (0.200, 0.120, 0.080), mats["Shiny"], NAVY, 32, 14))
    put("Body", "Gold", tube("ring", O, [c + (math.sin(a) * 0.200, math.cos(a) * 0.118, 0.018) for a in TURN], 0.016, mats["Gold"], GOLD, nv=8, close=True))

    # 首の紅白の より糸と、大きな鈴
    for k, col in ((0, RED), (1, WHITE)):
        ring = [np.array((math.sin(a) * 0.262, 1.040 - 0.045 * math.cos(a), math.cos(a) * 0.235 + 0.02)) + 0.026 * np.array((math.sin(a) * math.cos(12 * a + k * math.pi), math.sin(12 * a + k * math.pi), math.cos(a) * math.cos(12 * a + k * math.pi))) for a in np.linspace(0, 2 * math.pi, 78, endpoint=False)]
        put("Body", "Skin", tube("rope", O, ring, 0.031, mats["Shiny"], col, nv=7, close=True))
    p = bone("Bell", (0, 0.985, 0.290))
    c = p + (0, -0.130, 0.075)
    r = 0.122
    put("Bell", "Gold", ball("bell", O, c, r, mats["Gold"], GOLD, 28, 16))
    put("Bell", "Gold", tube("rim", O, [c + (math.sin(a) * r * 1.01, 0, math.cos(a) * r * 1.01) for a in TURN[::2]], 0.015, mats["Gold"], GOLD, nv=6, close=True))
    put("Bell", "Gold", tube("eye", O, [c + (0, r + 0.022 + math.cos(a) * 0.026, math.sin(a) * 0.026) for a in TURN[::3]], 0.012, mats["Gold"], GOLD, nv=8, close=True))
    slit = [c + r * 1.012 * np.array((math.sin(q) * 0.62, -0.42 - 0.30 * abs(math.cos(q)), 0)) for q in np.linspace(-1.2, 1.2, 14)]
    slit = [np.array((v[0], v[1], c[2] + math.sqrt(max(0, (r * 1.012) ** 2 - (v[0] - c[0]) ** 2 - (v[1] - c[1]) ** 2)))) for v in slit]
    put("Bell", "Leather", tube("slit", O, slit, 0.010, mats["Shiny"], BLACK, nv=8))
    for s in (-1, 1):
        put("Bell", "Leather", ball("hole", O, slit[0 if s < 0 else -1], 0.019, mats["Shiny"], BLACK, 12, 8))


def paw(bn, c, d, up, color):
    """手。d: 指の向き、up: 手の甲の向き"""
    side = unit(np.cross(up, d))
    lumps = [ball("palm", O, c, 0.096, None, color, 20, 14)]
    for k in (-1, 0, 1):
        q = c + d * 0.074 + side * k * 0.056
        lumps.append(tube("finger", O, [c, q, q + d * 0.060 + side * k * 0.012], [0.052, 0.047, 0.038], None, color, nv=12))
        n = np.linspace(0, 1, 5)
        tip = q + d * 0.088 + side * k * 0.017
        put(bn, "Shiny", tube("claw", O, [tip + d * 0.046 * t - up * 0.016 * t * t for t in n], 0.020 * (1 - n) ** 0.7 + 0.001, mats["Shiny"], BLACK, nv=8))
    lumps.append(tube("thumb", O, [c, c + side * 0.0 + up * 0.092 + d * 0.036], [0.046, 0.036], None, color, nv=12))
    o = thin(blend(lumps, 0.013, 4), 1000)
    put(bn, "Skin", paint(o, lambda p: mix(color, AMBER, clamp(0.5 - float(np.dot(p - c, d)) * 9))))


def make_arms():
    L = 0.44
    for s, k in ((-1, "L"), (1, "R")):
        S = bone("Arm" + k, (s * 0.265, 0.955, 0.0))
        d = unit(np.array((s * 0.84, -0.54, 0.0)))
        n = np.array((s * 0.54, 0.84, 0.0))
        z = np.array((0, 0, 1.0))
        # 口の広い、狩衣の そで。上の線は まっすぐ、下が たれる
        ts = [0, 0.08, 0.16, 0.24, 0.32, 0.40, 0.48, 0.56, 0.64, 0.71, 0.76, 0.765, 0.88, 1.0]
        size = lambda t: (0.115 + 0.135 * t ** 1.3, 0.105 + 0.045 * t)
        vs = []
        for t in ts:
            h, w = size(t)
            for a in TURN[::2]:
                q = 1 + (0.055 * math.sin(3 * a + 15 * t) * math.sin(math.pi * clamp(t / 0.76)) + 0.03 * math.sin(5 * a - 9 * t) * clamp(t * 2)) * (t < 0.99) * (t < 0.70 or t > 0.80)  # よこの しわ
                vs.append(S + d * L * t + n * (h * q * math.sin(a) - (h - 0.115)) + z * w * q * math.cos(a))
        o = outward(new_object("sleeve", vs, grid_faces(len(ts), 24, close_v=True), mats["Shiny"]))
        if sum(float(np.dot(g(f.normal), g(f.center) - (S + d * L * 0.5 - n * 0.05))) for f in o.data.polygons) < 0:
            o.data.flip_normals()
        o.data.shade_smooth()
        box_uv(o, FELT_SIZE)
        put("Arm" + k, "Skin", paint(o, lambda p: NAVY if float(np.dot(p - S, d)) > L * 0.7625 else mix(RED, RED_D, clamp(-float(np.dot(p - S, n)) * 3.2 - 0.15))))
        put("Arm" + k, "Skin", ball("shoulder", O, S, (0.112, 0.114, 0.104), mats["Shiny"], RED, 24, 16))
        rim = lambda t, q, S=S, d=d, n=n: [S + d * L * t + n * ((size(t)[0] + q) * math.sin(a) - (size(t)[0] - 0.115)) + z * (size(t)[1] + q) * math.cos(a) for a in TURN]
        put("Arm" + k, "Skin", tube("rim", O, rim(1.0, -0.006), 0.018, mats["Shiny"], NAVY, nv=6, close=True))
        put("Arm" + k, "Gold", tube("line", O, rim(0.763, 0.003), 0.009, mats["Gold"], GOLD, nv=5, close=True))
        # 下に重ねた、白い そで口と、そでくくりの ひも (白い ぬい目)
        for t, q, c in ((1.022, -0.010, WHITE), (1.040, -0.022, GOLD)):
            put("Arm" + k, "Skin", tube("under", O, rim(t, q), 0.013, mats["Shiny"], c, nv=6, close=True))
        for t in (0.835, 0.915):
            put("Arm" + k, "Skin", *stitches(rim(t, 0.004) + rim(t, 0.004)[:1], 0.034, 0.030, 0.0062, WHITE))
        put("Arm" + k, "Skin", *stitches([S + d * L * 0.13 + n * (0.128 * math.sin(a) - 0.012) + z * 0.116 * math.cos(a) for a in TURN[::2]] , 0.030, 0.026, 0.0062, GOLD))
        # そでの下の角に たれる、露 (つゆ) の ひも
        q = bone("Tsuyu" + k, S + d * L * 0.93 - n * (2 * size(0.93)[0] - 0.115 - 0.012))
        for t in (-1, 1):
            put("Tsuyu" + k, "Skin", tube("cord", O, spline([q, q + (t * 0.022, -0.045, 0.012), q + (t * 0.012, -0.105, 0.006)], 10), 0.0085, mats["Shiny"], WHITE, nv=7))
            tassel("Tsuyu" + k, q + (t * 0.012, -0.100, 0.006), 0.62, RED if t > 0 else WHITE)
        # そでの中の暗がり
        h, w = size(0.96)
        put("Arm" + k, "Skin", ball("dark", lambda v, S=S, d=d, n=n, h=h, w=w: S + d * L * 0.965 - n * (h - 0.115) + np.asarray(v)[:, :1] * d * 0.02 + np.asarray(v)[:, 1:2] * n * h * 0.97 + np.asarray(v)[:, 2:] * z * w * 0.97, (0, 0, 0), 1, mats["Shiny"], srgb(0x3A0A10), 24, 12))
        # そでの紋 (ほうじゅ)
        for f in (-1, 1):
            m = facing(S + d * L * 0.46 - n * 0.045 + z * f * (size(0.46)[1] + 0.012), (0, 0, f))
            jewel("Arm" + k, m)
        c = S + d * (L + 0.070) - n * 0.055
        bone("Hand" + k, S + d * L * 0.93 - n * 0.055)
        put("Hand" + k, "Skin", tube("wrist", O, [S + d * L * 0.85 - n * 0.055, c], 0.060, mats["Shiny"], YELLOW, nv=14))
        if s > 0:
            paw("HandR", c, unit(np.array((0.55, -0.10, 0.70))), np.array((0, 1.0, 0)), YELLOW)
            make_fan(c + (0.050, 0.010, 0.135))
        else:
            paw("HandL", c, unit(np.array((-0.80, 0.42, 0.40))), unit(np.array((0.42, 0.80, 0.20))), YELLOW)
            bone("Fire", c + (-0.050, 0.095, 0.050))


def make_fan(p):
    """ひらいた扇子。要 (かなめ) が手もと。紺の紙に、金の月と、すやり霞と、もみじ"""
    bone("Fan", p)
    n, R0, R1, span = 27, 0.125, 0.500, 1.15
    turn = 0.26
    ang = np.linspace(-span, span, n) + turn
    zig = lambda i: 0.013 if i % 2 else -0.013

    def at(a, r, side, out=0.0):
        """扇の紙の上の点。a: 向き、r: 要からの長さ。折り目にそう"""
        i = clamp((a - ang[0]) / (ang[-1] - ang[0])) * (n - 1)
        k = min(n - 2, int(i))
        z = zig(k) * (1 - (i - k)) + zig(k + 1) * (i - k)
        return p + (math.sin(a) * r, math.cos(a) * r, z * r / R1 + side * (0.004 + out))

    def leaf(side, f, color, kind="Skin", out=0.004, cells=5):
        """紙にかく絵。f(a) → その向きの (内がわ, 外がわ) の長さ。無い所は None。折り目ごとに切って面にそわせる"""
        vs, fs = [], []
        for i in range(n - 1):
            for c in range(cells):
                a0, a1 = (ang[i] + (ang[i + 1] - ang[i]) * q / cells for q in (c, c + 1))
                e0, e1 = f(a0), f(a1)
                if e0 is None and e1 is None:
                    continue
                if e0 is None or e1 is None:  # はしは とがらせる
                    m = np.mean(e1 if e0 is None else e0)
                    e0, e1 = (m, m) if e0 is None else e0, (m, m) if e1 is None else e1
                k = len(vs)
                vs += [at(a0, e0[0], side, out), at(a1, e1[0], side, out), at(a1, e1[1], side, out), at(a0, e0[1], side, out)]
                fs.append((k, k + 1, k + 2, k + 3))
        o = new_object("leaf", vs, fs, mats["Shiny"], smooth=False)
        if sum(g(f.normal)[2] for f in o.data.polygons) * side < 0:
            o.data.flip_normals()
        box_uv(o, FELT_SIZE)
        put("Fan", kind, paint(o, color))

    def disc(a0, r0, r):
        def f(a):
            q = (a - a0) * r0
            h = r * r - q * q
            return None if h <= 0 else (r0 - math.sqrt(h), r0 + math.sqrt(h))
        return f

    def mist(a0, a1, r0, w):  # 両はしの丸い 横の帯
        def f(a):
            q = min(a - a0, a1 - a) * r0
            if q <= 0:
                return None
            h = w * math.sqrt(max(0.0, 1 - (1 - min(1, q / w)) ** 2))
            return r0 - h, r0 + h
        return f
    for side in (1, -1):
        vs = []
        rs = [R0, 0.20, 0.28, 0.36, 0.450, 0.451, R1]
        for i, a in enumerate(ang):
            for r in rs:
                vs.append(p + (math.sin(a) * r, math.cos(a) * r, zig(i) * r / R1 + side * 0.004))
        o = new_object("paper", vs, grid_faces(n, len(rs)), mats["Shiny"], smooth=False)
        if sum(g(f.normal)[2] for f in o.data.polygons) * side < 0:
            o.data.flip_normals()
        box_uv(o, FELT_SIZE)
        put("Fan", "Skin", paint(o, lambda q: GOLD if np.linalg.norm((q - p)[:2]) > 0.4505 else mix(srgb(0x101A46), srgb(0x2F4AA0), clamp((np.linalg.norm((q - p)[:2]) - 0.13) / 0.30))))
        leaf(side, disc(turn, 0.315, 0.098), GOLD, "Gold", 0.005, 5)
        M = lambda a0, a1, r0, w, c, out: leaf(side, mist(turn + a0, turn + a1, r0, w), c, "Skin", out)
        M(-1.10, -0.46, 0.390, 0.021, CREAM, 0.004)
        M(-0.86, -0.34, 0.343, 0.018, GOLD, 0.004)
        M(0.42, 1.10, 0.262, 0.018, CREAM, 0.004)
        M(0.62, 1.02, 0.222, 0.014, GOLD, 0.004)
        for a0, r0, size, roll in ((0.72, 0.385, 0.052, 0.4), (0.98, 0.345, 0.038, -0.5), (-0.62, 0.225, 0.040, 0.9)):  # もみじ
            c = at(turn + a0, r0, side, 0.012)
            vs = [c + (0, 0, side * 0.004)]
            for i in range(14):
                t = roll + i / 14 * 2 * math.pi
                r = size * ((1.0 if i % 2 == 0 else 0.42) if i != 7 else 0.42)
                q = c + (math.sin(t) * r, math.cos(t) * r, 0)
                vs.append(q)
            o = new_object("momiji", vs, [(0, 1 + i, 1 + (i + 1) % 14) for i in range(14)], mats["Shiny"], smooth=False)
            if sum(g(f.normal)[2] for f in o.data.polygons) * side < 0:
                o.data.flip_normals()
            box_uv(o, FELT_SIZE)
            put("Fan", "Skin", paint(o, srgb(0xF0432C)))
    # 骨: 紙の下に うっすら うき、手もとで 1 点に あつまる。両はしの親骨は 太い黒ぬり
    for i, a in enumerate(ang[::2]):
        e = np.array((math.sin(a), math.cos(a), 0))
        edge = i in (0, n // 2)
        z = np.array((0, 0, zig(0) * 0.5))
        put("Fan", "Leather", tube("rib", O, [p - e * 0.035, p + e * R0 * 0.6, p + e * R0, p + e * (R1 + 0.008 if edge else R0 + 0.03) + z * edge], [0.009, 0.010, 0.012, 0.016 if edge else 0.007], mats["Shiny"], BLACK if edge else srgb(0x4A2A16), nv=7, flat=0.7))
        if not edge:
            for side in (1, -1):
                q = [at(a, r, side, 0.0) for r in (R0, 0.29, 0.446)]
                ribbon("Fan", "Skin", q, [(0, 0, side)] * 3, 0.0042, srgb(0x0B1130))
        else:
            for r in (0.17, 0.47):
                put("Fan", "Gold", ball("stud", O, p + e * r + (0, 0, 0.010), (0.014, 0.014, 0.010), mats["Gold"], GOLD, 10, 6))
    put("Fan", "Gold", ball("pin", O, p + (0, 0, 0.012), (0.018, 0.018, 0.014), mats["Gold"], GOLD, 14, 8))
    q = bone("FanT", p + (0.0, -0.022, 0.020))
    put("FanT", "Skin", tube("cord", O, spline([q, q + (0.006, -0.040, 0.012), q + (0, -0.080, 0.006)], 8), 0.0075, mats["Shiny"], RED, nv=7))
    tassel("FanT", q + (0, -0.076, 0.006), 0.95, RED)


def make_legs():
    """すそを しぼった はかまと、黒ぬりの げた"""
    for s, k in ((-1, "L"), (1, "R")):
        h = bone("Leg" + k, (s * 0.205, 0.560, 0.0))
        prof = spline([(0.080, 0.600), (0.165, 0.560), (0.205, 0.440), (0.215, 0.330), (0.175, 0.235), (0.098, 0.190)], 17)
        o = lathe("hakama", lambda v, h=h: np.asarray(v) + (h[0], 0, h[2]), np.vstack([[(0.0, 0.605)], prof, [(0.0, 0.185)]]), 45, mats["Shiny"], NAVY, closed=True)
        reshape(o, lambda p, h=h: h * (1, 0, 1) + (p - h * (1, 0, 1)) * (1 + 0.045 * math.cos(9 * math.atan2(p[0] - h[0], p[2])), 1, 1 + 0.045 * math.cos(9 * math.atan2(p[0] - h[0], p[2]))))
        reshape(o, lambda p, h=h: p + unit((p - h) * (1, 0, 1)) * (0.012 * math.sin(4 * math.atan2(p[0] - h[0], p[2]) + 34 * p[1]) * clamp((0.36 - p[1]) / 0.10) * clamp((p[1] - 0.20) / 0.05)))  # すその しわ
        put("Leg" + k, "Skin", paint(o, lambda p: mix(NAVY, srgb(0x101940), 0.8 * clamp((0.34 - p[1]) / 0.13))))
        f = bone("Foot" + k, (s * 0.205, 0.165, 0.0))
        at = lambda v, f=f: np.asarray(v, float) + (f[0], 0, f[2])
        put("Foot" + k, "Gold", tube("cuff", at, [(math.sin(a) * 0.098, 0.196, math.cos(a) * 0.098) for a in TURN[::2]], 0.016, mats["Gold"], GOLD, nv=8, close=True))
        lumps = [ball("heel", at, (0, 0.140, -0.02), (0.088, 0.075, 0.105), None, WHITE, 20, 14), tube("ankle", at, [(0, 0.13, -0.01), (0, 0.205, -0.01)], 0.080, None, WHITE, nv=18),
                 ball("toe", at, (-s * 0.052, 0.128, 0.120), (0.048, 0.044, 0.080), None, WHITE, 16, 12), ball("toes", at, (s * 0.034, 0.128, 0.105), (0.066, 0.044, 0.090), None, WHITE, 18, 12), ball("arch", at, (0, 0.130, 0.05), (0.088, 0.050, 0.090), None, WHITE, 18, 12)]
        put("Foot" + k, "Skin", paint(thin(blend(lumps, 0.013, 3), 1100), lambda p: mix(CREAM, WHITE, clamp((p[1] - 0.085) / 0.06))))
        for i in range(3):  # 足袋の こはぜ
            put("Foot" + k, "Gold", ball("kohaze", at, (s * 0.076, 0.135 + 0.022 * i, -0.040), (0.006, 0.008, 0.012), mats["Gold"], GOLD, 8, 5))
        put("Foot" + k, "Leather", slab("geta", lambda v, at=at: at(np.asarray(v) + (0, 0.076, 0.045)), 0.225, 0.040, 0.390, BLACK, 0.018, seg=2))
        put("Foot" + k, "Gold", tube("line", at, [(math.copysign(abs(math.sin(a)) ** 0.35, math.sin(a)) * 0.1135, 0.076, 0.045 + math.copysign(abs(math.cos(a)) ** 0.25, math.cos(a)) * 0.196) for a in TURN], 0.0045, mats["Gold"], GOLD, nv=5, close=True, up=(0, 1, 0)))
        for z in (-0.055, 0.125):
            put("Foot" + k, "Leather", slab("tooth", lambda v, at=at, z=z: at(np.asarray(v) + (0, 0.031, z)), 0.205, 0.062, 0.050, BLACK, 0.010))
        q = np.array((-s * 0.006, 0.098, 0.165))
        for t in (-1, 1):
            put("Foot" + k, "Skin", tube("thong", at, spline([q, (t * 0.060, 0.182, 0.085), (t * 0.098, 0.100, -0.015)], 14), 0.015, mats["Shiny"], RED, nv=8))


# --- しっぽと火 --------------------------------------------------------------

def tail(bn, length, r, seg=24, border=0.62, tip=WHITE, locks=False):
    """まっすぐ上 (+y) へのびた しっぽ。先の色は、ぎざぎざの はっきりした さかいで かわる"""
    at = [0.0, 0.10, 0.30, 0.52, 0.70, 0.84, 0.93, 1.0]
    rad = [0.26, 0.40, 0.78, 1.0, 0.95, 0.66, 0.36, 0.0]
    sp = spline([(q * r, y * length) for y, q in zip(at, rad)], 32 if locks else 40)
    y0 = border * length
    rb = float(np.interp(y0, sp[:, 1], sp[:, 0]))
    keep = sp[np.abs(sp[:, 1] - y0) > 0.012 * length]
    prof = np.vstack([[(0.0, 0.0)], keep[keep[:, 1] < y0], [(rb, y0 - 0.0006), (rb, y0 + 0.0006)], keep[keep[:, 1] > y0]])
    prof[:, 0] = np.maximum(prof[:, 0], 0)
    prof[-1, 0] = 0
    o = lathe("tail", O, prof, seg, mats["Shiny"], YELLOW, closed=True)
    hot = srgb(0xEE7414)
    base = lambda y: mix(mix(RUST, AMBER, clamp(y / (0.16 * length))), mix(YELLOW, hot, 0.8 * clamp((y / y0 - 0.70) / 0.30)), clamp(y / (0.40 * length)))
    end = lambda y: mix(CREAM, tip, clamp((y - y0) / (0.14 * length))) if y < 0.86 * length else mix(tip, srgb(0xFFD08A), clamp((y / length - 0.86) / 0.14))
    paint(o, (lambda p: end(p[1]) if p[1] > y0 else base(p[1])) if locks else lambda p: tip if p[1] > y0 else mix(AMBER, YELLOW, clamp(p[1] / (0.45 * length))))
    teeth = seg // 4

    def zig(p):
        a = (math.atan2(p[0], p[2]) / (2 * math.pi) * teeth) % 1
        k = math.exp(-((p[1] - y0) / (0.13 * length)) ** 2)
        return p + (0, (abs(a - 0.5) * 4 - 1) * 0.040 * length * k, 0)
    if locks:  # くしを入れたような みぞ。先へいくほど深い
        reshape(o, lambda p: p * (lambda k: (k, 1, k))(1 + 0.11 * clamp((p[1] / length - 0.22) / 0.4) * math.cos(5 * math.atan2(p[0], p[2]) + 2.2 * p[1])))
    reshape(o, zig)
    put(bn, "Skin", o)
    if not locks:
        return
    R = lambda y: float(np.interp(y, sp[:, 1], sp[:, 0]))
    n = np.linspace(0, 1, 9)
    for i in range(11):  # 毛先の束。6 本は白い先、5 本は さかいの下
        up = i < 6
        a = i * 2 * math.pi / 6 if up else (i - 5.5) * 2 * math.pi / 5
        lo, hi = ((0.64, 0.90 + 0.05 * (i % 2)) if up else (0.30, 0.565 + 0.03 * (i % 2)))
        path = []
        for t in n:
            y = (lo + (hi - lo) * t) * length
            q = R(y) * 0.97 + 0.034 * t ** 2.5
            w = a + 0.22 * t * (1 if i % 2 else -1)
            path.append((math.sin(w) * q, y, math.cos(w) * q))
        o = tube("lock", O, path, (0.052 if up else 0.058) * np.sin(np.pi * (0.10 + 0.90 * n)) ** 0.8 * (1 - 0.35 * n) + 0.001, mats["Shiny"], YELLOW, nv=7, flat=0.40, up=(math.sin(a), 0, math.cos(a)))
        put(bn, "Skin", paint(o, (lambda p: mix(end(p[1]), WHITE, 0.6)) if up else (lambda p: mix(base(p[1]), hot, clamp((p[1] / length - 0.42) / 0.15)))))


def make_flame():
    """きつね火。高さ 1、半径 0.33。舌が 3 つに分かれて、先が なびく"""
    deep, blue, cyan, pale = srgb(0x1236C8), srgb(0x1F7BF5), srgb(0x5FD8FF), srgb(0xF2FFFF)
    ys = np.linspace(0, 1, 22)
    rad = np.interp(ys, [0, 0.05, 0.15, 0.28, 0.45, 0.65, 0.84, 1.0], [0.0, 0.15, 0.235, 0.250, 0.200, 0.120, 0.050, 0.0])

    def fire(p):
        r = max(0.02, float(np.interp(p[1], ys, rad)))
        e = math.hypot(p[0] / (r * 1.1), (p[1] - 0.26) / (0.32 if p[1] < 0.26 else 0.60))
        e = max(e, 0.75) if p[2] < 0 else e
        return mix(pale, cyan, clamp((e - 0.22) / 0.20)) if e < 0.46 else mix(cyan, blue, clamp((e - 0.46) / 0.22)) if e < 0.72 else mix(blue, deep, clamp((e - 0.72) / 0.35))
    for x, z, tall, wide, lean in ((0, 0, 1.0, 1.0, 0.10), (-0.125, 0.045, 0.66, 0.74, -0.24), (0.135, 0.035, 0.52, 0.70, 0.26)):
        o = paint(lathe("flame", O, list(zip(rad, ys)), 14, mats["Shiny"], NAVY, closed=True), fire)
        put("Flame", "Shiny", reshape(o, lambda p: np.array((x + p[0] * wide + lean * p[1] ** 1.6 * (1 if x else math.sin(p[1] * 6.5)), p[1] * tall, z + p[2] * wide))))


def make_spark():
    """しっぽの先に ともる、小さな きつね火。高さ 1"""
    ys = np.linspace(0, 1, 10)
    rad = np.interp(ys, [0, 0.10, 0.28, 0.5, 0.75, 1.0], [0.0, 0.17, 0.25, 0.18, 0.075, 0.0])
    put("Spark", "Shiny", paint(lathe("spark", O, list(zip(rad, ys)), 9, mats["Shiny"], NAVY, closed=True), lambda p: mix(srgb(0xE8FFFF), srgb(0x1F7BF5), clamp((p[1] - 0.12) / 0.45))))


# --- 道に出す物 ---------------------------------------------------------------

def make_mini():
    """分身のキツネ (原点は足もと)。頭の上が、ふむ高さ 0.8"""
    t = np.linspace(0, 1, 8)
    lumps = [ball("skull", O, (0, 0.555, 0.18), (0.330, 0.235, 0.255), None, WHITE, 28, 18),
             tube("muzzle", O, [(0, 0.490 - 0.02 * q, 0.25 + 0.33 * q) for q in t], np.interp(t, [0, 0.4, 1], [0.170, 0.115, 0.060]), None, WHITE, nv=18, up=(0, 1, 0))]
    for s in (-1, 1):
        lumps.append(tube("cheek", O, [(s * (0.18 + 0.27 * q), 0.480 + 0.02 * q, 0.22 - 0.06 * q) for q in t], 0.150 * (1 - t) ** 0.75 + 0.012, None, WHITE, nv=14, flat=0.85, up=(0, 0, 1)))
        lumps.append(tube("ear", O, [(s * (0.205 + 0.085 * q), 0.68 + 0.27 * q, 0.13) for q in t], 0.118 * (1 - t) ** 0.62 + 0.012, None, WHITE, nv=14, flat=0.5, up=(0, 0, 1)))
    head = thin(blend(lumps, 0.016, 8), 2600)
    tree = bvh_of([head])
    put("Mini", "Skin", paint(head, soften(lambda p: YELLOW if p[2] < 0.20 - 0.25 * max(0, abs(p[0]) - 0.25) else WHITE)))
    C = np.array((0, 0.52, 0.12))
    S = lambda pts, w, c, out=0.007: stroke("Mini", tree, pts, w, c, C, n=10, nv=4, out=out, kind="Skin")
    for s in (-1, 1):
        S([(s * 0.070, 0.540), (s * 0.150, 0.590), (s * 0.255, 0.615)], [0.010, 0.030, 0.012], BLACK, 0.012)
        S([(s * 0.240, 0.575), (s * 0.290, 0.625), (s * 0.305, 0.680)], [0.018, 0.017, 0.0], RED)
        S([(s * 0.250, 0.500), (s * 0.315, 0.505), (s * 0.375, 0.520)], [0.013, 0.012, 0.0], RED)
        S([(s * 0.222, 0.735), (s * 0.255, 0.800), (s * 0.276, 0.865)], [0.044, 0.042, 0.0], RED)
        S([(s * 0.012, 0.425), (s * 0.075, 0.422), (s * 0.150, 0.465)], [0.009, 0.010, 0.004], BLACK)
    S([(0, 0.640), (0, 0.685), (0, 0.750)], [0.0, 0.026, 0.0], RED)
    put("Mini", "Skin", ball("nose", O, on(tree, 0, 0.495) + (0, 0, 0.004), (0.036, 0.027, 0.025), mats["Shiny"], BLACK, 14, 10))
    body = ball("body", O, (0, 0.350, -0.17), (0.215, 0.205, 0.330), mats["Shiny"], YELLOW, 24, 15)
    put("Mini", "Skin", paint(body, soften(lambda p: WHITE if p[1] < 0.26 else YELLOW)))
    put("Mini", "Skin", tube("scarf", O, [(math.sin(a) * 0.205, 0.365 - 0.045 * math.cos(a), 0.05 + math.cos(a) * 0.155) for a in TURN[::2]], 0.048, mats["Shiny"], RED, nv=10, close=True))
    put("Mini", "Skin", ball("bell", O, (0, 0.275, 0.235), 0.058, mats["Gold"], GOLD, 14, 8))
    # 足 (付け根が原点)
    put("MiniLeg", "Skin", paint(lathe("leg", O, [(0.0, 0.05), (0.070, 0.02), (0.066, -0.10), (0.058, -0.17), (0.057, -0.172), (0.066, -0.215), (0.060, -0.250), (0.0, -0.255)], 18, mats["Shiny"], YELLOW, closed=True), lambda p: WHITE if p[1] < -0.171 else YELLOW))
    tail("MiniTail", 0.97, 0.260, 20, 0.46, RED)  # 石だたみの上で、遠くからも見える色


def make_lantern():
    """きつね火の立つ、朱ぬりの台 (原点は足もと)"""
    W = 0.78
    put("Lantern", "Skin", slab("foot", lambda v: np.asarray(v) + (0, 0.07, 0), W * 2.3, 0.14, W * 2.0, BLACK, 0.03))
    for x in (-1, 1):
        for z in (-1, 1):
            put("Lantern", "Skin", tube("post", O, [(x * W * 0.92, 0.10, z * W * 0.75), (x * W * 0.80, 0.86, z * W * 0.65)], 0.085, mats["Shiny"], RED, nv=18))
    put("Lantern", "Skin", slab("panel", lambda v: np.asarray(v) + (0, 0.46, 0), W * 1.62, 0.56, W * 1.25, srgb(0xFFE9B8), 0.02))
    put("Lantern", "Skin", slab("beam", lambda v: np.asarray(v) + (0, 0.76, 0), W * 1.95, 0.11, W * 1.62, RED, 0.02))
    for f in (1,):
        m = facing((0, 0.45, f * (W * 0.625 + 0.002)), (0, 0, f))
        put("Lantern", "Skin", text("きつね火", m, 0.245, 0.006, BLACK, 0.012))
    put("Lantern", "Skin", lathe("bowl", O, [(0.0, 0.80), (0.50, 0.82), (0.74, 0.92), (0.80, 1.05), (0.76, 1.07), (0.60, 0.98), (0.0, 0.94)], 32, mats["Shiny"], BLACK, closed=True))
    put("Lantern", "Skin", tube("rim", O, [(math.sin(a) * 0.785, 1.065, math.cos(a) * 0.785) for a in TURN], 0.030, mats["Gold"], GOLD, nv=7, close=True))


start()
make_head()
make_robe()
make_arms()
make_legs()
tail("Tail", 1.55, 0.178, 20, locks=True)
make_flame()
make_spark()
make_mini()
make_lantern()
for objs in parts.values():  # 絵を貼らないので、UV は いらない (軽くなる)
    for o in objs:
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
HEAD = ("Head", "BrowL", "BrowR", "LidL", "LidR", "LowL", "LowR", "Hat")
finish({"Head": HEAD, "Hat": ("Hat", "Head"), "LidL": ("LidL", "Head"), "LidR": ("LidR", "Head"), "LowL": ("LowL", "Head"), "LowR": ("LowR", "Head"), "Body": ("Body", "Head", "Bell"), "Bell": ("Bell",), "ArmL": ("ArmL", "Body"), "ArmR": ("ArmR", "Body"),
        "LegL": ("LegL", "Body"), "LegR": ("LegR", "Body"), "FootL": ("FootL", "LegL"), "FootR": ("FootR", "LegR"), "Flame": (), "Spark": ()})
