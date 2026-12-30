"""ネコ部長 (五反田のボス) のモデルを作るスクリプト

    blender -b --factory-startup -P blender/build_boss_gotanda.py -- src/models/boss_gotanda.glb

顔・手・しっぽは なめらかな短い毛、背広は仕立てた布。みくちゃんの毛糸には合わせない (もこもこさせない)。
座標はゲームと同じ「x: 右, y: 上, z: 正面」。1 = みくちゃんの 1 m (ゲーム側で大きくする)。

glb に入るもの
  <骨>_<材質>   骨ごとの部品。材質は Pelt (短い毛) / Felt (フェルト) / Cloth (背広の布) / Gold / Leather / Shiny (つや)。頂点の色に、重なりの影を焼きこんである
  Pivot_<骨>    骨の付け根の場所 (親は src/boss.js の BONES)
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
    FELT_SIZE, OUT, Seat, activate, apply_modifiers, b, ball, box_uv, bvh_of, g, grid_faces, join, lathe, make_image, material, new_object, outward, paint, srgb, tris, tube, unit,
)

ORANGE, STRIPE, WHITE, BROWN = range(4)

NAVY, NAVY_DARK, NAVY_LIGHT = srgb(0x33426F), srgb(0x1A2850), srgb(0x313F66)
GREY, SHIRT, THREAD = srgb(0x56607A), srgb(0xF4F1EA), srgb(0xF2E3BE)
RED, GOLD, LEATHER = srgb(0xD2202B), srgb(0xFFC44A), srgb(0x7A3F1C)
PINK, WOOD, INK = srgb(0xF58CA0), srgb(0xD79A56), srgb(0xE0262C)

O = Seat((0, 0, 0))
parts = {}  # (骨, 材質) -> [部品]
pivots = {}
felt = shiny = wool = gold = leather = None
WEAVE = 0.272  # 布の絵 1 枚分の長さ (m)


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


def weave_maps(size=512):
    """仕立てた背広の布。細かい あや織りに、細いたてじま 2 本"""
    r = np.random.default_rng(11)
    v, u = np.mgrid[0:size, 0:size] / size
    f = np.fft.fftfreq(size) * size
    haze = np.fft.ifft2(np.fft.fft2(r.normal(0, 1, (size, size))) * np.exp(-(f[:, None] ** 2 + f[None] ** 2) / 900)).real
    haze /= haze.std()
    twill = np.sin(2 * math.pi * (u * 40 + v * 40) + 0.25 * haze)
    height = 0.5 + 0.5 * twill
    line = np.exp(-(((u * 2) % 1 - 0.5) / 0.020) ** 2)
    shade = np.clip(0.50 + 0.055 * twill + 0.018 * haze + 0.42 * line * (0.75 + 0.25 * twill), 0, 1)
    gx, gy = np.roll(height, -1, 1) - np.roll(height, 1, 1), np.roll(height, -1, 0) - np.roll(height, 1, 0)
    n = np.stack([-gx * 0.9, -gy * 0.9, np.ones_like(gx)], 2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.repeat(shade[..., None], 3, 2), n * 0.5 + 0.5


def axis_uv(o, p, q, around):
    """p → q の軸にまきつく布。around: ひとまわりの枚数"""
    p, q = np.array(p, float), np.array(q, float)
    d = unit(q - p)
    x = unit(np.cross(d, (0.3, 0.1, 1)))
    y = np.cross(d, x)
    me = o.data
    at = np.array([g(v.co) for v in me.vertices]) - p
    ang, along = np.arctan2(at @ y, at @ x) / (2 * math.pi), at @ d / WEAVE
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
    body = lathe("jacket", O, BODY, 72, wool, NAVY, closed=True, uscale=13, vscale=1 / WEAVE)
    v = belly([g(q.co) for q in body.data.vertices])
    for q, p in zip(body.data.vertices, v):
        q.co = b(p)
    body.data.update()
    reshape(body, creases)
    tree = BVHTree.FromPolygons([q.co for q in body.data.vertices], [tuple(f.vertices) for f in body.data.polygons])
    put("Body", "Cloth", body)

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
    c, n = on(0.17, 0.90, 0.006, True), unit(on(0.17, 0.90, 0.1, True) - on(0.17, 0.90, 0, True))
    m = facing(c, n)
    bone("Note", m([(0, 0.095, 0)])[0])
    tilt = lambda v: m(np.asarray(v, float) @ np.array(((0.990, 0.139, 0), (-0.139, 0.990, 0), (0, 0, 1))))
    lift = lambda y: 0.004 + 0.055 * max(0, (0.03 - y) / 0.125) ** 2  # 下のはしが めくれている
    sheet = new_object("note", tilt([((i / 5 - 0.5) * 0.23, y, lift(y)) for i in range(6) for y in np.linspace(-0.095, 0.095, 10)]), grid_faces(6, 10), felt)
    t = sheet.modifiers.new("t", "SOLIDIFY")
    t.thickness, t.offset = 0.006, 0
    apply_modifiers(sheet)
    outward(sheet)
    put("Note", "Paper", paint(sheet, lambda p: tuple(np.array(srgb(0xFFE14A)) * (1 if p[1] < c[1] + 0.06 else 0.86))))
    for i, word in enumerate(("しめきり", "きょう！")):
        o = text(word, lambda v, i=i: tilt([(x, y + 0.036 - 0.062 * i, z + lift(y + 0.036 - 0.062 * i)) for x, y, z in v]), 0.050, 0.004, srgb(0xC01828) if i else NAVY_DARK, 0.004)
        put("Note", "Paper", o)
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
    put("Tie", "Felt", cloth("knot", lambda u, v: ((u - 0.5) * 2 * (0.040 + 0.026 * v), 1.000 + 0.108 * v), 6, 5, 0.062, 0.050, RED, puff=0.012))
    wid = lambda v: 0.036 + 0.062 * v ** 0.8 if v < 0.86 else (0.036 + 0.062 * 0.86 ** 0.8) * (1 - v) / 0.14
    put("Tie", "Felt", cloth("blade", lambda u, v: ((u - 0.5) * 2 * max(0.002, wid(v)), 1.005 - 0.375 * v), 7, 18, 0.050, 0.026, RED, puff=0.010))
    for v in (0.22, 0.42, 0.62):  # ななめのしま
        w = wid(v) * 0.94
        put("Tie", "Felt", tube("band", O, [on(x, 1.005 - 0.375 * v + x * 0.55, 0.066 + 0.008 * (1 - (x / w) ** 2)) for x in np.linspace(-w, w, 9)], 0.013, felt, THREAD, nv=6, flat=0.5))
    y = 0.835
    f = on(0.052, y, 0.094)
    put("Tie", "Gold", ball("fish", O, f, (0.034, 0.021, 0.012), gold, GOLD, 14, 8), tube("fin", O, [f + (-0.024, 0, 0), f + (-0.040, 0, 0), f + (-0.060, 0, 0)], [0.004, 0.013, 0.024], gold, GOLD, nv=8, flat=0.35))
    put("Tie", "Gold", tube("clip", O, [on(x, y, 0.076) for x in np.linspace(-0.085, 0.085, 7)], 0.013, gold, GOLD, nv=8))


# --- 足 ---------------------------------------------------------------------

def make_legs():
    for s, k in ((-1, "L"), (1, "R")):
        c = bone("Foot" + k, (s * 0.235, 0.33, 0.02))
        at = lambda v, c=c: np.asarray(v, float) + (c[0], 0, c[2])
        trouser = lathe("trouser", at, [(0, 0.42), (0.17, 0.42), (0.195, 0.34), (0.190, 0.22), (0.198, 0.150), (0.185, 0.125), (0.0, 0.125)], 36, wool, GREY, closed=True, uscale=4, vscale=1 / WEAVE)
        put("Foot" + k, "Cloth", reshape(trouser, lambda p, c=c: p + (np.array((p[0] - c[0], 0, p[2] - c[2])) * 0.075 * math.sin(p[1] * 85 + 3 * math.atan2(p[0] - c[0], p[2] - c[2])) if p[1] < 0.30 else 0)))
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
        seam = [(x, z) for x, z in zip(np.linspace(-0.118, 0.118, 20), 0.246 - 0.030 * np.cos(np.linspace(-1.5, 1.5, 20)))]
        put("Foot" + k, "Leather", tube("seam", at, [(s * 0.02 + x, 0.085 + 0.105 * math.sqrt(max(0, 1 - (x / 0.165) ** 2 - ((z - 0.085) / 0.255) ** 2)), z) for x, z in seam], 0.0085, leather, srgb(0x4A2410), nv=6))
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
        put("Arm" + k, "Cloth", sleeve(tube("upper", O, *cap(a, e, 0.158, 0.140, 22), wool, NAVY, nv=28), a, e, 1.0))
        ts = np.array([-0.42, -0.36, -0.22, 0, 0.25, 0.5, 0.72, 0.86, 0.90, 0.90])
        rs = np.array([0.01, 0.085, 0.128, 0.142, 0.142, 0.146, 0.156, 0.160, 0.150, 0.09])
        tt = np.concatenate([ts[:3], np.linspace(0, 0.86, 24), ts[8:]])
        put("Fore" + k, "Cloth", sleeve(tube("lower", O, [e + (w - e) * t for t in tt], np.concatenate([rs[:3], np.interp(np.linspace(0, 0.86, 24), ts[3:8], rs[3:8]), rs[8:]]), wool, NAVY, nv=28), e, w, 0.0))
        d = unit(w - e)
        put("Fore" + k, "Felt", tube("cuff", O, [e + (w - e) * t for t in (0.80, 0.90, 1.00, 1.03, 1.03)], [0.140, 0.146, 0.150, 0.140, 0.08], felt, SHIRT, nv=20))
        x = unit(np.cross(d, (0, 0, 1)))
        y = np.cross(d, x)
        ringp = lambda t, r: [e + (w - e) * t + (x * math.cos(q) + y * math.sin(q)) * r for q in np.linspace(0, 2 * math.pi, 30)]
        put("Fore" + k, "Felt", *stitches(ringp(0.74, 0.162), 0.026, 0.022))
        # ひじの つぎあて
        back = 2 * e - a - w
        back = unit(back - d * d.dot(back))
        turn = np.cross(d, back)
        at = lambda u, v, r: e + d * (0.012 + 0.092 * v) + (back * math.cos(u * 0.62) + turn * math.sin(u * 0.62)) * r
        n = 10
        patch = new_object("patch", [at(u * math.sqrt(1 - v * v / 2), v * math.sqrt(1 - u * u / 2), 0.157) for u in np.linspace(-1, 1, n) for v in np.linspace(-1, 1, n)], grid_faces(n, n), leather)
        t = patch.modifiers.new("t", "SOLIDIFY")
        t.thickness, t.offset = 0.012, 0
        apply_modifiers(patch)
        outward(patch)
        patch.data.shade_smooth()
        put("Fore" + k, "Leather", paint(patch, srgb(0x8A4A22)))
        put("Fore" + k, "Felt", *stitches([at(0.80 * math.cos(q), 0.80 * math.sin(q), 0.165) for q in np.linspace(0, 2 * math.pi, 40)], 0.022, 0.017, 0.0052))
        if s < 0:  # うで時計
            put("Fore" + k, "Leather", tube("strap", O, ringp(0.955, 0.156), 0.026, leather, srgb(0x5A2A12), nv=8, close=False, flat=0.4, up=d))
            face = unit(np.array((s * 0.55, 0.45, 0.9)) - d * d.dot((s * 0.55, 0.45, 0.9)))
            m = facing(e + (w - e) * 0.955 + face * 0.158, face)
            disk = lambda name, prof, mat, color: lathe(name, lambda v: m(np.asarray(v)[:, [0, 2, 1]] * (1, -1, 1)), prof, 22, mat, color, closed=True)
            put("Fore" + k, "Gold", disk("watch", [(0, -0.01), (0.050, -0.01), (0.056, 0.004), (0.054, 0.018), (0.045, 0.022), (0, 0.016)], gold, GOLD))
            put("Fore" + k, "Shiny", disk("dial", [(0, 0.012), (0.043, 0.012), (0.043, 0.0215), (0, 0.0215)], shiny, srgb(0xFFF9EA)))
            for x, y in ((0.0, 0.034), (0.022, 0.010)):
                put("Fore" + k, "Shiny", tube("hand", m, [(0, 0, 0.024), (x, y, 0.024)], 0.0045, shiny, NAVY_DARK, nv=6))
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
        fur_shapes["Hand" + k] = blend(lumps, 0.017, 4)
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


def make_head():
    bone("Head", (0, 1.16, 0.0))
    bone("Glasses", (0, 1.60, 0.52))
    lumps = [ball("skull", O, HEAD, (0.600, 0.430, 0.470), None, WHITE_C, 32, 22),
             ball("chin", O, (0, 1.275, 0.18), (0.36, 0.145, 0.27), None, WHITE_C, 24, 14)]
    for s in (-1, 1):
        lumps.append(ball("cheek", O, (s * 0.375, 1.395, 0.12), (0.270, 0.235, 0.300), None, WHITE_C, 24, 14))
        lumps.append(ball("muzzle", O, (s * 0.118, 1.372, 0.440), (0.158, 0.122, 0.135), None, WHITE_C, 24, 14))
        # 耳
        root, tip = np.array((s * 0.375, 1.78, 0.02)), np.array((s * 0.520, 2.105, 0.02))
        t = np.linspace(0, 1, 8)
        lumps.append(tube("ear", O, [root + (tip - root) * q for q in t], 0.180 * (1 - t) ** 0.62 + 0.030, None, WHITE_C, nv=16, flat=0.48, up=(0, 0, 1)))
        # ほっぺの、とがった毛
        for (x, y, z), (dx, dy, dz), w in (((0.50, 1.47, 0.10), (0.235, -0.015, -0.05), 0.105), ((0.47, 1.36, 0.11), (0.250, -0.085, -0.04), 0.115), ((0.40, 1.26, 0.12), (0.185, -0.130, -0.02), 0.100)):
            lumps.append(tube("ruff", O, [np.array((s * (x + dx * q), y + dy * q - 0.03 * q * q, z + dz * q)) for q in t], w * (1 - t) ** 0.8 + 0.012, None, WHITE_C, nv=14, flat=0.75, up=(0, 0, 1)))
    fur_shapes["Head"] = blend(lumps, 0.019, 5)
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
        put("Lid" + k, "Felt", paint(o, BASE[ORANGE]))
        put("Lid" + k, "Felt", tube("lash", O, [e + EYE_R * 1.085 * np.array((-math.cos(a), 0, math.sin(a))) for a in np.linspace(0.04, math.pi - 0.04, 22)], 0.016, felt, srgb(0x5B2C12), nv=6))
        # 太いまゆ
        c = pivots["Brow" + k]
        path = spline([c + (-s * 0.120, -0.030, 0.050), c + (0, 0.022, 0.055), c + (s * 0.150, 0.000, -0.030)], 12)
        tufts = [tube("brow", O, path, 0.064 * np.linspace(1, 0.62, 12) * np.sin(np.linspace(0.50, 3.00, 12)) + 0.006, None, WHITE_C, nv=14, flat=0.62, up=(0, 0, 1))]
        for i, dx, dy, w in ((5, 0.036, 0.044, 0.030), (8, 0.060, 0.044, 0.030), (10, 0.074, 0.010, 0.026)):  # はねた毛先
            q = path[i] + (0, 0.004, 0)
            tufts.append(tube("tuft", O, spline([q - (s * dx * 0.5, dy * 0.25, 0), q + (s * dx * 0.35, dy * 0.55, -0.020), q + (s * dx, dy, -0.065)], 8), w * np.array([0.4, 0.9, 1, 0.95, 0.8, 0.58, 0.34, 0.12]), None, WHITE_C, nv=10, flat=0.7, up=(0, 0, 1)))
        fur_shapes["Brow" + k] = blend(tufts, 0.0095, 2)

        # ねぶそくの くま
        for rr, w, sp in ((1.10, 0.017, 0.92), (1.27, 0.010, 0.62)):
            arc = []
            for q in np.linspace(-sp, sp, 14):
                x, y = e[0] + math.sin(q) * EYE_R * rr, e[1] - math.cos(q) * EYE_R * rr
                hit = head.ray_cast(b((x, y, 3)), b((0, 0, -1)))[0]
                arc.append(g(hit) + (0, 0, -0.002))
            put("Head", "Felt", tube("bag", O, arc, w * np.sin(np.linspace(0.3, 2.84, 14)) + 0.001, felt, srgb(0xB9571C) if rr < 1.2 else srgb(0xCB6A28), nv=7, flat=0.7))
        # みけんの しわ
        crease = [g(head.ray_cast(b((s * (0.030 + 0.012 * math.sin(q * 3)), 1.665 + 0.085 * q, 3)), b((0, 0, -1)))[0]) for q in np.linspace(0, 1, 9)]
        put("Head", "Felt", tube("crease", O, crease, 0.012 * np.sin(np.linspace(0.3, 2.84, 9)), felt, srgb(0x6E2E0C), nv=6, flat=0.6))

        # めがね
        rim = EYE_R * 1.13
        gc = e + (s * 0.004, -0.012, 0.115)
        put("Glasses", "Gold", tube("rim", O, [gc + (rim * math.cos(a) * 1.03, rim * math.sin(a), -0.055 * max(0, s * math.cos(a)) ** 2) for a in np.linspace(0, 2 * math.pi, 44, endpoint=False)], 0.0185, gold, GOLD, nv=8, close=True))
        put("Glasses", "Gold", tube("temple", O, spline([gc + (s * rim * 1.03, 0.01, -0.055), gc + (s * (rim + 0.100), 0.012, -0.130), gc + (s * (rim + 0.200), 0.010, -0.330), gc + (s * (rim + 0.205), -0.02, -0.52)], 16), 0.0155, gold, GOLD, nv=8))
        for y in (-0.012, 0.012):  # 鼻あて
            put("Glasses", "Gold", ball("pad", O, (s * 0.052, 1.545 + y, 0.505), (0.012, 0.016, 0.010), gold, srgb(0xFFE0A0), 8, 6))
        # ひげ
        bone("Whisk" + k, (s * 0.215, 1.375, 0.535))
        for i, (dy, up) in enumerate(((0.030, 0.050), (0.0, -0.005), (-0.030, -0.065))):
            p0 = np.array((s * 0.215, 1.375 + dy, 0.545))
            put("Whisk" + k, "Shiny", tube("whisker", O, spline([p0, p0 + (s * 0.17, up * 0.8 + 0.01, 0.030), p0 + (s * 0.37, up * 1.7, -0.020)], 10), np.linspace(0.0085, 0.003, 10), shiny, srgb(0xFFF6E6), nv=6))
        # 口: 鼻の下から左右へ。かた方だけ高く上がる、ニヤリとした線
        lift = 0.050 if s > 0 else 0.0
        lip = spline([(0, 1.405, 0.590), (s * 0.012, 1.345, 0.605), (s * 0.080, 1.293, 0.600), (s * 0.175, 1.300 + lift * 0.4, 0.565), (s * 0.255, 1.362 + lift, 0.490)], 20)
        # キバ
        fang = lathe("fang", Seat((s * 0.082, 1.300, 0.585), back=-8, roll=s * 6), [(0, -0.088), (0.010, -0.070), (0.021, -0.036), (0.026, 0.0), (0.0, 0.006)], 16, shiny, srgb(0xFFFBEF), closed=True)
        put("Head", "Shiny", fang)
        put("Head", "Felt", tube("lip", O, lip, 0.0135, felt, srgb(0x5B2C12), nv=7))
    gc = EYE_AT + (0, -0.012, 0.115)
    x = EYE_AT[0] - EYE_R * 1.13 * 1.03
    put("Glasses", "Gold", tube("bridge", O, spline([(-x - 0.004, gc[1] + 0.03, gc[2]), (0, gc[1] + 0.058, gc[2] + 0.012), (x + 0.004, gc[1] + 0.03, gc[2])], 10), 0.0165, gold, GOLD, nv=8))
    # 鼻
    nose = ball("nose", O, (0, 1.442, 0.590), (0.070, 0.050, 0.046), felt, PINK, 22, 14)
    for v in nose.data.vertices:
        if v.co.z < 1.442:
            v.co.x *= 1 - (1.442 - v.co.z) / 0.05 * 0.55
    put("Head", "Felt", nose)
    # おこりマーク。頭に血がのぼると、ぽんと出る
    c = bone("Anger", (0.17, 2.045, 0.16))
    m = facing(c, (0.10, 0.10, 1))
    for i in range(4):
        t = i * math.pi / 2 + 0.25
        turn = lambda x, y: (x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t), 0)
        put("Anger", "Shiny", tube("vein", m, spline([turn(0.026, 0.110), turn(0.034, 0.052), turn(0.052, 0.034), turn(0.110, 0.026)], 12), 0.019 * np.sin(np.linspace(0.5, 2.64, 12)), shiny, srgb(0xE0182A), nv=8))
    # 耳にはさんだ、短くなった赤えんぴつ
    p0, p1 = np.array((0.548, 1.705, -0.30)), np.array((0.562, 1.660, 0.215))
    q = lambda t: p0 + (p1 - p0) * t
    put("Head", "Shiny", tube("pencil", O, [q(t) for t in (0.0, 0.02, 0.5, 0.80, 0.81)], [0.020, 0.027, 0.027, 0.027, 0.020], shiny, srgb(0xD2202B), nv=6))
    put("Head", "Shiny", tube("tip", O, [q(t) for t in (0.80, 0.93)], [0.026, 0.010], shiny, srgb(0xE9C48C), nv=8), tube("lead", O, [q(t) for t in (0.92, 0.985)], [0.0115, 0.002], shiny, srgb(0xD2202B), nv=8))
    put("Head", "Gold", tube("cap", O, [q(t) for t in (-0.055, -0.05, 0.05, 0.055)], [0.018, 0.029, 0.029, 0.020], gold, GOLD, nv=10))
    # あごが下がると見える口の中
    bone("Jaw", (0, 1.30, 0.44))
    put("Jaw", "Felt", ball("mouth", O, (0.006, 1.268, 0.500), (0.128, 0.066, 0.078), felt, srgb(0x6B1020), 22, 12), ball("tongue", O, (0.006, 1.232, 0.545), (0.062, 0.026, 0.042), felt, srgb(0xF0687E), 16, 10))


# --- しっぽ -----------------------------------------------------------------

def make_tail():
    path = spline([(0.0, 0.46, -0.44), (0.16, 0.40, -0.70), (0.44, 0.50, -0.82), (0.62, 0.78, -0.80), (0.62, 1.08, -0.74), (0.50, 1.24, -0.70)], 41)
    rad = np.interp(np.linspace(0, 1, 41), [0, 0.15, 0.85, 1], [0.095, 0.120, 0.125, 0.040])
    for i in range(4):
        a, c = i * 10, i * 10 + 10
        bone(f"Tail{i + 1}", path[a])
        t = np.linspace(a - (3 if i else 0), min(40, c + 2), 44)
        p = np.stack([np.interp(t, np.arange(41), path[:, k]) for k in range(3)], 1)
        fur_shapes[f"Tail{i + 1}"] = outward(tube("tail", O, p, np.interp(t, np.arange(41), rad) * (1 - 0.10 * (((t < a) & (i > 0)) | ((t > c) & (i < 3)))), None, WHITE_C, nv=26))  # つなぎ目は、となりの中へ細く入れて かくす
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
    put("Stamp", "Shiny", wooden(lathe("handle", at, spline([(0.0, 0.330), (0.070, 0.318), (0.098, 0.260), (0.080, 0.195), (0.052, 0.140), (0.048, 0.0), (0.060, -0.110), (0.105, -0.175), (0.165, -0.205)], 40), 44, shiny, WOOD, closed=True)))
    put("Stamp", "Gold", lathe("collar", at, [(0.10, -0.195), (0.175, -0.198), (0.185, -0.210), (0.185, -0.235), (0.175, -0.247), (0.10, -0.247)], 40, gold, GOLD, closed=True))
    block = wooden(lathe("block", at, [(0.0, -0.240), (0.235, -0.242), (0.258, -0.258), (0.262, -0.285), (0.262, -0.315), (0.262, -0.345), (0.262, -0.375), (0.250, -0.395), (0.0, -0.395)], 72, shiny, WOOD, closed=True))
    for v, c in zip(block.data.vertices, block.data.color_attributes["Color"].data):  # 使いこんで、朱肉が しみている
        q = g(v.co) - grip
        a = math.atan2(q[0], q[2])
        k = min(1, max(0, (-0.352 + 0.022 * math.sin(a * 5) + 0.016 * math.sin(a * 11 + 1) - q[1]) / 0.012))
        c.color = (*[c.color[i] * (1 - k) + INK[i] * 0.8 * k for i in range(3)], 1)
    put("Stamp", "Shiny", block)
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


    # 上の紙に「だめ」の印。ふせんとクリップ
    put("Papers", "Shiny", text("だめ", lambda v: top(np.asarray(v) + (0.135, -0.105, 0)), 0.062, 0.003, INK, 0.004))
    put("Papers", "Shiny", tube("seal", top, [(0.135 + math.cos(a) * 0.066, -0.105 + math.sin(a) * 0.050, 0.004) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)], 0.0045, shiny, INK, nv=5, close=True))
    for i, (h, z, color) in enumerate(((0.07, 0.05, 0xFF6FA0), (0.16, -0.06, 0x35C98E), (0.25, 0.02, 0xFFD23A))):
        put("Papers", "Shiny", slab("tab", lambda v, h=h, z=z: np.asarray(v) + hold + (0.262, h, z), 0.050, 0.006, 0.055, srgb(color), 0.002, seg=1))
    put("Papers", "Gold", tube("clip", top, spline([(-0.175, 0.150, 0.006), (-0.175, 0.205, 0.006), (-0.150, 0.215, 0.006), (-0.138, 0.195, 0.006), (-0.138, 0.120, 0.006), (-0.162, 0.108, 0.006), (-0.188, 0.120, 0.006), (-0.188, 0.180, 0.006)], 30), 0.0055, gold, GOLD, nv=6))
    # 山から ぱらぱら飛ぶ 1 枚。まん中が原点
    curl = lambda x, z: 0.030 * math.sin(x * 9) + 0.9 * max(0, x - 0.10) ** 2 + 0.25 * z * z
    page = new_object("page", [(x, curl(x, z), z) for x in np.linspace(-0.23, 0.23, 13) for z in np.linspace(-0.17, 0.17, 6)], grid_faces(13, 6), felt)
    t = page.modifiers.new("t", "SOLIDIFY")
    t.thickness, t.offset = 0.006, 0
    apply_modifiers(page)
    outward(page)
    page.data.shade_smooth()
    put("Sheet", "Paper", paint(page, srgb(0xFFFBEF)))
    for i in range(5):
        for e in (1, -1):  # 両面に字
            z = -0.115 + i * 0.046
            put("Sheet", "Paper", tube("line", O, [(x, curl(x, z) + 0.004 * e, z) for x in np.linspace(-0.18, 0.17 - 0.09 * (i % 2), 7)], 0.006, felt, srgb(0x66728A), nv=4, flat=0.3, up=(0, 1, 0)))
    put("Puff", "Skin", *[ball("puff", O, q, k, felt, (1, 1, 1), 10, 7) for q, k in (((0, 0, 0), 0.85), ((0.75, 0.25, 0.1), 0.62), ((-0.60, 0.45, 0), 0.55), ((0.10, 0.85, -0.1), 0.50))])  # 湯気の つぶ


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


# 部品ごとの、影を落としてくる骨 (書いていない骨は、自分の部品だけ)
SHADE = {"Body": ("Body", "Tie", "Head"), "Tie": ("Body", "Tie", "Head"), "Head": ("Head", "BrowL", "BrowR", "LidL", "LidR", "Jaw", "Glasses"), "LidL": ("LidL", "Head"), "LidR": ("LidR", "Head"),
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
            trees[group] = bvh_of([o for (q, _), l in parts.items() if q in group for o in l])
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


BASE = {ORANGE: srgb(0xF08A2C), STRIPE: srgb(0x8A3C10), WHITE: srgb(0xFBF1E2), BROWN: srgb(0x3A1A0C)}


def dress(name, o):
    """毛のある所を、なめらかな短い毛の 1 枚の面にする。しまは、まわりの点とならして、ふちをきれいにする"""
    limit = {"Head": 13500, "Hand": 2100, "Brow": 1000, "Tail": 1300}[name.rstrip("LR1234")]
    if tris(o) > limit:
        d = o.modifiers.new("d", "DECIMATE")
        d.ratio = limit / tris(o)
        apply_modifiers(o)
    o.data.shade_smooth()
    o.data.materials.clear()
    o.data.materials.append(felt)
    k = np.arange(14)
    around = np.stack([np.cos(k * 2.4) * np.sqrt(1 - ((k + 0.5) / 7 - 1) ** 2), np.sin(k * 2.4) * np.sqrt(1 - ((k + 0.5) / 7 - 1) ** 2), (k + 0.5) / 7 - 1], 1) * 0.010
    paint(o, lambda p: tuple(np.mean([BASE[coat(name, p + q)] for q in around], 0)))
    box_uv(o, FELT_SIZE)
    put(name, "Pelt", o)


def main():
    global felt, shiny, wool, gold, leather
    bpy.ops.wm.read_factory_settings(use_empty=True)
    felt, shiny, gold, leather = (material(n) for n in ("Felt", "Shiny", "Gold", "Leather"))
    wool = material("Cloth", 1.0, *(make_image(n, a) for n, a in zip(("weave", "weave_n"), weave_maps())))
    bone("Body", (0, 0.32, 0))
    make_body()
    make_tie()
    make_legs()
    make_arms()
    make_head()
    make_tail()
    make_goods()
    bpy.context.view_layer.update()
    for name, o in fur_shapes.items():
        dress(name, o)
    bake_shade()
    total = 0
    for (bn, kind), objs in parts.items():
        o = join(f"{bn}_{kind}", objs)
        if kind not in ("Cloth", "Pelt"):  # ほかの手ざわりは surface.js が貼るので、UV はいらない
            while o.data.uv_layers:
                o.data.uv_layers.remove(o.data.uv_layers[0])
        total += tris(o)
        print(f"[boss] {o.name:16s} tris={tris(o):6d}")
    for name, p in pivots.items():
        e = bpy.data.objects.new("Pivot_" + name, None)
        e.location = b(p)
        bpy.context.scene.collection.objects.link(e)
    print("[boss] 合計", total, "三角形")
    bpy.ops.export_scene.gltf(
        filepath=OUT, export_format="GLB", export_yup=True, export_apply=False, export_attributes=True, use_mesh_vertices=True,
        export_animations=False, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_image_format="WEBP", export_image_quality=90,
    )
    print(f"[boss] {OUT} {os.path.getsize(OUT) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
