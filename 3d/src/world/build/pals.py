"""踏める仲間と、飛ぶ群れを作るときに、どの世界でも使う道具。"""
import math
import random

from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

from kit import *
from shapes import *

BLACK, WHITE = "#15121a", "#ffffff"


def bend(points, n=5):
    """点を通る、なめらかな曲線 (Catmull-Rom)"""
    p = [Vector(q) for q in points]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(n):
            t = i / n
            out.append(((b * 2) + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
    return out + [p[-2]]


def limb(points, radii, n=10, k=5):
    """先の丸い、しなやかな管"""
    pts = bend(points, k)
    rs = []
    for i in range(len(pts)):
        x = i / (len(pts) - 1) * (len(radii) - 1)
        j = min(int(x), len(radii) - 2)
        rs.append(radii[j] + (radii[j + 1] - radii[j]) * (x - j))
    q = tube(pts, rs, n)
    q.sharp = 180
    return q


def mix(a, b, t):
    t = min(1, max(0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def step(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Face:
    """体の表面に、目や口をぴったり付ける。x・z は正面から見た場所"""

    def __init__(self, part):
        self.tree = BVHTree.FromPolygons(part.v, part.f)

    def at(self, x, z):
        hit, n, _, _ = self.tree.ray_cast(Vector((x, -5, z)), Vector((0, 1, 0)))
        return hit, (n if n.y < 0 else -n)

    def stud(self, part, x, z, out=0.0):
        """原点で -Y を向いた部品を、表面の向きに合わせて置く"""
        p, n = self.at(x, z)
        m = Vector((0, -1, 0)).rotation_difference(n).to_matrix().to_4x4()
        return part._apply(Matrix.Translation(p + n * out) @ m)

    def line(self, points, r, n=6):
        pts = []
        for x, z in points:
            p, m = self.at(x, z)
            pts.append(p + m * r * 0.25)
        q = tube(pts, r, n)
        q.sharp = 180
        return q


def smile(w, x0, z0, drop, n=9):
    return [(x0 + w * (2 * i / (n - 1) - 1), z0 - drop * (1 - (2 * i / (n - 1) - 1) ** 2)) for i in range(n)]


def eyeball(r, look=(0, 0), pupil=0.62):
    """白い目玉と黒目と光。正面 (-Y) を向く"""
    def cap(size, dx, dz, lift):
        c = Vector((math.sin(dx) * math.cos(dz), -math.cos(dx) * math.cos(dz), math.sin(dz)))
        q = lathe([(r * lift * math.sin(size * i / 5), -r * lift * math.cos(size * i / 5)) for i in range(6)], 18, False, sharp=180)
        return q._apply(Vector((0, 0, -1)).rotation_difference(c).to_matrix().to_4x4())
    dx, dz = look
    return [ball(r, 20, 14).mat("plain", "#f7f7ff", 0.12), cap(pupil, dx, dz, 1.012).mat("plain", BLACK, 0.08), cap(0.20, dx - 0.24, dz + 0.26, 1.03).mat("plain", WHITE, 0.2, 0, 0.9)]


def bean(rx, rz):
    """顔に描いたような、だ円の目"""
    return [ball(1, 18, 12).scale(rx, rx * 0.42, rz).mat("plain", BLACK, 0.08),
            ball(1, 10, 7).scale(rx * 0.36, rx * 0.16, rz * 0.27).at(-rx * 0.26, -rx * 0.40, rz * 0.40).mat("plain", WHITE, 0.2, 0, 0.9),
            ball(1, 8, 5).scale(rx * 0.18, rx * 0.10, rz * 0.13).at(rx * 0.30, -rx * 0.36, -rz * 0.36).mat("plain", WHITE, 0.2, 0, 0.8)]


def lite(world):
    """「かるい」画質の、遊んでいるとき用。同じ形を、部品ごとに間引く"""
    fine = REGISTRY[f"{world}_critter"]
    p = Prop(f"{world}_critter_lite", ao=fine.ao)
    p.parts = [q.copy() if q.whole else thin(q, 0.24) for q in fine.parts]
    p.glows = fine.glows


# --- 飛ぶ群れ ---------------------------------------------------------------
# 胴は頭がこちら (-Y)、体を起こして羽ばたいている姿。羽は根もとが原点で、面が水平、前のふちが -Y

def wing(name, outline, thick, paint, bones=None, camber=0.05, emit=0.1):
    """outline = [(前のふち y, 後ろのふち y, x)] を根もと → 先の順に"""
    n = len(outline) - 1
    for side, s in (("L", -1), ("R", 1)):
        p = Prop(f"{name}_wing{side}", ao=0.2, ground=False, ao_power=0.3)

        def fn(u, v, s=s):
            k = min(n - 1, int(u * n))
            t = u * n - k
            (a0, b0, x0), (a1, b1, x1) = outline[k], outline[k + 1]
            a, b, x = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t, x0 + (x1 - x0) * t
            return Vector((s * x, a + (b - a) * v, camber * math.sin(PI * min(1, u * 1.1)) + 0.02 * math.sin(PI * v)))

        q = fit_normals(sheet(fn, n, 3, thick=thick, w=0.5, h=0.3), (0, 0, 1))
        q.sharp = 60
        q.keep = True
        p.add(q.mat("plain", (1, 1, 1), 0.6, 0, emit).grade(lambda v: srgb(paint(abs(v.x), v.y))))
        for pts, r, c in bones or ():
            p.add(tube([(s * x, y, z) for x, y, z in pts], r, 5).mat("plain", c, 0.5, 0, emit))


def eyes(p, x, y, z, r, white=None, shine=True):
    for s in (-1, 1):
        if white:
            p.add(ball(r * 1.6, 9, 6).scale(1, 0.7, 1).at(s * x, y + r * 0.25, z).mat("plain", white, 0.2, 0, 0.5))
        p.add(ball(r, 8, 6).at(s * x, y, z).mat("plain", "#15110f", 0.12))
        if shine:
            p.add(ball(r * 0.36, 5, 4).at(s * x - r * 0.35, y - r * 0.85, z + r * 0.4).mat("plain", "#ffffff", 0.2, 0, 0.9))
