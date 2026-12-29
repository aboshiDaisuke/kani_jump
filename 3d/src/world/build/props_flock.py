"""鳥のむれ (flock) の 1 羽ぶん。胴・左の羽・右の羽を別々に作り、羽ばたきは JS で羽の付け根を回す。

胴は頭がこちら (-Y)、体を起こして羽ばたいている姿。羽は根もとが原点で、面が水平、前のふちが -Y。
"""
from shapes import *


def wing(name, outline, thick, paint, bones=None, camber=0.05):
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
        p.add(q.mat("plain", (1, 1, 1), 0.6, 0, EMIT).grade(lambda v: srgb(paint(abs(v.x), v.y))))
        for pts, r, c in bones or ():
            p.add(tube([(s * x, y, z) for x, y, z in pts], r, 5).mat("plain", c, 0.5, 0, EMIT))


def eyes(p, x, y, z, r, white=None, shine=True):
    for s in (-1, 1):
        if white:
            p.add(ball(r * 1.6, 9, 6).scale(1, 0.7, 1).at(s * x, y + r * 0.25, z).mat("plain", white, 0.2, 0, 0.5))
        p.add(ball(r, 8, 6).at(s * x, y, z).mat("plain", "#15110f", 0.12))
        if shine:
            p.add(ball(r * 0.36, 5, 4).at(s * x - r * 0.35, y - r * 0.85, z + r * 0.4).mat("plain", "#ffffff", 0.2, 0, 0.9))


# --- なみうちビーチ: カモメ --------------------------------------------------
EMIT = 0.10
p = Prop("beach_flock_body", ao=0.25, ground=False, ao_power=0.4)
b = ball(0.17, 14, 10).scale(0.92, 0.85, 1.55).rx(28).at(0, 0.02, -0.03)
p.add(b.mat("plain", "#ffffff", 0.5, 0, EMIT))
p.add(ball(0.135, 12, 9).at(0, -0.14, 0.24).mat("plain", "#ffffff", 0.5, 0, EMIT))
p.add(lathe([(0.042, 0), (0.036, 0.09), (0.0, 0.17)], 7).rx(98).at(0, -0.26, 0.23).mat("plain", "#ffab1f", 0.35, 0, 0.2))
eyes(p, 0.068, -0.245, 0.285, 0.024)
p.add(slab([(-0.05, 0), (0.05, 0), (0.12, 0.24), (0, 0.27), (-0.12, 0.24)], 0.02).rx(-62).at(0, 0.06, -0.22).mat("plain", "#eef2f6", 0.5, 0, EMIT))
for s in (-1, 1):
    p.add(tube([(s * 0.06, -0.02, -0.25), (s * 0.07, 0.03, -0.35)], 0.014, 4).mat("plain", "#ffab1f", 0.4, 0, 0.1), box(0.07, 0.09, 0.012).at(s * 0.07, 0.0, -0.37).mat("plain", "#ffab1f", 0.4, 0, 0.1))
wing("beach_flock", [(-0.13, 0.13, 0.0), (-0.16, 0.14, 0.13), (-0.17, 0.12, 0.26), (-0.12, 0.10, 0.38), (-0.02, 0.10, 0.48), (0.07, 0.10, 0.56)], 0.018,
     lambda x, y: "#1b1e24" if x > 0.40 else ("#ffffff" if y > 0.085 else "#9fb2c6"))

# --- にぎやか商店街: 鳩 -------------------------------------------------------
EMIT = 0.12
p = Prop("town_flock_body", ao=0.25, ground=False, ao_power=0.4)


def hato(v):
    if v.z > 0.18:
        return srgb("#4d6f96")
    if v.z > 0.10:
        return srgb("#2f9a7c") if math.sin(v.x * 26) > 0 else srgb("#8a56a8")
    return srgb("#9db4cf")


p.add(ball(0.19, 14, 10).scale(0.95, 0.88, 1.38).rx(24).at(0, 0.02, -0.03).mat("plain", (1, 1, 1), 0.45, 0, EMIT).grade(hato))
p.add(ball(0.12, 12, 9).at(0, -0.13, 0.26).mat("plain", "#4d6f96", 0.45, 0, EMIT))
p.add(lathe([(0.034, 0), (0.03, 0.05), (0.0, 0.12)], 7).rx(104).at(0, -0.235, 0.245).mat("plain", "#4a4038", 0.4), ball(0.034, 7, 5).scale(1.2, 0.8, 0.7).at(0, -0.25, 0.275).mat("plain", "#ffffff", 0.5, 0, 0.2))
eyes(p, 0.066, -0.215, 0.30, 0.021, "#ff9a3a")
p.add(slab([(-0.06, 0), (0.06, 0), (0.15, 0.22), (0.08, 0.27), (-0.08, 0.27), (-0.15, 0.22)], 0.02).rx(-60).at(0, 0.06, -0.20).mat("plain", (1, 1, 1), 0.5, 0, EMIT).grade(lambda v: srgb("#35465c") if v.z < -0.34 else srgb("#86a0c0")))
for s in (-1, 1):
    p.add(tube([(s * 0.06, -0.03, -0.24), (s * 0.07, 0.0, -0.33)], 0.017, 4).mat("plain", "#ff7f8f", 0.5, 0, 0.12), box(0.08, 0.1, 0.014).at(s * 0.07, -0.03, -0.35).mat("plain", "#ff7f8f", 0.5, 0, 0.12))
wing("town_flock", [(-0.12, 0.14, 0.0), (-0.16, 0.18, 0.12), (-0.17, 0.19, 0.24), (-0.14, 0.17, 0.35), (-0.06, 0.14, 0.45), (0.03, 0.09, 0.52)], 0.02,
     lambda x, y: "#2c3a4e" if x > 0.42 or 0.055 < y < 0.105 else ("#f3f7fb" if y > 0.12 else "#8ba5c6"))

# --- 夏まつり: コウモリ -------------------------------------------------------
EMIT = 0.42
FUR, SKIN = "#7a4fd0", "#b48aff"
p = Prop("festival_flock_body", ao=0.25, ground=False, ao_power=0.4)
p.add(ball(0.19, 14, 10).scale(1.0, 0.92, 1.12).at(0, 0, -0.08).mat("plain", FUR, 0.8, 0, EMIT))
p.add(ball(0.13, 10, 8).scale(1.0, 0.5, 1.1).at(0, -0.135, -0.09).mat("plain", "#d9c4ff", 0.8, 0, EMIT))
p.add(ball(0.175, 14, 10).scale(1.08, 0.95, 0.95).at(0, -0.06, 0.20).mat("plain", FUR, 0.8, 0, EMIT))
for s in (-1, 1):
    p.add(upright([(-0.085, 0), (0.075, 0), (0.05, 0.13), (0.0, 0.25), (-0.06, 0.12)][::1], 0.05, 0.012).ry(16 * s).at(s * 0.115, -0.05, 0.30).mat("plain", FUR, 0.8, 0, EMIT))
    p.add(upright([(-0.045, 0), (0.04, 0), (0.0, 0.16)], 0.012).ry(16 * s).at(s * 0.12, -0.083, 0.32).mat("plain", "#ff9fd0", 0.8, 0, 0.5))
    p.add(upright([(-0.018, 0), (0.0, -0.06), (0.018, 0)], 0.016).at(s * 0.04, -0.232, 0.135).mat("plain", "#ffffff", 0.3, 0, 0.9))
    p.add(ball(0.03, 6, 4).scale(1.2, 0.5, 0.8).at(s * 0.125, -0.195, 0.155).mat("plain", "#ff8fc0", 0.6, 0, 0.6))
eyes(p, 0.072, -0.225, 0.225, 0.034, "#fff2a0")
p.add(ball(0.02, 6, 4).at(0, -0.24, 0.175).mat("plain", "#2a1640", 0.4))
p.glow((0, -0.2, 0.1), "#7a58ff", 0.62)
wing("festival_flock", [(-0.13, 0.13, 0.0), (-0.15, 0.10, 0.10), (-0.17, 0.17, 0.19), (-0.15, 0.08, 0.29), (-0.11, 0.14, 0.38), (-0.06, 0.02, 0.47), (0.02, 0.06, 0.55)], 0.014,
     lambda x, y: SKIN if y > -0.12 else FUR,
     [([(0.0, -0.13, 0.02), (0.19, -0.17, 0.075), (0.38, -0.11, 0.06), (0.55, 0.03, 0.02)], [0.024, 0.02, 0.015, 0.008], FUR), ([(0.19, -0.17, 0.08), (0.19, 0.16, 0.08)], [0.014, 0.006], FUR), ([(0.36, -0.12, 0.07), (0.38, 0.13, 0.07)], [0.012, 0.005], FUR)], 0.055)

# --- ゆきのくに: シマエナガ ---------------------------------------------------
EMIT = 0.12
p = Prop("snow_flock_body", ao=0.25, ground=False, ao_power=0.4)
p.add(blob(0.245, 4, 0.03, 3, 3, (1.0, 0.96, 1.0)).at(0, 0, 0.02).mat("plain", "#ffffff", 0.75, 0, EMIT))
p.parts[-1].sharp = 180
eyes(p, 0.085, -0.205, 0.10, 0.030)
p.add(lathe([(0.026, 0), (0.0, 0.06)], 6).rx(92).at(0, -0.228, 0.065).mat("plain", "#1a1512", 0.4))
for s in (-1, 1):
    p.add(ball(0.03, 6, 4).scale(1.3, 0.45, 0.8).at(s * 0.135, -0.19, 0.045).mat("plain", "#ffb0a0", 0.7, 0, 0.15))
    p.add(tube([(s * 0.05, -0.04, -0.2), (s * 0.055, -0.05, -0.28)], 0.012, 4).mat("plain", "#2a211c", 0.6))
# 背中の茶色と、長い尾
p.add(ball(0.2, 12, 8).scale(1.02, 0.7, 0.95).at(0, 0.10, 0.03).mat("plain", (1, 1, 1), 0.75, 0, EMIT).grade(lambda v: srgb("#241c1a") if abs(v.x) < 0.07 else srgb("#c98a78")))
p.add(slab([(-0.035, 0), (0.035, 0), (0.055, 0.40), (0.02, 0.46), (-0.02, 0.46), (-0.055, 0.40)], 0.024).rx(-58).at(0, 0.12, -0.10).mat("plain", (1, 1, 1), 0.6, 0, 0.05).grade(lambda v: srgb("#1a1615") if abs(v.x) < 0.042 else srgb("#ffffff")))
wing("snow_flock", [(-0.10, 0.09, 0.0), (-0.14, 0.12, 0.10), (-0.15, 0.13, 0.20), (-0.12, 0.13, 0.30), (-0.04, 0.11, 0.38), (0.04, 0.08, 0.43)], 0.018,
     lambda x, y: "#ffffff" if (0.02 < y < 0.065 and x > 0.08) else ("#c0705c" if x < 0.09 else "#1d1817"), camber=0.06)

# --- 五反田: カラス ------------------------------------------------------------
EMIT = 0.10
p = Prop("gotanda_flock_body", ao=0.25, ground=False, ao_power=0.4)
INK = lambda v: srgb("#3f4d8c") if v.z > 0.12 and math.sin(v.x * 22) > 0.2 else srgb("#262b42")
p.add(ball(0.18, 14, 10).scale(0.92, 0.86, 1.5).rx(28).at(0, 0.02, -0.03).mat("plain", (1, 1, 1), 0.35, 0, EMIT).grade(INK))
p.add(ball(0.135, 12, 9).at(0, -0.14, 0.24).mat("plain", "#262b42", 0.35, 0, EMIT))
p.add(lathe([(0.052, 0), (0.046, 0.09), (0.022, 0.17), (0.0, 0.2)], 8).rx(102).at(0, -0.25, 0.235).mat("plain", "#ffb02e", 0.3, 0, 0.12))
eyes(p, 0.07, -0.24, 0.29, 0.024, "#ffffff")
p.add(slab([(-0.05, 0), (0.05, 0), (0.13, 0.24), (0, 0.29), (-0.13, 0.24)], 0.02).rx(-62).at(0, 0.06, -0.22).mat("plain", "#1c2034", 0.4, 0, EMIT))
for s in (-1, 1):
    p.add(tube([(s * 0.06, -0.02, -0.25), (s * 0.07, 0.03, -0.35)], 0.015, 4).mat("plain", "#ffb02e", 0.4, 0, 0.1), box(0.07, 0.09, 0.012).at(s * 0.07, 0.0, -0.37).mat("plain", "#ffb02e", 0.4, 0, 0.1))
wing("gotanda_flock", [(-0.13, 0.14, 0.0), (-0.16, 0.17, 0.13), (-0.17, 0.17, 0.26), (-0.13, 0.19, 0.38), (-0.04, 0.17, 0.48), (0.07, 0.14, 0.56)], 0.018,
     lambda x, y: "#4a59a0" if 0.04 < y < 0.085 else "#262b42")
