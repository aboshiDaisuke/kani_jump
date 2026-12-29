"""サイバー空間の仲間 (踏める敵) と、飛ぶ群れ。どの場面にも出るので、はじめに読む。

仲間は、まんまるのバグ (てんとう虫のロボット)。群れは、羽のはえたメール。
"""
from pals import *

CREAM, CORAL, ROSE, CYAN, LIME, INDIGO = "#fff6ea", "#ff5a68", "#ff3f92", "#48e6ff", "#c4ff58", "#4a3fa8"

p = Prop("cyber_critter", ao=0.3)
# 体と顔と足を、継ぎ目なくひとつに
body = meld([ball(0.33, 28, 20).scale(1.10, 1.02, 0.92).at(0, 0.05, 0.40), ball(0.255, 24, 18).scale(1.12, 0.80, 0.98).at(0, -0.165, 0.385)]
            + [ball(0.072, 14, 10).scale(1.0, 1.25, 0.8).at(s * x, y, 0.062) for s in (-1, 1) for x, y in ((0.15, -0.20), (0.24, 0.04), (0.17, 0.25))]
            + [limb([(s * x * 0.8, y * 0.8, 0.22), (s * x, y, 0.07)], [0.06, 0.052], 10) for s in (-1, 1) for x, y in ((0.15, -0.20), (0.24, 0.04), (0.17, 0.25))]
            + [limb([(s * 0.30, -0.14, 0.36), (s * 0.40, -0.20, 0.36), (s * 0.445, -0.24, 0.41)], [0.055, 0.048, 0.050], 12) for s in (-1, 1)] + [ball(0.066, 16, 12).at(s * 0.462, -0.25, 0.44) for s in (-1, 1)], 0.011, 4, 3000)


def coat(v):
    if v.z < 0.095 or (abs(v.x) > 0.415 and v.z > 0.36):
        return srgb(CYAN)  # くつと手
    d = ((v.x / 0.262) ** 2 + ((v.z - 0.385) / 0.232) ** 2) ** 0.5
    return mix(srgb(CREAM), srgb(INDIGO), step(0.99, 1.06, d)) if v.y < -0.10 and d < 1.10 else mix(srgb(ROSE), srgb(CORAL), (v.z - 0.35) / 0.4)


p.add(body.mat("plain", (1, 1, 1), 0.38, 0, 0.10).grade(coat))
face = Face(body)
for s in (-1, 1):
    for q in bean(0.046, 0.064):
        p.add(face.stud(q, s * 0.104, 0.415, -0.003))
    p.add(face.stud(ball(1, 14, 8).scale(0.036, 0.007, 0.023).mat("plain", "#ff8fae", 0.7, 0, 0.12), s * 0.182, 0.335))
p.add(face.line(smile(0.046, 0, 0.338, 0.030), 0.0085).mat("plain", BLACK, 0.4))
# つやのある 2 まいの羽のから。真ん中に光る線、まるいもよう
C, SX, SY, SZ = Vector((0, 0.075, 0.425)), 0.415, 0.375, 0.365


def shell(a, t, k=1.0):
    """a = 上から下へ、t = 左右へまわる角。前は顔が出るように開ける"""
    return C + Vector((math.sin(a) * math.sin(t) * SX, math.sin(a) * math.cos(t) * SY, math.cos(a) * SZ)) * k


for s in (-1, 1):
    def wingcase(u, v, s=s):
        t = s * (0.035 + u * 2.10)
        front = max(0.0, u * 2.10 - 1.35)
        a = 0.10 + (1.52 - 0.55 * front) * v
        return shell(a, t)
    q = fit_normals(sheet(wingcase, 18, 14, thick=0.0), (s, 0.3, 0.5))
    q.sharp = 180
    p.add(q.mat("plain", (1, 1, 1), 0.14, 0, 0.14).grade(lambda v: mix(srgb(ROSE), srgb(CORAL), (v.z - 0.35) / 0.4)))
    edge = [wingcase(i / 18, 1) for i in range(19)] + [wingcase(1, 1 - i / 8) for i in range(1, 9)]
    q = tube(edge, 0.013, 6)
    q.sharp = 180
    p.add(q.mat("plain", CYAN, 0.3, 0, 0.75))
    for a, t, r_ in ((0.62, 0.95, 0.072), (1.05, 1.62, 0.066), (1.12, 0.50, 0.072), (0.50, 2.02, 0.050)):  # もよう
        c0 = shell(a, s * t)
        n = Vector(((c0.x - C.x) / SX ** 2, (c0.y - C.y) / SY ** 2, (c0.z - C.z) / SZ ** 2)).normalized()
        m = Matrix.Translation(c0) @ Vector((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4()
        p.add(ball(1, 16, 8).scale(r_, r_, 0.016)._apply(m).mat("plain", "#3a2a78", 0.25), ball(1, 14, 6).scale(r_ * 0.55, r_ * 0.55, 0.022)._apply(m).mat("plain", LIME, 0.3, 0, 0.85))
q = tube([shell(0.10 + 1.42 * i / 12, 0.0, 1.0) for i in range(13)], 0.014, 6)
p.add(q.mat("plain", CYAN, 0.3, 0, 0.75))
# おでこの飾りと、光る玉のしょっかく
for s in (-1, 1):
    p.add(limb([(s * 0.085, -0.17, 0.60), (s * 0.125, -0.24, 0.72), (s * 0.195, -0.28, 0.785)], [0.018, 0.013, 0.011], 8).mat("plain", INDIGO, 0.35), ball(0.047, 16, 12).at(s * 0.205, -0.285, 0.805).mat("plain", LIME, 0.2, 0, 0.8))
    p.glow((s * 0.205, -0.32, 0.805), LIME, 0.20)
lite("cyber")

# --- 羽のはえたメール ----------------------------------------------------------
EMIT = 0.30
p = Prop("cyber_flock_body", ao=0.25, ground=False, ao_power=0.4)
T = lambda q: q.rx(-8)
p.add(T(box(0.50, 0.11, 0.345, 0.028, 2).at(0, 0, -0.17)).mat("plain", "#ffffff", 0.45, 0, EMIT))
flap = upright([(-0.235, 0.165), (0.0, -0.035), (0.235, 0.165)], 0.03, 0.006)
p.add(T(flap.at(0, -0.062, 0)).mat("plain", "#bff2ff", 0.45, 0, EMIT))
for s in (-1, 1):
    p.add(T(tube([(s * 0.235, -0.078, 0.160), (0, -0.082, -0.040)], 0.011, 5)).mat("plain", "#22b4f0", 0.4, 0, 0.5))
    p.add(T(tube([(s * 0.235, -0.062, -0.150), (s * 0.12, -0.064, -0.052)], 0.008, 4)).mat("plain", "#22b4f0", 0.4, 0, 0.4))
    p.add(T(ball(1, 8, 5).scale(0.028, 0.008, 0.017).at(s * 0.165, -0.062, -0.055)).mat("plain", "#ff9fc0", 0.6, 0, 0.3))
eyes(p, 0.098, -0.092, 0.045, 0.029)
heart = upright([(0, -0.055), (0.062, 0.012), (0.058, 0.044), (0.030, 0.056), (0, 0.034), (-0.030, 0.056), (-0.058, 0.044), (-0.062, 0.012)], 0.03, 0.006)
p.add(T(heart.at(0, -0.088, -0.062)).mat("plain", "#ff3f92", 0.35, 0, 0.6))
p.glow((0, 0.12, 0), "#48dcff", 0.34)
wing("cyber_flock", [(-0.10, 0.10, 0.06), (-0.17, 0.15, 0.16), (-0.19, 0.19, 0.28), (-0.13, 0.16, 0.40), (-0.02, 0.12, 0.50), (0.09, 0.11, 0.57)], 0.016,
     lambda x, y: "#ffffff" if y < 0.035 else ("#58dcff" if x < 0.36 else "#ff8fd0"), [([(0.06, -0.10, 0.02), (0.28, -0.19, 0.055), (0.42, -0.12, 0.05), (0.57, 0.09, 0.02)], [0.017, 0.015, 0.012, 0.006], "#22b4f0")], emit=0.34)
