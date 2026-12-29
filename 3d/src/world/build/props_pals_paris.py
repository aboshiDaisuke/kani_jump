"""パリ: 夕焼けの始まり の仲間 (踏める敵) と、飛ぶ群れ。どの場面にも出るので、はじめに読む。"""
from pals import *

# --- ベレー帽の子犬 -------------------------------------------------------------
p = Prop("paris_critter", ao=0.3)
FUR, TAN, NAVY, MILK, RED = "#fffaf0", "#d98f4e", srgb("#27407e"), srgb("#ffffff"), "#ee3d3d"
# 足とおしり
low = meld([ball(0.185, 22, 14).scale(1.0, 0.92, 0.75).at(0, 0, 0.165)] + [ball(0.082, 14, 10).scale(1.0, 1.4, 0.75).at(s * 0.098, -0.05, 0.056) for s in (-1, 1)], 0.011, 3, 1300)
p.add(low.mat("plain", (1, 1, 1), 0.75).grade(lambda v: mix(srgb(FUR), srgb(TAN), step(0.02, 0.09, v.y) * 0.9)))
# 紺と白の しましまシャツ。段の境目に輪を重ねて、くっきり分ける
prof = lambda t: 0.222 - 0.016 * t - 0.088 * t ** 3.2  # すそ → えり
STRIPES = 7
rings, tones = [], []
for k in range(STRIPES):
    for e in (0.0, 1.0):
        t = (k + e) / STRIPES
        rings.append((prof(t), 0.15 + 0.265 * t))
        tones.append(NAVY if k % 2 == 0 else MILK)
shirt = lathe([(0.19, 0.155)] + rings, 24, False, sharp=180)
shirt.whole = True
shirt.tint = [c for c in [NAVY] + tones for _ in range(24)]
p.add(shirt.scale(1.0, 0.95, 1.0).mat("fabric", (1, 1, 1), 0.85))


def sleeve(points, r0, r1, n=6):
    """しましまの そで"""
    pts = bend(points, 6)
    P, R, T = [], [], []
    for k in range(n):
        for e in (0.0, 1.0):
            t = (k + e) / n * (len(pts) - 1)
            i = min(int(t), len(pts) - 2)
            P.append(pts[i].lerp(pts[i + 1], t - i) + (pts[i + 1] - pts[i]).normalized() * (1e-3 if e == 0 else 0))
            R.append(r0 + (r1 - r0) * (k + e) / n)
            T.append(MILK if k % 2 == 0 else NAVY)
    q = tube(P, R, 12)
    q.sharp, q.whole = 180, True
    q.tint = [c for c in T for _ in range(12)]
    return q.mat("fabric", (1, 1, 1), 0.85)


p.add(sleeve([(-0.13, -0.01, 0.345), (-0.235, -0.07, 0.29), (-0.235, -0.165, 0.265)], 0.064, 0.056), ball(0.060, 16, 11).scale(1, 1.05, 0.95).at(-0.225, -0.198, 0.262).mat("plain", FUR, 0.75))
p.add(sleeve([(0.13, -0.01, 0.345), (0.255, -0.05, 0.375), (0.315, -0.09, 0.455)], 0.064, 0.054), ball(0.062, 16, 11).at(0.330, -0.100, 0.500).mat("plain", FUR, 0.75))
# かかえたバゲット
bread = limb([(-0.330, -0.215, 0.115), (-0.275, -0.228, 0.215), (-0.205, -0.235, 0.345), (-0.150, -0.240, 0.445)], [0.022, 0.046, 0.046, 0.022], 14, 4)
p.add(bread.mat("plain", (1, 1, 1), 0.7).grade(lambda v: mix(srgb("#cf7c2e"), srgb("#ffd083"), step(-0.1, 0.5, math.sin(v.z * 95 + v.x * 30)))))
p.add(ball(0.040, 12, 8).scale(1.25, 0.8, 0.9).at(-0.238, -0.272, 0.268).mat("plain", FUR, 0.75))
# 首の赤いスカーフ
q = tube([(math.sin(a) * 0.150, -math.cos(a) * 0.150 - 0.006, 0.408 + 0.010 * math.cos(a)) for a in (2 * PI * i / 28 for i in range(29))], 0.034, 9, False)
q.sharp = 180
p.add(q.mat("fabric", RED, 0.85), ball(0.036, 12, 8).at(0.055, -0.178, 0.386).mat("fabric", RED, 0.85))
for x, l, t in ((0.078, 0.10, 24), (0.040, 0.095, -8)):
    p.add(slab([(-0.014, 0), (0.014, 0), (0.036, -l), (-0.036, -l)], 0.016, 0.004).rx(90).ry(-t).at(x - 0.01, -0.196, 0.380).mat("fabric", RED, 0.85))

# 頭
head = meld([ball(0.215, 26, 18).scale(1.10, 0.94, 0.90).at(0, 0, 0.575), ball(0.105, 20, 14).scale(1.12, 1.0, 0.78).at(0, -0.185, 0.515), ball(0.07, 14, 10).scale(1, 0.8, 0.6).at(0, -0.17, 0.455)], 0.011, 4, 2900)


def coat(v):
    e = 0.012 * noise.noise(v * 12)
    spot = math.hypot((v.x - 0.115) / 0.082, (v.z - 0.600) / 0.098)  # かた目のまわりの ぶち
    if v.z < 0.45:
        return srgb(FUR)
    back = step(0.035, 0.065, v.y - e)
    return mix(srgb(FUR), srgb(TAN), max(back, 1 - step(0.90, 1.12, spot - e * 4) if v.y < 0.03 else 0))


p.add(head.mat("plain", (1, 1, 1), 0.72).grade(coat))
face = Face(head)
for s in (-1, 1):
    for q in bean(0.033, 0.045):
        p.add(face.stud(q, s * 0.093, 0.585, -0.003))
    p.add(face.stud(ball(1, 14, 8).scale(0.034, 0.007, 0.021).mat("plain", "#ff9aa8", 0.7), s * 0.160, 0.520))
    p.add(face.line(smile(0.029, s * 0.029, 0.494, 0.017), 0.0062).mat("plain", "#5a332c", 0.4))
    # たれ耳
    ear = meld([limb([(s * 0.155, 0.0, 0.705), (s * 0.235, -0.015, 0.680), (s * 0.272, -0.025, 0.575), (s * 0.262, -0.035, 0.485)], [0.040, 0.056, 0.066, 0.046], 14)], 0.011, 3, 650)
    c = Vector((s * 0.25, 0, 0.58))
    p.add(ear.warp(lambda v: Vector((c.x + (v.x - c.x) * 0.72, v.y * 1.15, v.z))).mat("plain", "#b86f35", 0.75))
p.add(face.stud(ball(1, 16, 10).scale(0.036, 0.022, 0.025).mat("plain", "#241a1c", 0.18), 0, 0.545, 0.004), ball(0.008, 7, 5).at(-0.012, -0.322, 0.562).mat("plain", WHITE, 0.2, 0, 0.8))
p.add(face.stud(ball(1, 12, 8).scale(0.017, 0.007, 0.022).mat("plain", "#ff7f8c", 0.45), 0, 0.462, 0.003))  # 舌

# 赤いベレー帽
HAT = lambda q: q.ry(-13).at(-0.045, 0.012, 0.735)
prof = [(0.0, 0.098), (0.07, 0.094), (0.15, 0.076), (0.205, 0.040), (0.212, 0.012), (0.18, -0.014), (0.135, -0.022)]
q = lathe([(max(0, v.x), v.z) for v in reversed(bend([(r, 0, z) for r, z in prof], 3))], 34, False, sharp=180)
p.add(HAT(q.warp(lambda v: Vector((v.x * 1.03, v.y, v.z + 0.008 * math.sin(math.atan2(v.x, v.y) * 5) * min(1, math.hypot(v.x, v.y) / 0.2)))).mat("fabric", RED, 0.95)))
p.add(HAT(lathe([(0.150, -0.036), (0.162, -0.024), (0.150, -0.010)], 28, False, sharp=180).mat("fabric", "#a81f2a", 0.9)), HAT(limb([(0, 0, 0.092), (0.004, 0, 0.115), (0.016, 0, 0.134)], [0.011, 0.009, 0.007], 8).mat("fabric", "#a81f2a", 0.9)))
# しっぽ
p.add(limb([(0.03, 0.15, 0.17), (0.10, 0.25, 0.22), (0.16, 0.27, 0.33), (0.13, 0.26, 0.40)], [0.034, 0.034, 0.028, 0.014], 12).mat("plain", (1, 1, 1), 0.75).grade(lambda v: mix(srgb(TAN), srgb(FUR), step(0.28, 0.34, v.z))))
lite("paris")

# --- つばめ ---------------------------------------------------------------------
EMIT = 0.10
p = Prop("paris_flock_body", ao=0.25, ground=False, ao_power=0.4)
BACK, BELLY, THROAT = srgb("#2f55b8"), srgb("#fffaf2"), srgb("#e8502e")
p.add(ball(0.155, 16, 12).scale(0.92, 0.84, 1.55).rx(24).at(0, 0.02, -0.02).mat("plain", (1, 1, 1), 0.4, 0, EMIT).grade(lambda v: BELLY if v.y < 0.03 - 0.25 * v.z and abs(v.x) < 0.125 else BACK))
p.add(ball(0.128, 16, 12).at(0, -0.12, 0.235).mat("plain", (1, 1, 1), 0.4, 0, EMIT).grade(lambda v: THROAT if v.z < 0.205 and v.y < -0.10 else BACK))
p.add(lathe([(0.040, 0), (0.026, 0.035), (0.0, 0.085)], 8).rx(98).at(0, -0.232, 0.238).mat("plain", "#ffb02e", 0.3, 0, 0.12))
eyes(p, 0.062, -0.215, 0.272, 0.022, "#ffffff")
for s in (-1, 1):  # 長く二つに分かれた尾
    p.add(slab([(0, 0), (s * 0.065, 0), (s * 0.115, 0.22), (s * 0.150, 0.47), (s * 0.085, 0.27), (s * 0.015, 0.15)][::s], 0.018).rx(-66).at(0, 0.05, -0.17).mat("plain", (1, 1, 1), 0.4, 0, EMIT).grade(lambda v: BACK))
wing("paris_flock", [(-0.09, 0.11, 0.0), (-0.13, 0.11, 0.10), (-0.14, 0.09, 0.20), (-0.11, 0.08, 0.32), (-0.04, 0.10, 0.45), (0.06, 0.13, 0.57), (0.17, 0.19, 0.66)], 0.016,
     lambda x, y: "#5f8cf0" if y < -0.05 else "#2f55b8" if x < 0.3 else "#1f3a8a", camber=0.06)
