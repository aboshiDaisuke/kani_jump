"""京都: 紅葉の秋の午後 の仲間 (踏める敵) と、飛ぶ群れ。どの場面にも出るので、はじめに読む。"""
from pals import *

# --- はっぴの子ぎつね ------------------------------------------------------------
p = Prop("kyoto_critter", ao=0.3)
FOX, CREAM, HAPPI = "#f0852c", "#fff8ea", "#d8341f"
body = meld([lathe([(max(0, v.x), v.z) for v in bend([(0, 0, 0.07), (0.17, 0, 0.075), (0.220, 0, 0.15), (0.200, 0, 0.27), (0.145, 0, 0.375), (0, 0, 0.40)], 4)], 28, False, sharp=180)]
            + [ball(0.08, 14, 10).scale(1.0, 1.35, 0.72).at(s * 0.092, -0.045, 0.052) for s in (-1, 1)]
            + [limb([(0.165, -0.02, 0.315), (0.275, -0.085, 0.265), (0.300, -0.13, 0.200)], [0.062, 0.058, 0.045], 12),
               limb([(-0.165, -0.02, 0.315), (-0.285, -0.11, 0.365), (-0.330, -0.17, 0.440)], [0.062, 0.058, 0.045], 12)], 0.011, 3, 2600)


def happi(v):
    if v.z < 0.085:
        return srgb("#ffffff")  # たび
    return srgb(FOX) if v.z < 0.128 else srgb(HAPPI)


p.add(body.mat("fabric", (1, 1, 1), 0.85).grade(happi))
for z0, z1, r0, r1, c in ((0.112, 0.176, 0.238, 0.226, "#223a78"), (0.128, 0.142, 0.2415, 0.2390, "#ffffff")):  # すそ。紺に白い線 (23 面までなら、lite でも間引かれない)
    p.add(lathe([(r0, z0), (r1, z1)], 23, False, sharp=60).mat("fabric", c, 0.85))
# 手と、白い そで口。そでの先から、まっすぐ のびる
HANDS = [((0.275, -0.085, 0.265), (0.300, -0.13, 0.200)), ((-0.285, -0.11, 0.365), (-0.330, -0.17, 0.440))]
for a, b in HANDS:
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    turn = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    p.add(lathe([(0.057, -0.014), (0.061, 0.014)], 18, False, sharp=60)._apply(Matrix.Translation(b + d * 0.030) @ turn).mat("fabric", "#ffffff", 0.85))
    p.add(ball(1, 16, 12).scale(0.052, 0.050, 0.056)._apply(Matrix.Translation(b + d * 0.070) @ turn).mat("plain", FOX, 0.7))
front = Face(body)
for s in (-1, 1):  # 白い えりと、紺のふち
    for w, o, c in ((0.030, 0.005, "#223a78"), (0.017, 0.010, "#ffffff")):
        def collar(u, v, s=s, w=w, o=o):
            z = 0.372 - 0.200 * v
            q, n = front.at(s * (0.092 * (1 - v) ** 1.2 + 0.020) + (u - 0.5) * 2 * w, z)
            return q + n * o
        p.add(fit_normals(sheet(collar, 4, 9, thick=0.005, w=0.1, h=0.2), (0, -1, 0)).mat("fabric", c, 0.8))
ring = [(0.219 * math.sin(a), -0.219 * math.cos(a), 0.205) for a in [i * 2 * PI / 28 for i in range(29)]]
p.add(tube(ring, 0.020, 8, False).mat("fabric", "#ffd23e", 0.8))  # 帯
p.add(ball(0.034, 12, 8).scale(1, 0.6, 1).at(0, -0.236, 0.205).mat("fabric", "#ffd23e", 0.8))
for s in (-1, 1):
    p.add(ball(0.040, 12, 8).scale(1.15, 0.45, 0.72).ry(s * 24).at(s * 0.052, -0.236, 0.200).mat("fabric", "#ffd23e", 0.8))

ears = [slab([(-0.088, -0.03), (0.088, -0.03), (0.020, 0.170), (-0.020, 0.170)], 0.075, 0.022).rx(90).ry(s * 17).at(s * 0.140, 0.035, 0.690) for s in (-1, 1)]
head = meld([ball(0.228, 26, 18).scale(1.12, 0.92, 0.84).at(0, -0.01, 0.560), limb([(0, -0.15, 0.515), (0, -0.23, 0.503), (0, -0.285, 0.500)], [0.110, 0.072, 0.036], 16)]
            + [ball(0.10, 16, 10).scale(1.0, 0.8, 0.8).at(s * 0.165, -0.055, 0.500) for s in (-1, 1)] + ears, 0.011, 3, 3400)


def fur(v):
    if v.z > 0.790:
        return srgb("#4a2c22")  # 耳の先
    edge = 0.515 + 0.26 * max(0, abs(v.x) - 0.045) + 0.008 * noise.noise(v * 14)
    if v.y < 0.03 and v.z < min(edge, 0.565):
        return srgb(CREAM)
    return srgb(FOX)


p.add(head.mat("plain", (1, 1, 1), 0.7).grade(fur))
face = Face(head)
for s in (-1, 1):
    for q in bean(0.032, 0.045):
        p.add(face.stud(q, s * 0.104, 0.572, -0.003))
    p.add(face.stud(ball(1, 14, 8).scale(0.034, 0.007, 0.021).mat("plain", "#ff8f86", 0.7), s * 0.178, 0.508))
    p.add(slab([(-0.040, 0), (0.040, 0), (0.008, 0.098), (-0.008, 0.098)], 0.008).rx(90).ry(s * 17).at(s * 0.146, -0.012, 0.698).mat("plain", "#ffe3c8", 0.7))
    p.add(face.stud(ball(1, 10, 6).scale(0.020, 0.007, 0.012).mat("plain", CREAM, 0.7), s * 0.088, 0.642))  # まゆ
    p.add(face.line(smile(0.024, s * 0.024, 0.478, 0.013), 0.0058).mat("plain", "#5a2f26", 0.4))
p.add(face.stud(ball(1, 14, 9).scale(0.026, 0.019, 0.019), 0, 0.512, 0.004).mat("plain", "#2a1a1a", 0.25))
# ねじり はちまき
band, n = [], 44
for i in range(n + 1):
    a = i * 2 * PI / n
    band.append((0.243 * math.sin(a), -0.01 - 0.202 * math.cos(a), 0.652 + 0.012 * math.cos(a)))
p.add(tube(band, [0.021 + 0.004 * math.sin(i * 1.9) for i in range(n + 1)], 8, False).mat("fabric", (1, 1, 1), 0.85).grade(lambda v: srgb("#ffffff") if math.sin(math.atan2(v.x, -v.y) * 11 + v.z * 60) > -0.35 else srgb("#3466c8")))
for s in (-1, 1):
    p.add(limb([(0.165, -0.165, 0.660), (0.195, -0.205, 0.690 + 0.02 * s), (0.225, -0.215, 0.690 + 0.048 * s)], [0.020, 0.019, 0.010], 8, 3).mat("fabric", "#ffffff", 0.85))
# ふさふさの しっぽ
tail = limb([(0.06, 0.16, 0.13), (0.20, 0.27, 0.15), (0.345, 0.30, 0.30), (0.355, 0.28, 0.46), (0.290, 0.27, 0.585)], [0.040, 0.075, 0.105, 0.088, 0.012], 16, 6)
p.add(tail.mat("plain", (1, 1, 1), 0.8).grade(lambda v: mix(srgb(FOX), srgb(CREAM), step(0.405, 0.435, v.z + 0.02 * math.sin(v.x * 70)))))
# 手に持った もみじ。くき から上へ
leaf = [(0, -0.02), (0.06, 0.02), (0.17, -0.03), (0.13, 0.07), (0.24, 0.13), (0.12, 0.15), (0.11, 0.26), (0.045, 0.19), (0, 0.33), (-0.045, 0.19), (-0.11, 0.26), (-0.12, 0.15), (-0.24, 0.13), (-0.13, 0.07), (-0.17, -0.03), (-0.06, 0.02)]
p.add(tube([(-0.352, -0.255, 0.455), (-0.362, -0.262, 0.54), (-0.378, -0.262, 0.605)], 0.009, 6).mat("plain", "#b32a16", 0.5))
p.add(upright([(a * 0.68, b * 0.68) for a, b in leaf], 0.022, 0.006).ry(-14).at(-0.381, -0.262, 0.610).mat("plain", "#ff4320", 0.5, 0, 0.18))
for a in (-62, -31, 0, 31, 62):  # 葉のすじ
    p.add(tube([(0, -0.014, 0.03), (math.sin(math.radians(a)) * 0.115, -0.014, 0.03 + math.cos(math.radians(a)) * 0.125)], 0.004, 4).ry(-14).at(-0.381, -0.262, 0.610).mat("plain", "#ffb06a", 0.5, 0, 0.15))
lite("kyoto")

# --- 赤とんぼ ------------------------------------------------------------------
EMIT = 0.22
RED = "#f0301c"
p = Prop("kyoto_flock_body", ao=0.25, ground=False, ao_power=0.4)
p.add(ball(0.115, 12, 9).scale(0.95, 1.0, 1.15).at(0, -0.02, 0.08).mat("plain", RED, 0.4, 0, EMIT))
p.add(ball(0.098, 12, 8).scale(1.15, 0.9, 0.9).at(0, -0.145, 0.185).mat("plain", "#ff6a3a", 0.4, 0, EMIT))
seg = 7
spine = [Vector((0, 0.00 + 0.030 * i, -0.02 - 0.073 * i)) for i in range(seg + 1)]
tail_ = tube(spine, [0.062, 0.054, 0.050, 0.048, 0.048, 0.046, 0.040, 0.018], 8)
tail_.sharp = 180
tail_.keep = True
p.add(tail_.mat("plain", RED, 0.4, 0, EMIT))
for i in range(1, seg):  # しっぽの ふし
    d = (spine[i] - spine[i - 1]).normalized() * 0.007
    p.add(tube([spine[i] - d, spine[i] + d], 0.056, 8, False).mat("plain", "#9c1a10", 0.5, 0, 0.1))
for s in (-1, 1):
    p.add(ball(0.082, 12, 8).at(s * 0.085, -0.185, 0.225).mat("plain", "#7a1e16", 0.08, 0, 0.18))
    p.add(ball(0.024, 6, 5).at(s * 0.085 - 0.026, -0.252, 0.262).mat("plain", "#ffffff", 0.2, 0, 0.9))
    p.add(tube([(s * 0.05, -0.08, 0.02), (s * 0.11, -0.15, -0.03), (s * 0.07, -0.18, -0.09)], 0.010, 4).mat("plain", "#4a1a14", 0.5))
p.add(tube([(-0.034, -0.232, 0.150), (0, -0.240, 0.138), (0.034, -0.232, 0.150)], 0.007, 4).mat("plain", "#6a1a12", 0.5))
# すきとおる羽。前と後ろの 2 まい。根もとが原点、面は水平
FORE = [(-0.06, 0.00, 0.0), (-0.115, 0.01, 0.14), (-0.150, 0.01, 0.30), (-0.150, 0.00, 0.46), (-0.120, -0.02, 0.58), (-0.080, -0.05, 0.63)]
HIND = [(0.02, 0.08, 0.0), (0.03, 0.185, 0.12), (0.035, 0.215, 0.26), (0.030, 0.185, 0.40), (0.030, 0.130, 0.50), (0.055, 0.085, 0.55)]
for side, s in (("L", -1), ("R", 1)):
    q_ = Prop(f"kyoto_flock_wing{side}", ao=0.2, ground=False, ao_power=0.3)
    for outline in (FORE, HIND):
        def fn(u, v, s=s, o=outline):
            k = min(4, int(u * 5))
            t = u * 5 - k
            a, b, x = (o[k][i] + (o[k + 1][i] - o[k][i]) * t for i in range(3))
            return Vector((s * x, a + (b - a) * v, 0.03 * math.sin(PI * min(1, u * 1.1))))
        w = fit_normals(sheet(fn, 5, 2, thick=0.012, w=0.5, h=0.2), (0, 0, 1))
        w.sharp, w.keep = 60, True
        q_.add(w.mat("plain", (1, 1, 1), 0.3, 0, 0.42).grade(lambda v: srgb("#ffb46a") if abs(v.x) < 0.13 else (srgb("#e84a24") if 0.42 < abs(v.x) < 0.50 and v.y < -0.09 else srgb("#fff7e8"))))
        q_.add(tube([(s * x, a, 0.036 * math.sin(PI * min(1, i / 5 * 1.1))) for i, (a, b, x) in enumerate(outline)], 0.009, 4).mat("plain", "#c8462a", 0.5, 0, 0.15))
