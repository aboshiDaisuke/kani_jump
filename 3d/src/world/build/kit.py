"""小物づくりの道具箱。形を足していくと、テクスチャの層・色・陰つきの軽い glb になる。

座標は Blender 流: X が右、Z が上、-Y がこちら (カメラ側) 向きの正面。単位は m。
three.js には (x, z, -y) で渡すので、正面は +Z になる。

頂点に持たせる物 (JS の materials.js と対):
  COLOR_0 = 色 (線形 RGB) と、焼き込んだ陰 (A)
  _SURF   = (層の番号, 粗さ, 金属, 発光)   層 255 は看板アトラス
  POSITION の 4 つ目 = 風でのゆれ (0 = 動かない、1..127 = つり下がった物、128..254 = 布)。sway_code を参照
"""
import json
import math
import random
import struct
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

HERE = Path(__file__).resolve().parent
TEX = json.loads((HERE.parent / "tex" / "layers.json").read_text())
LAYER = {n: i for i, n in enumerate(TEX["names"])}
METRES = dict(zip(TEX["names"], TEX["metres"]))
LEAF = json.loads((HERE.parent / "foliage_cells.json").read_text())
SIGN = json.loads((HERE.parent / "sign_cells.json").read_text())
SIGN_LAYER = 255
SIGN_UV = 32  # 看板の uv は 0..32 に広げて、量子化しても画素がずれないようにする

PI = math.pi


def srgb(h):
    """'#rrggbb' → 線形 RGB"""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x < 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


class Part:
    """面の集まり 1 つ。layer / color などは後から .mat() で決める"""

    def __init__(self, verts, faces, uvs=None, sharp=55):
        self.v = [Vector(p) for p in verts]
        self.f = [tuple(q) for q in faces]
        self.uv = uvs  # 面の角ごとの (u, v)。単位は m。None なら後で箱投影
        self.sharp = sharp  # この角度より急な折れ目は、くっきり見せる
        self.layer, self.color, self.rough, self.metal, self.emit = "plain", (1, 1, 1), 0.6, 0.0, 0.0
        self.sign = None
        self.turn = False
        self.shade = None
        self.tint = None  # 頂点ごとの色の並び
        self.keep = False
        self.whole = False  # lite でも間引かない (しま模様など、面を減らすとくずれる物)
        self.sway = None  # 頂点ごとの、風でゆれる幅 (m)。+ = つり下がった物、- = 布

    # --- 置き方 ---
    def _apply(self, m):
        self._bake_uv()
        self.v = [m @ p for p in self.v]
        if m.determinant() < 0:
            self.f = [tuple(reversed(q)) for q in self.f]
            self.uv = [list(reversed(q)) for q in self.uv]
        return self

    def at(self, x=0, y=0, z=0):
        return self._apply(Matrix.Translation((x, y, z)))

    def rx(self, deg):
        return self._apply(Matrix.Rotation(math.radians(deg), 4, "X"))

    def ry(self, deg):
        return self._apply(Matrix.Rotation(math.radians(deg), 4, "Y"))

    def rz(self, deg):
        return self._apply(Matrix.Rotation(math.radians(deg), 4, "Z"))

    def scale(self, x, y=None, z=None):
        y, z = (x if y is None else y), (x if z is None else z)
        return self._apply(Matrix.Diagonal((x, y, z, 1)))

    def warp(self, fn):
        """頂点を自由に動かす fn(Vector) → Vector"""
        self._bake_uv()
        self.v = [Vector(fn(p)) for p in self.v]
        return self

    # --- 見た目 ---
    def mat(self, layer="plain", color=(1, 1, 1), rough=0.6, metal=0.0, emit=0.0, turn=False):
        self.layer, self.rough, self.metal, self.emit, self.turn = layer, rough, metal, emit, turn
        self.color = srgb(color) if isinstance(color, str) else color
        return self

    def wind(self, fn, cloth=True):
        """風でゆれる幅 (m) を頂点ごとに決める fn(Vector) → 0..0.5。いまの置き場所で計算し、後から動かしてもよい"""
        self.sway = [max(0.0, fn(p)) * (-1 if cloth else 1) for p in self.v]
        return self

    def grade(self, fn):
        """頂点ごとの色 fn(Vector) → (r, g, b)。最後の形に対して計算する"""
        self.shade = fn
        return self

    def _bake_uv(self):
        if self.uv is not None:
            return
        self.uv = []
        for q in self.f:
            p = [self.v[i] for i in q]
            n = newell(p)
            a = max(range(3), key=lambda k: abs(n[k]))
            pick = {0: lambda c: (c.y, c.z), 1: lambda c: (c.x, c.z), 2: lambda c: (c.x, c.y)}[a]
            self.uv.append([pick(c) for c in p])

    def copy(self):
        self._bake_uv()
        o = Part(self.v, self.f, [list(q) for q in self.uv], self.sharp)
        for k in ("layer", "color", "rough", "metal", "emit", "sign", "turn", "shade", "tint", "keep", "sway"):
            setattr(o, k, getattr(self, k))
        return o


def newell(p):
    n = Vector((0, 0, 0))
    for i, a in enumerate(p):
        b = p[(i + 1) % len(p)]
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    return n


# --- 基本の形 ---------------------------------------------------------------

def from_bm(bm, sharp=55):
    bm.verts.ensure_lookup_table()
    p = Part([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], None, sharp)
    bm.free()
    return p


def box(w, d, h, bevel=0.0, seg=1, cuts=0):
    """底の中心が原点の箱。cuts は陰のグラデーション用の縦の切れ目"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, w * 0.45, d * 0.45, h * 0.45), segments=seg, profile=0.5, affect="EDGES")
    for i in range(cuts):
        z = h * (0.12 if cuts == 1 else (i + 1) / (cuts + 1))
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1))
    bm.verts.index_update()
    return from_bm(bm)


def lathe(profile, n=16, cap=True, arc=360, sharp=50):
    """(半径, 高さ) の並びを軸のまわりに回す。下から上へ並べる"""
    full = abs(arc) >= 360
    k = n if full else n + 1
    v, f, uv = [], [], []
    ln = [0.0]
    for a, b in zip(profile, profile[1:]):
        ln.append(ln[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    rmax = max(r for r, _ in profile)
    for r, z in profile:
        for i in range(k):
            a = math.radians(arc) * i / n
            v.append((r * math.sin(a), -r * math.cos(a), z))
    for j in range(len(profile) - 1):
        for i in range(n):
            a, b = j * k + i, j * k + (i + 1) % k
            q = [a, b, b + k, a + k]
            u0, u1 = i / n * math.radians(arc) * rmax, (i + 1) / n * math.radians(arc) * rmax
            t = [(u0, ln[j]), (u1, ln[j]), (u1, ln[j + 1]), (u0, ln[j + 1])]
            if profile[j][0] < 1e-6:
                q, t = [a, b + k, a + k], [t[0], t[2], t[3]]
            elif profile[j + 1][0] < 1e-6:
                q, t = [a, b, a + k], t[:3]
            f.append(tuple(q))
            uv.append(t)
    if cap and full:
        for j, flip in ((0, True), (len(profile) - 1, False)):
            if profile[j][0] > 1e-6:
                q = [j * k + i for i in range(n)]
                q = q[::-1] if flip else q
                f.append(tuple(q))
                uv.append([(v[i][0], v[i][1]) for i in q])
    return Part(v, f, uv, sharp)


def cyl(r, h, n=12, r2=None, bevel=0.0):
    r2 = r if r2 is None else r2
    if bevel:
        return lathe([(r - bevel, 0), (r, bevel), (r2, h - bevel), (r2 - bevel, h)], n)
    return lathe([(r, 0), (r2, h)], n)


def ball(r, n=16, m=10):
    return lathe([(r * math.sin(PI * i / m), -r * math.cos(PI * i / m)) for i in range(m + 1)], n, False, sharp=180)


def tube(points, r, n=6, caps=True, twist=0.0):
    """折れ線に沿った管。r は数か、点ごとの半径の並び"""
    p = [Vector(q) for q in points]
    rs = r if isinstance(r, (list, tuple)) else [r] * len(p)
    v, f, uv = [], [], []
    # どの区間とも平行にならない軸を選ぶ (平行だと断面がつぶれる)
    dirs = [(b - a).normalized() for a, b in zip(p, p[1:])]
    up = min((Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0))), key=lambda x: max(abs(d.dot(x)) for d in dirs) - (0.3 if x.z else 0))
    ln = 0.0
    lens = []
    for i, c in enumerate(p):
        t = ((p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)])).normalized()
        a = t.cross(up).normalized()
        b = a.cross(t).normalized()
        up = b
        if i:
            ln += (p[i] - p[i - 1]).length
        lens.append(ln)
        for k in range(n):
            w = 2 * PI * k / n + twist * ln
            v.append(c + (a * math.cos(w) + b * math.sin(w)) * rs[i])
    R = max(rs)
    for i in range(len(p) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            f.append((a, a + n, b + n, b))
            u0, u1 = k / n * 2 * PI * R, (k + 1) / n * 2 * PI * R
            uv.append([(u0, lens[i]), (u0, lens[i + 1]), (u1, lens[i + 1]), (u1, lens[i])])
    if caps:
        q = tuple(range(n))
        f.append(q)
        uv.append([(math.cos(2 * PI * k / n) * R, math.sin(2 * PI * k / n) * R) for k in q])
        q = tuple(reversed(range((len(p) - 1) * n, len(p) * n)))
        f.append(q)
        uv.append([(math.cos(2 * PI * k / n) * R, math.sin(2 * PI * k / n) * R) for k in range(n)])
    part = Part(v, f, uv, 70)
    return outward(part, p)


def outward(part, axis):
    """管の面が外を向いているか確かめて、逆なら裏返す"""
    a, b, c = (part.v[i] for i in part.f[0][:3])
    n = (b - a).cross(c - b)
    mid = (part.v[part.f[0][0]] + part.v[part.f[0][2]]) / 2
    if n.dot(mid - (axis[0] + axis[1]) / 2) < 0:
        part.f = [tuple(reversed(q)) for q in part.f]
        part.uv = [list(reversed(q)) for q in part.uv]
    return part


def sheet(fn, nu, nv, two=False, thick=0.0, w=1.0, h=1.0):
    """fn(u, v) (0..1) → 点。布や屋根のような曲がった面。thick > 0 なら板にする"""
    v, f, uv = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            v.append(Vector(fn(i / nu, j / nv)))
    k = nu + 1
    for j in range(nv):
        for i in range(nu):
            a = j * k + i
            f.append((a, a + 1, a + k + 1, a + k))
            uv.append([(x / nu * w, y / nv * h) for x, y in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
    if thick or two:
        nrm = [Vector((0, 0, 0)) for _ in v]
        for q in f:
            n = newell([v[i] for i in q])
            for i in q:
                nrm[i] += n
        b = len(v)
        v += [p - n.normalized() * thick for p, n in zip(v, nrm)]
        m = len(f)
        f += [tuple(reversed([i + b for i in q])) for q in f[:m]]
        uv += [list(reversed(q)) for q in uv[:m]]
        if thick:
            rim = [i for i in range(nu)] + [nu + j * k for j in range(nv)] + [nv * k + nu - i for i in range(nu)] + [(nv - j) * k for j in range(nv)]
            for i, a in enumerate(rim):
                c = rim[(i + 1) % len(rim)]
                f.append((c, a, a + b, c + b))
                uv.append([(0, 0), (0.1, 0), (0.1, thick), (0, thick)])
    return Part(v, f, uv, 50)


def slab(poly, h, bevel=0.0):
    """上から見た輪郭 (反時計回り) を高さ h に押し出す"""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in poly]
    face = bm.faces.new(vs)
    if face.normal.z < 0 or newell([v.co for v in vs]).z < 0:
        face.normal_flip()
    r = bmesh.ops.extrude_face_region(bm, geom=[face])
    top = [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, h), verts=top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel:
        es = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=2, profile=0.6, affect="EDGES")
    bm.verts.index_update()
    return from_bm(bm)


def upright(poly, d, bevel=0.0):
    """正面から見た輪郭 (x, z) を奥行き d に押し出す。中心が y = 0"""
    return slab(poly, d, bevel).rx(90).at(0, d / 2, 0)


def blob(r, seed=0, amp=0.25, freq=1.2, sub=2, squash=(1, 1, 1), octaves=4):
    """でこぼこした塊 (岩・雪・砂)。octaves を減らすと、角のないなめらかなふくらみになる"""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    off = Vector((seed * 7.1, seed * 3.7, seed * 1.3))
    for v in bm.verts:
        k = 1 + amp * noise.fractal(v.co * freq + off, 0.9, 2.0, octaves)
        v.co = Vector((v.co.x * squash[0], v.co.y * squash[1], v.co.z * squash[2])) * r * k
    bm.verts.index_update()
    return from_bm(bm, 180)


def plate(name, w, h, d=0.0):
    """看板アトラスの絵 name を貼った、正面向きの四角。底の中心が原点"""
    x, y, cw, ch = SIGN["cells"][name]
    s = SIGN["size"]
    u0, u1, v0, v1 = x / s, (x + cw) / s, 1 - (y + ch) / s, 1 - y / s
    p = Part([(-w / 2, -d, 0), (w / 2, -d, 0), (w / 2, -d, h), (-w / 2, -d, h)], [(0, 1, 2, 3)],
             [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]])
    p.sign = name
    return p


def wrap(part, name, box_uv):
    """part の uv (0..1) を看板の絵 name に割り当てる。box_uv = (幅, 高さ) の実寸"""
    x, y, cw, ch = SIGN["cells"][name]
    s = SIGN["size"]
    part.uv = [[((x + min(max(u / box_uv[0], 0.004), 0.996) * cw) / s, 1 - (y + ch - min(max(v / box_uv[1], 0.004), 0.996) * ch) / s) for u, v in q] for q in part.uv]
    part.sign = name
    return part


def meld(parts, voxel=0.012, smooth=3, faces=3000):
    """閉じた形どうしを、継ぎ目のない 1 つのなめらかな体にとけあわせる。faces = できあがりの三角形の数のめやす"""
    bm = bmesh.new()
    for p in parts:
        vs = [bm.verts.new(v) for v in p.v]
        for q in p.f:
            bm.faces.new([vs[i] for i in q])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    me = bpy.data.meshes.new("meld")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("meld", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size = "VOXEL", voxel
    m = ob.modifiers.new("s", "SMOOTH")
    m.factor, m.iterations = 0.5, smooth
    count = lambda: sum(len(p.vertices) - 2 for p in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio = min(1, faces / count())
    out = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    part = Part([v.co.copy() for v in out.vertices], [tuple(p.vertices) for p in out.polygons], None, 180)
    bpy.data.objects.remove(ob)
    return part


def thin(p, ratio):
    """面を間引いた写し。絵を貼った部品と、もとから少ない部品は、そのまま"""
    if p.sign or len(p.f) < 24:
        return p.copy()
    p._bake_uv()
    me = bpy.data.meshes.new("thin")
    me.from_pydata([tuple(v) for v in p.v], [], p.f)
    ob = bpy.data.objects.new("thin", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new("d", "DECIMATE").ratio = max(ratio, 24 / len(p.f))
    out = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    q = Part([v.co.copy() for v in out.vertices], [tuple(f.vertices) for f in out.polygons], None, p.sharp)
    q._bake_uv()
    for k in ("layer", "color", "rough", "metal", "emit", "turn", "shade", "keep"):
        setattr(q, k, getattr(p, k))
    if p.tint:
        q.tint = [p.tint[min(range(len(p.v)), key=lambda i: (p.v[i] - v).length_squared)] for v in q.v]
    bpy.data.objects.remove(ob)
    return q


def recut(p, size):
    """長い辺を size m より短く切る。頂点に焼く陰がなめらかになる"""
    p._bake_uv()
    bm = bmesh.new()
    wl = bm.verts.layers.float.new("sway")  # 切っても、間の値になる
    vs = [bm.verts.new(c) for c in p.v]
    for v, s in zip(vs, p.sway or ()):
        v[wl] = s
    uvl = bm.loops.layers.uv.new()
    for q, t in zip(p.f, p.uv):
        try:
            f = bm.faces.new([vs[i] for i in q])
        except ValueError:
            continue
        for lp, uv in zip(f.loops, t):
            lp[uvl].uv = uv
    for _ in range(5):
        es = [e for e in bm.edges if e.calc_length() > size]
        if not es:
            break
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
    bm.verts.index_update()
    o = p.copy()
    o.v = [v.co.copy() for v in bm.verts]
    o.sway = [v[wl] for v in bm.verts] if p.sway else None
    o.f = [tuple(v.index for v in f.verts) for f in bm.faces]
    o.uv = [[tuple(lp[uvl].uv) for lp in f.loops] for f in bm.faces]
    bm.free()
    return o


# --- 小物 1 つ --------------------------------------------------------------

REGISTRY = {}


class Prop:
    def __init__(self, name, ao=1.2, ground=True, fine=0.0, ao_power=1.0):
        self.name, self.ao, self.ground, self.fine, self.ao_power = name, ao, ground, fine, ao_power
        self.parts, self.cards, self.lights, self.glows = [], [], [], []
        REGISTRY[name] = self

    def add(self, *parts):
        self.parts += parts
        return self

    def merge(self, other, m=None):
        """別の小物をまるごと取り込む (陰は焼き直す)"""
        m = m or Matrix()
        self.parts += [p.copy()._apply(m) for p in other.parts]
        self.cards += [dict(c, v=[m @ p for p in c["v"]], n=[(m.to_3x3() @ n).normalized() for n in c["n"]]) for c in other.cards]
        self.lights += [((m @ Vector(p)), c, r) for p, c, r in other.lights]
        self.glows += [((m @ Vector(p)), c, r) for p, c, r in other.glows]
        return self

    def light(self, pos, color, reach):
        """まわりの壁や地面を照らす明かり (JS がチャンクを組むときに頂点へ焼く)"""
        self.lights.append((Vector(pos), srgb(color) if isinstance(color, str) else color, reach))
        return self

    def glow(self, pos, color, size):
        """光がにじむ丸 (いつもカメラを向く)"""
        self.glows.append((Vector(pos), srgb(color), size))
        return self

    def card(self, cell, quad, normal=None, color=(1, 1, 1), sway=(0, 0, 1, 1), nu=1, bend=None):
        """葉の板。quad = 左下・右下・右上・左上。sway は角ごとの揺れやすさ"""
        x, y, w, h = LEAF["cells"][cell]
        s = LEAF["size"]
        q = [Vector(p) for p in quad]
        n0 = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
        vs, ns, uvs, sw, idx = [], [], [], [], []
        for i in range(nu + 1):
            t = i / nu
            a, b = q[0].lerp(q[1], t), q[3].lerp(q[2], t)
            if bend:
                a, b = a + Vector(bend(t)), b + Vector(bend(t))
            vs += [a, b]
            uvs += [((x + w * t) / s, 1 - (y + h) / s), ((x + w * t) / s, 1 - y / s)]
            sw += [sway[0] * (1 - t) + sway[1] * t, sway[3] * (1 - t) + sway[2] * t]
            ns += [Vector(normal(v)).normalized() if callable(normal) else Vector(normal or n0).normalized() for v in (a, b)]
            if i:
                k = i * 2
                idx += [(k - 2, k, k + 1), (k - 2, k + 1, k - 1)]
        self.cards.append(dict(v=vs, n=ns, uv=uvs, sway=sw, idx=idx, color=srgb(color) if isinstance(color, str) else color))
        return self

    def cross(self, cell, x, y, z, w, h, n=2, rot=0.0, color=(1, 1, 1), sway=1.0, up=0.6, lean=0.0):
        """交差させた板。根元 (x, y, z)、幅 w、高さ h"""
        for k in range(n):
            a = rot + PI * k / n
            dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
            c = Vector((x, y, z + h * 0.35))
            nm = lambda p, c=c: (p - c).normalized() * (1 - up) + Vector((0, 0, up))
            ox, oy = -math.sin(a) * lean * h, math.cos(a) * lean * h
            self.card(cell, [(x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx + ox, y + dy + oy, z + h), (x - dx + ox, y - dy + oy, z + h)],
                      nm, color, (0, 0, sway, sway))
        return self


# --- 焼いて、書き出す -------------------------------------------------------

STEPS = (1.3, 0.62)  # いちばん遠くと影の絵には 1.3m 以上の部品だけ、中ほどには 0.62m 以上だけを描く


def extent(p):
    """部品の大きさ。keep をつけた部品は、小さくても遠くまで描く"""
    return STEPS[0] if p.keep else max(max(v[k] for v in p.v) - min(v[k] for v in p.v) for k in range(3))


def sway_code(m):
    """ゆれる幅 (m。0.5 まで) → 0..254"""
    k = min(127, round(abs(m) / 0.5 * 127))
    return 0 if k == 0 else k if m > 0 else min(254, 127 + k)


def assemble(prop):
    """部品を 1 つの Blender メッシュにし、角ごとの法線・色・素材を用意する"""
    verts, faces, uvs, nrms, cols, surfs, sways = [], [], [], [], [], [], []
    big = [0] * len(STEPS)
    for p in sorted(prop.parts, key=lambda p: sum(extent(p) < s for s in STEPS)):
        if prop.fine and p.sign is None:
            p = recut(p, prop.fine)
        p._bake_uv()
        base = len(verts)
        fn = [newell([p.v[i] for i in q]) for q in p.f]  # 長さ = 面積 × 2
        ring = [[] for _ in p.v]
        for k, q in enumerate(p.f):
            for i in q:
                ring[i].append(k)
        limit = math.cos(math.radians(p.sharp))
        unit = [n.normalized() if n.length > 1e-12 else Vector((0, 0, 1)) for n in fn]
        layer = SIGN_LAYER if p.sign else LAYER[p.layer]
        k_uv = SIGN_UV if p.sign else 1 / METRES[p.layer]
        col = [Vector(c) for c in p.tint] if p.tint else [Vector(p.shade(v)) if p.shade else Vector(p.color) for v in p.v]
        surf = (layer, p.rough, p.metal, p.emit)
        for k, q in enumerate(p.f):
            if fn[k].length < 1e-10:
                continue
            faces.append([base + i for i in q])
            for i, (u, v) in zip(q, p.uv[k]):
                n = Vector((0, 0, 0))
                for o in ring[i]:
                    if p.sharp >= 180 or unit[o].dot(unit[k]) > limit:
                        n += fn[o]
                nrms.append(n.normalized() if n.length > 1e-12 else unit[k])
                uvs.append((v * k_uv, u * k_uv) if p.turn else (u * k_uv, v * k_uv))
                cols.append(col[i])
                surfs.append(surf)
                sways.append(sway_code(p.sway[i]) if p.sway else 0)
        verts += p.v
        big = [len(faces) if extent(p) >= s else n for s, n in zip(STEPS, big)]
    me = bpy.data.meshes.new(prop.name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    if len(me.polygons) != len(faces):
        raise SystemExit(f"{prop.name}: 面の数が合わない")
    return me, uvs, nrms, cols, surfs, big, sways


def bake_ao(me, prop):
    """Cycles で陰を焼いて、角ごとの明るさ (0..1) を返す"""
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    ob = bpy.data.objects.new(prop.name, me)
    sc.collection.objects.link(ob)
    if prop.ground:
        g = bpy.data.meshes.new("g")
        s = 60
        g.from_pydata([(-s, -s, -0.002), (s, -s, -0.002), (s, s, -0.002), (-s, s, -0.002)], [], [(0, 1, 2, 3)])
        sc.collection.objects.link(bpy.data.objects.new("g", g))
    ca = me.color_attributes.new("ao", "FLOAT_COLOR", "CORNER")
    me.color_attributes.active_color = ca
    if not me.materials:
        me.materials.append(bpy.data.materials.new("m"))
    sc.world.light_settings.distance = prop.ao
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
    out = np.empty(len(ca.data) * 4, np.float32)
    ca.data.foreach_get("color", out)
    return np.clip(out.reshape(-1, 4)[:, 0], 0, 1) ** prop.ao_power


def unbury(me, ao):
    """ほかの部品にめりこんだ頂点は真っ黒に焼ける。大きな面に黒いしみが広がるので、同じ面の見えている角の値で置きかえる"""
    n = len(me.vertices)
    lv = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", lv)
    value = np.zeros(n)
    count = np.bincount(lv, minlength=n)
    value = np.bincount(lv, ao, n) / np.maximum(count, 1)
    dark = value < 0.10
    polys = [list(p.vertices) for p in me.polygons]
    for _ in range(4):
        total, hits = np.zeros(n), np.zeros(n)
        for q in polys:
            good = [i for i in q if not dark[i]]
            if good and len(good) < len(q):
                m = sum(value[i] for i in good) / len(good)
                for i in q:
                    if dark[i]:
                        total[i] += m
                        hits[i] += 1
        fix = hits > 0
        if not fix.any():
            break
        value[fix] = total[fix] / hits[fix] * 0.8
        dark[fix] = False
        ao = np.where(fix[lv], value[lv], ao)
    return ao


def solid(prop):
    me, uvs, nrms, cols, surfs, big, sways = assemble(prop)
    ao = unbury(me, bake_ao(me, prop))
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("loops", tri)
    big = [sum(1 for t in me.loop_triangles if t.polygon_index < n) for n in big]
    lv = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", lv)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    pos = co.reshape(-1, 3)[lv]
    # 同じ場所・同じ向きの角は陰をならす (焼きむらで頂点が分かれないように)
    key = np.round(np.concatenate([pos * 1000, np.array(nrms, np.float32) * 20], 1)).astype(np.int32)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    ao = (np.bincount(inv, ao) / np.bincount(inv))[inv].astype(np.float32)
    return dict(pos=pos, nrm=np.array(nrms, np.float32), uv=np.array(uvs, np.float32),
                col=np.concatenate([np.array(cols, np.float32), ao[:, None]], 1), surf=np.array(surfs, np.float32), tri=tri, big=big, sway=np.array(sways, np.int32))


def leaves(prop):
    pos, nrm, uv, col, tri = [], [], [], [], []
    for c in prop.cards:
        b = len(pos)
        pos += c["v"]
        nrm += c["n"]
        uv += c["uv"]
        col += [(*c["color"], s) for s in c["sway"]]
        tri += [i + b for t in c["idx"] for i in t]
    if not pos:
        return None
    return dict(pos=np.array([tuple(p) for p in pos], np.float32), nrm=np.array([tuple(p) for p in nrm], np.float32),
                uv=np.array(uv, np.float32), col=np.array(col, np.float32), surf=None, tri=np.array(tri, np.int32))


class Glb:
    """量子化した glb を直に書く (KHR_mesh_quantization)"""

    def __init__(self):
        self.bin = bytearray()
        self.j = dict(asset={"version": "2.0", "generator": "kani-jump world kit"}, scene=0, scenes=[{"nodes": []}], nodes=[], meshes=[],
                      accessors=[], bufferViews=[], buffers=[], extensionsUsed=["KHR_mesh_quantization"], extensionsRequired=["KHR_mesh_quantization"])

    def acc(self, arr, ctype, kind, norm=False, target=34962, minmax=False):
        while len(self.bin) % 4:
            self.bin.append(0)
        data = arr.tobytes()
        view = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data), "target": target}
        if target == 34962:
            view["byteStride"] = arr.strides[0]
        self.j["bufferViews"].append(view)
        self.bin += data
        a = {"bufferView": len(self.j["bufferViews"]) - 1, "componentType": ctype, "count": arr.shape[0], "type": kind}
        if norm:
            a["normalized"] = True
        if minmax:
            a["min"], a["max"] = [int(x) for x in arr[:, :3].min(0)], [int(x) for x in arr[:, :3].max(0)]
        self.j["accessors"].append(a)
        return len(self.j["accessors"]) - 1

    def mesh(self, g, uv_steps):
        """同じ角をまとめ、位置 int16・法線 int8・uv int16・色 u8 に縮める。返り値は (primitive, 位置の 1 目盛り)"""
        pos = np.stack([g["pos"][:, 0], g["pos"][:, 2], -g["pos"][:, 1]], 1)  # three.js の向きへ
        nrm = np.stack([g["nrm"][:, 0], g["nrm"][:, 2], -g["nrm"][:, 1]], 1)
        step = max(float(np.abs(pos).max()), 1e-3) / 32000
        n = len(pos)
        q = np.zeros((n, 12), np.int32)
        if g.get("sway") is not None:
            q[:, 11] = g["sway"]
        q[:, 0:3] = np.round(pos / step)
        q[:, 3:6] = np.round(np.clip(nrm, -1, 1) * 127)
        uvq = np.round(g["uv"] * uv_steps)
        q[:, 6:8] = np.clip(uvq, -32767, 32767)
        c = np.round(np.clip(np.concatenate([np.sqrt(np.clip(g["col"][:, :3], 0, 1)), g["col"][:, 3:4]], 1), 0, 1) * 255).astype(np.int32)
        q[:, 8] = c[:, 0] | c[:, 1] << 8 | c[:, 2] << 16
        q[:, 9] = c[:, 3]
        if g["surf"] is not None:
            s = g["surf"]
            sq = np.round(np.stack([s[:, 0], s[:, 1] * 255, s[:, 2] * 255, np.clip(s[:, 3], 0, 1) * 127], 1)).astype(np.int32)
            q[:, 10] = sq[:, 0] | sq[:, 1] << 8 | sq[:, 2] << 16 | sq[:, 3] << 24
        uq, inv = np.unique(q, axis=0, return_inverse=True)
        tri = inv.ravel()[g["tri"]].reshape(-1, 3)
        ok = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])
        self.big = [int(ok[:n].sum()) * 3 for n in g.get("big", [len(tri)] * len(STEPS))]  # 遠くでも描く部品の索引の数
        tri = tri[ok]
        # 三角形の並び順に頂点を詰め直す (GPU のキャッシュ効率と gzip の効き)
        order = np.full(len(uq), -1, np.int64)
        flat = tri.ravel()
        first = np.unique(flat, return_index=True)
        seq = first[0][np.argsort(first[1])]
        order[seq] = np.arange(len(seq))
        uq, tri = uq[seq], order[tri]
        m = len(uq)
        p16 = np.zeros((m, 4), np.int16)
        p16[:, :3] = uq[:, :3]
        p16[:, 3] = uq[:, 11]
        n8 = np.zeros((m, 4), np.int8)
        n8[:, :3] = uq[:, 3:6]
        rgb = uq[:, 8]
        c8 = np.stack([rgb & 255, rgb >> 8 & 255, rgb >> 16 & 255, uq[:, 9]], 1).astype(np.uint8)
        prim = {"attributes": {
            "POSITION": self.acc(p16, 5122, "VEC3", minmax=True), "NORMAL": self.acc(n8, 5120, "VEC3", True),
            "TEXCOORD_0": self.acc(uq[:, 6:8].astype(np.int16), 5122, "VEC2"), "COLOR_0": self.acc(c8, 5121, "VEC4", True)}}
        if g["surf"] is not None:
            s = uq[:, 10]
            s8 = np.stack([s & 255, s >> 8 & 255, s >> 16 & 255, (s >> 24 & 127) * 2], 1).astype(np.uint8)
            prim["attributes"]["_SURF"] = self.acc(s8, 5121, "VEC4")
        idx = tri.ravel()
        prim["indices"] = self.acc(idx.astype(np.uint16 if m < 65536 else np.uint32), 5123 if m < 65536 else 5125, "SCALAR", target=34963)
        return prim, step, len(tri), m

    def add(self, prop):
        prims, extras = [], {}
        g = solid(prop) if prop.parts else None
        tris = verts = 0
        for key, geo, steps in (("solid", g, 1024), ("leaf", leaves(prop), 16384)):
            if geo is None:
                continue
            prim, step, t, v = self.mesh(geo, steps)
            prim["extras"] = {"kind": key, "step": step, "uvStep": 1 / steps, "big": self.big}
            prims.append(prim)
            tris, verts = tris + t, verts + v
        point = lambda p: [round(p.x, 3), round(p.z, 3), round(-p.y, 3)]
        rnd = lambda c: [round(x, 3) for x in c]
        extras["lights"] = [[*point(p), *rnd(c), r] for p, c, r in prop.lights]
        extras["glows"] = [[*point(p), *rnd(c), r] for p, c, r in prop.glows]
        self.j["meshes"].append({"name": prop.name, "primitives": prims})
        self.j["nodes"].append({"name": prop.name, "mesh": len(self.j["meshes"]) - 1, "extras": extras})
        self.j["scenes"][0]["nodes"].append(len(self.j["nodes"]) - 1)
        print(f"  {prop.name:22} {tris:6} tris {verts:6} verts  far {[n // 3 for n in self.big]}")
        return tris

    def write(self, path):
        while len(self.bin) % 4:
            self.bin.append(0)
        self.j["buffers"] = [{"byteLength": len(self.bin)}]
        js = json.dumps(self.j, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        with open(path, "wb") as fp:
            fp.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(js) + 8 + len(self.bin)))
            fp.write(struct.pack("<I4s", len(js), b"JSON") + js)
            fp.write(struct.pack("<I4s", len(self.bin), b"BIN\0") + bytes(self.bin))
        print(f"{Path(path).name}: {Path(path).stat().st_size // 1024} KB")


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 64
    sc.world = bpy.data.worlds.new("w")


def export(path, names):
    start()
    glb = Glb()
    total = 0
    for n in names:
        total += glb.add(REGISTRY[n])
    glb.write(path)
    print(f"  total {total} tris")
