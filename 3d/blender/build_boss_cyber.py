"""バグの おうさま (サイバーのボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_cyber.py -- src/models/boss_cyber.glb

機械じかけの、大きなカブトムシの王さま。角は金のかんむり、おなかは古いブラウン管。
光る線 (Lit〜) は骨と同じ場所を原点にして、uv.x に線の番号 (0〜7)、uv.y に線の中の位置を入れる。
手足・コード・電源タップ・羽と、道に出す物は、原点を付け根にして置く (骨ではない)。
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

SHELL, DARK, HEAD = srgb(0x5426B4), srgb(0x1B1236), srgb(0x6B35CC)
SHELL_D, SHELL_L, BLUE = srgb(0x2A1268), srgb(0x9A6BEA), srgb(0x1F5FB0)
STEEL_D, GOLD_D, BLACK, WHITE = srgb(0x7C8794), srgb(0xB0701A), srgb(0x14101F), srgb(0xF6F3EA)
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


def plate(at, w, h, color, out=0.012, edge=0.009, nu=7, nv=5, kind="Carapace"):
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


def dome(e, r, rows, color, nu=26):
    """目にかぶせる、かたい まぶた。rows: [(上への角度, 半径の倍率)]"""
    vs = [e + r * k * np.array((-math.cos(a), math.sin(a) * math.sin(q), math.sin(a) * math.cos(q))) for a in np.linspace(0.02, math.pi - 0.02, nu) for q, k in rows]
    return crisp(sheet(vs, nu, len(rows), color, want=lambda c: c - e, kind="Carapace"), 28)


def thorn(bn, p, d, L, r, base=None, tip=None, kind="Carapace", nv=9):
    """とげ。p から d の向きへ。先は金"""
    p, d = np.array(p, float), unit(np.array(d, float))
    t = np.array((-0.15, 0.25, 0.6, 1.0))
    up = (0, 0, 1) if abs(d[2]) < 0.8 else (0, 1, 0)
    o = tube("thorn", O, [p + d * L * q for q in t], r * np.array((1.1, 0.80, 0.42, 0.06)), mats["Shiny"], GOLD, nv=nv, up=up)
    put(bn, kind, paint(o, lambda q: mix(base or SHELL_D, tip or GOLD, clamp(((q - p) @ d / L - 0.35) / 0.3))))


def keycap(bn, m, ch, k=0.082, color=None, ink=None, turn=0.0):
    """はがれた キーボードのキー。m: 置き方 (z が外)"""
    c, s_ = math.cos(turn), math.sin(turn)
    seat = lambda v: m(np.stack([np.asarray(v, float)[:, 0] * c - np.asarray(v, float)[:, 1] * s_, np.asarray(v, float)[:, 0] * s_ + np.asarray(v, float)[:, 1] * c, np.asarray(v, float)[:, 2]], 1))

    def shape(v):
        v = np.array(v, float)
        q = np.clip(v[:, 2] / (k * 0.5) + 0.5, 0, 1)
        v[:, :2] *= (1 - 0.24 * q)[:, None]
        v[:, 2] -= 0.05 * k * q * (1 - (2 * v[:, 0] / k) ** 2)
        return seat(v + (0, 0, k * 0.16))
    put(bn, "Case", slab("key", shape, k, k, k * 0.5, color or CREAM, k * 0.09, seg=2))
    put(bn, "Leather", text(ch, seat, k * 0.52, k * 0.405, ink or DARK, depth=0.0012))


def wrap_tape(bn, a, c, r, color=None):
    """折れた所に まいたテープ"""
    a, c = np.array(a, float), np.array(c, float)
    put(bn, "Case", crisp(tube("tape", O, [a, a + (c - a) * 0.45, a + (c - a) * 0.5, c], [r, r * 1.02, r * 1.10, r * 1.06], mats["Shiny"], color or srgb(0xE8C98A), nv=12), 30))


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
    put("Body", "Carapace", paint(torso, skin))
    for s in (-1, 1):  # 節ごとの、息をする あな
        for y in (0.56, 0.70, 0.84):
            q = around(tree, s * 58, y, 0.0)
            put("Body", "Gold", tube("ring", O, [around(tree, s * 58 + math.sin(a) * 3.4, y + math.cos(a) * 0.026, 0.003) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)], 0.0065, mats["Shiny"], GOLD_D, nv=5, close=True))
            put("Body", "Leather", ball("hole", O, q, (0.018, 0.020, 0.018), mats["Shiny"], BLACK, 8, 6))
    for s in (-1, 1):
        k = 0 if s < 0 else 1
        circuit("LitBody", tree, [(s * 40, 1.03), (s * 52, 0.95), (s * 52, 0.80), (s * 62, 0.72)], k)
        circuit("LitBody", tree, [(s * 42, 0.66), (s * 42, 0.55), (s * 56, 0.47), (s * 56, 0.42)], 4 + k)

    # おなかのブラウン管
    z = 0.400
    at = lambda v: np.asarray(v, float) + (0, CRT_Y, 0)
    case = slab("case", lambda v: at(v) + (0, 0, z - 0.02), 0.640, 0.480, 0.200, CREAM, 0.055, seg=4)
    OLD = srgb(0xC9A86A)
    put("Body", "Case", paint(case, lambda p: mix(CREAM, OLD, clamp(0.25 + 0.9 * speckle(p, 5) + 0.5 * (abs(p[0]) > 0.29) + 0.4 * (p[1] < CRT_Y - 0.2)))))
    crt = lambda x, y, out=0.0: np.array((x, CRT_Y + y, z + 0.080 + out))
    for x in (-0.283, 0.283):  # 角のねじ。右上は 1 本 ぬけている
        for y in (-0.200, 0.200):
            if (x > 0) and y > 0:
                put("Body", "Leather", ball("hole", O, crt(x, y), (0.013, 0.013, 0.003), mats["Shiny"], BLACK, 10, 4))
            else:
                put("Body", "Steel", *bolt(facing(crt(x, y, 0.002), (0, 0, 1), (x, 0.3, 0)), 0.016, STEEL_D))
    for s in (-1, 1):  # 横の みぞと、上のとって
        for i in range(4):
            put("Body", "Leather", tube("slot", O, [(s * 0.3205, CRT_Y - 0.10 + i * 0.045, z - 0.075), (s * 0.3205, CRT_Y - 0.10 + i * 0.045, z + 0.025)], 0.0075, mats["Shiny"], DARK, nv=5))
    put("Body", "Leather", tube("handle", O, spline([(-0.17, CRT_Y + 0.235, z), (-0.13, CRT_Y + 0.268, z), (0.13, CRT_Y + 0.268, z), (0.17, CRT_Y + 0.235, z)], 12), 0.014, mats["Shiny"], DARK, nv=8))
    crack = [(-0.315, -0.075), (-0.291, -0.100), (-0.298, -0.128), (-0.268, -0.150), (-0.272, -0.180)]
    put("Body", "Leather", tube("crack", O, [crt(x, y, 0.0015) for x, y in crack], [0.0055, 0.004, 0.0045, 0.003, 0.001], mats["Shiny"], BLACK, nv=4))
    put("Body", "Gold", slab("badge", lambda v: crt(-0.020, -0.193, 0.002) + np.asarray(v), 0.145, 0.052, 0.010, GOLD, 0.004))
    put("Body", "Leather", text("バグＴＶ", lambda v: crt(-0.020, -0.193, 0.0) + np.asarray(v), 0.031, 0.0078, DARK, depth=0.0012))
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
        put("Body", "Leather", ball("seat", O, (0.215 - i * 0.085, CRT_Y - 0.193, z + 0.080), (0.036, 0.036, 0.008), mats["Shiny"], DARK, 14, 6))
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
        nu, nv = 50, 18
        ridge = lambda u: abs(math.sin(u * 7 * math.pi)) ** 0.40

        def at(u, v, grow=0.0):
            t = (46 + 122 * v) * D
            wide = 104 * (1 - 0.50 * clamp((v - 0.45) / 0.55) ** 2) * (0.80 + 0.20 * math.sin(min(1, v * 3) * math.pi / 2))
            a = (1.6 + (wide - 1.6) * u) * D
            grow += 0.013 * ridge(u) * math.sin(math.pi * clamp(v * 0.96 + 0.02)) ** 0.4
            return c + (r + grow) * (s * math.sin(t) * math.sin(a), math.cos(t), -math.sin(t) * math.cos(a))
        away = lambda q: q - c
        o = sheet([at(i / (nu - 1), j / (nv - 1)) for i in range(nu) for j in range(nv)], nu, nv, SHELL, want=away)
        for i, q in enumerate(o.data.color_attributes["Color"].data):  # うねは 明るく、みぞは 暗く。外がわは 青く うつる
            u, v = (i // nv) / (nu - 1), (i % nv) / (nv - 1)
            col = mix(mix(SHELL, BLUE, 0.55 * u ** 1.6), SHELL_D, clamp((v - 0.45) / 0.55) * 0.85)
            q.color = (*mix(BLACK, mix(col, SHELL_L, 0.16 * clamp((ridge(u) - 0.85) / 0.15)), clamp((ridge(u) - 0.30) / 0.45)), 1)
        tree = bvh_of([o])
        put("Shell" + k, "Carapace", o)
        # うら
        put("Shell" + k, "Leather", sheet([at(i / 11, j / 9, -0.040) for i in range(12) for j in range(10)], 12, 10, TEAL_D, want=lambda q: c - q))
        t = np.linspace(0, 1, 18)
        rim = [at(0, v, -0.018) for v in t] + [at(u, 1, -0.018) for u in np.linspace(0, 1, 10)[1:]] + [at(1, v, -0.018) for v in t[::-1][1:]] + [at(u, 0, -0.018) for u in np.linspace(1, 0, 20)[1:-1]]
        put("Shell" + k, "Gold", tube("rim", O, rim, 0.026, mats["Shiny"], GOLD, nv=7, close=True))
        for v in (0.16, 0.30, 0.44, 0.58, 0.72):  # ふちの とげ
            q = at(1, v)
            thorn("Shell" + k, q, unit(q - c) * (1, 0.5, 0.4) + (s * 0.6, -0.35, 0), 0.105 - 0.05 * abs(v - 0.44), 0.030)
        # よせ集めの つぎあて: 左は鉄板、右はキー
        face_ = lambda az, y: facing(around(tree, s * (180 - az), y, 0.002, -0.05), around(tree, s * (180 - az), y, 0.1, -0.05) - around(tree, s * (180 - az), y, 0, -0.05))
        if s < 0:
            spot = lambda x, y, out=0.0: around(tree, -(180 - 33) + x, 0.905 + y - x * 0.0012, out + 0.014, -0.05)
            put("ShellL", "Steel", plate(spot, 21, 0.150, lambda q: mix(STEEL_D, STEEL, clamp(0.6 + speckle(q, 12))), 0.006, edge=0.010, kind="Steel"))
            for x in (-7.5, 7.5):
                for y in (-0.052, 0.052):
                    put("ShellL", "Steel", ball("rivet", O, spot(x, y, 0.008), 0.0125, mats["Shiny"], WHITE, 8, 5))
        else:
            for az, y, ch, col, turn in ((32, 0.93, "バ", CREAM, 0.15), (35, 0.62, "グ", PINK, -0.25), (60, 0.93, "！", YELLOW, 0.3)):
                keycap("ShellR", face_(az, y), ch, 0.105, col, WHITE if col is PINK else DARK, turn)
        n = 0 if s < 0 else 1
        w = lambda a: s * (180 - a)
        L = "LitShell" + k
        circuit(L, tree, [(w(22), 1.02), (w(22), 0.86), (w(44), 0.70), (w(44), 0.52)], 0 + n, z0=-0.05, r=0.0145)
        circuit(L, tree, [(w(48), 1.00), (w(48), 0.90), (w(70), 0.78), (w(70), 0.60)], 2 + n, z0=-0.05, r=0.0145)
        circuit(L, tree, [(w(9), 0.92), (w(9), 0.72), (w(24), 0.60), (w(24), 0.42)], 4 + n, z0=-0.05, r=0.0145)
        circuit(L, tree, [(w(74), 0.98), (w(84), 0.90), (w(84), 0.74)], 6 + n, z0=-0.05, r=0.0145)


def make_face(tree):
    """つぶつぶの複眼にふちどられた目。まぶたは 2 枚重ねの からり、まゆは とげのある角"""
    x, y, r = 0.212, 1.365, 0.160
    for s, k in ((-1, "L"), (1, "R")):
        e = on(tree, s * x, y) * (1, 0, 1) + (0, y, -r * 0.22)
        bone("Lid" + k, e)
        c = bone("Brow" + k, e + (0, r * 1.32, r * 0.2))
        rows = [(0.0, 1.140), (0.05, 1.165), (0.42, 1.120), (0.56, 1.070), (0.60, 1.150), (1.00, 1.110), (1.14, 1.070), (1.18, 1.145), (1.95, 1.080)]
        put("Lid" + k, "Carapace", paint(dome(e, r, rows, SHELL), lambda p, e=e: mix(SHELL_D, mix(SHELL, SHELL_L, 0.55), clamp((np.linalg.norm(p - e) / r - 1.075) / 0.075))))
        rim = lambda a, k_=1.13, dy=0.0: e + r * k_ * np.array((-math.cos(a), dy, math.sin(a)))
        put("Lid" + k, "Leather", tube("lash", O, [rim(a) for a in np.linspace(0.04, math.pi - 0.04, 22)], 0.0150, mats["Shiny"], BLACK, nv=6))
        # 複眼: くぼんだ ふちに、つぶが ならぶ
        ring = lambda a, R, out: on(tree, s * (x + math.sin(a * D) * R), y + math.cos(a * D) * R, out)
        put("Head", "Leather", tube("socket", O, [ring(a, 0.190, 0.0) for a in np.linspace(0, 360, 36, endpoint=False)], 0.0150, mats["Shiny"], DARK, nv=7, close=True))
        for i, a in enumerate(np.linspace(48, 142, 8)):
            put("Head", "Shiny", ball("facet", O, ring(a, 0.207, 0.010), 0.0180, mats["Shiny"], mix(CYAN, srgb(0x7A5BFF), i / 7), 9, 6))
        for px, py, R in ((0.448, 1.462, 0.030), (0.470, 1.392, 0.022)):  # 横の 小さな目
            q = on(tree, s * px, py, 0.004)
            put("Head", "Leather", ball("seat", O, q, R * 1.25, mats["Shiny"], DARK, 10, 7))
            n = unit(on(tree, s * px, py, 0.1) - q)
            put("Head", "Shiny", ball("eye", O, q + n * R * 0.55, R, mats["Shiny"], srgb(0xE01858), 12, 8), ball("glint", O, q + n * R * 1.38 + (-0.006, 0.010, 0), R * 0.24, mats["Shiny"], WHITE, 6, 4))
        # まゆ
        z = lambda dx: max(0.05, on(tree, c[0] + dx, c[1])[2] - c[2])
        path = spline([c + (-s * dx, dy, z(-s * dx) + 0.026) for dx, dy in ((0.150, -0.046), (0.075, -0.006), (-0.020, 0.018), (-0.110, 0.022), (-0.185, 0.062))], 14)
        w = np.interp(np.linspace(0, 1, 14), [0, 0.2, 0.5, 0.8, 1], [0.022, 0.048, 0.050, 0.032, 0.004])
        put("Brow" + k, "Carapace", paint(tube("brow", O, path, w * (1 + 0.07 * (np.arange(14) % 2)), mats["Shiny"], DARK, nv=11, flat=0.70, up=(0, 0, 1)), lambda p: mix(BLACK, SHELL_D, clamp((p[1] - c[1] - 0.030) / 0.03))))
        for i, L in ((3, 0.060), (6, 0.072), (9, 0.056)):
            thorn("Brow" + k, path[i] + (0, w[i] * 0.6, 0.004), (s * 0.55, 1, 0.12), L, 0.021, BLACK, nv=7)


def make_mouth(tree):
    """ひろったキーや金歯のまざった、ぎざぎざの口"""
    w, h, y0, lift, X = 0.262, 0.136, 1.098, 0.040, 0.0
    top = lambda u: y0 + 0.30 * w * u * u + lift * u
    low = lambda u: top(u) - h * max(0.0, 1 - u * u) ** 0.6
    vs = [on(tree, X + u * w, low(u) + (top(u) - low(u)) * v, 0.007) for u in np.linspace(-1, 1, 25) for v in np.linspace(0, 1, 7)]
    o = sheet(vs, 25, 7, DARK, want=lambda c: np.array((0, 0, 1.0)))
    put("Head", "Shiny", paint(o, lambda p: srgb(0x3A0A30) if p[1] > low(p[0] / w * 0.999) + 0.045 else srgb(0xC83C78)))
    ring = [on(tree, u * w, low(u), 0.010) for u in np.linspace(1.0, -1.0, 28)]
    put("Head", "Leather", tube("lip", O, ring, 0.0165, mats["Shiny"], DARK, nv=7))
    # 上くちびるは、はしの はね上がった からり
    u = np.linspace(-1.10, 1.10, 22)
    upper = tube("lip", O, [on(tree, q * w, top(np.clip(q, -1, 1)) + 0.012 + 0.10 * max(0, abs(q) - 1), 0.014) for q in u], 0.030 * np.sin(np.linspace(0.35, math.pi - 0.35, 22)) ** 0.5, mats["Shiny"], SHELL_D, nv=9)
    put("Head", "Carapace", paint(upper, lambda p: mix(BLACK, SHELL_D, clamp((p[1] - top(p[0] / w)) / 0.03))))

    def fang(u0, half, size, kind, col, up=False):
        edge = low if up else top
        sign = 1 if up else -1
        a, d, t = (on(tree, q * w, edge(np.clip(q, -1, 1)) + sign * e, 0.004 + 0.018 * (e > 0)) for q, e in ((u0 - half, 0), (u0 + half, 0), (u0, size)))
        mid = (a + d) / 2
        q = np.linspace(-0.08, 1, 7)
        r0 = np.linalg.norm(d - a) / 2
        put("Head", kind, paint(tube("tooth", O, [mid + (t - mid) * v for v in q], r0 * (1 - np.linspace(0, 1, 7)) ** 0.72 + 0.002, mats["Shiny"], col, nv=10, flat=0.45, up=(0, 0, 1)), lambda p: mix(tuple(np.array(col) * 0.72), col, clamp(abs(p[1] - mid[1]) / size / 0.45))))
    for u0, half, size in ((-0.80, 0.11, 0.045), (-0.56, 0.13, 0.090), (-0.02, 0.13, 0.082), (0.62, 0.13, 0.088), (0.84, 0.09, 0.040)):
        fang(u0, half, size, "Shiny", IVORY)
    fang(0.335, 0.125, 0.074, "Gold", GOLD)
    for u0 in (-0.42, 0.14, 0.47):
        fang(u0, 0.09, 0.046, "Shiny", IVORY, up=True)
    q = on(tree, -0.29 * w, top(-0.29) - 0.036, 0.008)  # 歯のかわりの キー
    keycap("Head", facing(q, (-0.05, -0.12, 1)), "バ", 0.070, CREAM, DARK, 0.10)
    for s in (-1, 1):  # 口もとの 小さな ひげ (しょくしゅ)
        q = on(tree, s * 0.120, 0.990, 0.0)
        path = spline([q, q + (s * 0.018, -0.030, 0.050), q + (s * 0.050, -0.030, 0.090), q + (s * 0.060, 0.005, 0.120)], 10)
        put("Head", "Leather", tube("palp", O, path, 0.017 * (1 - 0.35 * np.linspace(0, 1, 10)) * (1 + 0.22 * (np.arange(10) % 3 == 1)), mats["Shiny"], DARK, nv=8), )
        put("Head", "Gold", ball("tip", O, path[-1], 0.0165, mats["Shiny"], GOLD, 8, 6))


def make_head():
    h = bone("Head", (0, 1.06, 0))
    bone("LitHead", h)
    head = ball("head", O, (0, 1.345, 0.04), (0.560, 0.410, 0.440), mats["Shiny"], HEAD, 48, 30)
    reshape(head, lambda p: p + (0, 0, 0.05 * math.exp(-((p[1] - 1.12) / 0.14) ** 2) * clamp(p[2] / 0.4)))  # ほおと あご
    tree = bvh_of([head])
    put("Head", "Carapace", paint(head, lambda p: mix(mix(HEAD, SHELL_L, 0.45 * math.exp(-((p[1] - 1.20) / 0.07) ** 2) * clamp(p[2] / 0.3)), SHELL_D, clamp(0.75 * clamp((1.10 - p[1]) / 0.12) + 0.55 * clamp((p[1] - 1.56) / 0.08) + 0.6 * clamp(-p[2] / 0.3)))))
    make_face(tree)
    make_mouth(tree)
    # おでこから鼻先への うねと、小さな鼻の角
    line = [on(tree, 0, y, 0.004) for y in np.linspace(1.590, 1.290, 9)]
    put("Head", "Carapace", paint(tube("keel", O, line, [0.012, 0.020, 0.024, 0.024, 0.024, 0.026, 0.030, 0.034, 0.022], mats["Shiny"], SHELL, nv=9), lambda p: mix(SHELL_D, SHELL_L, clamp((p[2] - on(tree, p[0], p[1])[2]) / 0.03) * 0.6)))
    thorn("Head", on(tree, 0, 1.300, 0.012), (0, 1.0, 0.75), 0.120, 0.036, SHELL)
    for s in (-1, 1):
        # ほおの よろい板と、わきの とげ
        cheek = lambda x, y, out=0.0, s=s: around(tree, s * 85 + x, 1.300 + y, out, 0.04)
        put("Head", "Carapace", plate(cheek, 23, 0.330, lambda p: mix(SHELL_D, SHELL, clamp((p[1] - 1.12) / 0.3)), 0.014, edge=0.014, nu=6, nv=7))
        for y, L in ((-0.095, 0.085), (0.005, 0.115), (0.105, 0.090)):
            q = cheek(0, y, 0.010)
            thorn("Head", q, (s, 0.25, -0.12), L, 0.034)
        put("Head", "Steel", *bolt(facing(cheek(-s * 7.5, 0.140, 0.014), cheek(-s * 7.5, 0.140, 0.1) - cheek(-s * 7.5, 0.140)), 0.015, STEEL_D))
    c = bone("Crown", (0, 1.625, 0.04))
    for s in (-1, 1):
        k = 0 if s < 0 else 1
        circuit("LitHead", tree, [(s * 62, 1.46), (s * 70, 1.38), (s * 70, 1.26), (s * 56, 1.18)], 2 + k, z0=0.04)
        circuit("LitHead", tree, [(s * 100, 1.50), (s * 100, 1.34), (s * 118, 1.24), (s * 118, 1.10)], 6 + k, z0=0.04)

    # 金のかんむり。帯と、カブトムシの角
    band = [around(tree, a, 1.632 + 0.018 * math.cos(a * D), 0.012, 0.04) for a in np.linspace(0, 360, 48, endpoint=False)]
    put("Crown", "Gold", tube("band", O, band, 0.027, mats["Shiny"], GOLD, nv=10, close=True, flat=1.75, up=(0, 1, 0)))
    for dy in (-0.040, 0.040):
        put("Crown", "Gold", tube("edge", O, [p * (1, 1, 1) + (0, dy, 0) for p in np.array(band)], 0.016, mats["Shiny"], GOLD, nv=6, close=True, up=(0, 1, 0)))
    gem = around(tree, 0, 1.650, 0.036, 0.04)
    put("Crown", "Shiny", ball("gem", O, gem, (0.046, 0.040, 0.026), mats["Shiny"], PINK, 20, 12))
    for a in range(-165, 180, 30):  # つぶの かざり
        put("Crown", "Gold", ball("bead", O, around(tree, a, 1.632 + 0.018 * math.cos(a * D), 0.052, 0.04), 0.012, mats["Shiny"], GOLD, 8, 5))
    # なくした宝石のかわりの ナット
    q = around(tree, 52, 1.640, 0.034, 0.04)
    m = facing(q, around(tree, 52, 1.640, 0.2, 0.04) - q)
    put("Crown", "Steel", crisp(lathe("nut", lambda v: m(np.asarray(v, float)[:, [0, 2, 1]] * (1, -1, 1)), [(0.015, -0.014), (0.034, -0.014), (0.038, -0.006), (0.038, 0.010), (0.034, 0.016), (0.015, 0.016), (0.015, -0.014)], 6, mats["Shiny"], STEEL, closed=True)))
    for a in (-52, 128, -128):
        put("Crown", "Shiny", ball("gem", O, around(tree, a, 1.640, 0.034, 0.04), 0.026, mats["Shiny"], CYAN, 16, 10))

    def horn(pts, w0, w1, n=14):
        t = np.linspace(0, 1, n)
        wave = 1 + 0.045 * (np.arange(n) % 2) * (1 - t) * (n > 12)  # 根もとの しわ
        low = pts[0][1]
        put("Crown", "Gold", paint(tube("horn", O, spline(pts, n), (w0 + (w1 - w0) * t ** 0.8) * wave, mats["Shiny"], GOLD, nv=12), lambda p: mix(GOLD_D, GOLD, clamp((p[1] - low) / 0.14 + 0.15))), ball("end", O, pts[-1], w1 * 1.02, mats["Shiny"], GOLD, 12, 8))
    # まん中の大きな角は、先が ふたまたに分かれ、もう一度 分かれる
    horn([(0, 1.66, 0.22), (0, 1.80, 0.315), (0, 1.92, 0.340), (0, 2.00, 0.310)], 0.105, 0.056, 20)
    put("Crown", "Gold", ball("fork", O, (0, 2.005, 0.309), 0.060, mats["Shiny"], GOLD, 18, 12))
    tip = lambda p, r, col: put("Crown", "Shiny", ball("tip", O, p, r, mats["Shiny"], col, 14, 9))
    for s in (-1, 1):
        horn([(0, 2.00, 0.31), (s * 0.120, 2.035, 0.32), (s * 0.225, 2.110, 0.33), (s * 0.250, 2.205, 0.34)], 0.058, 0.018, 12)
        horn([(s * 0.115, 2.035, 0.32), (s * 0.105, 2.100, 0.33), (s * 0.075, 2.165, 0.335)], 0.042, 0.015, 7)
        horn([(s * 0.235, 1.645, 0.13), (s * 0.290, 1.750, 0.14), (s * 0.300, 1.855, 0.12), (s * 0.262, 1.945, 0.10)], 0.066, 0.024)
        horn([(s * 0.350, 1.625, -0.02), (s * 0.440, 1.700, -0.04), (s * 0.475, 1.790, -0.07), (s * 0.445, 1.870, -0.09)], 0.060, 0.022)
        if s < 0:  # 1 本は 折れて、テープでとめてある
            wrap_tape("Crown", (-0.297, 1.775, 0.137), (-0.300, 1.850, 0.123), 0.056)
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
        put("Jaw" + k, "Carapace", paint(tube("jaw", O, path[:15], w[:15] * (1 + 0.05 * (np.arange(15) % 3 == 0)), mats["Shiny"], SHELL, nv=13), lambda p: mix(SHELL, SHELL_D, clamp((1.03 - p[1]) / 0.06))))
        for i in (5, 9):  # あごの内がわの ぎざぎざ
            thorn("Jaw" + k, path[i] + (-s * w[i] * 0.55, 0.02, -w[i] * 0.2), (-s, 0.35, -0.1), 0.070, 0.026)
        put("Jaw" + k, "Gold", tube("tusk", O, path[13:], w[13:] + 0.006 * (1 - t[13:]), mats["Shiny"], GOLD, nv=14))


def segment(bn, L, r0, r1, col=SHELL):
    """うで・足の 1 節。上 (+y) へのびる。からりが 2 枚 重なる"""
    at = np.array((0.0, 0.10, 0.30, 0.52, 0.60, 0.605, 0.80, 0.96, 1.0))
    r = r0 + (r1 - r0) * at + np.array((-0.012, 0.012, 0.022, 0.018, 0.004, 0.018, 0.020, 0.006, -0.010))
    put(bn, "Carapace", crisp(paint(tube("seg", O, [(0, y * L, 0) for y in at], r, mats["Shiny"], col, nv=16), lambda p: mix(SHELL_D, col, clamp((math.hypot(p[0], p[2]) - min(r0, r1)) / 0.022))), 40))
    put(bn, "Leather", ball("joint", O, (0, 0, 0), r0 * 1.10, mats["Shiny"], DARK, 14, 9))
    put(bn, "Gold", tube("ring", O, [(math.sin(a) * (r1 + 0.012), L * 0.88, math.cos(a) * (r1 + 0.012)) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], 0.013, mats["Shiny"], GOLD, nv=6, close=True, up=(0, 1, 0)))
    for s in (-1, 1):  # 関節の じく
        put(bn, "Steel", crisp(tube("pin", O, [(s * r0 * 0.9, 0, 0), (s * (r0 * 1.10 + 0.012), 0, 0)], [0.034, 0.030], mats["Shiny"], STEEL, nv=8), 30))


def make_limbs():
    segment("Thigh", 0.25, 0.105, 0.084)
    segment("Shin", 0.25, 0.082, 0.098)
    put("Shin", "Gold", tube("thorn", O, [(0, 0.03, 0.05), (0, 0.045, 0.115), (0, 0.075, 0.155)], [0.050, 0.034, 0.010], mats["Shiny"], GOLD, nv=12))
    # ブーツ。原点は足首、底は -0.11
    boot = ball("boot", O, (0, -0.010, 0.055), (0.155, 0.125, 0.225), mats["Shiny"], SHELL, 24, 12)
    reshape(boot, lambda p: np.array((p[0], max(p[1], -0.085), p[2])))
    put("Boot", "Carapace", paint(boot, lambda p: mix(SHELL_D, SHELL, clamp((p[1] + 0.07) / 0.12))))
    put("Boot", "Gold", tube("band", O, [(math.sin(a) * 0.150, 0.012 + 0.058 * math.cos(a) ** 2 * (abs(a) < 1.6), 0.055 + math.cos(a) * 0.150) for a in np.linspace(-1.5, 1.5, 16)], 0.014, mats["Shiny"], GOLD, nv=6, up=(0, 1, 0)))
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
    t = np.linspace(0, 1, 60)
    put("Scepter", "Leather", tube("wire", O, [(math.sin(q * 44) * 0.032, -0.34 + 0.76 * q, math.cos(q * 44) * 0.032) for q in t], 0.0095, mats["Shiny"], TEAL, nv=5, up=(0, 1, 0)))
    wrap_tape("Scepter", (0, 0.175, 0), (0, 0.255, 0), 0.045)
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
    put("Tap", "Case", slab("box", lambda v: np.asarray(v) + (0, 0.095, 0), 0.380, 0.100, 0.180, CREAM, 0.028))
    for x in (-0.095, 0.095):
        put("Tap", "Leather", ball("hole", O, (x, 0.145, 0), (0.074, 0.008, 0.074), mats["Shiny"], DARK, 20, 6))
        for z in (-0.092, 0.092):
            put("Tap", "Leather", tube("wheel", O, [(x * 1.3, 0.044, z - 0.018), (x * 1.3, 0.044, z + 0.018)], 0.044, mats["Shiny"], DARK, nv=18))
    put("Tap", "Shiny", ball("lamp", O, (0.150, 0.100, 0.090), (0.020, 0.020, 0.012), mats["Shiny"], PINK, 12, 7))
    put("Tap", "Leather", text("でんげん", lambda v: np.asarray(v) + (-0.030, 0.097, 0.0905), 0.058, 0.0, DARK, depth=0.0015))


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
        put_drop("Cable", "Carapace", tube("post", O, [(s * 1.10, 0.10, 0), (s * 1.10, 3.30, 0)], 0.085, mats["Shiny"], SHELL, nv=20))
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
    put_drop("Cable", "Case", slab("socket", lambda v: np.asarray(v) + (-0.52, y, 0.08), 0.74, 0.84, 0.36, CREAM, 0.10, seg=5))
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
        put_drop("Laser", "Carapace", tube("post", O, [(s * 0.86, 0.08, 0), (s * 0.86, 0.80, 0)], [0.105, 0.085], mats["Shiny"], SHELL, nv=22))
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
for n in ("Carapace", "Case"):  # かたい からりと、古いプラスチック
    mats[n] = material(n)
make_body()
make_shells()
make_head()
make_limbs()
make_power()
make_wing()
make_drops()
for (bn, _), objs in parts.items():  # 光る線と画面のほかは、UV を外して軽くする
    for o in objs:
        while not bn.startswith(("Lit", "Screen")) and not bn.endswith("Glow") and o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
KINDS = ("Leather", "Shiny", "Gold", "Steel", "Carapace", "Case")
top = ("Head", "BrowL", "BrowR", "LidL", "LidR", "Crown")
same = {n + k: tuple(n + q for q in KINDS) for n in ("Cable", "Laser", "Window") for k in KINDS}
finish({**same, "Head": top, "Crown": ("Crown", "Head"), "LidL": ("LidL", "Head"), "LidR": ("LidR", "Head"), "Body": ("Body", "ShellL", "ShellR"), "ShellL": ("ShellL", "Body"), "ShellR": ("ShellR", "Body"), "JawL": ("JawL", "Head"), "JawR": ("JawR", "Head")})
