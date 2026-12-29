"""青い夜のニューヨークの仲間 (ニット帽のアライグマ) と、飛ぶ群れ (フクロウ)。どの場面にも出るので、はじめに読む。"""
from pals import *

# --- アライグマ。プレッツェルを持っている ------------------------------------------
p = Prop("newyork_critter", ao=0.3)
JACKET, SLEEVE = "#2f62d8", "#fff3dc"
FUR_, MASK, PALE = "#a9b0c4", "#3a3a52", "#fffaf0"
body = meld([lathe([(max(0, v.x), v.z) for v in bend([(0, 0, 0.07), (0.175, 0, 0.075), (0.225, 0, 0.15), (0.210, 0, 0.27), (0.150, 0, 0.375), (0, 0, 0.40)], 4)], 28, False, sharp=180)]
            + [ball(0.08, 14, 10).scale(1.05, 1.35, 0.72).at(s * 0.095, -0.045, 0.052) for s in (-1, 1)]
            + [limb([(-0.165, -0.02, 0.315), (-0.275, -0.085, 0.265), (-0.265, -0.165, 0.235)], [0.062, 0.054, 0.046], 12),
               limb([(0.165, -0.02, 0.315), (0.285, -0.10, 0.355), (0.335, -0.15, 0.440)], [0.062, 0.054, 0.048], 12)], 0.011, 3, 1700)


def coat(v):
    return srgb(MASK) if v.z < 0.100 else srgb(JACKET)


p.add(body.mat("fabric", (1, 1, 1), 0.85).grade(coat))
p.add(lathe([(0.234, 0.098), (0.232, 0.136)], 23, False, sharp=60).mat("fabric", "#ffd24a", 0.85))  # すそ
# 手と、クリーム色の そで口。そでの先から、まっすぐ のびる
for a, b in (((-0.275, -0.085, 0.265), (-0.265, -0.165, 0.235)), ((0.285, -0.10, 0.355), (0.335, -0.15, 0.440))):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    turn = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    p.add(lathe([(0.059, -0.018), (0.062, 0.018)], 18, False, sharp=60)._apply(Matrix.Translation(b + d * 0.030) @ turn).mat("fabric", SLEEVE, 0.85))
    p.add(ball(1, 16, 12).scale(0.053, 0.051, 0.058)._apply(Matrix.Translation(b + d * 0.074) @ turn).mat("plain", MASK, 0.7))
front = Face(body)
p.add(front.line([(0, 0.355 - 0.020 * k) for k in range(12)], 0.007).mat("plain", SLEEVE, 0.6))
for z in (0.32, 0.26, 0.20):
    p.add(front.stud(ball(0.0125, 10, 6).scale(1, 0.5, 1).mat("plain", "#ffd24a", 0.3, 0.3, 0.1), 0.026, z, 0.002))


def patch(u, v):  # むねの星
    a = u * 2 * PI
    k = (a / (2 * PI) * 10) % 2
    r = 0.046 * (1 - 0.52 * (k if k < 1 else 2 - k)) * v
    q, n = front.at(0.105 + r * math.sin(a), 0.265 + r * math.cos(a))
    return q + n * 0.006


p.add(fit_normals(sheet(patch, 20, 2), (0, -1, 0)).mat("plain", "#ffd24a", 0.6, 0, 0.1))
ears = [ball(0.085, 16, 12).scale(1, 0.5, 1.05).ry(s * 24).at(s * 0.190, 0.03, 0.725) for s in (-1, 1)]
head = meld([ball(0.232, 26, 18).scale(1.14, 0.92, 0.86).at(0, -0.01, 0.560), ball(0.105, 18, 12).scale(1.05, 1.05, 0.70).at(0, -0.195, 0.498)]
            + [ball(0.085, 14, 10).scale(1.2, 0.8, 0.8).at(s * 0.195, -0.045, 0.505) for s in (-1, 1)] + ears, 0.009, 3, 4200)


def raccoon(v):
    """目のまわりの黒いもよう・白い口もと・白いまゆ。さかいめは、少しだけ ぼかす"""
    if v.y > 0.05:
        return srgb(FUR_)
    d = math.hypot((abs(v.x) - 0.115) / 0.105, (v.z - 0.555 + 0.30 * (abs(v.x) - 0.10)) / 0.062)
    c = mix(srgb(PALE), srgb(FUR_), step(1.32, 1.58, d) * step(0.465, 0.485, v.z))
    c = mix(c, srgb(MASK), 1 - step(0.012, 0.026, abs(v.x)) if v.z > 0.60 else 0)
    c = mix(srgb(MASK), c, step(0.92, 1.08, d))
    if v.z < 0.55:
        c = mix(srgb(PALE), c, step(0.92, 1.08, math.hypot(v.x / 0.105, (v.z - 0.490) / 0.062)))
    return c


p.add(head.mat("plain", (1, 1, 1), 0.7).grade(raccoon))
face = Face(head)
for s in (-1, 1):
    p.add(*[face.stud(q, s * 0.100, 0.560, 0.002) for q in [ball(1, 18, 12).scale(0.047, 0.014, 0.057).mat("plain", "#ffffff", 0.2, 0, 0.25)]])
    for q in bean(0.034, 0.045):
        p.add(face.stud(q, s * 0.097, 0.556, 0.010))
    p.add(face.stud(ball(1, 14, 8).scale(0.034, 0.007, 0.020).mat("plain", "#ff8fa6", 0.7, 0, 0.1), s * 0.185, 0.480))
    p.add(ball(1, 12, 8).scale(0.046, 0.016, 0.050).ry(s * 24).at(s * 0.192, -0.012, 0.732).mat("plain", "#ff9db4", 0.7))
    for k in (0, 1):  # ひげ
        e, _ = face.at(s * 0.088, 0.492 - k * 0.020)
        p.add(tube([e, e + Vector((s * 0.080, -0.022, 0.010 - k * 0.022)), e + Vector((s * 0.145, -0.016, 0.010 - k * 0.046))], [0.0045, 0.0038, 0.002], 5).mat("plain", "#5a5468", 0.5))
p.add(face.stud(ball(1, 16, 10).scale(0.030, 0.020, 0.020).mat("plain", "#221c2c", 0.2), 0, 0.528, 0.002), face.stud(ball(1, 8, 5).scale(0.008, 0.004, 0.005).mat("plain", WHITE, 0.2, 0, 0.8), -0.009, 0.536, 0.018))
for s in (-1, 1):
    p.add(face.line(smile(0.025, s * 0.025, 0.500, 0.014), 0.006).mat("plain", "#4a2a3a", 0.4))


def knit(prof, ribs, deep, n):
    """毛糸で編んだような、たてのうね"""
    q = lathe([(max(0, v.x), v.z) for v in bend([(r, 0, z) for r, z in prof], 2)], n, False, sharp=180)
    return q.warp(lambda v: Vector(v) if math.hypot(v.x, v.y) < 1e-5 else Vector((v.x, v.y, 0)) * (1 + deep * math.cos(math.atan2(v.x, -v.y) * ribs)) + Vector((0, 0, v.z)))


HAT = lambda q: q.scale(0.72, 0.72, 0.62).rx(-10).at(0, 0.005, 0.690)  # 耳のあいだに、ちょこんとかぶる
p.add(HAT(knit([(0.246, 0.03), (0.244, 0.10), (0.215, 0.175), (0.145, 0.235), (0.06, 0.262), (0, 0.265)], 14, 0.022, 42).mat("rope", "#ff4a3a", 0.95, 0, 0.05)),
      HAT(knit([(0.250, 0.0), (0.276, 0.004), (0.288, 0.035), (0.278, 0.072), (0.246, 0.078)], 16, 0.022, 48).mat("fabric", "#ffd24a", 0.95, 0, 0.05)))
pom = blob(0.085, 4, 0.0, 1, 3)
p.add(HAT(pom.warp(lambda v: v * (1 + 0.13 * noise.noise(v * 70) + 0.06 * noise.noise(v * 40))).at(0, 0, 0.32).mat("fabric", "#fff6e2", 1.0, 0, 0.08)))

# しましまのしっぽ
tail = limb([(0.05, 0.17, 0.13), (0.17, 0.28, 0.13), (0.30, 0.27, 0.22), (0.36, 0.22, 0.36), (0.33, 0.20, 0.47)], [0.045, 0.062, 0.074, 0.066, 0.022], 12, 6)
p.add(tail.mat("plain", (1, 1, 1), 0.75).grade(lambda v: srgb(MASK) if math.sin((v.x * 0.8 + v.z * 1.25) * 38) > 0.1 else srgb("#d5d9e8")))

# 手に持ったプレッツェル
o = Vector((0.385, -0.235, 0.560))
pts = []
for i in range(33):
    t = i / 32 * 2 * PI
    pts.append(o + Vector((0.088 * math.sin(t) * (1 - 0.25 * math.cos(t)) - 0.060 * math.sin(2 * t) * max(0, -math.cos(t)) ** 1.5 * 1.6, -0.012 * math.cos(3 * t), 0.080 * math.cos(t) + 0.02)))
q = tube(pts, 0.021, 8, False)
q.sharp = 180
p.add(q.mat("plain", (1, 1, 1), 0.45, 0, 0.08).grade(lambda v: mix(srgb("#b8601e"), srgb("#e89a40"), step(-0.21, -0.17, -abs(v.y + 0.195) * 0 + v.z - 0.72))))
for s in (-1, 1):  # まんなかで ねじった所
    q = limb([o + Vector((s * 0.062, 0, -0.050)), o + Vector((s * 0.012, -0.012 * s, 0.005)), o + Vector((-s * 0.034, 0, 0.070))], [0.017, 0.019, 0.017], 8, 4)
    p.add(q.mat("plain", "#d07a2c", 0.45, 0, 0.08))
r = random.Random(4)
for k in range(12):  # 塩のつぶ
    c = pts[(k * 8 + 3) % 32]
    p.add(box(0.010, 0.008, 0.010).at(c.x + r.uniform(-0.006, 0.006), c.y - 0.020, c.z - 0.004).mat("plain", WHITE, 0.4, 0, 0.5))
lite("newyork")

# --- フクロウ ------------------------------------------------------------------
EMIT = 0.16
p = Prop("newyork_flock_body", ao=0.25, ground=False, ao_power=0.4)
BROWN, BUFF, CREAM_ = "#c07a4a", "#ffd9a0", "#fff4dc"


def plume(v):
    if v.y > 0.02:
        return srgb(BROWN)
    if math.hypot(v.x / 0.13, (v.z + 0.06) / 0.19) < 1:  # おなか。うろこのような点々
        return srgb("#e0a066") if math.sin(v.x * 62) * math.sin(v.z * 48) > 0.55 else srgb(CREAM_)
    return srgb(BROWN)


p.add(ball(0.19, 18, 13).scale(0.95, 0.86, 1.32).at(0, 0, -0.03).mat("plain", (1, 1, 1), 0.7, 0, EMIT).grade(plume))
p.add(ball(0.185, 16, 10).scale(1.12, 0.92, 0.88).at(0, -0.04, 0.245).mat("plain", BROWN, 0.7, 0, EMIT))
for s in (-1, 1):
    p.add(lathe([(0.115, 0), (0.105, 0.018), (0, 0.028)], 18, False, sharp=180).rx(90).rz(s * 16).at(s * 0.088, -0.195, 0.250).mat("plain", BUFF, 0.7, 0, EMIT))
    p.add(ball(0.072, 14, 10).scale(1, 0.5, 1).at(s * 0.086, -0.222, 0.255).mat("plain", "#ffe23a", 0.2, 0, 0.75), ball(0.042, 12, 8).scale(1, 0.5, 1).at(s * 0.080, -0.248, 0.255).mat("plain", "#15110f", 0.1), ball(0.015, 6, 4).at(s * 0.080 - 0.016, -0.270, 0.273).mat("plain", "#ffffff", 0.2, 0, 1.0))
    p.add(lathe([(0.055, 0), (0.03, 0.07), (0, 0.13)], 7, False).scale(1, 0.6, 1).ry(s * 30).at(s * 0.125, -0.05, 0.365).mat("plain", "#8a5232", 0.7, 0, EMIT))
    for d in (-0.03, 0, 0.03):
        p.add(ball(0.02, 6, 4).scale(0.8, 1.6, 0.8).at(s * 0.07 + d, -0.09, -0.285).mat("plain", "#ffb02e", 0.4, 0, 0.2))
p.add(lathe([(0.034, 0), (0.026, 0.05), (0, 0.095)], 8, False).rx(130).at(0, -0.215, 0.225).mat("plain", "#ff9a1e", 0.3, 0, 0.3))
p.add(slab([(-0.06, 0), (0.06, 0), (0.10, 0.16), (0, 0.20), (-0.10, 0.16)], 0.02).rx(-62).at(0, 0.08, -0.20).mat("plain", (1, 1, 1), 0.7, 0, EMIT).grade(lambda v: srgb("#ffd9a0") if math.sin(v.z * 70) > 0.3 else srgb("#a8623a")))
wing("newyork_flock", [(-0.13, 0.15, 0.0), (-0.17, 0.19, 0.11), (-0.19, 0.20, 0.23), (-0.17, 0.21, 0.35), (-0.10, 0.18, 0.46), (0.00, 0.12, 0.54)], 0.022,
     lambda x, y: CREAM_ if y > 0.12 else (BUFF if 0.0 < y < 0.055 else BROWN), emit=EMIT)
