"""5 つの世界の、踏める敵 = お話の仲間 (ヤドカリ・おそうじロボット・ちびおばけ・ミニ雪だるま・スーツねこ)。

お話の場面では、みくちゃんのとなりに大きく映る。部品の継ぎ目が見えないよう、体は meld() で 1 つにとけあわせる。
"""
import math
import random

from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

from kit import *
from shapes import fit_normals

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


# --- ヤドカリ ---------------------------------------------------------------
p = Prop("beach_critter", ao=0.35)


def turbo(turns=3.9, per=32, n=16, q=0.55, r0=0.165, a0=0.20, h0=0.47):
    """巻き貝。1 巻きごとに q 倍に縮みながら、のぼっていく。太い肋 (うね) と、とげ のなごりのこぶ付き"""
    v, f, cols = [], [], []
    steps = int(turns * per)
    cream, tan, brown, pink = (srgb(c) for c in ("#fff0d4", "#eeb878", "#9a4420", "#ffc7ab"))
    for i in range(steps + 1):
        t = i / per
        k = q ** t
        a = t * 2 * PI + 0.9
        c = Vector((math.cos(a) * r0 * k, math.sin(a) * r0 * k, h0 * (1 - k)))
        out = Vector((math.cos(a), math.sin(a), 0))
        for j in range(n):
            w = 2 * PI * j / n
            rib = 1 + 0.035 * math.cos(w * 6) + 0.05 * max(0, math.cos(w - 0.8)) ** 4 * (0.5 + 0.5 * math.cos(a * 9))
            v.append(c + (out * math.cos(w) + Vector((0, 0, math.sin(w)))) * a0 * k * rib)
            flame = step(0.0, 0.5, math.cos(a * 4 + math.sin(w * 2) * 0.7) * 0.75 + noise.noise(v[-1] * 9) * 0.6)
            band = step(0.55, 0.95, math.cos(w - 0.8))
            col = mix(mix(cream, tan, 0.5 + 0.5 * math.sin(w)), brown, flame * 0.9)
            cols.append(mix(mix(col, cream, band * 0.25), pink, step(0.12, 0.0, t)))
    for i in range(steps):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            f.append((a, a + n, b + n, b))
    f.append(tuple(steps * n + j for j in reversed(range(n))))
    s = Part(v, f, None, 180)
    s.tint = cols
    return s


p.add(turbo().rx(-30).rz(16).at(-0.02, 0.09, 0.32).mat("plain", (1, 1, 1), 0.32))
raw = [ball(0.2, 18, 12).scale(1.18, 1.12, 0.78).at(0, -0.17, 0.22), ball(0.155, 18, 12).scale(1.12, 1, 0.88).at(0, -0.33, 0.27)]
for s in (-1, 1):
    raw.append(limb([(s * 0.06, -0.36, 0.34), (s * 0.095, -0.40, 0.44), (s * 0.115, -0.42, 0.52)], [0.042, 0.03, 0.034]))
    for y, l, z in ((-0.13, 0.33, 0.29), (0.0, 0.37, 0.32), (0.13, 0.33, 0.29)):
        raw.append(limb([(s * 0.13, y, 0.19), (s * (0.17 + l * 0.42), y - 0.01, z), (s * (0.19 + l * 0.80), y - 0.03, 0.17), (s * (0.20 + l), y - 0.06, 0.012)], [0.05, 0.052, 0.042, 0.036, 0.02, 0.013]))
    k = 1.25 if s > 0 else 0.95  # はさみは、右だけ少し大きい
    x, y, z = s * 0.37, -0.45, 0.27
    raw.append(limb([(s * 0.13, -0.26, 0.21), (s * 0.30, -0.31, 0.21), (x, y + 0.03, z - 0.01)], [0.055, 0.05, 0.062]))
    raw.append(ball(0.105 * k, 16, 12).scale(0.92, 1.05, 0.95).at(x, y, z))
    raw.append(limb([(x + s * 0.03 * k, y - 0.03 * k, z + 0.03 * k), (x + s * 0.085 * k, y - 0.12 * k, z + 0.085 * k), (x + s * 0.02 * k, y - 0.215 * k, z + 0.075 * k)], [0.068 * k, 0.058 * k, 0.016 * k]))
    raw.append(limb([(x - s * 0.03 * k, y - 0.04 * k, z - 0.02 * k), (x - s * 0.055 * k, y - 0.12 * k, z - 0.012 * k), (x - s * 0.005 * k, y - 0.19 * k, z + 0.028 * k)], [0.052 * k, 0.042 * k, 0.014 * k]))
body = meld(raw, 0.0115, 3, 3600)


def crabby(v):
    red, orange, cream = srgb("#e2482a"), srgb("#ff8a4a"), srgb("#ffd9ae")
    c = mix(orange, red, step(0.10, 0.34, v.z) * 0.85 + noise.noise(v * 7) * 0.25)
    c = mix(c, cream, step(0.17, 0.09, v.z) * step(0.30, 0.20, abs(v.x)) * 0.8)  # おなか
    c = mix(c, cream, step(-0.56, -0.66, v.y) * 0.75)  # はさみの先
    c = mix(c, srgb("#b5321d"), step(0.07, 0.0, v.z) * step(0.35, 0.45, abs(v.x)) * 0.7)  # 足の先
    dots = noise.noise(v * 34)
    return mix(c, cream, step(0.42, 0.58, dots) * step(0.2, 0.26, v.z) * 0.6)


p.add(body.mat("plain", (1, 1, 1), 0.36).grade(crabby))
face = Face(body)
p.add(face.line(smile(0.062, 0, 0.262, 0.028), 0.0085).mat("plain", "#5a1a14", 0.4))
for s in (-1, 1):
    for q in eyeball(0.088, (-s * 0.10, -0.03)):
        p.add(q.at(s * 0.118, -0.43, 0.575))
    p.add(face.stud(ball(1, 12, 8).scale(0.034, 0.007, 0.022).mat("plain", "#ff7f86", 0.6), s * 0.112, 0.268))
    p.add(limb([(s * 0.035, -0.45, 0.33), (s * 0.10, -0.56, 0.44), (s * 0.22, -0.62, 0.42)], [0.010, 0.007, 0.003], 6).mat("plain", "#e2482a", 0.4))

# --- おそうじロボット -------------------------------------------------------
p = Prop("town_critter", ao=0.35)
SHELL = ("plain", "#f6f8fa", 0.16)
TEAL = ("plain", "#22b8cf", 0.22)
DARK = ("plain", "#20262e", 0.35)


def turned(prof, n=40, k=3, cap=False):
    """角のない、なめらかなろくろ"""
    pts = [(max(0, v.x), v.z) for v in bend([(r, 0, z) for r, z in prof], k)]
    pts[-1] = (prof[-1][0], prof[-1][1])
    return lathe(pts, n, cap, sharp=180)


p.add(turned([(0.36, 0.045), (0.43, 0.055), (0.465, 0.10)], k=3).mat(*DARK))
p.add(turned([(0.468, 0.10), (0.488, 0.115), (0.492, 0.15), (0.488, 0.185), (0.468, 0.20)], k=3).mat(*TEAL))  # ぶつかっても痛くないゴム
p.add(turned([(0.455, 0.20), (0.462, 0.225), (0.445, 0.29), (0.385, 0.345), (0.30, 0.372), (0.235, 0.378)]).mat(*SHELL))
p.add(lathe([(0.262, 0.374), (0.268, 0.386), (0.256, 0.394)], 44, False, sharp=180).mat("plain", "#7df3ff", 0.3, 0, 0.9))  # 首のまわりの光
p.add(turned([(0.235, 0.372), (0.232, 0.40), (0.262, 0.425)], k=3).mat(*DARK))
head = turned([(0.255, 0.42), (0.283, 0.46), (0.290, 0.55), (0.272, 0.65), (0.215, 0.735), (0.115, 0.782), (0, 0.795)])
p.add(head.mat(*SHELL))
skin = Face(head)


def visor(grow, lift):
    def fn(u, v):
        x, z = (u - 0.5) * 2, (v - 0.5) * 2
        d = (abs(x) ** 4 + abs(z) ** 4) ** 0.25  # 角の丸い四角
        m = max(abs(x), abs(z))
        k = m / d if d else 1
        x, z = x * k, z * k
        q, n = skin.at(x * (0.205 + grow), 0.565 + z * (0.112 + grow))
        return q + n * lift * (1 - step(0.86, 1.0, m) * 0.9)
    return fn


p.add(fit_normals(sheet(visor(0.017, 0.010), 20, 12, w=0.46, h=0.2), (0, -1, 0)).mat("plain", "#c6ced6", 0.25, 0.6))
q = fit_normals(sheet(visor(0.0, 0.019), 20, 12, w=0.46, h=0.2), (0, -1, 0))
q.sharp = 180
p.add(wrap(q, "face_robot", (0.46, 0.2)).mat("plain", (1, 1, 1), 0.06, 0, 0.9))
p.add(lathe([(0.055, 0), (0.05, 0.018), (0.018, 0.03)], 18, False).at(0, 0, 0.786).mat(*TEAL), limb([(0, 0, 0.80), (0.004, 0, 0.87), (0.0, 0, 0.93)], [0.011, 0.009], 8).mat("plain", "#c5cacd", 0.25, 0.8), ball(0.046, 18, 12).at(0, 0, 0.955).mat("plain", "#ff5a3a", 0.2, 0, 0.75))
for s in (-1, 1):
    p.add(cyl(0.062, 0.03, 20, 0.052, 0.008).ry(s * 90).at(s * 0.278, 0, 0.55).mat(*TEAL))  # 耳
    p.add(ball(0.062, 18, 12).at(s * 0.405, -0.06, 0.345).mat(*DARK))  # 肩
    hand = Vector((s * 0.50, -0.30, 0.40))
    p.add(meld([limb([(s * 0.41, -0.07, 0.355), (s * 0.505, -0.15, 0.385), hand], [0.046, 0.040, 0.044], 12), ball(0.062, 16, 12).at(*hand),
                limb([hand + Vector((-s * 0.02, 0, 0.03)), hand + Vector((-s * 0.055, -0.03, 0.065))], [0.028, 0.022], 10)], 0.010, 3, 700).mat(*TEAL))
    # 前で回るブラシ
    p.add(lathe([(0.052, 0.05), (0.06, 0.06), (0.04, 0.085), (0, 0.09)], 18, False).at(s * 0.31, -0.33, 0).mat(*DARK))
    for k in range(16):
        a = 2 * PI * k / 16 + s * 0.2
        d, t = Vector((math.sin(a), -math.cos(a), 0)), Vector((math.cos(a), math.sin(a), 0))
        o = Vector((s * 0.31, -0.33, 0))
        p.add(tube([o + d * 0.045 + Vector((0, 0, 0.06)), o + d * 0.12 + t * 0.012 + Vector((0, 0, 0.035)), o + d * 0.19 + t * 0.045 + Vector((0, 0, 0.004))], [0.013, 0.017, 0.007], 5).mat("plain", ("#ffb71f", "#f79a12")[k % 2], 0.75))
for k in (-1, 0, 1):  # 背中の空気あな
    p.add(box(0.16, 0.02, 0.012, 0.005).at(0, 0.452, 0.255 + k * 0.024).rx(0).mat(*DARK))
p.add(ball(0.018, 12, 8).scale(1, 1, 0.5).at(-0.05, -0.415, 0.315).mat("plain", "#5dff9a", 0.3, 0, 0.9), ball(0.018, 12, 8).scale(1, 1, 0.5).at(0.05, -0.415, 0.315).mat("plain", "#ff8f3a", 0.3, 0, 0.9))
# 右手のほうき
tilt = lambda q: q.ry(5).at(0.485, -0.325, 0)
p.add(tilt(cyl(0.0135, 0.62, 10).at(0, 0, 0.19).mat("hinoki", (0.95, 0.75, 0.5), 0.5)), tilt(ball(0.0175, 10, 8).at(0, 0, 0.81).mat(*TEAL)), tilt(lathe([(0.018, 0.17), (0.034, 0.18), (0.034, 0.215), (0.018, 0.225)], 16, False).mat("plain", "#e4572e", 0.6)))
r = random.Random(4)
for k in range(26):
    a = r.uniform(0, 2 * PI)
    d = r.uniform(0.2, 1)
    x, y = math.cos(a) * d, math.sin(a) * d
    p.add(tilt(tube([(x * 0.022, y * 0.018, 0.19), (x * 0.055, y * 0.032, 0.10), (x * 0.088, y * 0.045, r.uniform(0.0, 0.015))], [0.010, 0.011, 0.005], 5).mat("plain", ("#e9c271", "#d9a94f", "#f3d58f")[k % 3], 0.85)))

# --- ちびおばけ -------------------------------------------------------------
p = Prop("festival_critter", ao=0.3)
drape = [(0.0, 0.10), (0.30, 0.10), (0.405, 0.115), (0.40, 0.20), (0.375, 0.32), (0.345, 0.44), (0.315, 0.55), (0.262, 0.665), (0.175, 0.755), (0.085, 0.795), (0, 0.803)]
cloth = lathe([(max(0, v.x), v.z) for v in bend([(r, 0, z) for r, z in drape], 4)], 56, False, sharp=180)


def sway(v):
    a = math.atan2(v.x, -v.y)
    w = step(0.46, 0.08, v.z)
    fold = math.cos(a * 7 + math.sin(a * 2) * 0.5)
    r = math.hypot(v.x, v.y)
    k = 1 + w * (0.10 * fold + 0.05)
    drop = 0.055 * w * fold * min(1, r / 0.3)
    return Vector((v.x * k, v.y * k + 0.05 * w, v.z - drop + (0.05 * w * (1 - r / 0.4) if r < 0.4 else 0)))


cloth.warp(sway)
body = meld([cloth] + [limb([(s * 0.24, -0.05, 0.42), (s * 0.40, -0.12, 0.43), (s * 0.495, -0.20, 0.49)], [0.10, 0.082, 0.052], 14) for s in (-1, 1)], 0.0125, 4, 4600)


def misty(v):
    c = mix(srgb("#c3dcff"), srgb("#fbfdff"), step(0.05, 0.50, v.z))
    return mix(c, srgb("#a9c4f5"), step(0.16, 0.03, v.z) * 0.6)


p.add(body.mat("plain", (1, 1, 1), 0.42, 0, 0.30).grade(misty))
face = Face(body)
for s in (-1, 1):
    for q in bean(0.050, 0.074):
        p.add(face.stud(q, s * 0.118, 0.500, -0.004))
    p.add(face.stud(ball(1, 14, 8).scale(0.046, 0.008, 0.027).mat("plain", "#ff9dbb", 0.6, 0, 0.25), s * 0.205, 0.425))
p.add(face.stud(ball(1, 18, 12).scale(0.052, 0.014, 0.043).warp(lambda v: Vector((v.x, v.y, min(v.z, 0.012)))).mat("plain", "#8e2440", 0.4), 0, 0.422),
      face.stud(ball(1, 14, 9).scale(0.031, 0.016, 0.022).mat("plain", "#ff7d96", 0.35, 0, 0.15), 0, 0.398, 0.003))


def kerchief(u, v):
    """ひたいの三角の布"""
    w = (1 - v) * 0.125 + 0.004
    q, n = face.at((u - 0.5) * 2 * w, 0.615 + v * 0.15)
    return q + n * (0.018 + 0.040 * v * v)


p.add(sheet(kerchief, 8, 8, thick=0.007).mat("plain", "#bcd0ff", 0.75, 0, 0.22))
p.add(face.line([(0.30 * (i / 14 - 0.5) * 1.7, 0.622 + 0.012 * math.cos((i / 14 - 0.5) * 3)) for i in range(15)], 0.0095).mat("plain", "#bcd0ff", 0.75, 0, 0.22))
for s in (-1, 1):  # ひとだま
    o = Vector((s * 0.53, 0.10, 0.70 + s * 0.03))
    q = lathe([(max(0, v.x), v.z) for v in bend([(0, 0, -0.072), (0.052, 0, -0.045), (0.066, 0, 0.0), (0.046, 0, 0.055), (0.020, 0, 0.115), (0, 0, 0.175)], 4)], 20, False, sharp=180)
    p.add(q.warp(lambda v, s=s: Vector((v.x + s * 0.045 * max(0, v.z / 0.17) ** 2 - s * 0.02 * math.sin(max(0, v.z) * 26), v.y, v.z))).at(*o).mat("plain", (1, 1, 1), 0.3, 0, 0.9)
          .grade(lambda v, o=o: mix(srgb("#dffaff"), srgb("#2fa8ff"), step(-0.02, 0.13, v.z - o.z))))
    p.glow(o, "#3ab8ff", 0.36)
p.glow((0, 0, 0.42), "#7fb8e8", 0.6)

# --- ミニ雪だるま -----------------------------------------------------------
p = Prop("snow_critter", ao=0.3)


def lumpy(r, seed, squash, amp=0.035):
    return blob(r, seed, amp, 1.6, 3, squash, 2)


body = meld([lumpy(0.355, 2, (1.06, 1.0, 0.86)).at(0, 0, 0.275), lumpy(0.262, 5, (1.04, 1.0, 0.96)).at(0, -0.015, 0.635)], 0.015, 3, 3000)
p.add(body.mat("snow", (1.22, 1.23, 1.28), 0.75).grade(lambda v: mix((1.02, 1.12, 1.30), (1.24, 1.24, 1.27), step(0.0, 0.32, v.z))))
face = Face(body)
for s in (-1, 1):
    for q in bean(0.036, 0.050):
        p.add(face.stud(q, s * 0.098, 0.675, -0.003))
    p.add(face.stud(ball(1, 14, 8).scale(0.040, 0.008, 0.026).mat("plain", "#ff9aa8", 0.7), s * 0.165, 0.595))
p.add(face.line(smile(0.072, 0, 0.560, 0.030), 0.0085).mat("plain", BLACK, 0.4))
nose = limb([(0, 0.02, 0), (0.002, -0.08, 0.002), (0.0, -0.165, 0.012), (0.004, -0.225, 0.028)], [0.040, 0.036, 0.022, 0.006], 14, 6)
o = face.at(0, 0.622)[0]
p.add(nose.warp(lambda v: Vector((v.x * (1 + 0.07 * math.sin(v.y * 130)), v.y, v.z * (1 + 0.05 * math.sin(v.y * 130))))).at(0, o.y + 0.015, o.z).mat("plain", (1, 1, 1), 0.5)
      .grade(lambda v: mix(srgb("#ff8a26"), srgb("#e4600f"), 0.5 + 0.5 * math.sin(v.y * 130))))
for z in (0.36, 0.25):
    p.add(face.stud(lathe([(0.030, 0.0), (0.033, 0.006), (0.026, 0.014), (0.010, 0.011), (0, 0.010)], 16, False).rx(90).mat("plain", "#3a2a24", 0.35), 0, z, -0.002))


def knit(prof, ribs, deep, n):
    """毛糸で編んだような、たてのうね"""
    q = lathe([(max(0, v.x), v.z) for v in bend([(r, 0, z) for r, z in prof], 2)], n, False, sharp=180)
    return q.warp(lambda v: Vector((v.x, v.y, v.z)) if math.hypot(v.x, v.y) < 1e-5 else Vector((v.x, v.y, 0)) * (1 + deep * math.cos(math.atan2(v.x, -v.y) * ribs)) + Vector((0, 0, v.z)))


HAT = lambda q: q.rx(-7).rz(0).at(0, 0.005, 0.735)
p.add(HAT(knit([(0.246, 0.03), (0.244, 0.10), (0.215, 0.175), (0.145, 0.235), (0.06, 0.262), (0, 0.265)], 20, 0.022, 80).mat("rope", "#f0342a", 0.95)))
p.add(HAT(knit([(0.250, 0.0), (0.276, 0.004), (0.288, 0.035), (0.278, 0.072), (0.246, 0.078)], 22, 0.020, 88).mat("fabric", "#fff3e2", 0.95)))
pom = blob(0.080, 4, 0.0, 1, 3)
p.add(HAT(pom.warp(lambda v: v * (1 + 0.13 * noise.noise(v * 70) + 0.06 * noise.noise(v * 40))).at(0, 0, 0.315).mat("fabric", (1.25, 1.22, 1.16), 1.0)))

SCARF = ("fabric", "#2f9ad8", 0.95)
ring = [Vector((math.sin(a) * 0.252, -math.cos(a) * 0.245 - 0.012, 0.452 + 0.012 * math.sin(a * 3))) for a in (2 * PI * i / 40 for i in range(41))]
q = tube(ring, [0.050 + 0.005 * math.sin(i * 1.9) for i in range(40)] + [0.050], 12, False)
q.sharp = 180
p.add(q.warp(lambda v: Vector((v.x, v.y, 0.452 + (v.z - 0.452) * 1.05))).mat(*SCARF))
knot = ball(0.055, 16, 12).scale(1.0, 0.8, 1.05).at(0.125, -0.262, 0.440)
p.add(knot.mat(*SCARF))
for dx, l, az in ((0.02, 0.20, 9), (-0.03, 0.155, -11)):  # たれた はしと、ふさ
    def tail(u, v, dx=dx, l=l, az=az):
        x = 0.125 + dx * v + (u - 0.5) * (0.062 + 0.028 * v) + math.sin(math.radians(az)) * l * v
        z = 0.43 - l * v
        s, _ = face.at(x, z)
        return Vector((x, (s.y if s else -0.3) - 0.026 - 0.006 * math.sin(v * 9), z))
    q = sheet(tail, 5, 9, thick=0.020, w=0.1, h=l)
    p.add(q.mat(*SCARF))
    for k in range(5):
        e = tail((k + 0.5) / 5, 1)
        p.add(tube([e + Vector((0, 0.010, 0.006)), e + Vector((0.003 * (k - 2), 0.004, -0.034))], [0.0095, 0.006], 6).mat("fabric", "#dff2ff", 0.95))

for s in (-1, 1):  # 小枝の腕と、ミトン
    p.add(limb([(s * 0.27, 0.0, 0.34), (s * 0.40, -0.03, 0.40), (s * 0.525, -0.07, 0.50)], [0.021, 0.016, 0.014], 8).mat("log", (0.62, 0.42, 0.3), 0.95))
    p.add(limb([(s * 0.40, -0.03, 0.40), (s * 0.455, -0.03, 0.385)], [0.010, 0.004], 6, 3).mat("log", (0.62, 0.42, 0.3), 0.95))
    c = Vector((s * 0.555, -0.08, 0.555))
    d = Vector((s * 0.42, -0.10, 0.90)).normalized()
    p.add(meld([limb([c - d * 0.035, c + d * 0.02, c + d * 0.062], [0.046, 0.058, 0.044], 14), ball(0.044, 14, 10).at(*(c + d * 0.062)),
                limb([c - d * 0.005, c + Vector((-s * 0.055, -0.01, 0.028)), c + Vector((-s * 0.078, -0.012, 0.055))], [0.030, 0.026, 0.020], 10), ball(0.020, 10, 8).at(*(c + Vector((-s * 0.078, -0.012, 0.055))))], 0.009, 3, 700).mat(*SCARF))
    cuff = lathe([(0.040, -0.014), (0.052, -0.010), (0.054, 0.012), (0.040, 0.018)], 18, False, sharp=180)
    p.add(cuff._apply(Matrix.Translation(c - d * 0.040) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()).mat("fabric", "#fff3e2", 0.95))

# --- スーツねこ (五反田) ------------------------------------------------------
p = Prop("gotanda_critter", ao=0.3)
SUIT, FURC = "#2f4a86", "#ffffff"
body = meld([lathe([(max(0, v.x), v.z) for v in bend([(0, 0, 0.07), (0.17, 0, 0.075), (0.215, 0, 0.15), (0.205, 0, 0.27), (0.150, 0, 0.375), (0, 0, 0.40)], 4)], 28, False, sharp=180)]
            + [ball(0.08, 14, 10).scale(1.0, 1.35, 0.72).at(s * 0.092, -0.045, 0.052) for s in (-1, 1)]
            + [limb([(-0.165, -0.02, 0.315), (-0.285, -0.075, 0.255), (-0.315, -0.10, 0.185)], [0.060, 0.052, 0.046], 12),
               limb([(0.165, -0.02, 0.315), (0.285, -0.10, 0.375), (0.325, -0.14, 0.470)], [0.060, 0.052, 0.046], 12)], 0.011, 3, 2600)


def suit(v):
    if v.z < 0.095:
        return srgb("#4a2f22")  # くつ
    if (v.x < -0.27 and v.z < 0.205) or (v.x > 0.27 and v.z > 0.445):
        return srgb("#ffffff")  # 手
    if (v.x < -0.27 and v.z < 0.222) or (v.x > 0.27 and v.z > 0.425):
        return srgb("#f3f6ff")  # そで口
    return srgb("#24396a") if v.z < 0.15 and abs(v.x) < 0.012 else srgb(SUIT)


p.add(body.mat("fabric", (1, 1, 1), 0.85).grade(suit))
front = Face(body)
for k, (w, z0, z1, c, o) in enumerate(((0.080, 0.375, 0.215, "#ffffff", 0.004), (0.026, 0.368, 0.232, "#ef4a4a", 0.012))):
    def chest(u, v, w=w, z0=z0, z1=z1, o=o, k=k):  # シャツと、赤いネクタイ
        half = w * (1 - v) + 0.002 if k == 0 else w * (0.62 + 0.55 * math.sin(PI * min(1, v * 1.05)) * v) * (1 if v < 0.82 else (1 - v) / 0.18 + 0.05)
        q, n = front.at((u - 0.5) * 2 * half, z0 + (z1 - z0) * v)
        return q + n * o
    p.add(fit_normals(sheet(chest, 6, 9, thick=0.006, w=0.1, h=0.15), (0, -1, 0)).mat("plain", c, 0.6))
for z in (0.20, 0.16):
    p.add(front.stud(ball(0.0115, 10, 6).scale(1, 0.5, 1).mat("plain", "#ffd35a", 0.3, 0.5), 0.004, z, 0.002))
ears = [slab([(-0.075, -0.03), (0.075, -0.03), (0.018, 0.115), (-0.018, 0.115)], 0.07, 0.02).rx(90).ry(s * 20).at(s * 0.150, 0.035, 0.690) for s in (-1, 1)]
head = meld([ball(0.232, 26, 18).scale(1.10, 0.92, 0.86).at(0, -0.01, 0.560), ball(0.10, 18, 12).scale(1.25, 0.8, 0.72).at(0, -0.175, 0.505)] + ears, 0.011, 3, 3200)


def patch(v):
    edge = 0.05 * noise.noise(v * 11)
    if v.z > 0.565 + edge and v.x > 0.035 + edge:
        return srgb("#f39a3d")
    if v.z > 0.585 + edge and v.x < -0.055 + edge:
        return srgb("#5a4a46")
    return srgb("#fffaf2")


p.add(head.mat("plain", (1, 1, 1), 0.7).grade(patch))
face = Face(head)
for s in (-1, 1):
    for q in bean(0.034, 0.046):
        p.add(face.stud(q, s * 0.096, 0.560, -0.003))
    p.add(face.stud(ball(1, 14, 8).scale(0.034, 0.007, 0.021).mat("plain", "#ff9aa8", 0.7), s * 0.170, 0.500))
    for k in (0, 1):  # ひげ
        e, _ = face.at(s * 0.125, 0.512 - k * 0.022)
        p.add(tube([e, e + Vector((s * 0.085, -0.028, 0.012 - k * 0.026)), e + Vector((s * 0.160, -0.030, 0.014 - k * 0.052))], [0.0055, 0.0045, 0.002], 5).mat("plain", "#6a5b55", 0.5))
p.add(face.stud(ball(1, 14, 9).scale(0.021, 0.013, 0.014).mat("plain", "#ff7f95", 0.35), 0, 0.532, 0.002))
for s in (-1, 1):
    p.add(face.line(smile(0.027, s * 0.027, 0.512, 0.015), 0.0062).mat("plain", "#6a3a34", 0.4))
    p.add(slab([(-0.036, 0), (0.036, 0), (0.006, 0.068), (-0.006, 0.068)], 0.008).rx(90).ry(s * 20).at(s * 0.158, -0.012, 0.705).mat("plain", "#ffb3c0", 0.7))
p.add(limb([(0.06, 0.17, 0.13), (0.14, 0.28, 0.16), (0.20, 0.30, 0.30), (0.15, 0.29, 0.42)], [0.036, 0.034, 0.031, 0.024], 12).mat("plain", (1, 1, 1), 0.7).grade(lambda v: mix(srgb("#fffaf2"), srgb("#f39a3d"), step(0.24, 0.30, v.z))))
# 右手 (画面の左) のかばん
p.add(box(0.215, 0.075, 0.140, 0.018, 3).at(-0.325, -0.115, 0.028).mat("plain", "#a5602f", 0.45), box(0.219, 0.079, 0.012, 0.004).at(-0.325, -0.115, 0.108).mat("plain", "#7a4220", 0.5),
      box(0.030, 0.012, 0.026, 0.004).at(-0.325, -0.157, 0.098).mat("plain", "#ffd35a", 0.3, 0.6),
      tube([(-0.375, -0.115, 0.165), (-0.368, -0.115, 0.198), (-0.282, -0.115, 0.198), (-0.275, -0.115, 0.165)], 0.0085, 6).mat("plain", "#7a4220", 0.5))

# 「かるい」画質の、遊んでいるとき用。同じ形を、部品ごとに間引く
for name in ("beach", "town", "festival", "snow", "gotanda"):
    fine = REGISTRY[f"{name}_critter"]
    p = Prop(f"{name}_critter_lite", ao=fine.ao)
    p.parts = [thin(q, 0.24) for q in fine.parts]
    p.glows = fine.glows
