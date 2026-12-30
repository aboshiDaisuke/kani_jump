"""ネコ部長 (五反田のボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_gotanda.py -- src/models/boss_gotanda.glb

みくちゃんと同じ材料で作る。毛糸のふさ・フェルトの絵は mikuchan.glb の物をゲーム側で使い回すので、ここには形だけを入れる。
座標はゲームと同じ「x: 右, y: 上, z: 正面」。1 = みくちゃんの 1 m (ゲーム側で大きくする)。

glb に入るもの
  <骨>_<材質>   骨ごとの部品。材質は Felt (フェルト) / Knit (毛糸の編み地) / Gold / Leather / Shiny (つや)。頂点の色に、重なりの影を焼きこんである
  Pivot_<骨>    骨の付け根の場所 (親は src/boss.js の BONES)
  Roots         毛を植える点の表。_skin: 面の向き、_coat: (色の番号, 骨の番号, 0)。前が毛束、後ろが糸くず。どちらも先頭から n 個取っても均等
  目の玉は、みくちゃんの物をゲーム側で使う (場所は boss.js の EYES)
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_mikuchan import (  # noqa: E402
    COLS, FELT_SIZE, LOCKS, OUT, ROWS, SS, Canvas, Seat, activate, apply_modifiers, b, ball, box_uv, bvh_of, farthest_order, g, grid_faces, join, lathe,
    make_image, material, new_object, outward, paint, points, rng, srgb, surface_samples, tris, tube, unit,
)

FUR_BONES = ("Head", "BrowL", "BrowR", "HandL", "HandR", "Tail1", "Tail2", "Tail3", "Tail4")  # boss.js と同じ順
ORANGE, STRIPE, WHITE, BROWN = range(4)

NAVY, NAVY_DARK, NAVY_LIGHT = srgb(0x3A4C7E), srgb(0x1A2850), srgb(0x313F66)
GREY, SHIRT, THREAD = srgb(0x56607A), srgb(0xF4F1EA), srgb(0xF2E3BE)
RED, GOLD, LEATHER = srgb(0xD2202B), srgb(0xFFC44A), srgb(0x7A3F1C)
PINK, WOOD, INK = srgb(0xF58CA0), srgb(0xD79A56), srgb(0xE0262C)

O = Seat((0, 0, 0))
parts = {}  # (骨, 材質) -> [部品]
pivots = {}
felt = shiny = knit = gold = leather = None
KNIT = 0.272  # 編み地の絵 1 枚分の長さ (m)。8 目 x 10 段


def put(bone, kind, *objs):
    parts.setdefault((bone, kind), []).extend(objs)
    return objs[0]


def bone(name, p):
    pivots[name] = np.array(p, float)
    return pivots[name]


# --- 体 ---------------------------------------------------------------------

def spline(pts, n):
    """点を通る、なめらかな曲線"""
    p = np.array(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for x in np.linspace(0, len(pts) - 1 - 1e-9, n):
        i, t = int(x), x % 1
        a, q, c, d = p[i:i + 4]
        out.append((2 * q + (c - a) * t + (2 * a - 5 * q + 4 * c - d) * t * t + (3 * q - a - 3 * c + d) * t ** 3) / 2)
    return np.array(out)


BODY = spline([(0.0, 0.300), (0.40, 0.305), (0.515, 0.36), (0.565, 0.52), (0.580, 0.68), (0.530, 0.86), (0.440, 1.01), (0.300, 1.12), (0.0, 1.16)], 44)
BODY[:, 0] = np.maximum(BODY[:, 0], 0)


def belly(v):
    """回した形を、前におなかの出た体にする"""
    v = np.array(v, float)
    k = np.exp(-((v[:, 1] - 0.64) / 0.26) ** 2)
    front = np.clip(v[:, 2] / 0.58, 0, 1)
    v[:, 2] = v[:, 2] * 0.86 + 0.09 * k * front
    return v


def knit_maps(size=512, cols=8, rows=10):
    """メリヤス編み。よった毛糸の V の字を、1 目ずつ描く"""
    n = size * SS
    c = Canvas(n, n, wrap=True)
    r = np.random.default_rng(11)
    w, h = n / cols, n / rows
    t = np.linspace(0, 1, 30)
    for j in range(rows):
        for i in range(cols):
            for s in (-1, 1):
                wob = r.normal(0, 0.012, 2) * w
                mx = (i + 0.5) * w + s * w * (0.085 + 0.33 * t) + s * w * 0.05 * np.sin(math.pi * t) + wob[0]
                my = (j - 0.30) * h + 1.78 * h * t + wob[1]
                mz = 30 * np.sin(math.pi * t) ** 0.8
                for k in range(30):  # よりのかかった糸
                    a = r.uniform(0, 6.283) + 3.4 * t * s
                    q = math.sqrt(r.uniform(0.15, 1)) * w * 0.200 * (0.72 + 0.28 * np.sin(math.pi * t))
                    x, z = mx + q * np.cos(a) + np.cumsum(r.normal(0, 0.25, 30)), mz + q * np.sin(a)
                    c.fiber(np.stack([x, my + r.uniform(-3, 3)], 1), z, r.uniform(1.7, 3.0), r.uniform(0.62, 0.95) + (0.3 if r.random() < 0.06 else 0))
            for _ in range(2):  # 目からはみ出した毛羽
                a = r.uniform(0, 6.283) + np.cumsum(r.normal(0, 0.2, 14))
                xy = np.cumsum(np.stack([np.cos(a), np.sin(a)], 1) * 5, 0) + ((i + r.random()) * w, (j + r.random()) * h)
                c.fiber(xy, np.full(14, 46.0), 1.3, 0.95)
    shade, ao, nrm, alpha = c.result(SS, 8, 0.030)
    v = np.clip(shade * (0.30 + 0.70 * np.clip(ao, 0, 1.1)) * 1.02, 0.03, 1)
    v = np.where(alpha > 0.5, v, 0.05)
    ln = np.linalg.norm(nrm, axis=2, keepdims=True)
    nn = np.where(ln > 0.05, nrm / np.maximum(ln, 1e-3), (0, 0, 1))
    return np.repeat(v[..., None], 3, 2), nn * 0.5 + 0.5


def axis_uv(o, p, q, around):
    """p → q の軸にまきつく編み地。around: ひとまわりの枚数"""
    p, q = np.array(p, float), np.array(q, float)
    d = unit(q - p)
    x = unit(np.cross(d, (0.3, 0.1, 1)))
    y = np.cross(d, x)
    me = o.data
    at = np.array([g(v.co) for v in me.vertices]) - p
    ang, along = np.arctan2(at @ y, at @ x) / (2 * math.pi), at @ d / KNIT
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for f in me.polygons:
        first = None
        for li in f.loop_indices:
            i = me.loops[li].vertex_index
            a = ang[i] if first is None else first + (ang[i] - first + 0.5) % 1 - 0.5
            first = a if first is None else first
            layer.data[li].uv = (a * around, along[i])
    return o


def reshape(o, fn):
    """頂点を動かす。fn(ゲーム座標) → ゲーム座標"""
    for v in o.data.vertices:
        v.co = b(fn(g(v.co)))
    o.data.update()
    return o


def creases(p):
    """ボタンに引っぱられて寄るしわと、わきのたるみ"""
    if p[2] > 0.1:
        x, y = p[0] - 0.02, p[1] - 0.585
        a, d = math.atan2(y, x), math.hypot(x, y)
        k = math.exp(-((d - 0.26) / 0.16) ** 2)
        p = p * (1, 1, 1 + 0.030 * k * math.cos(a * 7 + 0.6) * abs(math.cos(a)))
    k = math.exp(-((abs(p[0]) - 0.50) / 0.10) ** 2) * math.exp(-((p[1] - 0.72) / 0.22) ** 2)
    return p * (1 + 0.022 * k * math.sin(p[1] * 46 + p[2] * 9), 1, 1)


body = tree = None


def on(x, y, out=0.0, back=False):
    """体の表面で、正面 (back = うしろ) から見て (x, y) にある点"""
    s = -1 if back else 1
    hit, n, _, _ = tree.ray_cast(b((x, y, 3 * s)), b((0, 0, -s)))
    if hit is None:
        hit, n, _, _ = tree.find_nearest(b((x, y, 0.4 * s)))
    n = g(n)
    if n[2] * s < 0:
        n = -n
    return g(hit) + n * out


def cloth(name, fn, nu, nv, out, thick, color, back=False, mat=None, puff=0.0):
    """体にそわせる布。fn(u, v) → 正面から見た (x, y)"""
    vs = []
    for i in range(nu):
        for j in range(nv):
            u, v = i / (nu - 1), j / (nv - 1)
            x, y = fn(u, v)
            swell = puff * (math.sin(math.pi * u) * math.sin(math.pi * v)) ** 0.5 if puff else 0
            vs.append(on(x, y, out + swell, back))
    o = new_object(name, vs, grid_faces(nu, nv), mat or felt)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    want = b((0, 0, -1 if back else 1))
    if sum((f.normal.dot(want) * f.calc_area() for f in bm.faces)) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    m = o.modifiers.new("t", "SOLIDIFY")
    m.thickness, m.offset = thick, 0
    e = o.modifiers.new("b", "BEVEL")
    e.width, e.segments, e.limit_method, e.angle_limit = thick * 0.42, 2, "ANGLE", math.radians(50)
    apply_modifiers(o)
    o.data.shade_smooth()
    box_uv(o, FELT_SIZE)
    return paint(o, color)


def quadrilateral(p00, p10, p01, p11):
    a, c, d, e = (np.array(p, float) for p in (p00, p10, p01, p11))
    return lambda u, v: tuple((a * (1 - u) + c * u) * (1 - v) + (d * (1 - u) + e * u) * v)


def stitches(path, dash=0.030, gap=0.022, r=0.0062, color=THREAD, lift=0.004):
    """布にうまった縫い目。path は表面の点"""
    path = np.array(path, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    at = lambda d: np.stack([np.interp(d, s, path[:, k]) for k in range(3)], -1)
    out = []
    x = gap / 2
    while x + dash < s[-1]:
        out.append(tube("st", O, at(np.linspace(x, x + dash, 4)), [r * 0.6, r, r, r * 0.6], felt, color, nv=5))
        x += dash + gap
    return out


def make_body():
    global body, tree
    body = lathe("jacket", O, BODY, 72, knit, NAVY, closed=True, uscale=13, vscale=1 / KNIT)
    v = belly([g(q.co) for q in body.data.vertices])
    for q, p in zip(body.data.vertices, v):
        q.co = b(p)
    body.data.update()
    reshape(body, creases)
    tree = BVHTree.FromPolygons([q.co for q in body.data.vertices], [tuple(f.vertices) for f in body.data.polygons])
    put("Body", "Knit", body)

    # シャツ → ネクタイ → えり、の順に重ねる
    v_low = 0.70
    put("Body", "Felt", cloth("shirt", lambda u, v: ((u - 0.5) * 2 * (0.012 + 0.205 * v ** 0.9), v_low + (1.115 - v_low) * v), 9, 12, 0.006, 0.014, SHIRT))
    for s in (-1, 1):
        # 背広のえり。上は首のうしろへ、下はボタンへ細くなる
        lapel = spline([(0.012, v_low - 0.015), (0.125, 0.86), (0.200, 0.985), (0.225, 1.10)], 12)
        outer = spline([(0.030, v_low - 0.02), (0.235, 0.855), (0.335, 0.925), (0.325, 1.06)], 12)

        def fn(u, v, s=s, a=lapel, c=outer):
            i = v * 11
            k = min(10, int(i))
            f = lambda q: q[k] + (q[k + 1] - q[k]) * (i - k)
            p = f(a) * (1 - u) + f(c) * u
            return s * p[0], p[1]
        put("Body", "Felt", cloth("lapel", fn, 6, 12, 0.026, 0.024, NAVY_LIGHT))
        put("Body", "Felt", *stitches([on(s * p[0], p[1], 0.041) for p in outer * 0.9 + lapel * 0.1]))
        # シャツのえり
        put("Body", "Felt", cloth("collar", quadrilateral((s * 0.015, 1.075), (s * 0.165, 1.000), (s * 0.060, 1.135), (s * 0.235, 1.115)), 5, 4, 0.050, 0.022, SHIRT))
        # 腰のポケットのふた
        put("Body", "Felt", cloth("flap", quadrilateral((s * 0.265, 0.520), (s * 0.450, 0.545), (s * 0.255, 0.600), (s * 0.440, 0.622)), 6, 4, 0.016, 0.020, NAVY_LIGHT))
        put("Body", "Felt", *stitches([on(s * (0.275 + 0.165 * t), 0.536 + 0.024 * t, 0.029) for t in np.linspace(0, 1, 6)]))
    # 前の合わせ目と、すそへ開くカーブ
    edge = spline([(0.015, v_low - 0.01), (0.020, 0.58), (0.030, 0.46), (0.085, 0.36), (0.150, 0.318)], 20)
    put("Body", "Felt", tube("edge", O, [on(x, y, 0.004) for x, y in edge], 0.013, felt, NAVY_LIGHT, nv=6))
    put("Body", "Felt", *stitches([on(x + 0.034, y, 0.006) for x, y in edge]))
    ring = []
    for a in np.linspace(0, 2 * math.pi, 72, endpoint=False):
        d = np.array((math.sin(a), 0, math.cos(a)))
        hit, n, _, _ = tree.ray_cast(b(d * 3 + (0, 0.385, 0)), b(-d))
        ring.append(g(hit) + g(n) * 0.004)
    put("Body", "Felt", *stitches(ring, 0.034, 0.028))
    # 大きな金ボタン
    for y in (0.655, 0.515):
        c, n = on(0.060, y, 0.012), unit(on(0.060, y, 0.1) - on(0.060, y, 0))
        put("Body", "Gold", button(c, n, 0.043, GOLD))
    # むねポケットと、のぞくハンカチ
    put("Body", "Felt", cloth("pocket", quadrilateral((0.300, 0.800), (0.425, 0.815), (0.298, 0.842), (0.420, 0.857)), 5, 3, 0.018, 0.020, NAVY_LIGHT))
    for k, (x, h) in enumerate(((0.325, 0.045), (0.362, 0.062), (0.398, 0.043))):
        put("Body", "Felt", cloth("hanky", lambda u, v, x=x, h=h: (x + (u - 0.5) * 0.050 * (1 - v * 0.8), 0.848 + h * v), 4, 4, 0.012 + 0.004 * k, 0.014, RED))
    # 名ふだ「部長」
    tag_c, tag_n = on(-0.345, 0.835, 0.018), unit(on(-0.345, 0.835, 0.1) - on(-0.345, 0.835, 0))
    m = facing(tag_c, tag_n)
    put("Body", "Gold", slab("tag", m, 0.170, 0.082, 0.020, GOLD, mat=gold))
    put("Body", "Shiny", slab("tag2", m, 0.150, 0.062, 0.027, srgb(0xFFF7E2)))
    put("Body", "Shiny", text("部長", m, 0.056, 0.0155, NAVY_DARK))
    # 背中: まん中の縫い目、すその切れこみ、横のベルト
    put("Body", "Felt", *stitches([on(0.0, y, 0.004, True) for y in np.linspace(1.08, 0.36, 26)]))
    put("Body", "Felt", cloth("belt", quadrilateral((-0.20, 0.655), (0.20, 0.655), (-0.20, 0.725), (0.20, 0.725)), 9, 3, 0.014, 0.022, NAVY_LIGHT, back=True))
    for s in (-1, 1):
        c, n = on(s * 0.165, 0.69, 0.024, True), unit(on(s * 0.165, 0.69, 0.1, True) - on(s * 0.165, 0.69, 0, True))
        put("Body", "Gold", button(c, n, 0.026, GOLD))
    collar = [on(x, y, 0.028, True) for x, y in spline([(-0.27, 1.085), (-0.14, 1.060), (0, 1.050), (0.14, 1.060), (0.27, 1.085)], 20)]
    put("Body", "Felt", tube("collar_back", O, collar, 0.040, felt, NAVY_LIGHT, nv=8, flat=0.6, up=(0, 0.3, -1)))
    # 首もと
    put("Body", "Felt", lathe("neck", O, [(0.225, 1.06), (0.245, 1.10), (0.235, 1.17), (0.0, 1.18)], 32, felt, SHIRT, closed=True))


def facing(c, n, up=(0, 1, 0)):
    """中心 c、n を正面に向けた置き方"""
    z = unit(np.array(n, float))
    x = unit(np.cross(up, z))
    y = np.cross(z, x)
    return lambda v: np.asarray(v, float) @ np.stack([x, y, z]) + c


def button(c, n, r, color):
    m = facing(c, n)
    prof = [(0, -0.2), (0.9, -0.2), (1.0, 0.05), (0.96, 0.28), (0.82, 0.36), (0.68, 0.22), (0, 0.18)]
    o = lathe("button", lambda v: m(np.asarray(v)[:, [0, 2, 1]] * (1, -1, 1)), [(p * r, q * r) for p, q in prof], 20, gold, color, closed=True)
    holes = [lathe("hole", lambda v, x=x, y=y: m(np.asarray(v)[:, [0, 2, 1]] * (1, -1, 1) + (x * r, y * r, 0)), [(0, 0.10 * r), (0.11 * r, 0.10 * r), (0.11 * r, 0.21 * r), (0, 0.215 * r)], 8, gold, LEATHER, closed=True) for x, y in ((-0.24, 0.24), (0.24, 0.24), (-0.24, -0.24), (0.24, -0.24))]
    return join("button", [o] + holes)


def slab(name, seat, w, h, d, color, bevel=0.012, mat=None, seg=3):
    """角の丸い板。seat で置く"""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    for v in o.data.vertices:
        v.co = (v.co.x * w, v.co.y * d, v.co.z * h)
    e = o.modifiers.new("b", "BEVEL")
    e.width, e.segments = min(bevel, d * 0.49, h * 0.49), seg
    apply_modifiers(o)
    at = seat([g(v.co) for v in o.data.vertices])
    for v, p in zip(o.data.vertices, at):
        v.co = b(p)
    o.data.update()
    o.data.shade_smooth()
    activate(o)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(40))
    apply_modifiers(o)
    o.data.materials.append(mat or shiny)
    box_uv(o, FELT_SIZE)
    return paint(o, color)


FONT = None


def text(s, seat, size, z, color, depth=0.006, mat=None):
    global FONT
    FONT = FONT or bpy.data.fonts.load("/System/Library/Fonts/ヒラギノ角ゴシック W7.ttc")
    c = bpy.data.curves.new("t", "FONT")
    c.body, c.font, c.align_x, c.align_y, c.size, c.extrude, c.resolution_u = s, FONT, "CENTER", "CENTER", size, depth / 2, 2
    o = bpy.data.objects.new("t", c)
    bpy.context.scene.collection.objects.link(o)
    activate(o)
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.active_object
    at = seat([(v.co.x, v.co.y, v.co.z + z) for v in o.data.vertices])
    for v, p in zip(o.data.vertices, at):
        v.co = b(p)
    o.data.update()
    o.data.materials.clear()
    o.data.materials.append(mat or shiny)
    box_uv(o, FELT_SIZE)
    return paint(o, color)


def make_tie():
    """結び目から先がゆれるネクタイ"""
    bone("Tie", on(0, 1.055, 0.04))
    put("Tie", "Felt", cloth("knot", lambda u, v: ((u - 0.5) * 2 * (0.040 + 0.026 * v), 1.000 + 0.085 * v), 6, 5, 0.062, 0.050, RED, puff=0.012))
    wid = lambda v: 0.036 + 0.062 * v ** 0.8 if v < 0.86 else (0.036 + 0.062 * 0.86 ** 0.8) * (1 - v) / 0.14
    put("Tie", "Felt", cloth("blade", lambda u, v: ((u - 0.5) * 2 * max(0.002, wid(v)), 1.005 - 0.375 * v), 7, 18, 0.050, 0.026, RED, puff=0.010))
    for v in (0.22, 0.42, 0.62):  # ななめのしま
        w = wid(v) * 0.94
        put("Tie", "Felt", tube("band", O, [on(x, 1.005 - 0.375 * v + x * 0.55, 0.066 + 0.008 * (1 - (x / w) ** 2)) for x in np.linspace(-w, w, 9)], 0.013, felt, THREAD, nv=6, flat=0.5))
    y = 0.835
    put("Tie", "Gold", tube("clip", O, [on(x, y, 0.076) for x in np.linspace(-0.085, 0.085, 7)], 0.013, gold, GOLD, nv=8))


# --- 足 ---------------------------------------------------------------------

def make_legs():
    for s, k in ((-1, "L"), (1, "R")):
        c = bone("Foot" + k, (s * 0.235, 0.33, 0.02))
        at = lambda v, c=c: np.asarray(v, float) + (c[0], 0, c[2])
        trouser = lathe("trouser", at, [(0, 0.42), (0.17, 0.42), (0.195, 0.34), (0.190, 0.22), (0.198, 0.150), (0.185, 0.125), (0.0, 0.125)], 36, knit, GREY, closed=True, uscale=4, vscale=1 / KNIT)
        put("Foot" + k, "Knit", reshape(trouser, lambda p, c=c: p + (np.array((p[0] - c[0], 0, p[2] - c[2])) * 0.075 * math.sin(p[1] * 85 + 3 * math.atan2(p[0] - c[0], p[2] - c[2])) if p[1] < 0.30 else 0)))
        put("Foot" + k, "Felt", *stitches([at([(math.sin(a) * 0.200, 0.168, math.cos(a) * 0.200)])[0] for a in np.linspace(0, 2 * math.pi, 40)], 0.026, 0.024))
        shoe = ball("shoe", at, (s * 0.02, 0.085, 0.085), (0.165, 0.105, 0.255), leather, LEATHER, 40, 26)
        toe = lambda p, c=c: p[2] - c[2]
        paint(shoe, lambda p: tuple(np.array(LEATHER) * (1.5 if abs(toe(p) - 0.215) < 0.012 else 0.62 + 0.55 * np.clip((p[1] - 0.05) / 0.12, 0, 1)) * (0.72 if toe(p) > 0.225 else 1)))
        for v in shoe.data.vertices:
            v.co.z = max(v.co.z, 0.030)
        put("Foot" + k, "Leather", shoe)
        welt = [at([(s * 0.02 + math.sin(a) * 0.166, 0.050, 0.085 + math.cos(a) * 0.256)])[0] for a in np.linspace(0, 2 * math.pi, 60)]
        put("Foot" + k, "Felt", *stitches(welt, 0.022, 0.018, 0.0055))
        put("Foot" + k, "Leather", lathe("sole", lambda v, at=at, s=s: at(np.asarray(v) * (0.172, 1, 0.262) + (s * 0.02, 0, 0.085)), [(0, 0.0), (0.98, 0.0), (1.0, 0.012), (1.0, 0.034), (0.95, 0.044), (0, 0.044)], 32, leather, srgb(0x33190C), closed=True))
        for z in (0.245, 0.210, 0.175):  # くつひも
            put("Foot" + k, "Felt", tube("lace", at, [(s * 0.02 + x, 0.085 + 0.106 * math.sqrt(max(0, 1 - (x / 0.165) ** 2 - ((z - 0.085) / 0.255) ** 2)) + 0.004, z) for x in np.linspace(-0.062, 0.062, 7)], 0.011, felt, THREAD, nv=6))


# --- うで -------------------------------------------------------------------

SHOULDER, ELBOW, WRIST = np.array((0.415, 0.985, 0.0)), np.array((0.665, 0.800, 0.045)), np.array((0.800, 0.560, 0.150))
fur_shapes = {}  # 骨 -> 毛の下地


def sleeve(o, p, q, bend):
    """そで。ひじ (bend: 0 = 付け根、1 = 先) に寄るほど、横じわが深い"""
    p, d = np.array(p, float), np.array(q, float) - np.array(p, float)
    size = d.dot(d)

    def fold(v):
        t = (v - p).dot(d) / size
        out = v - (p + d * t)
        k = math.exp(-((t - bend) / 0.34) ** 2) * (1 if 0 < t < 1 else 0.3)
        return v + out * 0.085 * k * math.sin(t * 34 + 1.8 * math.sin(3 * math.atan2(out[1], out[2])))
    return axis_uv(reshape(o, fold), p, q, 4)


def make_arms():
    for s, k in ((-1, "L"), (1, "R")):
        m = np.array((s, 1, 1))
        a, e, w = SHOULDER * m, ELBOW * m, WRIST * m
        bone("Arm" + k, a), bone("Fore" + k, e), bone("Hand" + k, w)
        cap = lambda p, q, r0, r1, n=14: (
            [p + (q - p) * t for t in np.concatenate([[-0.34, -0.28, -0.16], np.linspace(0, 1, n), [1.10, 1.17, 1.20]])],
            np.concatenate([[0.05 * r0 / 0.15, r0 * 0.68, r0 * 0.92], np.linspace(r0, r1, n), [r1 * 0.88, r1 * 0.62, r1 * 0.06]]))
        put("Arm" + k, "Knit", sleeve(tube("upper", O, *cap(a, e, 0.158, 0.140, 22), knit, NAVY, nv=28), a, e, 1.0))
        ts = np.array([-0.42, -0.36, -0.22, 0, 0.25, 0.5, 0.72, 0.86, 0.90, 0.90])
        rs = np.array([0.01, 0.085, 0.128, 0.142, 0.142, 0.146, 0.156, 0.160, 0.150, 0.09])
        tt = np.concatenate([ts[:3], np.linspace(0, 0.86, 24), ts[8:]])
        put("Fore" + k, "Knit", sleeve(tube("lower", O, [e + (w - e) * t for t in tt], np.concatenate([rs[:3], np.interp(np.linspace(0, 0.86, 24), ts[3:8], rs[3:8]), rs[8:]]), knit, NAVY, nv=28), e, w, 0.0))
        d = unit(w - e)
        put("Fore" + k, "Felt", tube("cuff", O, [e + (w - e) * t for t in (0.80, 0.90, 1.00, 1.03, 1.03)], [0.140, 0.146, 0.150, 0.140, 0.08], felt, SHIRT, nv=20))
        x = unit(np.cross(d, (0, 0, 1)))
        y = np.cross(d, x)
        ringp = lambda t, r: [e + (w - e) * t + (x * math.cos(q) + y * math.sin(q)) * r for q in np.linspace(0, 2 * math.pi, 30)]
        put("Fore" + k, "Felt", *stitches(ringp(0.74, 0.162), 0.026, 0.022))
        side = unit(np.array((s * 1.0, 0.25, 0.15)) - d * d.dot((s * 1.0, 0.25, 0.15)))
        for t in (0.52, 0.64):  # そでのボタン
            put("Fore" + k, "Gold", button(e + (w - e) * t + side * 0.150, side, 0.021, GOLD))
        # 手: まるい肉球の手。4 本の指と親指
        c = w + d * 0.135
        z = unit(np.array((-s * 0.35, 0.0, 1.0)) - d * d.dot((-s * 0.35, 0.0, 1.0)))
        x = np.cross(d, z)
        lumps = [ball("p", O, c, 0.150, None, WHITE_C, 20, 14)]
        for i in (-1, 0, 1):
            lumps.append(ball("f", O, c + d * (0.100 - 0.018 * abs(i)) + x * i * 0.092 + z * 0.018, 0.072, None, WHITE_C, 14, 10))
        lumps.append(ball("t", O, c - x * s * 0.0 + unit(x * (-1 if (x[0] * s) > 0 else 1) + z * 0.5) * 0.140 - d * 0.02, 0.064, None, WHITE_C, 14, 10))
        fur_shapes["Hand" + k] = blend(lumps, 0.022, 3)
        palm = facing(c + z * 0.150 + d * 0.0, z, up=d)
        put("Hand" + k, "Felt", ball("pad", palm, (0, -0.012, 0.018), (0.062, 0.050, 0.030), felt, PINK, 18, 10))
        for i in (-1, 0, 1):
            put("Hand" + k, "Felt", ball("bean", palm, (i * 0.066, 0.080 - 0.014 * abs(i), 0.004), (0.026, 0.030, 0.022), felt, PINK, 12, 8))


WHITE_C = (1, 1, 1)


def blend(objs, voxel, smooth):
    """いくつかの玉を、つなぎ目のない 1 つの形にする"""
    o = join("blend", objs)
    r = o.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size = "VOXEL", voxel
    s = o.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = 0.6, smooth
    apply_modifiers(o)
    o.data.shade_smooth()
    return o


# --- 頭 ---------------------------------------------------------------------

HEAD = np.array((0, 1.50, 0.02))
EYE_AT, EYE_R = np.array((0.205, 1.585, 0.395)), 0.155


eyes = []


def make_head():
    bone("Head", (0, 1.16, 0.0))
    lumps = [ball("skull", O, HEAD, (0.600, 0.430, 0.470), None, WHITE_C, 32, 22),
             ball("chin", O, (0, 1.275, 0.18), (0.36, 0.145, 0.27), None, WHITE_C, 24, 14)]
    for s in (-1, 1):
        lumps.append(ball("cheek", O, (s * 0.375, 1.395, 0.12), (0.270, 0.235, 0.300), None, WHITE_C, 24, 14))
        lumps.append(ball("muzzle", O, (s * 0.118, 1.372, 0.440), (0.158, 0.122, 0.135), None, WHITE_C, 24, 14))
        # 耳
        root, tip = np.array((s * 0.375, 1.78, 0.02)), np.array((s * 0.520, 2.105, 0.02))
        t = np.linspace(0, 1, 8)
        lumps.append(tube("ear", O, [root + (tip - root) * q for q in t], 0.185 * (1 - t) ** 0.75 + 0.022, None, WHITE_C, nv=16, flat=0.48, up=(0, 0, 1)))
    fur_shapes["Head"] = blend(lumps, 0.030, 4)
    head = bvh_of([fur_shapes["Head"]])

    for s, k in ((-1, "L"), (1, "R")):
        # 耳の内がわ (うすい桃色のフェルト)
        c0, c1 = np.array((s * 0.392, 1.840, 0.120)), np.array((s * 0.500, 2.050, 0.085))
        vs = []
        for i in range(9):
            for j in range(7):
                v, u = i / 8, (j / 6 - 0.5) * 2
                w = 0.098 * (1 - v) ** 0.8 + 0.004
                p = c0 + (c1 - c0) * v + np.array((u * w, -u * s * w * 0.30, 0))
                hit = head.ray_cast(b(p + (0, 0, 1)), b((0, 0, -1)))
                vs.append((g(hit[0]) if hit[0] is not None else p) + (0, 0, 0.036 - 0.034 * u * u - 0.012 * v))
        o = new_object("inner", vs, grid_faces(9, 7), felt)
        sol = o.modifiers.new("t", "SOLIDIFY")
        sol.thickness = 0.02
        apply_modifiers(o)
        outward(o)
        o.data.shade_smooth()
        box_uv(o, FELT_SIZE)
        put("Head", "Felt", paint(o, PINK))

        e = EYE_AT * (s, 1, 1)
        bone("Lid" + k, e)
        bone("Brow" + k, e + (0, 0.20, 0.03))
        eyes.append(ball("eye", O, e, EYE_R, shiny, (1, 1, 1), 24, 16))  # 毛を避けさせるためだけに使う
        # まぶた: 毛と同じ色のフェルトの半分の玉。骨を前へ回すと閉じる
        vs, nu, nv = [], 26, 12
        for i in range(nu):
            for j in range(nv):
                a, q = math.pi * i / (nu - 1), math.pi * 0.62 * j / (nv - 1)
                r = EYE_R * 1.075
                vs.append(e + r * np.array((-math.cos(a), math.sin(a) * math.sin(q), math.sin(a) * math.cos(q))))
        o = new_object("lid", vs, grid_faces(nu, nv), felt)
        sol = o.modifiers.new("t", "SOLIDIFY")
        sol.thickness, sol.offset = 0.018, 0
        apply_modifiers(o)
        outward(o)
        o.data.shade_smooth()
        box_uv(o, FELT_SIZE)
        put("Lid" + k, "Felt", paint(o, srgb(0xD9791F)))
        put("Lid" + k, "Felt", tube("lash", O, [e + EYE_R * 1.085 * np.array((-math.cos(a), 0, math.sin(a))) for a in np.linspace(0.04, math.pi - 0.04, 22)], 0.016, felt, srgb(0x5B2C12), nv=6))
        # 太いまゆ
        c = pivots["Brow" + k]
        path = spline([c + (-s * 0.120, -0.030, 0.050), c + (0, 0.022, 0.055), c + (s * 0.150, 0.000, -0.030)], 12)
        fur_shapes["Brow" + k] = tube("brow", O, path, 0.034 * np.sin(np.linspace(0.5, 2.6, 12)) + 0.010, None, WHITE_C, nv=10)

        # めがね
        rim = EYE_R * 1.13
        gc = e + (s * 0.004, -0.012, 0.115)
        put("Head", "Gold", tube("rim", O, [gc + (rim * math.cos(a) * 1.03, rim * math.sin(a), -0.055 * max(0, s * math.cos(a)) ** 2) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], 0.0185, gold, GOLD, nv=10, close=True))
        put("Head", "Gold", tube("temple", O, spline([gc + (s * rim * 1.03, 0.01, -0.055), gc + (s * (rim + 0.100), 0.012, -0.130), gc + (s * (rim + 0.200), 0.010, -0.330), gc + (s * (rim + 0.205), -0.02, -0.52)], 16), 0.0155, gold, GOLD, nv=8))
        # ひげ
        for i, (dy, up) in enumerate(((0.030, 0.050), (0.0, -0.005), (-0.030, -0.065))):
            p0 = np.array((s * 0.215, 1.375 + dy, 0.545))
            put("Head", "Shiny", tube("whisker", O, spline([p0, p0 + (s * 0.17, up * 0.8 + 0.01, 0.030), p0 + (s * 0.37, up * 1.7, -0.020)], 10), np.linspace(0.0085, 0.003, 10), shiny, srgb(0xFFF6E6), nv=6))
        # 口: 鼻の下から左右へ。かた方だけ高く上がる、ニヤリとした線
        lift = 0.050 if s > 0 else 0.0
        lip = spline([(0, 1.405, 0.590), (s * 0.012, 1.345, 0.605), (s * 0.080, 1.293, 0.600), (s * 0.175, 1.300 + lift * 0.4, 0.565), (s * 0.255, 1.362 + lift, 0.490)], 20)
        # キバ
        fang = lathe("fang", Seat((s * 0.082, 1.300, 0.585), back=-8, roll=s * 6), [(0, -0.088), (0.010, -0.070), (0.021, -0.036), (0.026, 0.0), (0.0, 0.006)], 16, shiny, srgb(0xFFFBEF), closed=True)
        put("Head", "Shiny", fang)
        put("Head", "Felt", tube("lip", O, lip, 0.0135, felt, srgb(0x5B2C12), nv=7))
    gc = EYE_AT + (0, -0.012, 0.115)
    x = EYE_AT[0] - EYE_R * 1.13 * 1.03
    put("Head", "Gold", tube("bridge", O, spline([(-x - 0.004, gc[1] + 0.03, gc[2]), (0, gc[1] + 0.058, gc[2] + 0.012), (x + 0.004, gc[1] + 0.03, gc[2])], 10), 0.0165, gold, GOLD, nv=8))
    # 鼻
    nose = ball("nose", O, (0, 1.442, 0.590), (0.070, 0.050, 0.046), felt, PINK, 22, 14)
    for v in nose.data.vertices:
        if v.co.z < 1.442:
            v.co.x *= 1 - (1.442 - v.co.z) / 0.05 * 0.55
    put("Head", "Felt", nose)
    # あごが下がると見える口の中
    bone("Jaw", (0, 1.30, 0.44))
    put("Jaw", "Felt", ball("mouth", O, (0.006, 1.268, 0.500), (0.128, 0.066, 0.078), felt, srgb(0x6B1020), 22, 12), ball("tongue", O, (0.006, 1.232, 0.545), (0.062, 0.026, 0.042), felt, srgb(0xF0687E), 16, 10))


# --- しっぽ -----------------------------------------------------------------

def make_tail():
    path = spline([(0.0, 0.46, -0.44), (0.16, 0.40, -0.70), (0.44, 0.50, -0.82), (0.62, 0.78, -0.80), (0.62, 1.08, -0.74), (0.50, 1.24, -0.70)], 41)
    rad = np.interp(np.linspace(0, 1, 41), [0, 0.15, 0.85, 1], [0.070, 0.085, 0.088, 0.060])
    for i in range(4):
        a, c = i * 10, i * 10 + 10
        bone(f"Tail{i + 1}", path[a])
        t = np.linspace(a - (3 if i else 0), min(40, c + 2), 16)
        p = np.stack([np.interp(t, np.arange(41), path[:, k]) for k in range(3)], 1)
        fur_shapes[f"Tail{i + 1}"] = outward(tube("tail", O, p, np.interp(t, np.arange(41), rad), None, WHITE_C, nv=14))
        fur_shapes[f"Tail{i + 1}"]["span"] = (a, c)
    make_tail.path = path


# --- 持ち物 -----------------------------------------------------------------

def wooden(o):
    from mathutils import noise
    c = np.array(WOOD)

    def grain(p):
        q = Vector((p[0] * 9, p[1] * 1.3, p[2] * 9))
        k = math.sin((q.x + 0.8 * noise.noise(q * 0.7)) * 5.0) * 0.5 + 0.5
        return tuple(c * (0.62 + 0.42 * k + 0.10 * noise.noise(q * 6)) * (1, 0.97 - 0.05 * (1 - k), 0.94 - 0.12 * (1 - k)))
    return paint(o, grain)


def make_goods():
    # はんこ。右手 (画面では左) に持つ。柄が y、印面が下
    d = unit(WRIST - ELBOW)
    grip = WRIST + d * 0.165 + (-0.02, 0, 0.055)
    bone("Stamp", grip)
    at = lambda v: np.asarray(v, float) + grip
    put("Stamp", "Shiny", wooden(lathe("handle", at, spline([(0.0, 0.330), (0.070, 0.318), (0.098, 0.260), (0.080, 0.195), (0.052, 0.140), (0.048, 0.0), (0.060, -0.110), (0.105, -0.175), (0.165, -0.205)], 60), 64, shiny, WOOD, closed=True)))
    put("Stamp", "Gold", lathe("collar", at, [(0.10, -0.195), (0.175, -0.198), (0.185, -0.210), (0.185, -0.235), (0.175, -0.247), (0.10, -0.247)], 40, gold, GOLD, closed=True))
    put("Stamp", "Shiny", wooden(lathe("block", at, [(0.0, -0.240), (0.235, -0.242), (0.258, -0.258), (0.262, -0.300), (0.262, -0.375), (0.250, -0.395), (0.0, -0.395)], 96, shiny, WOOD, closed=True)))
    put("Stamp", "Felt", lathe("rubber", at, [(0.0, -0.390), (0.236, -0.390), (0.240, -0.400), (0.236, -0.425), (0.0, -0.427)], 48, felt, INK, closed=True))
    m = lambda v: np.stack([np.asarray(v, float)[:, 0], -np.asarray(v, float)[:, 2], np.asarray(v, float)[:, 1]], 1) + grip + (0, -0.427, 0)
    put("Stamp", "Felt", tube("ring", m, [(math.cos(a) * 0.205, math.sin(a) * 0.205, 0.0) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], 0.013, felt, srgb(0x8E0F17), nv=6, close=True))
    put("Stamp", "Felt", text("だめ", m, 0.205, 0.004, srgb(0x8E0F17), 0.016, felt))

    # 書類の山。左手の上
    d = unit((WRIST - ELBOW) * (-1, 1, 1))
    hold = WRIST * (-1, 1, 1) + d * 0.16
    bone("Papers", hold)
    r = np.random.default_rng(5)
    y = 0.0
    for i in range(15):
        h = 0.021 if i % 5 else 0.030
        color = srgb(0x3E8ED0) if i == 5 else srgb(0xF5C445) if i == 10 else tuple(np.array(srgb(0xFBF7EC)) * r.uniform(0.90, 1.0))
        t = math.radians(r.uniform(-7, 7))
        rot = np.array(((math.cos(t), 0, math.sin(t)), (0, 1, 0), (-math.sin(t), 0, math.cos(t))))
        off = np.array((r.uniform(-0.014, 0.014), y + h / 2, r.uniform(-0.014, 0.014)))
        put("Papers", "Shiny", slab("sheet", lambda v, rot=rot, off=off: np.asarray(v) @ rot + off + hold, 0.50, h * 0.86, 0.38, color, 0.004, seg=1))
        y += h
    top = lambda v: np.stack([np.asarray(v, float)[:, 0], np.asarray(v, float)[:, 2] + y, -np.asarray(v, float)[:, 1]], 1) + hold
    for i in range(6):
        put("Papers", "Shiny", slab("line", lambda v, i=i: top(np.asarray(v) + (-0.03 if i % 2 else 0, 0.11 - i * 0.043, 0)), 0.34 - 0.06 * (i % 2), 0.012, 0.008, srgb(0x77839A), 0.002, seg=1))


# --- 毛 ---------------------------------------------------------------------

def coat(bone_name, p):
    """毛の色の番号"""
    if bone_name.startswith("Hand"):
        return WHITE
    if bone_name.startswith("Brow"):
        return BROWN
    if bone_name.startswith("Tail"):
        i = int(np.argmin(np.linalg.norm(make_tail.path - p, axis=1)))
        return WHITE if i >= 34 else STRIPE if i % 9 >= 6 else ORANGE
    x, y, z = abs(p[0]), p[1], p[2]
    if z > 0 and ((x / 0.34) ** 2 + ((y - 1.32) / 0.155) ** 2 < 1 or (z > 0.2 and x < 0.055 + 0.10 * max(0, 1.62 - y) and y < 1.66)):
        return WHITE  # 口もと・あご・鼻すじ
    if y > 1.70 and z > -0.30 and y < 1.99:  # ひたいの 3 本じま
        if x < 0.052 or abs(x - 0.180 - 0.10 * (y - 1.72)) < 0.050:
            return STRIPE
    if x > 0.40 and z > -0.12:  # ほっぺの 2 本じま
        for y0 in (1.475, 1.350):
            if abs(y - y0 - 0.18 * (x - 0.5)) < 0.040:
                return STRIPE
    if z < -0.12 and y < 1.86:  # 後ろ頭のしま
        for y0 in (1.74, 1.56, 1.38):
            if abs(y - y0 + 0.25 * x) < 0.034:
                return STRIPE
    if y > 2.02:
        return STRIPE  # 耳の先
    return ORANGE


COUNT = {"Head": 9400, "BrowL": 300, "BrowR": 300, "HandL": 1050, "HandR": 1050, "Tail1": 520, "Tail2": 540, "Tail3": 540, "Tail4": 600}
LENGTH = {"Head": 0.158, "Brow": 0.092, "Hand": 0.100, "Tail": 0.135}
WISP = 0.13  # 糸くずの割合


def grow(name):
    o = fur_shapes[name]
    me = o.data
    me.calc_loop_triangles()
    tree = bvh_of([o])
    want = COUNT[name]
    p = surface_samples(o, want * 4)
    if name.startswith("Tail"):
        a, c = o["span"]
        i = np.argmin(np.linalg.norm(make_tail.path[None] - p[:, None], axis=2), axis=1)
        p = p[(i >= a) & ((i < c) | (name == "Tail4"))]
    p = p[farthest_order(p, min(want, len(p)))]
    count = len(p)
    wisp = np.zeros(count, bool)
    wisp[np.linspace(3, count - 1, int(count * WISP)).astype(int)] = True
    vn = np.array([g(v.normal) for v in me.vertices])
    n = np.zeros_like(p)
    for i, q in enumerate(p):
        f = tree.find_nearest(b(q))[2]
        vs = list(me.polygons[f].vertices)
        w = 1 / (np.linalg.norm(np.array([g(me.vertices[k].co) for k in vs]) - q, axis=1) + 1e-4)
        n[i] = (vn[vs] * w[:, None]).sum(0)
    n = unit(n)
    # 毛並み
    kind = name.rstrip("LR1234")
    if kind == "Head":
        nose = np.array((0, 1.50, 0.62))
        t = np.where(p[:, 2:3] > -0.1, p - nose, p - np.array((0, 1.85, -0.3)))
        t[:, 1] -= 0.30
        ear = p[:, 1] > 1.86
        t[ear] = np.sign(p[ear, :1]) * np.array(((0.35, 0, 0),)) + np.array((0, 1.0, 0))
    elif kind == "Tail":
        i = np.clip(np.argmin(np.linalg.norm(make_tail.path[None] - p[:, None], axis=2), axis=1), 0, 39)
        t = make_tail.path[i + 1] - make_tail.path[i]
    elif kind == "Hand":
        t = np.repeat(unit((WRIST - ELBOW) * (-1 if name.endswith("L") else 1, 1, 1))[None], count, 0)
    else:
        t = np.repeat(np.array(((-1.0 if name.endswith("L") else 1.0), 0.15, 0))[None], count, 0)
    t = unit(t)
    knot = p[farthest_order(p, max(4, round(count / 5)))]  # 5 束ずつ寄り集まって、丸いふさになる
    group = np.argmin(np.linalg.norm(p[:, None] - knot[None], axis=2), axis=1)
    t = t + rng.normal(0, 1, knot.shape)[group] * 0.24 + rng.normal(0, 1, t.shape) * 0.12
    t = unit(t - (t * n).sum(1, keepdims=True) * n)
    gather = knot[group] - p
    gather -= (gather * n).sum(1, keepdims=True) * n
    rise = (48 if kind == "Head" else 42) + rng.normal(0, 6, len(knot))[group] + rng.normal(0, 4, count)
    rise[wisp] += rng.uniform(0, 20, wisp.sum())
    a = np.radians(np.clip(rise, 26, 86))[:, None]
    up = unit(t * np.cos(a) + n * np.sin(a) + gather * 2.9)
    face = unit(n - (n * up).sum(1, keepdims=True) * up)
    puff = np.linalg.norm(gather, axis=1)
    length = LENGTH[kind] * (1 - 0.16 * np.clip(puff / 0.028, 0, 1.3) ** 2) * (rng.uniform(0.93, 1.09, len(knot))[group] + rng.uniform(-0.05, 0.05, count)) * np.where(wisp, 1.10, 1)
    width = rng.uniform(0.038, 0.050, count) * (0.82 if kind in ("Hand", "Brow") else 1) * np.where(wisp, 1.25, 1)
    if kind == "Head":
        near = np.linalg.norm((p - (0, 1.37, 0.50)) / (0.34, 0.20, 0.25), axis=1)
        k = np.clip(near - 0.35, 0, 1)
        length *= 0.46 + 0.54 * k  # 口もとは短くそろえる
        width *= 0.76 + 0.24 * k
        ear = np.clip((p[:, 1] - 1.86) / 0.12, 0, 1)
        length *= 1 - 0.40 * ear
        width *= 1 - 0.18 * ear
        ruff = np.clip((np.abs(p[:, 0]) - 0.42) / 0.12, 0, 1) * np.exp(-((p[:, 1] - 1.36) / 0.13) ** 2)
        length *= 1 + 0.40 * ruff  # ほっぺの長い毛
    # 部品のそばは短く、部品の中は植えない
    keep = np.ones(count, bool)
    near = [q for (bn, _), l in parts.items() if bn in (name, "Jaw", "LidL", "LidR", "Fore" + name[-1:]) for q in l if q.name.split(".")[0] not in ("whisker", "temple")]
    solid = bvh_of(near + (eyes if kind in ("Head", "Brow") else []))
    for i in range(count):
        tip = p[i] + up[i] * length[i] * 0.8
        hit = min(solid.find_nearest(b(q))[3] for q in (tip, (p[i] + tip) / 2))
        length[i] *= 0.55 + 0.45 * min(1, hit / 0.05)
        h = solid.ray_cast(b(p[i]), b(n[i]), 0.30)
        if h[0] is not None and h[3] < 0.10 and solid.find_nearest(b(p[i]))[3] < 0.045:
            keep[i] = False
    # 影: 下へいくほど深く、ふさのすきまも濃く。めがね・まゆ・目の下にも落ちる
    ao = np.interp(n[:, 1], [-1, -0.5, 0.1, 0.7], [0.26, 0.46, 0.80, 1.0])
    if kind == "Head":
        ao *= np.interp(p[:, 1], [1.14, 1.28, 1.52, 1.70], [0.50, 0.74, 0.94, 1.0])
    ao *= rng.uniform(0.92, 1.05, count) * (1.04 - 0.24 * np.clip(puff / 0.034, 0, 1.2) ** 2)
    for i in range(count):
        for q in ((0, 1, 0.35), (0.5, 0.8, 0.1), (-0.5, 0.8, 0.1)):
            if solid.ray_cast(b(p[i] + n[i] * 0.05), b(q).normalized(), 0.22)[0] is not None:
                ao[i] *= 0.90
    pal = np.array([coat(name, q) for q in p], float)
    seed = np.where(wisp, LOCKS + rng.integers(0, COLS * ROWS - LOCKS, count), rng.integers(0, LOCKS, count)) + rng.uniform(0.02, 0.98, count)
    rank = (np.arange(count) + 0.5) / count + wisp  # 全部の部位で、均等に間引けるように。糸くずは後ろへ
    return dict(p=p[keep], rank=rank[keep], _up=up[keep], _face=face[keep], _size=np.stack([width, length, seed], 1)[keep],
                _look=np.stack([np.clip(ao, 0.12, 1.05), rng.uniform(-1, 1, count), wisp.astype(float)], 1)[keep], _skin=n[keep],
                _coat=np.stack([pal, np.full(count, FUR_BONES.index(name)), np.zeros(count)], 1)[keep])


# 部品ごとの、影を落としてくる骨 (書いていない骨は、自分の部品だけ)
SHADE = {"Body": ("Body", "Tie", "Head"), "Tie": ("Body", "Tie", "Head"), "Head": ("Head", "BrowL", "BrowR", "LidL", "LidR"), "LidL": ("LidL", "Head"), "LidR": ("LidR", "Head"),
         "FootL": ("FootL", "Body"), "FootR": ("FootR", "Body")}


def bake_shade():
    """部品の重なり・すきまの影を、頂点の色にかける"""
    k = np.arange(22) + 0.5
    z = np.sqrt(1 - k / 22 * 0.96)
    ring = np.sqrt(1 - z * z)
    rays = np.stack([ring * np.cos(k * 2.39996), ring * np.sin(k * 2.39996), z], 1)
    trees = {}
    for (bn, _), objs in parts.items():
        group = SHADE.get(bn, (bn,))
        if group not in trees:
            trees[group] = bvh_of([o for (q, _), l in parts.items() if q in group for o in l] + [fur_shapes[q] for q in group if q in fur_shapes])
        tree = trees[group]
        for o in objs:
            layer = o.data.color_attributes["Color"].data
            for v, c in zip(o.data.vertices, layer):
                n = v.normal
                turn = Vector((0, 0, 1)).rotation_difference(n)
                p = v.co + n * 0.008
                dark = 0.0
                for q in rays:
                    hit = tree.ray_cast(p, turn @ Vector(q), 0.30)
                    if hit[0] is not None:
                        dark += 1 - (hit[3] / 0.30) ** 0.5 * 0.8
                f = max(0.30, 1 - 0.95 * dark / len(rays))
                c.color = (c.color[0] * f, c.color[1] * f ** 1.06, c.color[2] * f ** 1.03, 1)


def make_fur():
    sets = [grow(n) for n in FUR_BONES]
    order = np.argsort(np.concatenate([s["rank"] for s in sets]), kind="stable")
    cat = lambda k: np.concatenate([s[k] for s in sets])[order]
    return points("Roots", cat("p"), {k: cat(k) for k in ("_up", "_face", "_size", "_look", "_skin", "_coat")})


# 毛の下地の色 (毛のすきまから見える)
BASE = {ORANGE: srgb(0xC96A1A), STRIPE: srgb(0x7E3510), WHITE: srgb(0xCFC3B4), BROWN: srgb(0x3A1C0E)}


def main():
    global felt, shiny, knit, gold, leather
    bpy.ops.wm.read_factory_settings(use_empty=True)
    felt, shiny, gold, leather = (material(n) for n in ("Felt", "Shiny", "Gold", "Leather"))
    knit = material("Knit", 1.0, *(make_image(n, a) for n, a in zip(("knit", "knit_n"), knit_maps())))
    bone("Body", (0, 0.32, 0))
    make_body()
    make_tie()
    make_legs()
    make_arms()
    make_head()
    make_tail()
    make_goods()
    bpy.context.view_layer.update()
    roots = make_fur()
    bake_shade()
    for o in eyes:
        bpy.data.objects.remove(o)
    for name, o in fur_shapes.items():
        limit = {"Head": 5200, "Hand": 700, "Brow": 400, "Tail": 500}[name.rstrip("LR1234")]
        if tris(o) > limit:
            d = o.modifiers.new("d", "DECIMATE")
            d.ratio = limit / tris(o)
            apply_modifiers(o)
        for v in o.data.vertices:  # 毛の中に沈める
            v.co -= v.normal * (0.012 if name.startswith("Head") else 0.006)
        o.data.materials.clear()
        o.data.materials.append(felt)
        paint(o, lambda p, name=name: BASE[coat(name, p)])
        box_uv(o, FELT_SIZE)
        put(name, "Felt", o)
    total = 0
    for (bn, kind), objs in parts.items():
        o = join(f"{bn}_{kind}", objs)
        total += tris(o)
        print(f"[boss] {o.name:16s} tris={tris(o):6d}")
    for name, p in pivots.items():
        e = bpy.data.objects.new("Pivot_" + name, None)
        e.location = b(p)
        bpy.context.scene.collection.objects.link(e)
    print("[boss] 合計", total, "三角形、毛", len(roots.data.vertices), "本")
    bpy.ops.export_scene.gltf(
        filepath=OUT, export_format="GLB", export_yup=True, export_apply=False, export_attributes=True, use_mesh_vertices=True,
        export_animations=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_image_format="WEBP", export_image_quality=90,
    )
    print(f"[boss] {OUT} {os.path.getsize(OUT) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
