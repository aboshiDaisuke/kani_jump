"""ちょうちん夏まつりの小物と障害物。夜なので、明かりのある物は emit と light / glow を持つ。"""
from mathutils import Matrix

from shapes import *

WARM = "#ffb45e"
VERMILION = "#e23a1e"


def small_lantern(r, h, sign="lantern_red", emit=0.8, turn=0.0):
    """遠目用の軽いちょうちん。上の端が原点からぶら下がる"""
    m, n = 4, 8
    prof = [(r * (0.55 + 0.45 * math.sin(PI * (0.08 + 0.84 * i / m)) ** 0.7), h * i / m) for i in range(m + 1)]
    q = lathe(prof, n, False, sharp=180)
    ln = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(prof, prof[1:]))
    wrap(q, sign, (2 * PI * max(a[0] for a in prof), ln)).mat("plain", (1, 1, 1), 0.7, 0, emit)
    q.keep = True
    out = [q.rz(90 + turn)]
    for z in (-0.02, h - 0.015):
        out.append(cyl(r * 0.6, 0.04, 6).at(0, 0, z).mat("plain", "#17120f", 0.4))
    return [k.at(0, 0, -h - 0.04).wind(hang, False) for k in out]


def bulb(p, x, y, z, r=0.055):
    p.add(ball(r, 6, 4).at(x, y, z).mat("plain", "#fff0c8", 0.3, 0, 1.0))
    p.glow((x, y - 0.02, z), "#ffc070", 0.42)


def curtain(p, x0, x1, y, z, h, c1, c2, n, emit=0.0):
    """紅白の幕のような縦じまの布"""
    w = (x1 - x0) / n
    for k in range(n):
        fn = lambda u, v, k=k: Vector((x0 + (k + u) * w, y - 0.02 * math.sin((k + u) * 2.6), z + h * v))
        q = fit_normals(sheet(fn, 1, 2, w=w, h=h), (0, -1, 0)).mat("fabric", (c1, c2)[k % 2], 0.9, 0, emit)
        p.add(q.wind(lambda v: 0.055 * (1 - (v.z - z) / h)))


def stall(name, board, c1, c2, goods, w=3.4, d=2.3):
    """屋台。間口 w、正面が -Y"""
    p = Prop(name, ao=1.2, fine=1.0)
    h = 2.75
    for x in (-w / 2, w / 2):
        for y in (0, d):
            p.add(box(0.07, 0.07, h).at(x, y, 0).mat("hinoki", (0.86, 0.68, 0.5), 0.8))
    # 屋根 (しまのテント) と前の垂れ
    n = 10
    for k in range(n):
        x0 = -w / 2 - 0.2 + (w + 0.4) * k / n
        x1 = x0 + (w + 0.4) / n
        c = (c1, c2)[k % 2]
        fn = lambda u, v, x0=x0, x1=x1: Vector((x0 + (x1 - x0) * u, -0.75 + (d + 0.95) * v, h - 0.12 + 0.62 * math.sin(PI * min(1, 0.12 + v * 0.8)) ** 0.8))
        q = fit_normals(sheet(fn, 1, 4, w=0.4, h=3), (0, 0, 1))
        p.add(q.mat("fabric", c, 0.85, 0, 0.10))
        u = q.copy().mat("fabric", c, 0.9, 0, 0.22)
        u.f, u.uv = [tuple(reversed(g)) for g in u.f], [list(reversed(g)) for g in u.uv]
        p.add(u.at(0, 0, -0.03))
        p.add(upright([(x0, 0), (x1, 0), (x1, -0.2), ((x0 + x1) / 2, -0.28), (x0, -0.2)][::-1], 0.015).at(0, -0.75, h + 0.12).mat("fabric", c, 0.9, 0, 0.18))
    # 看板
    p.add(box(w * 0.94, 0.1, 0.86).at(0, -0.70, h - 0.72).mat("hinoki", (0.7, 0.5, 0.34), 0.7))
    p.add(plate(board, w * 0.9, 0.78).at(0, -0.76, h - 0.68).mat("plain", (1, 1, 1), 0.6, 0, 0.55))
    # 台と前幕
    p.add(box(w - 0.1, 0.8, 0.06, 0.01).at(0, 0.02, 0.92).mat("hinoki", (0.95, 0.78, 0.58), 0.7))
    curtain(p, -w / 2 + 0.05, w / 2 - 0.05, -0.37, 0.06, 0.86, c1, c2, 8, 0.06)
    for s in (-1, 1):
        # 横の幕も同じ柄にして、中の明かりが透けて見えるようにする
        for k in range(5):
            q = fit_normals(sheet(lambda u, v, s=s, k=k: Vector((s * w / 2, d * (k + u) / 5, 0.1 + (h - 0.2) * v)), 1, 2, w=d / 5, h=h), (s, 0, 0))
            p.add(q.mat("fabric", (c1, c2)[k % 2], 0.9, 0, 0.26))
            q2 = q.copy()
            q2.f, q2.uv = [tuple(reversed(g)) for g in q2.f], [list(reversed(g)) for g in q2.uv]
            p.add(q2)
    curtain(p, -w / 2, w / 2, d - 0.02, 0.1, h - 0.1, c2, c1, 6, 0.25)
    goods(p, w)
    for k in range(4):
        bulb(p, -w / 2 + 0.45 + k * (w - 0.9) / 3, -0.42, h - 0.86)
    p.light((0, -0.5, 1.9), (1.0, 0.56, 0.22), 2.6)
    p.light((0, 0.8, 2.0), (0.8, 0.42, 0.16), 1.6)
    return p


def g_takoyaki(p, w):
    p.add(box(1.5, 0.6, 0.12, 0.01).at(-0.5, 0.0, 0.98).mat("plain", "#23262a", 0.35, 0.7))
    for i in range(7):
        for j in range(3):
            p.add(lathe([(0.07, 0), (0.06, 0.04), (0, 0.065)], 6, False, sharp=180).at(-1.12 + i * 0.2, -0.17 + j * 0.18, 1.1).mat("plain", "#c8782e", 0.4))
    for k in range(3):
        p.add(box(0.42, 0.26, 0.05).at(0.95, -0.12 + k * 0.05, 0.98 + k * 0.055).mat("plain", "#f2dfb6", 0.7))
    p.add(ball(0.34, 10, 7).scale(1, 0.85, 0.85).at(1.1, -0.45, 3.45).mat("plain", "#e8402a", 0.35, 0, 0.25))
    for k in range(5):
        a = k * PI / 2.5
        p.add(tube([(1.1 + 0.25 * math.cos(a), -0.45 + 0.2 * math.sin(a), 3.25), (1.1 + 0.45 * math.cos(a), -0.45 + 0.36 * math.sin(a), 3.14), (1.1 + 0.5 * math.cos(a), -0.45 + 0.4 * math.sin(a), 3.25)], [0.09, 0.06, 0.03], 5).mat("plain", "#e8402a", 0.35, 0, 0.25))
    for s in (-1, 1):
        p.add(ball(0.07, 7, 5).at(1.1 + s * 0.13, -0.74, 3.5).mat("plain", "#ffffff", 0.3, 0, 0.3), ball(0.035, 6, 4).at(1.1 + s * 0.13, -0.80, 3.5).mat("plain", "#101010", 0.3))


def g_wataame(p, w):
    for k in range(12):
        c = ["#ff9cc4", "#8fd8f2", "#fff08f", "#d7b2f5"][k % 4]
        p.add(ball(0.19, 7, 5).scale(1, 0.75, 1.35).at(-1.35 + (k % 6) * 0.54, 0.15 + 0.4 * (k // 6), 2.05 - 0.55 * (k // 6)).mat("plain", c, 0.4, 0, 0.3))
    for k in range(3):
        p.add(cyl(0.012, 0.35, 4).at(-0.9 + k * 0.5, -0.15, 0.98).mat("hinoki", (1, 0.9, 0.7)), blob(0.2, k + 3, 0.25, 2.5, 1).at(-0.9 + k * 0.5, -0.15, 1.45).mat("plain", ("#ffb7d3", "#ffffff", "#b7e6f7")[k], 1.0, 0, 0.25))


def g_kingyo(p, w):
    p.add(box(2.5, 0.75, 0.2, 0.02).at(0, -0.02, 0.96).mat("plain", "#2f8fd0", 0.4), box(2.36, 0.62, 0.012).at(0, -0.02, 1.155).mat("plain", "#7fd6ee", 0.05, 0, 0.3))
    r = random.Random(5)
    for k in range(12):
        a = r.uniform(0, 360)
        q = [ball(0.05, 6, 4).scale(0.6, 1.4, 0.4), upright([(-0.04, 0), (0.04, 0), (0, 0.03)], 0.02).rx(90).at(0, 0.09, 0)]
        for t in q:
            p.add(t.rz(a).at(r.uniform(-1.05, 1.05), r.uniform(-0.25, 0.2), 1.175).mat("plain", ("#ff4a22", "#ff4a22", "#fff3ea", "#20202a")[k % 4], 0.3, 0, 0.3))
    for k in range(6):
        p.add(ball(0.11, 7, 5).scale(1, 0.8, 1.2).at(-1.2 + k * 0.48, 0.5, 1.75).mat("plain", "#a9e4f5", 0.1, 0, 0.3), ball(0.035, 5, 4).at(-1.2 + k * 0.48, 0.42, 1.72).mat("plain", "#ff4a22", 0.3, 0, 0.3))


def g_ringo(p, w):
    p.add(box(2.9, 0.55, 0.16).rx(14).at(0, 0.05, 1.0).mat("hinoki", (0.95, 0.85, 0.7)))
    for i in range(9):
        for j in range(2):
            x, y, z = -1.28 + i * 0.32, -0.1 + j * 0.26, 1.2 + j * 0.09
            p.add(ball(0.105, 7, 5).at(x, y, z).mat("plain", ("#d4121a", "#d4121a", "#ff8a1f")[(i + j) % 3], 0.06, 0, 0.12), cyl(0.012, 0.22, 4).at(x, y, z + 0.08).mat("hinoki", (1, 0.92, 0.75)))
    p.add(ball(0.3, 10, 7).at(-1.15, -0.45, 3.5).mat("plain", "#e0141d", 0.08, 0, 0.3), cyl(0.03, 0.5, 5).at(-1.15, -0.45, 3.7).mat("hinoki", (1, 0.9, 0.7)))


def g_omen(p, w):
    r = random.Random(6)
    for i in range(6):
        for j in range(3):
            x, z = -1.3 + i * 0.52, 1.25 + j * 0.42
            c = ["#ffffff", "#ff6f9c", "#ffd23f", "#6fc4ee", "#8bd07a", "#ff7a3a"][(i * 2 + j) % 6]
            y = 0.95 + 0.02 * j
            p.add(lathe([(0.17, 0), (0.14, 0.05), (0, 0.08)], 10, False).scale(0.9, 1.1, 1).rx(90).at(x, y, z).mat("plain", c, 0.25, 0, 0.3))
            for s in (-1, 1):
                p.add(box(0.045, 0.012, 0.03).at(x + s * 0.06, y - 0.075, z + 0.02).mat("plain", "#1b1512", 0.4))
                if (i + j) % 3 == 0:
                    p.add(upright([(-0.05, 0), (0.05, 0), (0.02 * s, 0.13)], 0.03).at(x + s * 0.09, y, z + 0.13).mat("plain", c, 0.25, 0, 0.3))
            p.add(box(0.06, 0.012, 0.02).at(x, y - 0.078, z - 0.07).mat("plain", "#e0141d", 0.4))
    p.add(box(3.1, 0.04, 1.4).at(0, 1.02, 1.0).mat("bamboo", (0.6, 0.5, 0.36), 0.8))


def g_kakigori(p, w):
    p.add(box(0.5, 0.45, 0.12, 0.02).at(-0.9, 0, 0.98).mat("plain", "#3aa6d8", 0.35), cyl(0.06, 0.7, 8).at(-0.9, 0.12, 1.1).mat("plain", "#3aa6d8", 0.35), cyl(0.2, 0.22, 10).at(-0.9, 0, 1.55).mat("plain", "#eef8fc", 0.1, 0, 0.3), cyl(0.16, 0.05, 10).at(-0.9, 0, 1.85).mat("plain", "#c9ced1", 0.3, 0.8))
    for k in range(5):
        c = ("#e8202a", "#36b24a", "#ffd21f", "#2a78e0", "#b04ad0")[k]
        p.add(lathe([(0.07, 0), (0.07, 0.24), (0.025, 0.31), (0.025, 0.38)], 7).at(-0.15 + k * 0.24, 0.1, 0.98).mat("plain", c, 0.1, 0, 0.4))
    for k in range(4):
        p.add(cyl(0.08, 0.1, 8, 0.11).at(0.05 + k * 0.36, -0.22, 0.98).mat("plain", "#ffffff", 0.4), blob(0.13, k, 0.2, 3, 1).scale(1, 1, 0.9).at(0.05 + k * 0.36, -0.22, 1.13).mat("plain", ("#ff6f78", "#8ee29b", "#ffe98a", "#8fbdf5")[k], 0.6, 0, 0.3))
    p.add(flag("ice", 0.8, 0.8, 0.05, emit=0.4).at(0.7, -0.62, 2.02))


def g_yakisoba(p, w):
    p.add(box(1.7, 0.62, 0.1, 0.01).at(-0.4, 0.0, 0.98).mat("plain", "#23262a", 0.35, 0.7))
    p.add(blob(0.5, 4, 0.3, 3, 2, (1.2, 0.5, 0.22)).at(-0.45, 0, 1.1).mat("rope", (0.62, 0.33, 0.12), 0.7))
    for k in range(6):
        p.add(blob(0.05, k, 0.3, 3, 1).at(-0.8 + k * 0.15, -0.1 + 0.08 * (k % 3), 1.2).mat("plain", ("#6aa33a", "#e0141d")[k % 2], 0.6))
    for k in range(4):
        p.add(box(0.34, 0.24, 0.07, 0.01).at(0.85 + 0.38 * (k % 2), -0.1, 0.98 + 0.08 * (k // 2)).mat("plain", "#f7efe0", 0.6))


def g_ramune(p, w):
    p.add(box(2.6, 0.7, 0.34, 0.03).at(0, -0.02, 0.96).mat("plain", "#e8f6fa", 0.4), box(2.45, 0.58, 0.02).at(0, -0.02, 1.27).mat("plain", "#aee6f5", 0.08, 0, 0.35))
    r = random.Random(3)
    for k in range(16):
        x = -1.1 + (k % 8) * 0.31
        q = lathe([(0.055, 0), (0.055, 0.17), (0.03, 0.22), (0.04, 0.28), (0.028, 0.33)], 7).rx(r.uniform(-22, 10)).rz(r.uniform(-30, 30)).at(x, -0.15 + 0.26 * (k // 8), 1.2)
        p.add(q.mat("plain", ("#5fd6d8", "#6fc4ee", "#8be0b0")[k % 3], 0.06, 0, 0.4))
    for k in range(9):
        p.add(blob(0.09, k, 0.3, 2, 1).at(r.uniform(-1.1, 1.1), r.uniform(-0.25, 0.2), 1.29).mat("plain", "#f2fbff", 0.15, 0, 0.3))


stall("f_takoyaki", "takoyaki", "#e23222", "#fff6e6", g_takoyaki)
stall("f_wataame", "wataame", "#f58ab4", "#fff6f8", g_wataame)
stall("f_kingyo", "kingyo", "#2f7fd0", "#f4fbff", g_kingyo)
stall("f_ringo", "ringo", "#f2b01f", "#fff8e2", g_ringo)
stall("f_omen", "omen", "#7a4cc0", "#f8f0ff", g_omen)
stall("f_kakigori", "kakigori", "#3aa6e0", "#ffffff", g_kakigori)
stall("f_yakisoba", "yakisoba", "#f08a22", "#fff3df", g_yakisoba)
stall("f_ramune", "ramune", "#2bb5a8", "#f3fffb", g_ramune)

# 道にそって続くちょうちんの列 (X が道の向き、7.5 m ごとにつながる)
p = Prop("f_line", ao=0.4, ground=True)
p.add(cyl(0.07, 4.35, 7).mat("hinoki", (0.62, 0.44, 0.30), 0.8), box(0.07, 0.8, 0.07).at(0, 0, 4.0).mat("hinoki", (0.62, 0.44, 0.30), 0.8))
p.add(rope((0, 0, 3.92), (7.5, 0, 3.92), 0.018, 0.35, 8, 3).mat("plain", "#1c1613", 0.8))
for k in range(5):
    x = 0.75 + k * 1.5
    t = x / 7.5
    z = 3.92 - 0.35 * 4 * t * (1 - t)
    p.add(*[q.rz(90).at(x, 0, z) for q in small_lantern(0.2, 0.52, "lantern_red" if k % 2 == 0 else "lantern_white", 0.8)])
    p.glow((x, 0, z - 0.3), "#ff7a34" if k % 2 == 0 else "#ffc987", 0.62)
p.light((1.5, 0, 3.4), (1.0, 0.42, 0.16), 2.6).light((5.8, 0, 3.4), (1.0, 0.46, 0.18), 2.6)

# 道の上を横切るちょうちん (x が道を横切る)
p = Prop("f_cross", ao=0.4, ground=False)
p.add(rope((-5.0, 0, 7.6), (5.0, 0, 7.6), 0.018, 0.75, 12, 3).mat("plain", "#1c1613", 0.8))
for k in range(9):
    x = -4.4 + k * 1.1
    t = (x + 5) / 10
    z = 7.6 - 0.75 * 4 * t * (1 - t)
    p.add(*[q.at(x, 0, z) for q in small_lantern(0.27, 0.68, "lantern_red" if k % 2 == 0 else "lantern_white", 0.8)])
    p.glow((x, -0.05, z - 0.36), "#ff7a34" if k % 2 == 0 else "#ffc987", 0.8)
p.light((-2.5, 0, 6.2), (1.0, 0.5, 0.22), 3.2).light((2.5, 0, 6.2), (1.0, 0.5, 0.22), 3.2)
p = Prop("f_mast", ao=0.6)
p.add(cyl(0.1, 8.0, 8, 0.07).mat("hinoki", (0.62, 0.44, 0.30), 0.8))

# 石灯ろう
p = Prop("f_toro", ao=0.7, fine=0.8)
g = ("granite", (0.92, 0.92, 0.88), 0.9)
p.add(box(0.95, 0.95, 0.2, 0.03).mat(*g), cyl(0.36, 0.16, 8, 0.28).at(0, 0, 0.2).mat(*g), cyl(0.17, 0.85, 10, 0.15).at(0, 0, 0.36).mat(*g), cyl(0.2, 0.2, 6, 0.4).at(0, 0, 1.2).mat(*g))
p.add(cyl(0.27, 0.42, 6).at(0, 0, 1.4).mat(*g))
for k in range(6):
    a = k * 60 + 30
    p.add(plate("shoji", 0.2, 0.28).at(0, -0.243, 1.47).rz(a).mat("plain", (1, 0.9, 0.7), 0.6, 0, 0.9))
p.add(lathe([(0.58, 0), (0.6, 0.06), (0.34, 0.22), (0.12, 0.34)], 6).at(0, 0, 1.82).mat(*g), ball(0.12, 8, 6).scale(1, 1, 1.25).at(0, 0, 2.26).mat(*g))
p.glow((0, 0, 1.62), "#ffb45e", 0.8).light((0, 0, 1.7), (1.0, 0.55, 0.22), 1.5)


def torii(name, w, h, r, sign=None):
    """鳥居。w は柱の中心どうしの幅、h は笠木の下の高さ"""
    p = Prop(name, ao=1.6, fine=1.4)
    red, black = ("planks", (1.0, 0.13, 0.05), 0.55), ("plain", "#1b1615", 0.5)
    for s in (-1, 1):
        p.add(cyl(r * 1.35, 0.9, 14).at(s * w / 2, 0, 0).mat(*black), tube([(s * w / 2, 0, 0.6), (s * (w / 2 - 0.12), 0, h)], [r, r * 0.86], 14).mat(*red, 0.0, 0.06))
    def kasagi(W, d, t, z, up, mat):
        def fn(u, v):
            x = (u - 0.5) * W
            return Vector((x, (v - 0.5) * d, z + up * (abs(u - 0.5) * 2) ** 2.4))
        q = sheet(fn, 12, 1, thick=t, w=W, h=d)
        return fit_normals(q, (0, 0, 1)).mat(*mat)
    p.add(kasagi(w + 3.2, r * 3.0, 0.24, h + 0.78, 0.55, black), kasagi(w + 2.9, r * 2.4, 0.42, h + 0.54, 0.5, red))
    p.add(box(w + 1.3, r * 1.0, 0.42).at(0, 0, h - 1.05).mat(*red, 0.0, 0.06))
    for s in (-1, 1):
        for k in (-1, 1):
            p.add(box(0.16, r * 1.4, 0.3).at(s * w / 2 + k * (r + 0.1) - s * 0.1, 0, h - 1.0).mat(*red))
    p.add(box(0.9, 0.14, 1.0, 0.03).at(0, -0.06, h - 0.66).mat(*black), plate("n_shrine", 0.62, 0.86).at(0, -0.14, h - 0.6).mat("plain", (1, 0.95, 0.85), 0.6, 0, 0.35))
    return p


torii("f_torii", 9.8, 6.6, 0.3)
p = torii("gate_festival", 10.4, 7.2, 0.42)
# しめなわ
pts = [Vector((x, -0.55, 6.0 - 0.75 * (1 - (x / 4.6) ** 2))) for x in [-4.6 + i * 0.77 for i in range(13)]]
p.add(tube(pts, [0.1 + 0.16 * (1 - (v.x / 4.6) ** 2) for v in pts], 9, True, 2.2).mat("rope", (1.0, 0.84, 0.5), 0.95, 0, 0.12))
for k in range(4):
    x = -2.7 + k * 1.8
    z = 5.75 - 0.75 * (1 - (x / 4.6) ** 2)
    for j in range(4):
        p.add(box(0.2, 0.012, 0.22).at(x + (0.1 if j % 2 else -0.03), -0.55, z - 0.3 - j * 0.2).mat("washi", (1, 1, 1), 0.8, 0, 0.3))
for s in (-1, 1):
    p.add(*[q.at(s * 3.4, -0.4, 5.85) for q in lantern(0.42, 1.05, "lantern_red", 14, 0, 0.85)])
    p.glow((s * 3.4, -0.8, 5.25), "#ff7a34", 1.6).light((s * 3.4, -0.8, 5.0), (1.0, 0.45, 0.18), 4)

# のぼり、朱塗りの柵 (3 m)
for n in ("n_festival", "n_takoyaki", "n_kakigori", "n_yakisoba"):
    p = Prop(f"f_{n}", ao=0.5)
    p.add(cyl(0.025, 3.1, 6).mat("plain", "#f2f0ea", 0.4), tube([(0, 0, 3.0), (0.62, 0, 3.0)], 0.013, 4).mat("plain", "#f2f0ea", 0.4), flag(n, 0.58, 2.2, 0.05, 4, 6, emit=0.12).at(0.02, 0, 2.99))
p = Prop("f_fence", ao=0.6)
for k in range(3):
    p.add(box(0.13, 0.13, 0.95).at(-1 + k, 0, 0).mat("planks", (1.0, 0.13, 0.05), 0.55), box(0.17, 0.17, 0.07).at(-1 + k, 0, 0.95).mat("plain", "#1b1615", 0.5))
for z in (0.32, 0.72):
    p.add(box(3.0, 0.07, 0.11).at(0, 0, z).mat("planks", (1.0, 0.13, 0.05), 0.55, turn=True))

# 奉納の酒だる
p = Prop("f_barrels", ao=0.7)
k = 0
for row, n in ((0, 4), (1, 4), (2, 4)):
    for i in range(n):
        x, z = (i - 1.5) * 0.66, 0.35 + row * 0.62
        p.add(lathe([(0.27, 0), (0.31, 0.12), (0.31, 0.46), (0.27, 0.58)], 10).at(x, 0, z).mat("washi", ("#f7f0de", "#f7f0de")[k % 2], 0.8, 0, 0.06))
        c = ("#d0201a", "#1f4f9a", "#1f7a4a", "#b88a1a")[(i + row) % 4]
        p.add(lathe([(0.312, 0.14), (0.314, 0.2), (0.312, 0.26)], 10, False).at(x, 0, z).mat("plain", c, 0.7, 0, 0.05), cyl(0.15, 0.015, 10).rx(90).at(x, -0.305, z + 0.36).mat("plain", c, 0.7, 0, 0.08))
        k += 1
p.add(box(2.9, 0.75, 0.1).at(0, 0, 0.24).mat("hinoki", (0.75, 0.55, 0.38), 0.8), box(2.9, 0.75, 0.08).at(0, 0, 2.3).mat("hinoki", (0.75, 0.55, 0.38), 0.8))
for x in (-1.42, 1.42):
    for y in (-0.33, 0.33):
        p.add(box(0.1, 0.1, 2.35).at(x, y, 0).mat("hinoki", (0.75, 0.55, 0.38), 0.8))
kr = sheet(lambda u, v: Vector(((u - 0.5) * 3.5, (v - 0.5) * 1.5, 2.75 - 0.42 * abs(v - 0.5) * 2)), 2, 4, thick=0.08, w=3.5, h=1.5)
p.add(fit_normals(kr, (0, 0, 1)).mat("darkwood", (0.8, 0.66, 0.52), 0.8))

# やぐら
p = Prop("f_yagura", ao=1.6, fine=1.4)
for x in (-1.5, 1.5):
    for y in (-1.5, 1.5):
        p.add(box(0.18, 0.18, 5.6).at(x, y, 0).mat("hinoki", (0.72, 0.52, 0.36), 0.8))
p.add(box(3.8, 3.8, 0.16).at(0, 0, 2.7).mat("hinoki", (0.85, 0.65, 0.46), 0.8))
for a in range(4):
    for q in range(8):
        w = 3.6 / 8
        fn = lambda u, v, q=q: Vector((-1.8 + (q + u) * w, -1.88, 1.75 + 0.95 * v))
        p.add(fit_normals(sheet(fn, 1, 1, w=w, h=1), (0, -1, 0)).rz(a * 90).mat("fabric", ("#e0261a", "#fff6ea")[q % 2], 0.9, 0, 0.2))
    p.add(box(3.7, 0.07, 0.1).at(0, -1.82, 3.5).rz(a * 90).mat("hinoki", (0.72, 0.52, 0.36), 0.8))
    for k in range(4):
        p.add(*[q.at(-1.5 + k, -2.15, 5.5).rz(a * 90) for q in small_lantern(0.2, 0.5, "lantern_red", 0.8)])
        v = Vector((-1.5 + k, -2.15, 5.2))
        g = Matrix.Rotation(a * PI / 2, 4, "Z") @ v
        p.glow((g.x, g.y, g.z), "#ff7a34", 0.6)
rf = lathe([(3.1, 0), (2.2, 0.45), (0.9, 1.2), (0.1, 1.75)], 4).rz(45).at(0, 0, 5.5)
rf.sharp = 20
p.add(rf.mat("kawara", (0.75, 0.80, 0.92), 0.5))
p.add(cyl(0.62, 1.1, 14, None, 0.06).rx(90).at(0, 0.55, 3.75).mat("plain", "#7a2a16", 0.4), plate("drum", 1.15, 1.15).at(0, -0.56, 3.18).mat("plain", (1, 1, 1), 0.7, 0, 0.2))
p.light((0, -2.4, 4.2), (1.0, 0.5, 0.2), 4)

# 杉の木と、木立
for i, (h, w) in enumerate(((13, 5.2), (10.5, 4.4), (15.5, 5.8))):
    p = Prop(f"f_cedar{i + 1}", ao=1.5)
    p.add(tube([(0, 0, -0.2), (0.05, 0, h * 0.3), (0, 0.03, h * 0.62)], [0.34, 0.24, 0.1], 8).mat("cedarbark", (0.9, 0.82, 0.76), 0.95))
    p.cross("cedar", 0, 0, h * 0.10, w, h * 0.92, 3, i, (0.9, 0.95, 0.9), 0.45, 0.35)
p = Prop("f_forest", ao=0.1)
r = random.Random(4)
for i in range(5):
    x = -6 + i * 3
    h = r.uniform(9, 14)
    p.card("cedar", [(x - h * 0.24, r.uniform(-1, 1), -0.3)] + [(x + h * 0.24, 0, -0.3), (x + h * 0.24, 0, h), (x - h * 0.24, 0, h)], (0, -0.8, 0.6), (0.62, 0.66, 0.72), (0, 0, 0.4, 0.4))
p = Prop("f_fern", ao=0.1)
p.cross("fern", 0, 0, -0.06, 1.3, 0.85, 3, 0.5, (1, 1, 1), 0.7, 0.75)
p = Prop("f_bush", ao=0.1)
p.cross("leafB", 0, 0, -0.15, 1.7, 1.35, 3, 0.2, (0.9, 0.95, 0.85), 0.5, 0.7)

# --- 障害物 -----------------------------------------------------------------

# 横だおしの太鼓が 2 つ
p = Prop("festival_low", ao=0.5)
for s in (-1, 1):
    X = s * 0.475
    p.add(lathe([(0.40, -0.36), (0.455, -0.18), (0.47, 0), (0.455, 0.18), (0.40, 0.36)], 22, False, sharp=180).rx(90).at(X, 0, 0.475).mat("planks", (0.95, 0.20, 0.08), 0.3, 0, 0.12, turn=True))
    q = lathe([(0.41, -0.375), (0, -0.40)][::-1], 22, False).rx(-90).at(X, 0, 0.475)
    v = [(X, -0.39, 0.475)] + [(X + 0.415 * math.sin(2 * PI * i / 24), -0.375, 0.475 + 0.415 * math.cos(2 * PI * i / 24)) for i in range(24)]
    f = Part(v, [(0, 1 + (i + 1) % 24, 1 + i) for i in range(24)])
    f.uv = [[((v[i][0] - X) / 0.87 + 0.5, (v[i][2] - 0.475) / 0.87 + 0.5) for i in g] for g in f.f]
    p.add(fit_normals(wrap(f, "drum", (1, 1)), (0, -1, 0)).mat("plain", (1, 1, 1), 0.6, 0, 0.45))
    for i in range(16):
        a = 2 * PI * i / 16
        p.add(ball(0.026, 5, 4).at(X + 0.425 * math.sin(a), -0.33, 0.475 + 0.425 * math.cos(a)).mat("plain", "#ffce4a", 0.25, 0.6, 0.2))
    p.add(box(0.14, 0.62, 0.12).at(X - 0.26, 0, 0).mat("hinoki", (0.8, 0.6, 0.42)), box(0.14, 0.62, 0.12).at(X + 0.26, 0, 0).mat("hinoki", (0.8, 0.6, 0.42)))
p.light((0, -1, 1), (0.6, 0.3, 0.12), 0.8)

# ちょうちんの列 (下をくぐる)
p = Prop("festival_bar", ao=0.5)
for s in (-1, 1):
    p.add(cyl(0.075, 3.65, 9).at(s * 1.12, 0, 0).mat("planks", (1.0, 0.16, 0.06), 0.5, 0, 0.12), cyl(0.15, 0.2, 9).at(s * 1.12, 0, 0).mat("plain", "#1b1615", 0.5))
for z in (3.48, 2.26):
    p.add(box(2.6 if z > 3 else 2.24, 0.11, 0.12).at(0, 0, z).mat("planks", (1.0, 0.16, 0.06), 0.5, 0, 0.12, turn=True))
for row, z in enumerate((3.46, 2.24)):
    for k in range(4):
        # くぐる障害物なので、ゆれは小さく
        p.add(*[q.wind(lambda v: -v.z * 0.14, False).at(-0.81 + k * 0.54, 0, z) for q in lantern(0.255, 1.08, "lantern_red" if (k + row) % 2 == 0 else "lantern_white", 12, 0, 0.9)])
        p.glow((-0.81 + k * 0.54, -0.2, z - 0.62), "#ff7a34" if (k + row) % 2 == 0 else "#ffc987", 0.62)

# 屋台
p = Prop("festival_wall", ao=0.9, fine=0.8)
w, d = 1.96, 3.1
for s in (-1, 1):
    for y in (-1.5, 1.5):
        p.add(box(0.08, 0.08, 2.9).at(s * 0.94, y, 0).mat("hinoki", (0.86, 0.66, 0.46), 0.8))
    for q in wheel(0.36, 0.1, "#8a5a33"):
        p.add(q.at(s * 0.98, 0.7, 0))
    # 横の幕: 紅白のしま。上で吊って、下へいくほどひだがゆれる
    n = 8
    for k in range(n):
        def fold(u, v, k=k, s=s):
            t = (k + u) / n
            return Vector((s * (0.950 + 0.026 * (1 - 0.75 * v) * math.sin(t * 2 * PI * n * 0.75)), -1.47 + 2.94 * t, 0.88 + 1.92 * v))
        p.add(fit_normals(sheet(fold, 3, 2, w=0.37, h=1.92), (s, 0, 0)).mat("fabric", ("#e23222", "#fff6e6")[k % 2], 0.9, 0, 0.16).wind(lambda v: 0.05 * math.sin(PI * min(1, max(0, (v.z - 0.88) / 1.92)))))
    # 幕を吊る竹ざお、板張りの下半分と、押さえの木
    p.add(cyl(0.028, 3.1, 7).rx(90).at(s * 0.965, 1.55, 2.80).mat("bamboo", (1.1, 0.95, 0.6), 0.7))
    for z in (0.32, 0.80):
        p.add(box(0.05, 3.06, 0.075, 0.012).at(s * 0.985, 0, z).mat("hinoki", (0.62, 0.40, 0.26), 0.7))
    # のぼりの絵と、横にも下がるちょうちん
    p.add(box(0.03, 0.52, 1.50, 0.01).at(s * 0.985, 0.62, 1.05).mat("hinoki", (0.62, 0.40, 0.26), 0.7))
    p.add(plate("n_takoyaki", 0.44, 1.42).rz(90 * s).at(s * 1.004, 0.62, 1.09).mat("plain", (1, 1, 1), 0.7, 0, 0.35))
    for y in (-1.05, -0.35):
        p.add(*[q.at(s * 0.99, y, 2.74) for q in lantern(0.105, 0.30, "lantern_red" if y < -0.7 else "lantern_white", 10, 90 * s, 0.75, 6)])
p.add(box(w, d, 0.55).at(0, 0, 0.3).mat("planks", (0.95, 0.66, 0.44), 0.75))
curtain(p, -0.97, 0.97, -1.58, 0.18, 0.95, "#e23222", "#fff6e6", 6, 0.3)
p.add(box(2.06, 0.5, 0.07, 0.01).at(0, -1.5, 1.14).mat("hinoki", (0.98, 0.8, 0.58), 0.6))
# 店の中: 板の壁に、品書きと棚。明かりで白くとばないよう、光らせすぎない
p.add(box(1.86, 0.1, 1.12).at(0, -0.95, 1.2).mat("hinoki", (1.15, 0.86, 0.58), 0.8, 0, 0.20))
for x, sign in ((-0.62, "poster1"), (0.0, "menu"), (0.62, "poster2")):
    p.add(plate(sign, 0.40, 0.54).at(x, -1.012, 1.66).mat("plain", (1, 1, 1), 0.7, 0, 0.30))
p.add(box(1.80, 0.16, 0.035).at(0, -1.06, 1.60).mat("hinoki", (0.75, 0.5, 0.32), 0.7))
for k, c in enumerate(("#d9402a", "#f2b52a", "#5a9a3a", "#d9402a", "#f4ead2")):
    p.add(lathe([(0.036, 0), (0.038, 0.10), (0.014, 0.135), (0.012, 0.17)], 8).at(0.42 + k * 0.095, -1.07, 1.63).mat("plain", c, 0.3, 0, 0.12))
p.add(box(1.0, 0.36, 0.1, 0.01).at(-0.35, -1.5, 1.2).mat("plain", "#23262a", 0.35, 0.7))
for i in range(5):
    for j in range(2):
        # 上半分にソースがかかった、まんまるのたこ焼き
        sauce = lambda v, i=i: srgb("#6b2d10") if v.z > 1.352 + 0.012 * math.sin(v.x * 70 + i) else srgb("#e29442")
        p.add(ball(0.078, 14, 9).at(-0.74 + i * 0.19, -1.58 + j * 0.17, 1.33).mat("plain", "#d98232", 0.28, 0, 0.12).grade(sauce))
        p.add(box(0.05, 0.012, 0.004).rz(35 * (i + j) % 90).at(-0.74 + i * 0.19, -1.58 + j * 0.17, 1.408).mat("plain", "#4f8f3a", 0.8, 0, 0.1))
for k in range(2):
    p.add(box(0.36, 0.3, 0.09).at(0.62, -1.5, 1.21 + k * 0.1).mat("plain", "#fbe9c4", 0.7, 0, 0.3))
p.add(box(2.0, 0.12, 0.6).at(0, -1.62, 2.3).mat("plain", "#7a1a12", 0.6), plate("takoyaki", 1.94, 0.54).at(0, -1.69, 2.33).mat("plain", (1, 1, 1), 0.5, 0, 0.85))
n = 8
for k in range(n):
    x0, x1 = -1.08 + 2.16 * k / n, -1.08 + 2.16 * (k + 1) / n
    fn = lambda u, v, x0=x0, x1=x1: Vector((x0 + (x1 - x0) * u, -1.85 + 3.5 * v, 2.92 + 0.62 * math.sin(PI * min(1, 0.1 + v * 0.8)) ** 0.7))
    p.add(fit_normals(sheet(fn, 1, 5, thick=0.04, w=0.27, h=3.5), (0, 0, 1)).mat("fabric", ("#e23222", "#fff6e6")[k % 2], 0.85, 0, 0.3))
    p.add(upright([(x0, 0), (x1, 0), (x1, -0.16), ((x0 + x1) / 2, -0.23), (x0, -0.16)][::-1], 0.015).at(0, -1.86, 3.14).mat("fabric", ("#e23222", "#fff6e6")[k % 2], 0.9, 0, 0.35))
for s in (-1, 1):
    p.add(*[q.at(s * 0.92, -1.78, 2.35) for q in lantern(0.17, 0.48, "lantern_red", 12, 0, 0.9)])
    p.glow((s * 0.92, -1.98, 2.05), "#ff7a34", 0.6)
p.glow((0, -1.75, 2.02), "#ffb45e", 0.42).light((0, -1.9, 1.7), (1.0, 0.55, 0.22), 1.6)

# ころがるだるま
p = Prop("festival_mover", ao=0.3, ground=False)
prof = [(0, -0.70), (0.30, -0.66), (0.54, -0.50), (0.69, -0.20), (0.70, 0.08), (0.60, 0.38), (0.40, 0.60), (0.18, 0.69), (0, 0.705)]


def smooth(profile, k=3):
    """(半径, 高さ) の並びを、なめらかな曲線でこまかくする (Catmull-Rom)"""
    out = []
    q = [profile[0]] + profile + [profile[-1]]
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for i in range(k):
            t = i / k
            out.append(tuple(max(0.0, x) if n == 0 else x for n, x in enumerate(
                0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1))))
    return out + [profile[-1]]


prof = smooth(prof, 2)
b = lathe(prof, 32, False, sharp=180)
p.add(b.mat("plain", "#e01a16", 0.22, 0, 0.16))


def girth(z):
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / max(1e-6, z1 - z0)
    return 0.0


def gold(points, r=0.017):
    """胴のふくらみに沿った金の線。points = (正面からの角度, 高さ)"""
    pts = [Vector((math.sin(a) * (girth(z) + 0.004), -math.cos(a) * (girth(z) + 0.004), z)) for a, z in points]
    p.add(tube(pts, [r * (0.45 + 0.55 * math.sin(PI * (i + 0.5) / len(pts))) for i in range(len(pts))], 5).mat("plain", "#ffce4a", 0.28, 0.45, 0.25))


# 背中: 金の輪の中に巴の紋。まわりに雲のような渦と、おなかの波
gold([(PI + 0.52 * math.cos(t / 20 * 2 * PI), 0.04 + 0.34 * math.sin(t / 20 * 2 * PI)) for t in range(21)], 0.024)


def badge(u, v):
    z, a = 0.04 + 0.31 * v * math.sin(u * 2 * PI), PI + 0.47 * v * math.cos(u * 2 * PI)
    return Vector((math.sin(a) * (girth(z) + 0.010), -math.cos(a) * (girth(z) + 0.010), z))


crest = sheet(badge, 24, 3, w=1, h=1)  # 丸い絵の外を写さないよう、円の形に貼る
crest.uv = [[(0.5 + 0.47 * v * math.cos(u * 2 * PI), 0.5 + 0.47 * v * math.sin(u * 2 * PI)) for u, v in q] for q in crest.uv]
crest.sharp = 180
p.add(fit_normals(wrap(crest, "drum", (1, 1)), (0, 1, 0)).mat("plain", (1.0, 0.82, 0.42), 0.3, 0, 0.2))
for s in (-1, 1):
    for k in range(4):  # 背中の両わきに流れる線
        gold([(PI + s * (0.84 + 0.17 * k + 0.10 * math.sin(i / 7 * PI)), -0.30 + 0.07 * k + 0.60 * i / 7 * (1 - 0.16 * k)) for i in range(8)])
gold([(i / 40 * 2 * PI, -0.52 + 0.022 * math.sin(i / 40 * 2 * PI * 10)) for i in range(41)], 0.02)
gold([(i / 30 * 2 * PI, 0.565) for i in range(31)], 0.016)


def onbody(u, v):
    """顔の絵を、胴のふくらみに沿わせて貼る"""
    z = -0.44 + 0.92 * v
    r = 0
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if z0 <= z <= z1:
            r = r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    a = (u - 0.5) * 1.62
    return Vector((math.sin(a) * (r + 0.012), -math.cos(a) * (r + 0.012), z))


f = sheet(onbody, 12, 10, w=1, h=1)
f.sharp = 180
p.add(fit_normals(wrap(f, "daruma", (1, 1)), (0, -1, 0)).mat("plain", (1, 1, 1), 0.25, 0, 0.4))

# 世界の境目に渡す敷石 (となりの世界の地面との継ぎ目をかくす)
p = Prop("festival_sill", ao=0.2, ground=False)
for k in range(12):
    p.add(box(0.93, 0.62, 0.30, 0.02).at((k - 5.5) * 0.95, 0, -0.27).mat(*("granite", (0.80, 0.78, 0.74), 0.9), turn=True))

# ============================================================================
# まつりの場所ごとの、新しい主役と小物
# ============================================================================

INK, GOLD, VERM = "#1b1615", "#f0b93a", "#d8301a"
RED = ("planks", (1.0, 0.13, 0.05), 0.55)
PINE = ("hinoki", (0.80, 0.58, 0.40), 0.8)
OLD = ("hinoki", (0.46, 0.32, 0.23), 0.8)
STONE = ("granite", (0.92, 0.92, 0.88), 0.9)


def word(s, h, color="#ffffff", emit=0.5):
    """立体の文字の、見える正面だけ"""
    q = text(s, h, 0.03, color, emit)
    q.f = [g for g in q.f if newell([q.v[j] for j in g]).normalized().y < -0.5]
    q.uv = None
    return q


def tate(s, h, color, emit=0.5):
    """縦書き。上の中央が原点"""
    return [word("｜" if c == "ー" else c, h, color, emit).at(0, 0, -(k + 1) * h * 1.08) for k, c in enumerate(s)]


def paper(r, h, color="#ff6a34", emit=0.85, n=6, band=False):
    """遠くや、たくさん並べる所の軽いちょうちん。上の端が原点"""
    q = lathe([(r * 0.62, 0), (r, h * 0.5), (r * 0.62, h)], n, False, sharp=180).at(0, 0, -h - 0.03).mat("washi", color, 0.7, 0, emit)
    q.keep = q.slim = True
    out = [q]
    if band:
        out.append(cyl(r * 0.66, 0.05, 5).at(0, 0, -h - 0.05).mat("plain", INK, 0.5))
    return out


def mini(r, h, sign="lantern_red", emit=0.78):
    """絵のついた ちょうちんの、いちばん軽い形"""
    prof = [(r * 0.62, 0), (r, h * 0.5), (r * 0.62, h)]
    q = lathe(prof, 7, False, sharp=180)
    wrap(q, sign, (2 * PI * r, 2 * math.hypot(r * 0.38, h * 0.5))).mat("plain", (1, 1, 1), 0.7, 0, emit)
    q.keep = True
    return [q.rz(90).at(0, 0, -h - 0.03), cyl(r * 0.66, 0.05, 5).at(0, 0, -h - 0.06).mat("plain", INK, 0.5)]


def lattice(x0, x1, n, z, h, y, w=0.06, d=0.06):
    """縦の格子を 1 つの部品で"""
    v, f = [], []
    for k in range(n):
        x, b = x0 + (x1 - x0) * (k + 0.5) / n, len(v)
        for a, c in ((-w / 2, y + d), (-w / 2, y), (w / 2, y), (w / 2, y + d)):
            v += [(x + a, c, z), (x + a, c, z + h)]
        f += [(b, b + 2, b + 3, b + 1), (b + 2, b + 4, b + 5, b + 3), (b + 4, b + 6, b + 7, b + 5)]
    q = Part(v, f)
    q.slim = True
    return q


def hip(w, d, z0, z1, tw, td, lift=0.3, nu=6, nv=3, thick=0.16, layer="kawara", tint=(0.75, 0.80, 0.92), rib="#3b4350", emit=0.05):
    """四方へ流れる、軒の反った屋根"""
    out = []

    def edge(A, B, TA, TB, s, v):
        z = z0 + (z1 - z0) * (0.62 * v + 0.38 * v * v) + lift * abs(s) ** 3 * (1 - v) ** 2
        return Vector((s * (A + (TA - A) * v), -(B + (TB - B) * v), z))
    for k, (A, B, TA, TB) in enumerate(((w / 2, d / 2, tw / 2, td / 2), (d / 2, w / 2, td / 2, tw / 2)) * 2):
        q = sheet(lambda u, v, a=(A, B, TA, TB): edge(*a, u * 2 - 1, v), nu, nv, thick=thick, w=A * 2, h=math.hypot(B - TB, z1 - z0))
        out.append(fit_normals(q, (0, -0.4, 1)).mat(layer, tint, 0.5, 0, emit).rz(k * 90))
    for sx in (-1, 1) if rib else ():
        for sy in (-1, 1):
            pts = [(sx * q.x, sy * -q.y, q.z + 0.05) for q in (edge(w / 2, d / 2, tw / 2, td / 2, 1, i / 4) for i in range(5))]
            out.append(tube(pts, 0.10, 5).mat("plain", rib, 0.5))
    return out


def gable(w, y0, y1, z0, z1, layer="darkwood", tint=(0.8, 0.66, 0.52), thick=0.1, emit=0.0):
    """切妻の屋根。棟が X に走る"""
    ym = (y0 + y1) / 2
    return [fit_normals(sheet(lambda u, v, ya=ya: Vector(((u - 0.5) * w, ya + (ym - ya) * v, z0 + (z1 - z0) * (0.8 * v + 0.2 * v * v))), 4, 3, thick=thick, w=w, h=abs(ym - ya) * 1.2), (0, -0.4 if ya < ym else 0.4, 1)).mat(layer, tint, 0.8, 0, emit) for ya in (y0, y1)]


def stripes(p, x0, x1, y, z, h, n, c1="#e0261a", c2="#fff6ea", emit=0.2, sag=0.0):
    """紅白の幕。1 面だけ (こちら向き)"""
    w = (x1 - x0) / n
    for k in range(n):
        fn = lambda u, v, k=k: Vector((x0 + (k + u) * w, y - 0.03 * math.sin((k + u) * 2.1), z + h * v - (sag * abs(math.sin((k + u) / n * 2 * PI * 1.5)) * (1 - v))))
        p.add(fit_normals(sheet(fn, 1, 1, w=w, h=h), (0, -1, 0)).mat("fabric", (c1, c2)[k % 2], 0.9, 0, emit))


FUR = {"bear": "#b9793f", "rabbit": "#fff3ee", "cat": "#f3b25a", "panda": "#ffffff", "tanuki": "#8a6748", "pig": "#ffb3bd"}


def folk(p, x, y, z, kind, robe, turn=0, pose="stand", obi="#ffd45a", s=1.0):
    """ゆかたの どうぶつ。お客さんと、おどる人。turn = 0 で こちら (-Y) を向く"""
    fur = FUR[kind]
    sit = pose == "sit"
    q = []
    hz = 0.50 if sit else 0.78
    q.append(lathe([(0.27, 0), (0.25, 0.12), (0.17, hz - 0.12), (0.11, hz)], 7, False, sharp=80).mat("fabric", robe, 0.9, 0, 0.12))
    q.append(lathe([(0.205, hz * 0.52), (0.185, hz * 0.52 + 0.13)], 7, False).mat("plain", obi, 0.8, 0, 0.1))
    q.append(ball(0.235, 8, 6).scale(1.08, 0.95, 0.95).at(0, 0, hz + 0.18).mat("plain", fur, 0.85, 0, 0.10))
    for e in (-1, 1):
        if kind == "rabbit":
            q.append(ball(0.065, 5, 3).scale(1, 0.7, 2.9).at(e * 0.10, 0.02, hz + 0.52).mat("plain", fur, 0.85, 0, 0.10))
        elif kind == "cat":
            q.append(cyl(0.085, 0.16, 4, 0.0).at(e * 0.14, 0, hz + 0.33).mat("plain", fur, 0.85, 0, 0.10))
        else:
            q.append(ball(0.08, 5, 3).at(e * 0.18, 0.02, hz + 0.36).mat("plain", INK if kind == "panda" else fur, 0.85, 0, 0.08))
        q.append(ball(0.030, 4, 3).at(e * 0.09, -0.215, hz + 0.21).mat("plain", INK, 0.3))
        a, b = {"stand": ((e * 0.24, -0.06, hz - 0.30), (e * 0.22, -0.16, hz - 0.36)), "sit": ((e * 0.22, -0.14, hz - 0.20), (e * 0.16, -0.24, hz - 0.22)),
                "dance": ((e * 0.30, -0.05, hz + 0.02), (e * 0.30 + 0.10, -0.12, hz + 0.34)), "cheer": ((e * 0.30, 0, hz + 0.05), (e * 0.36, 0, hz + 0.38))}[pose]
        q.append(tube([(e * 0.12, 0, hz - 0.10), a, b], [0.07, 0.075, 0.05], 4).mat("fabric", robe, 0.9, 0, 0.12))
    q.append(ball(0.05, 5, 3).scale(1.3, 1, 0.9).at(0, -0.225, hz + 0.14).mat("plain", "#fff2e4" if kind != "pig" else "#ff8f9e", 0.6, 0, 0.1))
    p.add(*[k.scale(s).rz(turn).at(x, y, z) for k in q])


def trim(p, back=0.93):
    """見えない面を捨てる: 地面の近くの下向きの面と、道に背を向けた面 (back = None なら残す)"""
    for q in p.parts:
        if q.sway:
            continue
        keep = []
        for i, g in enumerate(q.f):
            v = [q.v[j] for j in g]
            n = newell(v)
            n = n.normalized() if n.length > 1e-9 else n
            if (n.z < -0.9 and sum(c.z for c in v) / len(v) < 1.5) or (back and n.y > back):
                continue
            keep.append(i)
        if q.uv:
            q.uv = [q.uv[i] for i in keep]
        q.f = [q.f[i] for i in keep]
    p.parts = [q for q in p.parts if q.f]


AVG = {"planks": (0.548, 0.524, 0.487), "hinoki": (0.433, 0.263, 0.122), "darkwood": (0.107, 0.069, 0.042), "log": (0.254, 0.175, 0.111), "granite": (0.434, 0.424, 0.403), "bamboo": (0.391, 0.271, 0.116), "washi": (0.879, 0.879, 0.879), "fabric": (0.659, 0.644, 0.632), "rope": (0.562, 0.562, 0.562), "cedarbark": (0.117, 0.065, 0.037)}


def lean(p):
    """細い棒や小さい物は、木目の絵をやめて平均の色で塗る。角の頂点を分けずに済み、データが 3 分の 1 になる"""
    for q in p.parts:
        if q.sign:
            continue
        a, b, c = sorted(max(v[k] for v in q.v) - min(v[k] for v in q.v) for k in range(3))
        thinbar = getattr(q, "slim", False) or b < 0.42 or c < 0.72
        if (thinbar or q.layer == "washi") and q.layer in AVG and not q.tint:
            q.color, q.layer = tuple(x * y for x, y in zip(q.color, AVG[q.layer])), "plain"
        if q.layer == "plain":
            q.uv = [[(0.0, 0.0)] * len(g) for g in q.f]
            if q.sharp == 70 or thinbar and (c < 0.60 or max(len(g) for g in q.f) <= 4):
                q.sharp = 180
        if a < 0.075 and b > 0.1 and len(q.v) == 8 and len(q.f) <= 6 and not getattr(q, "slim", False):  # うすい板は、広い面だけ
            big = sorted(range(len(q.f)), key=lambda i: -newell([q.v[j] for j in q.f[i]]).length)[:2]
            top = newell([q.v[j] for j in q.f[big[0]]]).length
            big = [i for i in big if newell([q.v[j] for j in q.f[i]]).length > top * 0.8]
            q._bake_uv()
            q.f, q.uv = [q.f[i] for i in big], [q.uv[i] for i in big]


ROBES = ["#2f5fb0", "#e4577e", "#f4f0e6", "#5b3f9a", "#e08a22", "#2b8f7a", "#c9342a", "#7fb6e6"]
KINDS = list(FUR)
for name, a in (("dance1", ("rabbit", ROBES[1], 0, "dance")), ("dance2", ("bear", ROBES[0], 0, "dance", "#ff6a4a")), ("dance3", ("cat", ROBES[2], 0, "dance", "#c9342a")), ("dance4", ("panda", ROBES[6], 0, "dance", "#ffffff")),
                ("cheer1", ("tanuki", ROBES[5], 0, "cheer")), ("cheer2", ("bear", "#c9342a", 0, "cheer", "#ffffff")), ("cheer3", ("rabbit", "#22366e", 0, "cheer", "#ff5a3a")),
                ("sit1", ("cat", ROBES[7], 0, "sit", "#e4577e")), ("sit2", ("pig", ROBES[3], 0, "sit")), ("sit3", ("bear", ROBES[4], 0, "sit", "#22366e"))):
    p = Prop(f"f_{name}", ao=0.5)
    folk(p, 0, 0, 0, *a)


# --- 形のちがう屋台 -----------------------------------------------------------

def booth(name, label, c1, c2, goods, w=3.4, style="gable", ink="#fff6e4", board=None):
    """木の小屋 (gable) か、とんがりテント (peak) の屋台"""
    p = Prop(name, ao=1.2)
    d, h = 2.5, 2.7
    for x in (-w / 2, w / 2):
        for y in (0, d):
            p.add(box(0.12, 0.12, h + 0.1).at(x, y, 0).mat(*(OLD if style == "gable" else PINE)))
    if style == "gable":
        p.add(*gable(w + 0.8, -0.85, d + 0.4, h + 0.02, h + 1.05, "planks", srgb(c1), 0.09, 0.10))
        p.add(tube([(-w / 2 - 0.45, d / 2 - 0.22, h + 1.08), (w / 2 + 0.45, d / 2 - 0.22, h + 1.08)], 0.1, 6).mat("plain", INK, 0.5))
        for s in (-1, 1):
            p.add(fit_normals(Part([(s * w / 2, 0, h), (s * w / 2, d, h), (s * w / 2, d / 2 - 0.2, h + 0.86)], [(0, 1, 2)]), (s, 0, 0)).mat("planks", (0.9, 0.62, 0.4), 0.8, 0, 0.1))
            p.add(box(0.05, d - 0.1, h - 0.1).at(s * w / 2, d / 2, 0.05).mat("planks", (0.80, 0.52, 0.34), 0.8, 0, 0.06))
        p.add(box(w, 0.05, h).at(0, d, 0).mat("planks", (0.9, 0.62, 0.42), 0.8, 0, 0.16))
        by, bz = -0.92, h - 0.20
        p.add(box(w * 0.92, 0.08, 0.74, 0.02).at(0, by, bz).mat("plain", board or c1, 0.6, 0, 0.12), box(w * 0.92 + 0.12, 0.05, 0.86, 0.02).at(0, by + 0.04, bz - 0.06).mat("plain", ink, 0.6, 0, 0.2))
        p.add(word(label, min(0.54, w * 0.80 / len(label)), ink, 0.65).at(0, by - 0.05, bz + 0.12))
    else:
        n = 4
        for k in range(8):  # とんがり屋根
            a0, a1 = [(j / 8 + 1 / 16 * 0) * 2 * PI + PI / 4 for j in (k, k + 1)]
            c = Vector((0, d / 2 - 0.1, h + 2.1))
            corner = lambda t: Vector((max(-1, min(1, 1.5 * math.cos(t))) * (w / 2 + 0.3), d / 2 - 0.1 + max(-1, min(1, 1.5 * math.sin(t))) * (d / 2 + 0.55), h))
            A, B = corner(a0), corner(a1)
            def fn(u, v, A=A, B=B, c=c):
                e = A.lerp(B, u)
                q = e.lerp(c, v)
                return Vector((q.x, q.y, h + (c.z - h) * v ** 1.45))
            p.add(fit_normals(sheet(fn, 1, 5, w=1.4, h=2.4), (A + B - 2 * c).xy.to_3d() + Vector((0, 0, 0.6))).mat("fabric", (c1, c2)[k % 2], 0.85, 0, 0.16))
            e0, e1 = A, B
            p.add(fit_normals(Part([e0, e1, e1 - Vector((0, 0, 0.30)), (e0 + e1) / 2 - Vector((0, 0, 0.42)), e0 - Vector((0, 0, 0.30))], [(0, 1, 2, 3, 4)]), (A + B - 2 * c).xy.to_3d()).mat("fabric", (c2, c1)[k % 2], 0.9, 0, 0.22))
        p.add(cyl(0.03, 0.8, 5).at(0, d / 2 - 0.1, h + 2.0).mat("plain", "#f2f0ea", 0.4), upright([(0, 0), (0.62, 0.17), (0, 0.34)], 0.02).at(0, d / 2 - 0.1, h + 2.42).mat("fabric", c1, 0.9, 0, 0.3), ball(0.08, 6, 5).at(0, d / 2 - 0.1, h + 2.82).mat("plain", GOLD, 0.3, 0.5, 0.2))
        for s in (-1, 1):
            q = fit_normals(sheet(lambda u, v, s=s: Vector((s * w / 2, d * u, 0.1 + (h - 0.1) * v)), 1, 1, w=d, h=h), (s, 0, 0)).mat("fabric", c2, 0.9, 0, 0.26)
            q2 = q.copy()
            q2.f, q2.uv = [tuple(reversed(g)) for g in q2.f], [list(reversed(g)) for g in q2.uv]
            p.add(q, q2.at(-s * 0.02, 0, 0))
        p.add(box(w, 0.05, h).at(0, d, 0).mat("fabric", c1, 0.9, 0, 0.22))
        p.add(box(w * 0.9, 0.08, 0.62, 0.02).at(0, -0.66, h - 0.30).mat("plain", board or "#fff6e4", 0.6, 0, 0.35), word(label, min(0.46, w * 0.78 / len(label)), ink, 0.35).at(0, -0.71, h - 0.20))
    p.add(box(w - 0.12, 0.85, 0.08, 0.01).at(0, 0.0, 0.92).mat("hinoki", (0.95, 0.78, 0.58), 0.7))
    stripes(p, -w / 2 + 0.06, w / 2 - 0.06, -0.42, 0.06, 0.86, round(w * 2), c1, c2, 0.08)
    goods(p, w)
    n = max(3, round(w))
    for k in range(n):
        bulb(p, -w / 2 + 0.4 + k * (w - 0.8) / (n - 1), -0.5, h - 0.42)
    p.light((0, -0.6, 1.9), (1.0, 0.58, 0.24), 3.4)
    return p


def g_shateki(p, w):
    toys = ["#ff7aa0", "#ffd23f", "#6fc4ee", "#8bd07a", "#ff7a3a", "#b98be0"]
    for j in range(3):
        z = 1.15 + j * 0.52
        p.add(box(w - 0.3, 0.36, 0.06).at(0, 1.75 + j * 0.16, z).mat("fabric", "#c9281e", 0.9, 0, 0.15))
        for k in range(7):
            x, c = (k - 3) * (w - 0.7) / 6.6, toys[(k * 2 + j) % 6]
            y = 1.7 + j * 0.16
            if (k + j) % 3 == 0:  # くま
                p.add(ball(0.13, 6, 4).at(x, y, z + 0.17).mat("plain", c, 0.8, 0, 0.25), ball(0.10, 6, 4).at(x, y - 0.02, z + 0.36).mat("plain", c, 0.8, 0, 0.25))
                for s in (-1, 1):
                    p.add(ball(0.045, 4, 2).at(x + s * 0.075, y, z + 0.45).mat("plain", c, 0.8, 0, 0.25))
            elif (k + j) % 3 == 1:
                p.add(box(0.24, 0.12, 0.34).at(x, y, z + 0.06).mat("plain", c, 0.5, 0, 0.25), box(0.16, 0.02, 0.12).at(x, y - 0.065, z + 0.18).mat("plain", "#ffffff", 0.5, 0, 0.3))
            else:
                p.add(lathe([(0.07, 0), (0.12, 0.10), (0.10, 0.24), (0.04, 0.32)], 6, False).at(x, y, z + 0.06).mat("plain", c, 0.3, 0, 0.25))
    for k in range(4):  # コルク銃
        x = (k - 1.5) * w / 4.4
        p.add(tube([(x, -0.42, 1.06), (x + 0.04, 0.42, 1.12)], 0.028, 6).mat("plain", "#4a4f55", 0.3, 0.7), box(0.07, 0.34, 0.12, 0.02).at(x, -0.40, 0.98).mat("darkwood", (1, 0.75, 0.5), 0.5))
    p.add(cyl(0.62, 0.08, 20).rx(90).at(w / 2 - 0.1, -0.98, 3.55).mat("plain", "#ffffff", 0.5, 0, 0.4))
    for r_, c, y in ((0.62, "#e0261a", -0.0), (0.42, "#ffffff", 0.02), (0.22, "#e0261a", 0.04)):
        p.add(cyl(r_, 0.02, 14).rx(90).at(w / 2 - 0.1, -1.05 - y, 3.55).mat("plain", c, 0.5, 0, 0.45))


def g_wanage(p, w):
    for j in range(2):
        for k in range(4):
            x, y = (k - 1.5) * 0.74, 0.15 + j * 0.95
            z = 1.0 + j * 0.42
            p.add(box(0.56, 0.5, 0.05).at(x, y, z - 0.02).mat("planks", (0.95, 0.75, 0.5), 0.7, 0, 0.1), cyl(0.045, 0.42, 6).at(x, y, z).mat("plain", ("#e0261a", "#2f7fd0", "#f2b52a", "#2b9f6a")[(k + j) % 4], 0.4, 0, 0.3))
            if (k + j) % 2:
                a = [i * PI / 5 for i in range(11)]
                p.add(tube([(x + 0.17 * math.cos(t), y + 0.17 * math.sin(t), z + 0.07) for t in a], 0.025, 4, False).mat("rope", (1.0, 0.8, 0.4), 0.7, 0, 0.3))
    p.add(box(w - 0.4, 0.8, 0.5).at(0, 1.1, 0.9).mat("fabric", "#2b7f6a", 0.9, 0, 0.12))


def g_yoyo(p, w):
    p.add(box(2.7, 0.9, 0.24, 0.05).at(0, 0, 0.96).mat("plain", "#ff7ea6", 0.4, 0, 0.1), box(2.5, 0.72, 0.02).at(0, 0, 1.19).mat("plain", "#7fd6ee", 0.05, 0, 0.35))
    r = random.Random(9)
    cs = ["#ff4a5a", "#ffd23f", "#4aa8f0", "#7ad06a", "#c07af0", "#ff9a3a"]
    for k in range(12):
        x, y = -1.1 + (k % 6) * 0.44 + r.uniform(-0.08, 0.08), -0.24 + (k // 6) * 0.36
        p.add(ball(0.125, 6, 4).at(x, y, 1.26).mat("plain", cs[(k * 5) % 6], 0.08, 0, 0.4), tube([(x - 0.07, y, 1.33), (x + 0.07, y, 1.40)], 0.012, 3, False).mat("plain", "#ffffff", 0.4, 0, 0.3))
    for k in range(5):  # 上から下げた ヨーヨー
        x = -1.3 + k * 0.65
        p.add(ball(0.17, 7, 4).at(x, 1.3, 2.05 - 0.12 * (k % 2)).mat("plain", cs[k % 6], 0.08, 0, 0.4), cyl(0.006, 0.4, 3).at(x, 1.3, 2.18).mat("plain", "#ffffff", 0.5))


def g_banana(p, w):
    p.add(box(w - 0.5, 0.5, 0.14).rx(12).at(0, 0, 1.0).mat("plain", "#fff1f5", 0.6, 0, 0.15))
    for i in range(10):
        for j in range(2):
            x, y = (i - 4.5) * 0.29, -0.14 + j * 0.26
            c = ("#5a2c16", "#ff8fb4", "#fff3df", "#7fd0e8")[(i + j) % 4]
            p.add(tube([(x, y, 1.16), (x + 0.02, y, 1.30), (x + 0.05, y, 1.42), (x + 0.03, y, 1.52)], [0.04, 0.055, 0.05, 0.02], 5, False).mat("plain", c, 0.3, 0, 0.2))
    p.add(tube([(-0.8, -0.95, 3.95), (-0.35, -1.0, 4.42), (0.2, -1.0, 4.60), (0.72, -0.95, 4.52)], [0.12, 0.25, 0.25, 0.10], 9).mat("plain", "#5a2c16", 0.2, 0, 0.12), tube([(-1.0, -0.95, 3.66), (-0.8, -0.95, 3.96)], [0.05, 0.11], 7).mat("plain", "#ffe07a", 0.4, 0, 0.3))
    for k in range(8):
        p.add(box(0.10, 0.03, 0.035).ry(k * 47).at(-0.5 + k * 0.15, -1.24, 4.36 + 0.09 * (k % 3)).mat("plain", ("#ff6f9c", "#7fe0ff", "#ffe45a")[k % 3], 0.5, 0, 0.5))


def g_corn(p, w):
    p.add(box(2.4, 0.7, 0.18, 0.02).at(-0.2, 0, 0.98).mat("plain", "#23262a", 0.5, 0.5), box(2.2, 0.5, 0.02).at(-0.2, 0, 1.16).mat("plain", "#ff5a1e", 0.6, 0, 0.7))
    for k in range(9):
        x = -1.25 + k * 0.26
        p.add(lathe([(0.03, -0.26), (0.075, -0.16), (0.08, 0.10), (0.03, 0.26)], 6, False, sharp=80).rx(82).at(x, -0.02, 1.25).mat("plain", ("#ffcf3a", "#f2b52a", "#d98a22")[k % 3], 0.4, 0, 0.22))
        p.add(cyl(0.014, 0.25, 4).rx(82).at(x, -0.27, 1.22).mat("hinoki", (1, 0.9, 0.7)))
    p.add(lathe([(0.10, 0), (0.33, 0.25), (0.34, 0.95), (0.20, 1.35), (0, 1.5)], 10, False, sharp=180).ry(-14).at(-0.6, -0.85, 3.62).mat("plain", "#ffcf3a", 0.4, 0, 0.3))
    for s in (-1, 1):
        p.add(tube([(-0.6 + s * 0.12, -0.9, 3.60), (-0.6 + s * 0.40, -0.98, 4.0), (-0.65 + s * 0.62, -0.95, 4.6)], [0.14, 0.15, 0.02], 5).mat("plain", "#5fae3a", 0.6, 0, 0.2))
    p.add(box(0.5, 0.4, 0.5).at(1.3, 0.1, 0.98).mat("planks", (0.9, 0.7, 0.45), 0.8))


booth("f_shateki", "しゃてき", "#b3241a", "#fff3dc", g_shateki, 6.0, "gable", "#ffe9b0")
booth("f_wanage", "わなげ", "#2b9f7a", "#fff8e2", g_wanage, 3.5, "peak", "#1f7a5c")
booth("f_yoyo", "ヨーヨーつり", "#ef4f86", "#ffeef4", g_yoyo, 3.6, "peak", "#c92a5e")
booth("f_banana", "チョコバナナ", "#7a3f8f", "#fff1f8", g_banana, 3.6, "gable", "#ffe6f2")
booth("f_corn", "やきもろこし", "#2f6b3a", "#fff6d8", g_corn, 3.6, "gable", "#ffe27a")


# --- どの場所でも使う物 ------------------------------------------------------------

# 道ばたの行灯。ちょうちんの列の、終わりの柱にもなる
p = Prop("f_post", ao=0.6)
p.add(box(0.30, 0.30, 0.30).mat(*STONE), box(0.13, 0.13, 4.0).at(0, 0, 0.2).mat(*OLD), box(0.10, 0.86, 0.10).at(0, 0, 3.94).mat(*OLD))
p.add(box(0.40, 0.40, 0.62).at(0, 0, 2.92).mat("washi", "#ffdf9e", 0.7, 0, 0.85), box(0.50, 0.50, 0.07).at(0, 0, 2.86).mat("plain", INK, 0.6), lathe([(0.48, 0), (0.10, 0.26), (0, 0.28)], 4, False, sharp=30).rz(45).at(0, 0, 3.54).mat("plain", INK, 0.5))
p.glow((0, 0, 3.2), "#ffb45e", 0.8)

# 山のふもとの、明かりのともった宿 (15 m)
p = Prop("f_inn", ao=1.5)
r = random.Random(31)
for x, w, fl, tone in ((-4.8, 5.4, 3, (0.62, 0.42, 0.30)), (0.7, 5.0, 2, (0.78, 0.60, 0.44)), (5.4, 4.2, 3, (0.50, 0.34, 0.28))):
    h = fl * 2.6
    p.add(box(w, 5, h).at(x, 2.5, 0).mat("darkwood", tone, 0.8))
    for f in range(fl):
        for k in range(3):
            lit = r.random() < 0.72
            p.add(box(w / 3 - 0.30, 0.06, 1.25).at(x + (k - 1) * w / 3.1, -0.02, f * 2.6 + 0.85).mat("washi", "#ffcf82" if lit else "#2a2c40", 0.7, 0, 0.75 if lit else 0.05))
        p.add(lattice(x - w / 2 + 0.1, x + w / 2 - 0.1, round(w * 1.1), f * 2.6 + 0.80, 1.35, -0.11, 0.05, 0.05).mat("plain", "#33231b", 0.8))
        p.add(fit_normals(sheet(lambda u, v, x=x, w=w, z=f * 2.6 + 2.45: Vector((x + (u - 0.5) * (w + 0.4), -0.95 + 1.0 * v, z + 0.35 * v)), 2, 1, thick=0.10, w=w, h=1), (0, -0.3, 1)).mat("kawara", (0.55, 0.60, 0.75), 0.6))
        if f == 1:
            for k in range(4):
                p.add(*[q.at(x + (k - 1.5) * w / 4.2, -0.82, f * 2.6 + 2.42) for q in paper(0.17, 0.42, "#ff7a3c", 0.9, 6, False)])
    p.add(*[q.at(x, 2.5, 0) for q in hip(w + 1.3, 6.4, h + 0.05, h + 1.9, w * 0.6, 0.3, 0.25, 2, 1, tint=(0.55, 0.60, 0.75), rib=None)])

# 奉納ちょうちんの壁 (6 m)
p = Prop("f_chouwall", ao=0.8)
for x in (-3.0, 0, 3.0):
    p.add(box(0.18, 0.18, 4.1).at(x, 0, 0).mat(*RED), box(0.26, 0.26, 0.4).at(x, 0, 0).mat("plain", INK, 0.5))
for j in range(3):
    p.add(box(6.2, 0.10, 0.10).at(0, 0, 3.86 - j * 1.0).mat(*RED))
    for k in range(9):
        p.add(*[q.at(-2.64 + k * 0.66, -0.08, 3.85 - j * 1.0) for q in (mini(0.23, 0.66, "lantern_white" if (k + j) % 3 else "lantern_red") if k % 2 == 0 else paper(0.23, 0.66, "#ffd9a0", 0.6, 8))])
p.add(*gable(6.9, -0.7, 0.7, 4.0, 4.5, "darkwood", (0.55, 0.42, 0.34), 0.08))
p.glow((-1.5, -0.4, 2.6), "#ff9a50", 2.0).glow((1.5, -0.4, 2.6), "#ff9a50", 2.0).light((0, -0.9, 2.4), (1.0, 0.52, 0.22), 4.2)


# --- 花火の見える橋 -------------------------------------------------------------

p = Prop("f_river", ao=0.4, ground=False)
for s in (-1, 1):
    p.add(box(54, 14.4, 0.1).at(s * 32.7, 0, -2.45).mat("plain", "#152a4c", 0.05, 0.25))
    for y in (-6.85, 6.85):
        p.add(box(54, 1.25, 2.9).at(s * 32.7, y, -2.85).mat("stonewall", (0.72, 0.72, 0.78), 0.9), box(54, 1.3, 0.16).at(s * 32.7, y, 0.0).mat(*STONE))
    r = random.Random(5 + s)
    for k in range(40):  # 水にうつる明かり
        x, y = s * (5.8 + 30 * r.random() ** 1.4), r.uniform(-5.6, 5.6)
        p.add(box(r.uniform(0.5, 1.7), 0.05, 0.004).at(x, y, -2.342).mat("plain", ("#ffb050", "#ff6a3a", "#ffe0a0", "#6f8cff", "#ff7ab0")[k % 5], 0.3, 0, 0.75))

p = Prop("f_bridge", ao=0.8)  # 木の橋の らんかん。行灯つき
for s in (-1, 1):
    x = s * 5.35
    p.add(box(0.5, 15.8, 0.22, 0.02).at(x, 0, 0).mat(*OLD), box(0.6, 15.8, 0.7).at(x, 0, -0.7).mat("planks", (0.42, 0.30, 0.24), 0.8))
    p.add(box(0.20, 15.6, 0.16, 0.03).at(x, 0, 1.12).mat(*OLD), box(0.09, 15.4, 0.12).at(x, 0, 0.66).mat(*OLD))
    for a in (90, -90):
        p.add(lattice(-7.6, 7.6, 30, 0.20, 0.92, -0.04, 0.09, 0.04).rz(a).at(x, 0, 0).mat("hinoki", (0.46, 0.32, 0.23), 0.8))
    for y in (-7.8, -3.9, 0, 3.9, 7.8):
        p.add(box(0.30, 0.30, 1.55, 0.02).at(x, y, 0).mat(*OLD), box(0.38, 0.38, 0.08).at(x, y, 1.55).mat("plain", INK, 0.5))
        p.add(box(0.34, 0.34, 0.52).at(x, y, 1.63).mat("washi", "#ffe0a4", 0.7, 0, 0.85), lathe([(0.36, 0), (0.06, 0.22), (0, 0.24)], 4, False, sharp=30).rz(45).at(x, y, 2.15).mat("plain", INK, 0.5))
        p.glow((x, y, 1.9), "#ffb45e", 0.7)
        p.add(cyl(0.2, 2.5, 7).at(x + s * 0.2, y, -2.9).mat("log", (0.5, 0.4, 0.34), 0.9))
    p.light((x, -4, 2.3), (1.0, 0.55, 0.24), 3.4).light((x, 4, 2.3), (1.0, 0.55, 0.24), 3.4)

# 屋形船。川を下る (x の向きに走る)
p = Prop("f_yakata", ao=0.6, ground=False)
hullf = lambda u, v: Vector(((u - 0.5) * 12, (v - 0.5) * 3.0 * (1 - abs(u - 0.5) ** 4 * 14), 0.62 * abs(v - 0.5) ** 2 * 4 * 0.9 + 1.0 * abs(u - 0.5) ** 3 * 4 - 0.35))
p.add(fit_normals(sheet(hullf, 14, 6, thick=0.08, w=12, h=3), (0, 0, 1)).mat("planks", (0.55, 0.30, 0.18), 0.6))
p.add(box(8.4, 2.3, 0.1).at(0, 0, 0.25).mat(*PINE), box(8.0, 1.9, 1.0).at(0, 0, 0.32).mat("washi", "#ffd490", 0.7, 0, 0.75))
for a in (0, 180):
    p.add(lattice(-4.0, 4.0, 16, 0.32, 1.0, -1.0, 0.08, 0.05).mat("plain", "#4a2a1c", 0.7).rz(a), box(8.1, 0.06, 0.10).at(0, -1.0, 0.72).mat("plain", "#4a2a1c", 0.7).rz(a))
p.add(fit_normals(sheet(lambda u, v: Vector(((u - 0.5) * 9.2, (v - 0.5) * 2.9, 1.34 + 0.30 * math.cos((v - 0.5) * PI))), 4, 6, thick=0.08, w=9.2, h=3), (0, 0, 1)).mat("thatch", (0.52, 0.42, 0.34), 0.9))
for s in (-1, 1):
    for k in range(11):
        p.add(*[q.at(-4.3 + k * 0.86, s * 1.42, 1.34) for q in paper(0.15, 0.36, ("#ff5a30", "#ffd9a0")[k % 2], 0.95, 6, False)])

# 花火の台船と、ふきだす花火
p = Prop("f_barge", ao=0.7, ground=False)
p.add(box(7, 3.4, 0.6, 0.08).mat("planks", (0.42, 0.30, 0.25), 0.8), box(6.8, 3.2, 0.08).at(0, 0, 0.6).mat("planks", (0.62, 0.46, 0.36), 0.8))
for k in range(12):
    x, y = -2.6 + (k % 6) * 1.04, -0.8 + (k // 6) * 1.6
    p.add(cyl(0.22, 1.2 + 0.25 * (k % 3), 7).at(x, y, 0.66).mat("plain", "#3a4356", 0.4, 0.5), cyl(0.235, 0.12, 7).at(x, y, 1.3).mat("plain", VERM, 0.5, 0, 0.2))
r = random.Random(12)
for cx, H, cs in ((-2.0, 6.5, ("#ffd070", "#fff3c0")), (0.6, 8.5, ("#ff7ab8", "#ffe0f0")), (2.8, 6.0, ("#7fe0ff", "#e6fbff"))):
    for k in range(20):
        a, v = r.uniform(0, 2 * PI), r.uniform(0.35, 1.0)
        pts = [(cx + math.cos(a) * 1.9 * v * t, math.sin(a) * 0.8 * v * t, 1.8 + H * v * (1 - (1 - t) ** 2) * (1.2 - 0.2 * t) - 0.9 * H * v * max(0, t - 0.75) ** 1.3) for t in (0, 0.3, 0.68, 1.0)]
        q = tube(pts, [0.02, 0.06, 0.055, 0.01], 3, False).mat("plain", cs[k % 2], 0.4, 0, 1.0)
        q.keep = q.slim = True
        p.add(q)
    p.glow((cx, 0, 2.6), cs[0], 2.6).glow((cx, 0, 1.8 + H * 0.7), cs[0], 3.4)

# ナイアガラ花火: 川の上に張った綱から、火の粉が滝のように落ちる (18 m)
p = Prop("f_niagara", ao=0, ground=False)
p.add(tube([(-9 + 18 * k / 10, 0, 7.6 - 1.0 * math.sin(PI * k / 10)) for k in range(11)], 0.05, 4).mat("plain", "#ffe9b0", 0.5, 0, 0.9))
for s in (-1, 1):
    p.add(tube([(s * 9, 0, -2.4), (s * 9, 0, 8.4)], 0.16, 6).mat("log", (0.5, 0.4, 0.34), 0.9))
r = random.Random(3)
for k in range(60):
    x = -8.8 + 17.6 * k / 59
    top = 7.6 - 1.0 * math.sin(PI * (x + 9) / 18)
    L = r.uniform(4.2, 8.4)
    w = r.uniform(0.05, 0.12)
    y = r.uniform(-0.3, 0.3)
    q = Part([(x - w, y, top), (x + w, y, top), (x + w * 0.4 + 0.12, y, top - L), (x - w * 0.4 + 0.12, y, top - L)], [(0, 3, 2, 1)]).mat("plain", ("#fff4c8", "#ffd070", "#ffb84a")[k % 3], 0.5, 0, 1.0)
    q.keep = True
    p.add(q)
for k in range(7):
    p.glow((-7.8 + k * 2.6, -0.4, 4.6), "#ffc860", 2.6)

# 川ぞいの さじき席と お客さん (8 m)。正面 (-Y) が川の方
p = Prop("f_seats", ao=0.9)
p.add(box(8, 3.4, 0.36).at(0, 0, 0).mat(*PINE), box(7.8, 3.2, 0.03).at(0, 0, 0.36).mat("fabric", "#c9281e", 0.95))
for x in (-3.9, -1.3, 1.3, 3.9):
    for y in (-1.6, 1.6):
        p.add(cyl(0.05, 2.7, 6).at(x, y, 0.3).mat("bamboo", (0.95, 0.85, 0.6), 0.6))
for y in (-1.6, 1.6):
    p.add(tube([(-4, y, 2.9), (4, y, 2.9)], 0.04, 5).mat("bamboo", (0.95, 0.85, 0.6), 0.6))
    for k in range(9):
        p.add(*[q.at(-3.6 + k * 0.9, y, 2.88) for q in paper(0.15, 0.36, ("#ff5a30", "#ffd9a0")[k % 2], 0.9, 6, False)])
for x in (-1.9, 0.9):
    p.add(box(0.7, 0.5, 0.22).at(x, -0.1, 0.39).mat("plain", INK, 0.3), ball(0.12, 7, 5).at(x - 0.12, -0.1, 0.68).mat("plain", "#ff5a4a", 0.4, 0, 0.2), cyl(0.06, 0.16, 7).at(x + 0.18, -0.1, 0.61).mat("plain", "#bfe8f5", 0.2, 0, 0.3))
p.light((0, -0.6, 2.4), (1.0, 0.55, 0.24), 4.0)

# --- 金魚と遊びの広場 --------------------------------------------------------------

p = Prop("f_pool", ao=1.0)
p.add(lathe([(2.35, 0), (2.35, 0.62), (2.25, 0.72), (2.05, 0.72), (2.0, 0.55)], 20, False).mat("planks", (0.35, 0.62, 0.95), 0.6, 0, 0.06), cyl(2.02, 0.03, 20).at(0, 0, 0.52).mat("plain", "#5fd0ee", 0.05, 0, 0.42))
for z in (0.12, 0.50):
    p.add(lathe([(2.38, 0), (2.38, 0.07)], 20, False).at(0, 0, z).mat("plain", GOLD, 0.4, 0.4, 0.1))
r = random.Random(8)
for k in range(18):
    a, d, c = r.uniform(0, 2 * PI), 1.8 * r.random() ** 0.5, ("#ff4a22", "#ff4a22", "#fff3ea", "#ff8a2a", "#20202a")[k % 5]
    for q in (ball(0.11, 5, 3).scale(0.6, 1.5, 0.4), upright([(-0.09, 0), (0.09, 0), (0, 0.06)], 0.012).rx(90).at(0, 0.2, 0)):
        p.add(q.rz(r.uniform(0, 360)).at(math.cos(a) * d, math.sin(a) * d, 0.565).mat("plain", c, 0.3, 0, 0.35))
for s in (-1, 1):  # 大きな金魚ちょうちんを下げる やぐら
    p.add(tube([(s * 2.6, 1.3, 0), (s * 1.9, 0.7, 5.0)], 0.10, 7).mat(*PINE), tube([(s * 2.6, -1.3 + 0.2, 0), (s * 1.9, 0.5, 5.0)], 0.10, 7).mat(*PINE))
p.add(tube([(-2.4, 0.6, 4.9), (2.4, 0.6, 4.9)], 0.11, 7).mat(*PINE))
RED2 = "#ff3f1e"
fish = lathe([(0.02, -1.25), (0.42, -1.05), (0.78, -0.55), (0.86, 0.0), (0.70, 0.55), (0.34, 1.0), (0.12, 1.2)], 14, True, sharp=180).ry(-90).scale(1, 0.85, 1).at(-0.1, 0.3, 3.35)
p.add(fish.mat("washi", RED2, 0.6, 0, 0.62).grade(lambda v: srgb("#fff0dc") if v.z < 2.98 + 0.12 * math.sin(v.x * 4) else srgb(RED2)))
for k, (dx, dz) in enumerate(((0.75, 0.95), (1.05, 0.10), (0.75, -0.85))):
    q = sheet(lambda u, v, dx=dx, dz=dz: Vector((1.0 + (dx + 0.25) * v, 0.3 + 0.18 * math.sin(u * 5 + v * 3), 3.35 + dz * v + (u - 0.5) * 0.85 * v)), 4, 3, two=True, w=1, h=1)
    p.add(q.mat("washi", "#ff6a3a", 0.6, 0, 0.6))
for s in (-1, 1):
    p.add(ball(0.24, 10, 7).at(-0.72, 0.3 + s * 0.52, 3.62).mat("plain", "#ffffff", 0.4, 0, 0.6), ball(0.13, 8, 6).at(-0.78, 0.3 + s * 0.70, 3.64).mat("plain", INK, 0.3))
    p.add(sheet(lambda u, v, s=s: Vector((-0.1 + 0.6 * u, 0.3 + s * (0.62 + 0.55 * v), 3.05 - 0.35 * v * (0.4 + u))), 2, 2, two=True, w=1, h=1).mat("washi", "#ffb06a", 0.6, 0, 0.6))
    p.add(cyl(0.01, 0.8, 3).at(s * 0.4 - 0.1, 0.45, 4.1).mat("plain", INK, 0.6))
p.glow((0, -0.7, 3.3), "#ff7a4a", 2.4).light((0, -0.6, 2.2), (1.0, 0.50, 0.26), 5.0).light((0, 0, 1.2), (0.4, 0.75, 0.9), 2.0)

# --- みこしと太鼓 -----------------------------------------------------------------

p = Prop("f_mikoshi", ao=0.8)
for s in (-1, 1):
    p.add(tube([(s * 0.75, -3.6, 1.28), (s * 0.75, 3.6, 1.28)], 0.11, 8).mat("plain", "#6a3320", 0.35), tube([(-1.9, s * 1.5, 1.42), (1.9, s * 1.5, 1.42)], 0.09, 7).mat("plain", "#6a3320", 0.35))
    for y in (-3.6, 3.6):
        p.add(cyl(0.125, 0.22, 8).rx(90).at(s * 0.75, y + 0.11, 1.28).mat("plain", GOLD, 0.3, 0.6, 0.1))
    for y in (-1.9, 1.9):  # 馬
        p.add(tube([(s * 1.15, y - 0.3, 0), (s * 1.0, y, 1.18)], 0.07, 5).mat(*PINE), tube([(s * 1.15, y + 0.3, 0), (s * 1.0, y, 1.18)], 0.07, 5).mat(*PINE))
for y in (-1.9, 1.9):
    p.add(box(2.3, 0.16, 0.14).at(0, y, 1.08).mat(*PINE))
p.add(box(2.3, 2.3, 0.22, 0.03).at(0, 0, 1.40).mat("plain", INK, 0.2), box(2.34, 2.34, 0.06).at(0, 0, 1.48).mat("plain", GOLD, 0.3, 0.6, 0.12), box(1.9, 1.9, 0.18).at(0, 0, 1.62).mat("plain", VERM, 0.35, 0, 0.08))
for a in range(4):
    p.add(lattice(-1.0, 1.0, 9, 1.80, 0.34, -1.02, 0.05, 0.05).mat("plain", VERM, 0.4, 0, 0.1).rz(a * 90), box(2.1, 0.06, 0.06).at(0, -1.02, 2.12).mat("plain", GOLD, 0.3, 0.5, 0.12).rz(a * 90))
    p.add(box(0.16, 0.16, 1.55).at(0.66, 0.66, 1.80).mat("plain", GOLD, 0.3, 0.6, 0.14).rz(a * 90))
    p.add(box(1.05, 0.03, 1.05).at(0, -0.62, 1.92).mat("plain", "#ffcf6a", 0.4, 0.3, 0.32).rz(a * 90), box(0.05, 0.04, 1.05).at(0, -0.64, 1.92).mat("plain", INK, 0.4).rz(a * 90))
    p.add(cyl(0.20, 0.03, 12).rx(90).at(0, -0.66, 2.46).mat("plain", VERM, 0.4, 0, 0.2).rz(a * 90))
    # 角から垂れる 赤いひもと 鈴
    q = Vector((1.12, -1.12, 0))
    p.add(tube([(1.18, -1.18, 3.52), (1.0, -1.0, 2.6), (1.05, -1.05, 1.62)], 0.06, 6).mat("rope", (1.0, 0.16, 0.10), 0.9, 0, 0.15).rz(a * 90), ball(0.12, 8, 6).at(1.18, -1.18, 3.36).mat("plain", GOLD, 0.25, 0.7, 0.2).rz(a * 90))
    p.add(lathe([(0.10, 0), (0.12, 0.05), (0.04, 0.34)], 7).at(1.05, -1.05, 1.36).mat("rope", (1.0, 0.16, 0.10), 0.9, 0, 0.15).rz(a * 90))
p.add(box(1.75, 1.75, 0.20).at(0, 0, 3.34).mat("plain", GOLD, 0.3, 0.6, 0.12))
p.add(*hip(2.9, 2.9, 3.50, 4.45, 0.36, 0.36, 0.34, 4, 3, 0.10, "plain", srgb("#2a2430"), GOLD, 0.02))
p.add(box(0.5, 0.5, 0.22, 0.03).at(0, 0, 4.40).mat("plain", GOLD, 0.25, 0.7, 0.15))
# 金の ほうおう
p.add(tube([(0, 0.35, 4.86), (0, 0.05, 4.92), (0, -0.22, 5.14), (0, -0.20, 5.42), (0, -0.36, 5.50)], [0.10, 0.17, 0.12, 0.07, 0.05], 8).mat("plain", GOLD, 0.25, 0.6, 0.22), cyl(0.04, 0.3, 5).at(0, 0, 4.58).mat("plain", GOLD, 0.3, 0.6))
p.add(cyl(0.05, 0.14, 5, 0.0).rx(100).at(0, -0.40, 5.50).mat("plain", "#e0261a", 0.4), upright([(-0.10, 0), (0.0, 0.22), (0.10, 0)], 0.03).rz(90).at(0, -0.22, 5.52).mat("plain", "#e0261a", 0.4, 0, 0.2))
for s in (-1, 1):
    p.add(sheet(lambda u, v, s=s: Vector((s * (0.10 + 0.95 * u), 0.05 + 0.25 * u + 0.35 * v, 4.95 + 0.75 * u - 0.28 * v * (1 + u))), 4, 2, two=True, w=1, h=1).mat("plain", GOLD, 0.3, 0.5, 0.25))
for k in range(-2, 3):
    p.add(tube([(0, 0.3, 4.9), (k * 0.14, 0.75, 5.35), (k * 0.26, 1.0, 5.95 - 0.12 * abs(k))], [0.05, 0.05, 0.09], 5).mat("plain", GOLD, 0.3, 0.5, 0.25))
p.glow((0, -1.4, 2.6), "#ffc060", 1.6).light((0, -2.6, 3.2), (1.0, 0.70, 0.34), 4.4)

# 神酒所のテント
p = Prop("f_miki", ao=1.2)
W = 7.0
for x in (-W / 2, 0, W / 2):
    for y in (0, 3.4):
        p.add(cyl(0.05, 2.9, 6).at(x, y, 0).mat("plain", "#c9ced4", 0.4, 0.5))
p.add(*gable(W + 0.5, -0.35, 3.75, 2.85, 4.05, "fabric", (0.95, 0.93, 0.90), 0.04, 0.14))
for s in (-1, 1):
    p.add(fit_normals(Part([(s * W / 2, -0.2, 2.9), (s * W / 2, 3.6, 2.9), (s * W / 2, 1.7, 3.95)], [(0, 1, 2)]), (s, 0, 0)).mat("fabric", "#f4efe6", 0.9, 0, 0.2))
stripes(p, -W / 2, W / 2, -0.32, 2.22, 0.70, 14, emit=0.22)
stripes(p, -W / 2, W / 2, 3.35, 0, 2.9, 14, emit=0.26)
p.add(box(2.7, 0.1, 0.78, 0.02).at(0, -0.46, 2.72).mat(*PINE), word("むぎちゃ", 0.44, INK, 0.0).at(0, -0.52, 2.86))
for x in (-1.9, 1.9):
    p.add(box(2.6, 0.85, 0.80).at(x, 0.5, 0).mat("fabric", "#fff8ee", 0.9, 0, 0.12))
    for k in range(5):
        p.add(lathe([(0.10, 0), (0.10, 0.26), (0.03, 0.38), (0.03, 0.5)], 7).at(x - 1.0 + k * 0.34, 0.5, 0.8).mat("plain", ("#2f6b3a", "#6a3a1c")[k % 2], 0.15, 0, 0.12))
    p.add(box(0.7, 0.5, 0.22).at(x + 0.85, 0.45, 0.8).mat("plain", VERM, 0.3, 0, 0.1), ball(0.16, 8, 6).scale(1, 1, 0.55).at(x + 0.85, 0.45, 1.10).mat("plain", "#ffffff", 0.7, 0, 0.2), ball(0.12, 8, 6).scale(1, 1, 0.55).at(x + 0.85, 0.45, 1.24).mat("plain", "#ffffff", 0.7, 0, 0.2), ball(0.07, 7, 5).at(x + 0.85, 0.45, 1.36).mat("plain", "#ff9a2a", 0.5, 0, 0.2))
for s in (-1, 1):
    p.add(*[q.at(s * (W / 2 + 0.0), -0.55, 2.8) for q in lantern(0.30, 0.80, "lantern_red", 12, 0, 0.8, 6)])
p.light((0, -0.4, 2.2), (1.0, 0.70, 0.40), 5.0)

# 大だいこの舞台
p = Prop("f_stage", ao=1.3)


def drum(p, x, y, z, r, d, tilt=0, body=VERM):
    """太鼓。皮が -Y を向く"""
    q = [lathe([(r * 0.90, 0), (r * 1.08, d * 0.3), (r * 1.08, d * 0.7), (r * 0.90, d)], 14, False, sharp=180).rx(90).at(0, d / 2, 0).mat("planks", srgb(body), 0.35, 0, 0.12, turn=True)]
    v = [(0, -d / 2 - 0.02, 0)] + [(r * 0.93 * math.sin(2 * PI * i / 16), -d / 2 - 0.01, r * 0.93 * math.cos(2 * PI * i / 16)) for i in range(16)]
    f = Part(v, [(0, 1 + (i + 1) % 16, 1 + i) for i in range(16)])
    f.uv = [[(v[i][0] / (r * 1.95) + 0.5, v[i][2] / (r * 1.95) + 0.5) for i in g] for g in f.f]
    q.append(fit_normals(wrap(f, "drum", (1, 1)), (0, -1, 0)).mat("plain", (1, 1, 1), 0.6, 0, 0.42))
    n = 12
    for i in range(n):
        a = 2 * PI * i / n
        q.append(ball(r * 0.045 + 0.016, 4, 2).at(r * 0.955 * math.sin(a), -d / 2 + 0.05, r * 0.955 * math.cos(a)).mat("plain", GOLD, 0.25, 0.6, 0.2))
    p.add(*[k.rx(-tilt).at(x, y, z) for k in q])


p.add(box(9.0, 5.0, 0.95).at(0, 1.6, 0).mat(*PINE), box(9.3, 5.3, 0.12).at(0, 1.6, 0.95).mat("planks", (0.85, 0.62, 0.42), 0.7), box(4.6, 2.4, 0.7).at(0, 2.7, 1.07).mat("planks", (0.80, 0.55, 0.36), 0.7))
stripes(p, -4.6, 4.6, -1.08, 0.05, 0.92, 18, emit=0.16)
stripes(p, -4.6, 4.6, 4.1, 1.05, 4.0, 14, "#22366e", "#f2ead8", 0.18)
drum(p, 0, 2.6, 3.35, 1.38, 1.9)
for s in (-1, 1):
    p.add(tube([(s * 1.5, 2.0, 1.8), (s * 0.9, 2.6, 2.4)], 0.13, 6).mat(*OLD), tube([(s * 1.5, 3.2, 1.8), (s * 0.9, 2.6, 2.4)], 0.13, 6).mat(*OLD))
    drum(p, s * 2.9, 0.9, 1.78, 0.52, 0.8, 24)
    drum(p, s * 1.45, 0.1, 1.62, 0.42, 0.62, 30)
    for x, y, z in ((2.9, 1.0, 1.07), (1.45, 0.2, 1.07)):
        p.add(tube([(s * x - 0.35, y + 0.3, z), (s * x + 0.35, y, z + 0.4)], 0.05, 5).mat(*OLD), tube([(s * x + 0.35, y + 0.3, z), (s * x - 0.35, y, z + 0.4)], 0.05, 5).mat(*OLD))
    p.add(cyl(0.12, 5.6, 8).at(s * 4.4, -0.7, 0).mat(*RED), cyl(0.12, 5.6, 8).at(s * 4.4, 4.1, 0).mat(*RED))
p.add(box(9.2, 0.16, 0.24).at(0, -0.7, 5.4).mat(*RED), *gable(10.4, -1.9, 5.3, 5.55, 7.3, "kawara", (0.62, 0.68, 0.82), 0.14))
p.add(box(3.9, 0.12, 0.98).at(0, -2.0, 5.42).mat("plain", "#a3201a", 0.5, 0, 0.2), word("まつりだいこ", 0.60, "#ffd45a", 0.6).at(0, -2.09, 5.64))
for k in range(9):
    p.add(*[q.at(-4.0 + k, -0.9, 5.36) for q in (mini(0.22, 0.56, ("lantern_red", "lantern_white")[k % 2]) if abs(k - 4) > 1 else [])])
p.light((-2.5, -1.4, 3.2), (1.0, 0.58, 0.28), 4.6).light((2.5, -1.4, 3.2), (1.0, 0.58, 0.28), 4.6)

# --- 神社 -----------------------------------------------------------------------

p = Prop("f_honden", ao=2.0)
p.add(box(13, 10.5, 1.7, 0.04).at(0, 5.0, 0).mat("stonewall", (0.86, 0.86, 0.90), 0.9), box(13.3, 10.8, 0.16).at(0, 5.0, 1.7).mat(*STONE))
for k in range(8):
    p.add(box(5.4, 0.42, 0.225 * (8 - k)).at(0, -0.4 - k * 0.38, 0).mat(*STONE))
for s in (-1, 1):
    p.add(box(0.5, 3.6, 0.5).rx(29).at(s * 2.95, -1.7, 0.52).mat(*STONE), box(0.62, 0.62, 1.0).at(s * 2.95, -3.5, 0).mat(*STONE))
    p.add(lattice(3.1 * s, 6.5 * s, 9, 1.86, 0.9, -0.12, 0.10, 0.10).mat("plain", VERM, 0.5, 0, 0.05), box(3.5, 0.13, 0.12).at(s * 4.8, -0.08, 2.72).mat(*RED))
z = 1.86
p.add(box(9.4, 6.4, 0.55).at(0, 5.6, z).mat("planks", (0.72, 0.5, 0.36), 0.8), box(8.2, 5.2, 3.7).at(0, 5.8, z + 0.5).mat("plain", "#f6e9cf", 0.85, 0, 0.12))
for k in range(5):  # 正面の柱と、しょうじ
    x = -4.1 + k * 2.05
    p.add(cyl(0.21, 3.8, 10).at(x, 3.1, z + 0.5).mat(*RED))
    if k < 4 and k not in (1, 2):
        p.add(box(1.5, 0.05, 2.5).at(x + 1.02, 3.12, z + 0.75).mat("washi", "#ffd998", 0.7, 0, 0.7), lattice(x + 0.3, x + 1.75, 8, z + 0.75, 2.5, 3.02, 0.05, 0.05).mat("plain", "#6a2418", 0.6))
p.add(box(3.9, 0.05, 3.0).at(0, 3.14, z + 0.6).mat("plain", "#ffbf62", 0.7, 0, 0.55), box(1.5, 0.5, 1.3).at(0, 2.95, z + 0.6).mat("plain", GOLD, 0.3, 0.5, 0.2), cyl(0.42, 0.06, 20).rx(90).at(0, 2.66, z + 2.55).mat("plain", "#fff3c8", 0.1, 0.6, 0.5))
p.add(box(8.8, 0.3, 0.34).at(0, 3.0, z + 4.1).mat(*RED), box(8.8, 0.24, 0.24).at(0, 3.0, z + 3.45).mat(*RED))
for s in (-1, 1):
    p.add(box(0.05, 4.8, 0.3).at(s * 4.14, 5.8, z + 1.6).mat(*RED), box(0.05, 4.8, 0.3).at(s * 4.14, 5.8, z + 3.2).mat(*RED))
COPPER = (0.30, 0.52, 0.46)
p.add(box(9.6, 6.6, 0.4).at(0, 5.8, z + 4.3).mat("plain", "#f1e4ca", 0.7, 0, 0.08))
p.add(*[q.at(0, 5.8, 0) for q in hip(13.2, 10.6, z + 4.6, z + 7.4, 7.2, 1.0, 0.7, 6, 3, 0.2, "planks", COPPER, "#2c4a44", 0.04)])
p.add(*[q.at(0, 5.8, 0) for q in gable(8.2, -2.0, 2.0, z + 7.0, z + 9.2, "planks", COPPER, 0.18)])
for s in (-1, 1):
    p.add(fit_normals(Part([(s * 3.8, 4.2, z + 7.2), (s * 3.8, 7.4, z + 7.2), (s * 3.8, 5.8, z + 8.95)], [(0, 1, 2)]), (s, 0, 0)).mat("plain", "#f1e4ca", 0.7, 0, 0.1))
    p.add(tube([(s * 3.9, 4.9, z + 8.5), (s * 3.9, 6.3, z + 10.4)], 0.10, 5).mat("plain", GOLD, 0.35, 0.5, 0.05), tube([(s * 3.9, 6.7, z + 8.5), (s * 3.9, 5.3, z + 10.4)], 0.10, 5).mat("plain", GOLD, 0.35, 0.5, 0.05))
p.add(box(8.4, 0.5, 0.45, 0.05).at(0, 5.8, z + 9.05).mat("plain", "#23302e", 0.5))
for k in range(5):
    p.add(lathe([(0.20, 0), (0.24, 0.45), (0.20, 0.9)], 8).rx(90).at(-2.8 + k * 1.4, 6.25, z + 9.62).mat("plain", "#5a3324", 0.6))
# 向拝: 丸くそった のき、しめなわ、鈴
kf = lambda u: 0.95 * math.exp(-((u - 0.5) * 4.4) ** 2) - 0.25 * math.exp(-((abs(u - 0.5) - 0.40) * 9) ** 2)
p.add(fit_normals(sheet(lambda u, v: Vector(((u - 0.5) * 6.4, -0.9 + 4.4 * v, z + 3.75 + kf(u) + 0.8 * v)), 12, 1, thick=0.2, w=6.4, h=4.4), (0, 0, 1)).mat("planks", COPPER, 0.7, 0, 0.04))
p.add(tube([((u - 0.5) * 6.4, -0.95, z + 3.66 + kf(u)) for u in [i / 12 for i in range(13)]], 0.13, 6).mat("plain", GOLD, 0.35, 0.5, 0.12))
for s in (-1, 1):
    p.add(box(0.36, 0.36, 3.6).at(s * 2.5, -0.5, z).mat(*RED), box(0.5, 0.5, 0.24).at(s * 2.5, -0.5, z).mat("plain", INK, 0.5))
p.add(box(5.6, 0.26, 0.34).at(0, -0.5, z + 3.2).mat(*RED))
pts = [Vector((x, -0.80, z + 3.35 - 0.45 * (1 - (x / 2.4) ** 2))) for x in [-2.4 + i * 0.4 for i in range(13)]]
p.add(tube(pts, [0.09 + 0.24 * (1 - (v.x / 2.4) ** 2) for v in pts], 9, True, 2.2).mat("rope", (1.0, 0.84, 0.5), 0.95, 0, 0.14))
for x in (-1.2, 0, 1.2):
    p.add(tube([(x, -0.35, z + 3.1), (x, -0.40, z + 1.1)], 0.07, 6).mat("rope", ((1.0, 0.2, 0.12), (1, 0.95, 0.9))[x == 0], 0.9, 0, 0.12), ball(0.22, 9, 7).at(x, -0.35, z + 2.95).mat("plain", GOLD, 0.25, 0.7, 0.2))
p.add(box(2.4, 0.9, 0.8, 0.03).at(0, 1.2, z).mat("hinoki", (0.62, 0.42, 0.30), 0.8), lattice(-1.1, 1.1, 14, z + 0.82, 0.02, 0.8, 0.05, 0.8).mat("plain", "#33231b", 0.8))
for s in (-1, 1):
    p.add(*[q.at(s * 1.7, -0.95, z + 3.1) for q in lantern(0.34, 0.95, "lantern_red", 14, 0, 0.8, 7)])
    for k in range(3):
        p.add(*[q.at(s * (3.3 + k * 0.95), 2.75, z + 3.4) for q in mini(0.24, 0.6, "lantern_white")])
    p.glow((s * 1.7, -1.3, z + 2.6), "#ff7a34", 1.2).light((s * 1.8, -1.6, z + 2.4), (1.0, 0.55, 0.26), 4.6)
p.light((0, 1.8, z + 2.6), (1.0, 0.68, 0.34), 5.0)

# 狛犬
p = Prop("f_koma", ao=0.8)
p.add(box(1.25, 1.45, 0.3, 0.03).mat(*STONE), box(0.98, 1.18, 0.95).at(0, 0, 0.3).mat(*STONE), box(1.14, 1.34, 0.16, 0.03).at(0, 0, 1.25).mat(*STONE))
k = meld([ball(0.34, 14, 10).scale(0.95, 1.2, 0.95).at(0, 0.24, 0.34), tube([(0, 0.22, 0.35), (0, 0.0, 0.70), (0, -0.10, 1.05)], [0.34, 0.31, 0.24], 12), ball(0.31, 14, 10).scale(1.05, 1, 0.95).at(0, -0.18, 1.20), ball(0.19, 12, 8).scale(1.15, 1, 0.8).at(0, -0.44, 1.10),
          tube([(0, 0.52, 0.2), (0, 0.74, 0.55), (0, 0.62, 1.0)], [0.10, 0.22, 0.05], 10)]
         + [tube([(s * 0.17, -0.12, 0.8), (s * 0.18, -0.30, 0.4), (s * 0.18, -0.34, 0.05)], [0.13, 0.10, 0.10], 9) for s in (-1, 1)] + [ball(0.12, 10, 7).scale(1, 1.4, 0.7).at(s * 0.18, -0.42, 0.07) for s in (-1, 1)]
         + [ball(0.10, 9, 6).at(s * 0.27, 0.0, 1.38) for s in (-1, 1)] + [ball(0.13, 9, 6).at(0.30 * math.cos(a), 0.02 + 0.05 * math.sin(a), 1.12 + 0.30 * math.sin(a)) for a in [i * PI / 4 for i in range(8)]], 0.026, 3, 620)
p.add(k.at(0, 0, 1.40).mat("plain", "#c9c7bd", 0.9))
for s in (-1, 1):
    p.add(ball(0.05, 7, 5).at(s * 0.12, -0.46, 2.68).mat("plain", INK, 0.4))

# 絵馬かけ
p = Prop("f_ema", ao=0.8)
for x in (-2.0, 2.0):
    p.add(box(0.15, 0.15, 2.5).at(x, 0, 0).mat(*RED))
p.add(*gable(4.9, -0.65, 0.65, 2.45, 2.95, "planks", COPPER, 0.08), box(4.0, 0.06, 1.75).at(0, 0.05, 0.62).mat("planks", (0.7, 0.5, 0.36), 0.8))
r = random.Random(3)
for j in range(4):
    p.add(box(4.1, 0.08, 0.05).at(0, -0.03, 2.22 - j * 0.44).mat(*RED))
    for k in range(10):
        c = ("#f0c890", "#e8b878", "#f6d8a8")[(k + j) % 3]
        q = [Part([(-0.14, 0, 0), (0.14, 0, 0), (0.14, 0, 0.18), (0, 0, 0.27), (-0.14, 0, 0.18)], [(0, 1, 2, 3, 4)]).mat("plain", c, 0.8, 0, 0.14), Part([(-0.05, 0, 0.05), (0.05, 0, 0.05), (0.05, 0, 0.15), (-0.05, 0, 0.15)], [(0, 1, 2, 3)]).at(0, -0.012, 0).mat("plain", ("#e0261a", "#2f5fb0", "#2b8f5a", INK)[(k * 3 + j) % 4], 0.6, 0, 0.1)]
        p.add(*[g.ry(r.uniform(-9, 9)).at(-1.8 + k * 0.4, -0.09 - 0.03 * (k % 2), 1.92 - j * 0.44) for g in q])
p.light((0, -0.8, 1.8), (1.0, 0.6, 0.3), 2.2)

# 手水舎
p = Prop("f_chozu", ao=1.0)
for x in (-1.5, 1.5):
    for y in (-1.0, 1.0):
        p.add(box(0.36, 0.36, 0.2).at(x, y, 0).mat(*STONE), box(0.18, 0.18, 2.6).at(x, y, 0.15).mat(*OLD))
p.add(*hip(4.5, 3.5, 2.75, 3.9, 2.0, 0.3, 0.3, 4, 2, 0.12, "planks", COPPER, "#2c4a44"), box(3.2, 2.2, 0.16).at(0, 0, 2.6).mat(*OLD))
p.add(box(2.4, 1.1, 0.75, 0.10).mat("granite", (0.78, 0.80, 0.80), 0.9), box(2.1, 0.8, 0.02).at(0, 0, 0.75).mat("plain", "#4fa8b8", 0.05, 0, 0.35))
p.add(tube([(-1.15, 0.4, 1.35), (-0.55, 0.12, 1.12)], 0.05, 7).mat("bamboo", (0.8, 0.95, 0.5), 0.5), tube([(-1.15, 0.4, 0), (-1.15, 0.4, 1.4)], 0.06, 7).mat("bamboo", (0.8, 0.95, 0.5), 0.5), cyl(0.02, 0.36, 5).at(-0.55, 0.12, 0.76).mat("plain", "#cfeefa", 0.1, 0, 0.5))
for k in range(4):
    p.add(tube([(-0.3 + k * 0.36, -0.62, 0.82), (-0.3 + k * 0.36, 0.22, 0.84)], 0.014, 4).mat(*PINE), cyl(0.07, 0.09, 8).at(-0.3 + k * 0.36, 0.26, 0.80).mat(*PINE))
p.add(*[q.at(0, -1.2, 2.6) for q in lantern(0.22, 0.56, "lantern_white", 10, 0, 0.8, 5)])
p.light((0, -0.6, 2.0), (1.0, 0.62, 0.32), 2.6)

# 神楽殿: 屋根つきの舞台で、きつねの舞
p = Prop("f_kagura", ao=1.5)
p.add(box(7.0, 6.0, 1.2).at(0, 2.6, 0).mat(*OLD), box(7.4, 6.4, 0.16).at(0, 2.6, 1.2).mat("planks", (0.88, 0.64, 0.44), 0.7))
for a in (0,):
    p.add(lattice(-3.6, 3.6, 25, 0.1, 1.1, -0.50, 0.12, 0.06).mat(*OLD))
for x in (-3.3, 3.3):
    for y in (-0.3, 5.5):
        p.add(box(0.24, 0.24, 3.4).at(x, y, 1.36).mat(*RED))
p.add(box(7.0, 0.05, 2.9).at(0, 5.45, 1.36).mat("plain", "#ffd98a", 0.7, 0, 0.42))
# 奥の、松の絵
p.add(tube([(-0.4, 5.38, 1.4), (0.1, 5.36, 2.2), (-0.3, 5.36, 3.0), (0.5, 5.36, 3.7)], [0.16, 0.14, 0.11, 0.06], 5).mat("plain", "#6a4026", 0.9))
for x, zz, w in ((-1.3, 2.7, 1.5), (1.1, 2.4, 1.4), (-0.8, 3.5, 1.5), (0.9, 3.45, 1.6), (0.3, 4.0, 1.2)):
    p.add(ball(0.5, 9, 5).scale(w, 0.08, 0.5).at(x, 5.36, zz).mat("plain", "#2f7a4a", 0.9, 0, 0.15))
p.add(box(7.4, 0.24, 0.3).at(0, -0.3, 4.55).mat(*RED), *[q.at(0, 2.6, 0) for q in hip(9.6, 8.6, 4.9, 7.2, 4.0, 0.4, 0.5, 4, 1, 0.16, "planks", COPPER, "#2c4a44", 0.04)], box(4.4, 0.5, 0.4).at(0, 2.6, 7.1).mat("plain", "#23302e", 0.5))
stripes(p, -3.4, 3.4, -0.45, 3.95, 0.62, 12, "#5b3f9a", "#f4ead8", 0.18)
drum(p, 2.5, 3.6, 2.15, 0.42, 0.6)
p.add(box(0.7, 0.5, 0.34).at(2.5, 3.6, 1.36).mat(*OLD))
for k in range(5):
    p.add(*[q.at(-2.8 + k * 1.4, -0.55, 4.55) for q in mini(0.22, 0.56, ("lantern_red", "lantern_white")[k % 2])])
p.light((0, 0.2, 3.6), (1.0, 0.64, 0.32), 5.2)

# --- 七夕 ------------------------------------------------------------------------

TANA = [("#ff4f7e", "#ffd0de"), ("#3f8ff0", "#cfe6ff"), ("#ffc52e", "#fff2bf"), ("#46b86a", "#d2f5d8"), ("#a062e0", "#ead6ff")]


def fukinagashi(p, x, y, z, k, L=2.6, r=0.42):
    """くす玉と、長いふきながし。z = くす玉の真ん中"""
    c1, c2 = TANA[k % 5]
    q = ball(r, 8, 5).at(x, y, z).mat("washi", c1, 0.7, 0, 0.42)
    q.keep = True
    p.add(q)
    for i in range(8):  # 花かざり
        a, b = i * PI / 4, (i % 2) * 0.7 - 0.35
        p.add(ball(r * 0.36, 4, 2).at(x + math.cos(a) * math.cos(b) * r * 0.92, y + math.sin(a) * math.cos(b) * r * 0.92, z + math.sin(b) * r * 0.92).mat("washi", (c2, "#ffffff")[i % 2], 0.7, 0, 0.45))
    p.add(lathe([(r * 0.80, 0), (r * 0.80, 0.24)], 10, False).at(x, y, z - r - 0.20).mat("washi", c2, 0.7, 0, 0.42))
    for i in range(7):
        a = i * 2 * PI / 7
        w = 0.14
        d = Vector((-math.sin(a), math.cos(a), 0))
        o = Vector((math.cos(a), math.sin(a), 0))
        def fn(u, v, a=a, d=d, o=o):
            t = 1 - v
            return Vector((x, y, z - r - 0.18 - L * t)) + o * (r * 0.78 + 0.12 * math.sin(t * 5 + a * 2)) + d * (u - 0.5) * 2 * w
        q = sheet(fn, 1, 2, two=True, w=0.2, h=L).mat("washi", (c1, c2, "#ffffff")[i % 3], 0.8, 0, 0.36)
        p.add(q.wind(lambda v: 0.26 * max(0, min(1, (z - r - v.z) / L)) ** 1.3))


for i, xs in enumerate(((0.08, 1.9, 3.6), (0.15, 2.7))):  # 道の上へ しなる、おおきな竹。根元は x = 0、道は +x の向き
    p = Prop(f"f_take{i + 1}", ao=0.8)
    H = 9.6 if i == 0 else 8.8
    pts = [Vector((-0.2 + 5.4 * t ** 2.6, 0, H * (t * 1.18 - 0.18 * t ** 3))) for t in [k / 9 for k in range(10)]]
    p.add(tube(pts, [0.13 - 0.085 * k / 9 for k in range(10)], 7).mat("plain", "#7fa845", 0.45, 0, 0.05))
    for k in range(1, 9):
        p.add(tube([pts[k] - Vector((0, 0, 0.03)), pts[k] + Vector((0, 0, 0.03))], 0.15 - 0.085 * k / 9, 7, False).mat("plain", "#d5dba0", 0.6))
    r = random.Random(60 + i)
    for k in range(4, 10):
        for j in range(3):
            c = pts[k] + Vector((r.uniform(-0.7, 0.7), r.uniform(-0.9, 0.9), r.uniform(-0.1, 0.8)))
            if c.z - 0.6 < 4.8:  # 低い葉は、走る道の上へ出さない
                c.x = min(c.x, -0.3)
            p.cross("leafA", c.x, c.y, c.z - 0.6, 1.7, 1.3, 2, r.uniform(0, 3), (0.62, 0.95, 0.45), 0.5)
    for j, x in enumerate(xs):
        t = max(0, (x + 0.2) / 5.4) ** (1 / 2.6)
        z = H * (t * 1.18 - 0.18 * t ** 3)
        # ふきながしの すそは、道の上で 4.7 m より上
        zc = z - 0.75
        L = min(2.7, zc - 0.6 - 4.85)
        p.add(cyl(0.012, 0.5, 3).at(x, 0, zc + 0.3).mat("plain", "#ffffff", 0.5))
        fukinagashi(p, x, 0, zc, j + i * 3, L, 0.46 - 0.05 * j)
        p.glow((x, -0.1, zc), TANA[(j + i * 3) % 5][0], 1.1)
    for k in range(10):  # ねもとの短冊
        z = 1.2 + 0.32 * k
        s = -1 if k % 2 else 1
        p.add(tube([(-0.2, 0, z), (-0.2 + s * 0.35, -0.2, z + 0.25)], 0.014, 3).mat("plain", "#7fa845", 0.5))
        p.add(sheet(lambda u, v, z=z, s=s: Vector((-0.2 + s * 0.35 + (u - 0.5) * 0.13, -0.22, z + 0.22 - 0.42 * (1 - v))), 1, 1, two=True, w=0.13, h=0.42).mat("washi", TANA[k % 5][k % 2], 0.8, 0, 0.35).wind(lambda v: 0.06))

# 短冊をつるす 笹の列 (6 m)
p = Prop("f_sasa", ao=0.8)
r = random.Random(77)
for s in (-1, 1):
    p.add(cyl(0.06, 2.9, 7).at(s * 2.9, 0, 0).mat("bamboo", (0.75, 0.95, 0.45), 0.5))
for z in (1.35, 2.1, 2.8):
    p.add(tube([(-3.0, 0, z), (3.0, 0, z)], 0.035, 6).mat("bamboo", (0.75, 0.95, 0.45), 0.5))
    for k in range(15):
        x, h = -2.7 + k * 0.385 + r.uniform(-0.05, 0.05), r.uniform(0.42, 0.56)
        q = sheet(lambda u, v, x=x, z=z, h=h: Vector((x + (u - 0.5) * 0.17, -0.06, z - 0.06 - h * (1 - v))), 1, 1, two=True, w=0.17, h=h).mat("washi", TANA[r.randrange(5)][r.randrange(2)], 0.8, 0, 0.36)
        p.add(q.wind(lambda v, z=z: 0.10 * max(0, z - v.z)))
for k in range(7):
    p.cross("leafA", -2.8 + k * 0.93, 0.15, 2.4, 1.5, 1.4, 2, k, (0.62, 0.95, 0.45), 0.5)
p.light((0, -1.0, 2.0), (1.0, 0.72, 0.42), 3.4)

# 願いごとを書く台と、天の川の あんどん
p = Prop("f_negai", ao=0.9)
p.add(box(4.4, 1.3, 0.10, 0.02).at(0, 0, 0.82).mat(*PINE), box(4.2, 1.15, 0.8).at(0, 0, 0.02).mat("fabric", "#22366e", 0.9, 0, 0.12))
for k in range(9):
    p.add(box(0.14, 0.36, 0.012).rz(k * 23 % 50 - 25).at(-1.8 + k * 0.44, -0.2 + 0.2 * (k % 3), 0.92).mat("washi", TANA[k % 5][k % 2], 0.8, 0, 0.3))
p.add(box(5.4, 0.16, 1.7, 0.03).at(0, 1.25, 1.35).mat("washi", "#24449a", 0.7, 0, 0.55), box(5.6, 0.12, 0.12).at(0, 1.25, 1.27).mat(*OLD), box(5.6, 0.12, 0.12).at(0, 1.25, 3.05).mat(*OLD))
r = random.Random(4)
for k in range(46):
    x = r.uniform(-2.5, 2.5)
    p.add(cyl(r.choice((0.025, 0.035, 0.055)), 0.01, 5).rx(90).at(x, 1.155, 2.2 + 0.18 * x + r.gauss(0, 0.22)).mat("plain", r.choice(("#ffffff", "#ffe98a", "#9fe0ff")), 0.5, 0, 0.95))
p.add(word("ねがいごと", 0.44, "#fff2bf", 0.8).at(-0.9, 1.14, 2.54))
for x in (-2.7, 2.7):
    p.add(box(0.16, 0.16, 3.2).at(x, 1.25, 0).mat(*OLD))
p.glow((0, 0.9, 2.2), "#6f8cff", 2.2).light((0, -0.2, 2.4), (0.85, 0.75, 0.75), 3.6)

# --- 風りんの回廊 -----------------------------------------------------------------

GLASS = ["#7fd8f5", "#ff9ab8", "#ffe28a", "#9fe8b0", "#c9a8ff", "#ffffff"]


def furin(p, x, y, z, k, s=1.0):
    """風りん。つり元が (x, y, z)。短冊まで 0.62 m"""
    c = GLASS[k % 6]
    q = [lathe([(0.12, 0), (0.125, 0.09), (0.0, 0.215)], 6, False, sharp=180).at(0, 0, -0.27).mat("plain", c, 0.06, 0, 0.30), cyl(0.007, 0.32, 3).at(0, 0, -0.36).mat("plain", "#ffffff", 0.5, 0, 0.3)]
    q.append(sheet(lambda u, v: Vector(((u - 0.5) * 0.10, 0, -0.62 + 0.27 * v)), 1, 1, two=True).mat("washi", (c, "#ffffff")[k % 2], 0.8, 0, 0.22))
    p.add(*[g.scale(s).wind(lambda v: -v.z * 0.30, False).at(x, y, z) for g in q])


# 道をまたぐ木の門。下の端 (短冊) まで 4.75 m
p = Prop("f_furin", ao=0.9)
for s in (-1, 1):
    for y in (-0.9, 0.9):
        p.add(box(0.22, 0.22, 5.7).at(s * 4.85, y, 0).mat(*OLD), box(0.40, 0.40, 0.24).at(s * 4.85, y, 0).mat(*STONE))
    p.add(box(0.14, 2.0, 0.16).at(s * 4.85, 0, 3.3).mat(*OLD), box(0.14, 2.4, 0.18).at(s * 4.85, 0, 5.5).mat(*OLD))
for y in (-0.9, 0.9):
    p.add(box(10.6, 0.18, 0.28).at(0, y, 5.66).mat(*OLD))
for k in range(12):
    p.add(box(0.10, 2.6, 0.14).at(-5.06 + k * 0.92, 0, 5.94).mat(*OLD))
for y in (-0.55, 0, 0.55):
    p.add(tube([(-4.8, y, 5.48), (4.8, y, 5.48)], 0.03, 4).mat("bamboo", (0.9, 0.8, 0.55), 0.6))
    for k in range(13):
        furin(p, -4.38 + k * 0.73, y, 5.47, k + round(y * 4) + 7, 1.12)
p.light((0, 0, 5.0), (0.70, 0.78, 0.80), 4.0)
for x in (-3, 0, 3):
    p.glow((x, -0.6, 5.2), "#3f6f9a", 0.8)

# 道ばたの 風りんの棚 (4.5 m)
p = Prop("f_furinwall", ao=0.8)
for x in (-2.2, 0, 2.2):
    p.add(box(0.14, 0.14, 3.0).at(x, 0, 0).mat(*OLD))
p.add(box(4.9, 0.7, 0.10).at(0, 0, 3.0).mat("planks", (0.55, 0.40, 0.30), 0.8), box(4.4, 0.16, 0.42).at(0, 0, 0.1).mat("planks", (0.62, 0.45, 0.34), 0.8))
for j in range(3):
    p.add(tube([(-2.2, -0.08, 2.86 - j * 0.80), (2.2, -0.08, 2.86 - j * 0.80)], 0.03, 5).mat("bamboo", (0.9, 0.8, 0.55), 0.6))
    for k in range(11):
        furin(p, -1.98 + k * 0.396, -0.10, 2.85 - j * 0.80, k * 2 + j * 3, 1.05)
p.light((0, -0.9, 1.9), (0.85, 0.80, 0.72), 3.0)
p.glow((-1.0, -0.4, 1.9), "#9fd8ff", 1.2).glow((1.1, -0.4, 1.9), "#ffb0c8", 1.2)

# 風りんを作る ガラスの工房
p = Prop("f_glass", ao=1.5)
p.add(box(7.2, 5, 3.4).at(0, 3.4, 0).mat("darkwood", (0.66, 0.46, 0.34), 0.8), box(6.4, 0.1, 2.5).at(0, 0.88, 0.4).mat("washi", "#ffcf88", 0.7, 0, 0.55))
p.add(lattice(-3.2, 3.2, 12, 0.4, 2.5, 0.72, 0.08, 0.06).mat("plain", "#33231b", 0.7), box(7.4, 0.3, 0.26).at(0, 0.75, 2.95).mat(*OLD))
p.add(*[q.at(0, 3.4, 0) for q in gable(8.4, -3.9, 3.4, 3.3, 6.0, "kawara", (0.60, 0.66, 0.84), 0.16)])
for s in (-1, 1):
    p.add(fit_normals(Part([(s * 3.6, 0.9, 3.4), (s * 3.6, 5.9, 3.4), (s * 3.6, 3.2, 5.5)], [(0, 1, 2)]), (s, 0, 0)).mat("darkwood", (0.66, 0.46, 0.34), 0.8))
p.add(box(4.3, 0.12, 0.92, 0.03).at(0, -0.62, 3.25).mat("plain", "#1f4f7a", 0.5, 0, 0.2), word("ふうりんや", 0.62, "#e6fbff", 0.7).at(0, -0.70, 3.40))
p.add(box(5.6, 0.9, 0.85).at(0, 0.1, 0).mat(*PINE))
for k in range(10):
    p.add(lathe([(0.15, 0), (0.17, 0.10), (0.12, 0.24), (0, 0.30)], 9, False, sharp=180).at(-2.4 + k * 0.53, 0.0, 0.86).mat("plain", GLASS[k % 6], 0.05, 0, 0.55))
for k in range(9):
    furin(p, -2.8 + k * 0.7, -0.45, 3.1, k, 1.3)
p.add(cyl(0.45, 5.0, 10, 0.36).at(2.4, 5.0, 2.6).mat("brick", (0.8, 0.6, 0.5), 0.9), box(1.2, 1.2, 0.2).at(2.4, 5.0, 7.5).mat("brick", (0.7, 0.5, 0.45), 0.9))
p.light((0, -0.8, 2.2), (1.0, 0.70, 0.42), 4.6)

# あさがおの鉢だな
p = Prop("f_asagao", ao=0.7)
for j in range(3):
    p.add(box(3.2, 0.42, 0.07).at(0, j * 0.42, 0.25 + j * 0.42).mat(*PINE))
    for k in range(6):
        x = -1.3 + k * 0.52
        p.add(cyl(0.12, 0.22, 6, 0.16).at(x, j * 0.42, 0.32 + j * 0.42).mat("plain", ("#b8562e", "#3f6f9a")[(k + j) % 2], 0.7))
        p.cross("broadleaf", x, j * 0.42, 0.45 + j * 0.42, 0.62, 0.72, 2, k + j, (0.75, 1.05, 0.7), 0.3)
        p.add(lathe([(0.0, 0), (0.05, 0.04), (0.13, 0.09)], 7, False).rx(62).at(x + 0.05, j * 0.42 - 0.2, 0.86 + j * 0.42).mat("plain", ("#5a6af0", "#e04f9a", "#9a5ae0")[(k + j) % 3], 0.7, 0, 0.35))
for s in (-1, 1):
    p.add(box(0.07, 1.3, 1.1).at(s * 1.6, 0.42, 0).mat(*PINE))

# --- ちょうちんの塔 (山車) ------------------------------------------------------------


def cartwheel(r, w):
    out = [cyl(r, w, 11).ry(90).at(-w / 2, 0, 0).mat("plain", INK, 0.5), cyl(r * 0.8, w + 0.03, 11).ry(90).at(-w / 2 - 0.015, 0, 0).mat("plain", "#7a3422", 0.6)]
    for k in range(3):
        out.append(box(w + 0.07, 0.10, r * 1.6).at(0, 0, -r * 0.8).mat("plain", "#d9794a", 0.6).rx(k * 60))
    for q in out:
        q.slim = True
    return out + [cyl(r * 0.26, w * 1.5, 6).ry(90).at(-w * 0.75, 0, 0).mat("plain", GOLD, 0.35, 0.5, 0.1)]


p = Prop("f_dashi", ao=1.4)
for s in (-1, 1):
    for y in (-1.3, 1.3):
        p.add(*[q.at(s * 1.75, y, 0.72) for q in cartwheel(0.72, 0.24)])
p.add(box(3.2, 4.2, 0.36, 0.03).at(0, 0, 0.75).mat("plain", "#5a2418", 0.5), box(3.6, 4.6, 0.12).at(0, 0, 2.75).mat("plain", INK, 0.3), box(3.64, 4.64, 0.05).at(0, 0, 2.80).mat("plain", GOLD, 0.3, 0.5, 0.15))
for a, (A, B) in enumerate(((3.0, 4.0), (4.0, 3.0)) * 2):
    p.add(box(A, 0.05, 1.6).at(0, -B / 2, 1.12).mat("fabric", "#b3201c", 0.9, 0, 0.14).rz(a * 90), box(A, 0.07, 0.12).at(0, -B / 2 - 0.02, 1.2).mat("plain", GOLD, 0.4, 0.4, 0.2).rz(a * 90), box(A, 0.07, 0.12).at(0, -B / 2 - 0.02, 2.5).mat("plain", GOLD, 0.4, 0.4, 0.2).rz(a * 90))
    p.add(cyl(0.48, 0.03, 18).rx(90).at(0, -B / 2 - 0.03, 1.9).mat("plain", "#fff0cf", 0.6, 0, 0.4).rz(a * 90), word("祭", 0.66, "#b3201c", 0.1).at(0, -B / 2 - 0.08, 1.60).rz(a * 90))
    p.add(lattice(-A / 2, A / 2, round(A * 3), 2.86, 0.45, -B / 2 - 0.1, 0.06, 0.05).mat("plain", VERM, 0.4, 0, 0.1).rz(a * 90), box(A + 0.3, 0.08, 0.08).at(0, -B / 2 - 0.1, 3.28).mat("plain", VERM, 0.4, 0, 0.1).rz(a * 90))
z = 3.3
for j in range(7):  # ちょうちんの山。上へ細くなる
    n = 7 - j
    w = 0.52 * n
    p.add(box(w + 0.2, w + 0.2, 0.08).at(0, 0, z + 0.86).mat(*OLD))
    for a in (0, 1, 3):
        for k in range(n):
            x = (k - (n - 1) / 2) * 0.52
            if k == n - 1 and n > 1:
                continue
            c = ("#ff5a2e", "#ffdca4")[(k + j) % 2]
            p.add(*[q.at(x, -(n - 1) / 2 * 0.52, z + 0.88).rz(a * 90) for q in paper(0.255, 0.76, c, 0.9, 6)])
        if n == 1:
            break
    p.glow((0, -w / 2, z + 0.5), "#ff8a40", 0.7 + 0.24 * n)
    z += 0.88
p.add(cyl(0.05, 1.5, 5).at(0, 0, z).mat("plain", GOLD, 0.3, 0.6), box(0.7, 0.7, 0.06).at(0, 0, z + 0.2).mat("plain", GOLD, 0.3, 0.6, 0.2), box(0.34, 0.03, 0.8).at(0, 0, z + 0.6).mat("washi", "#ffffff", 0.7, 0, 0.6))
for s in (-1, 1):
    p.add(tube([(s * 0.5, -2.2, 0.9), (s * 0.7, -3.4, 0.6), (s * 0.7, -4.6, 0.25)], 0.05, 5).mat("rope", (1.0, 0.9, 0.7), 0.9, 0, 0.1))
p.light((0, -2.6, 4.2), (1.0, 0.52, 0.22), 6.0).light((0, -2.4, 1.6), (1.0, 0.52, 0.22), 3.4)

# 大きな紙の あかり: 波にのる 竜 (ねぶた)
p = Prop("f_nebuta", ao=1.3)
p.add(box(3.4, 7.6, 0.4).at(0, 0, 0.7).mat("plain", "#33231b", 0.6), box(3.8, 8.0, 0.9).at(0, 0, 1.1).mat("washi", "#ffe6b0", 0.7, 0, 0.5))
for s in (-1, 1):
    for y in (-2.6, 0, 2.6):
        p.add(*[q.at(s * 1.75, y, 0.55) for q in cartwheel(0.55, 0.2)])
    for k in range(4):  # 台の、波の絵
        a = [i * PI / 4 for i in range(5)]
        for r_, c in ((0.72, "#1f5fb0"), (0.46, "#7fc4f0")):
            p.add(tube([(s * 1.92, -2.9 + k * 1.93 + math.cos(t) * r_, 1.2 + math.sin(t) * r_ * 0.95) for t in a], 0.05, 4, False).mat("plain", c, 0.6, 0, 0.4))
p.add(box(3.9, 8.1, 0.10).at(0, 0, 1.98).mat("plain", VERM, 0.4, 0, 0.12))
body = [(0.2, 3.4, 2.4), (0.9, 2.6, 3.9), (0.1, 1.5, 4.7), (-0.9, 0.5, 3.6), (-0.4, -0.6, 2.8), (0.8, -1.2, 3.6), (0.7, -1.7, 5.0), (0.0, -2.0, 5.9), (-0.1, -2.8, 6.0)]
def spline(P, k):
    q = [Vector(P[0])] + [Vector(a) for a in P] + [Vector(P[-1])]
    out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        out += [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in [i / k for i in range(k)]]
    return out + [q[-1]]
pts = spline(body, 4)
rad = [0.12 + 0.50 * math.sin(PI * min(1, 0.08 + i / len(pts) * 0.75)) ** 0.7 for i in range(len(pts))]
q = tube(pts, rad, 10).mat("washi", "#35b56a", 0.7, 0, 0.55)
q.sharp = 180
q.keep = True
tip = {}
p.add(q.grade(lambda v: srgb("#2fae68") if (int(v.y * 5) + int(v.z * 5)) % 2 else srgb("#74d98a")))
for i in range(2, len(pts) - 2, 2):  # 背びれ
    d = (pts[i + 1] - pts[i - 1]).normalized()
    up = (Vector((0, 0.5, 1)) - d * d.dot(Vector((0, 0.5, 1)))).normalized()
    a = pts[i] + up * rad[i] * 0.9
    p.add(Part([a - d * 0.24, a + d * 0.24, a + up * 0.55 + d * 0.0, a - d * 0.24, a + d * 0.24, a + up * 0.55], [(0, 1, 2), (5, 4, 3)]).mat("washi", "#ff9a2a", 0.7, 0, 0.65))
h = Vector((-0.1, -3.0, 6.0))  # 頭
p.add(ball(0.72, 12, 8).scale(1.0, 1.05, 0.85).at(*h).mat("washi", "#35b56a", 0.7, 0, 0.55), ball(0.55, 12, 7).scale(1.05, 1.4, 0.55).at(h.x, h.y - 0.75, h.z + 0.02).mat("washi", "#74d98a", 0.7, 0, 0.55), ball(0.48, 10, 6).scale(1.0, 1.35, 0.35).at(h.x, h.y - 0.66, h.z - 0.42).mat("washi", "#ffe6b0", 0.7, 0, 0.55))
p.add(ball(0.42, 9, 5).scale(1.0, 1.3, 0.22).at(h.x, h.y - 0.72, h.z - 0.24).mat("plain", "#c9201c", 0.6, 0, 0.4))
for s in (-1, 1):
    p.add(ball(0.21, 9, 6).at(h.x + s * 0.38, h.y - 0.42, h.z + 0.46).mat("washi", "#ffffff", 0.6, 0, 0.75), ball(0.10, 7, 5).at(h.x + s * 0.42, h.y - 0.60, h.z + 0.48).mat("plain", INK, 0.4), tube([(h.x + s * 0.20, h.y - 0.44, h.z + 0.72), (h.x + s * 0.58, h.y - 0.46, h.z + 0.80)], 0.07, 5).mat("washi", "#ff9a2a", 0.7, 0, 0.6))
    p.add(tube([(h.x + s * 0.30, h.y + 0.2, h.z + 0.5), (h.x + s * 0.52, h.y + 0.7, h.z + 1.15), (h.x + s * 0.46, h.y + 1.05, h.z + 1.75)], [0.13, 0.10, 0.03], 6).mat("washi", "#ffd45a", 0.7, 0, 0.6))
    p.add(tube([(h.x + s * 0.40, h.y - 1.2, h.z), (h.x + s * 1.0, h.y - 1.35, h.z + 0.25), (h.x + s * 1.5, h.y - 0.9, h.z - 0.2)], [0.05, 0.04, 0.012], 5).mat("washi", "#ffd45a", 0.7, 0, 0.7))
    p.add(ball(0.09, 6, 4).at(h.x + s * 0.2, h.y - 1.42, h.z + 0.14).mat("washi", "#2a8f52", 0.7, 0, 0.5))
    for k in range(4):
        p.add(cyl(0.07, 0.17, 3, 0.0).rx(180).at(h.x + s * (0.42 - 0.02 * k), h.y - 1.15 + k * 0.2, h.z - 0.12).mat("washi", "#ffffff", 0.6, 0, 0.7))
    for k in range(4):  # たてがみ
        p.add(tube([(h.x + s * 0.5, h.y + 0.3, h.z + 0.3 - 0.22 * k), (h.x + s * (1.0 + 0.1 * k), h.y + 0.75, h.z + 0.55 - 0.32 * k)], [0.17, 0.02], 5).mat("washi", ("#ff5a2e", "#ff9a2a")[k % 2], 0.7, 0, 0.65))
for x, y, s_ in ((-1.1, 1.9, 1.0), (1.2, 0.7, 0.85), (-1.2, -1.6, 0.9), (1.25, -2.7, 1.0), (0.3, 2.9, 0.8)):  # 波
    a = [i * 0.62 for i in range(8)]
    p.add(tube([(x + s_ * (0.75 - 0.10 * t) * math.cos(t), y, 2.55 + s_ * (0.80 - 0.09 * t) * math.sin(t)) for t in a], [0.30 * s_ * (1 - 0.10 * i) for i in range(8)], 5).mat("washi", "#3f8ff0", 0.7, 0, 0.55))
    for k in range(4):
        p.add(ball(0.13 * s_, 5, 3).at(x + s_ * 0.8 * math.cos(1.2 + k * 0.4), y - 0.25, 2.62 + s_ * 0.98 * math.sin(1.2 + k * 0.4)).mat("washi", "#ffffff", 0.7, 0, 0.7))
p.add(ball(0.42, 12, 8).at(0.9, -3.0, 4.3).mat("washi", "#ff5a4a", 0.6, 0, 0.8))
p.glow((0, -1.4, 4.2), "#7fe09a", 3.0).glow((0.9, -3.4, 4.3), "#ff7a5a", 1.6).light((0, -4.6, 4.0), (0.75, 0.85, 0.55), 5.0).light((-2.6, -1, 3), (0.85, 0.75, 0.45), 4.4).light((2.6, -1, 3), (0.85, 0.75, 0.45), 4.4)

# --- 灯ろう流しの池 ---------------------------------------------------------------

p = Prop("f_pond", ao=0.4, ground=False)
for s in (-1, 1):
    p.add(box(40, 21.2, 0.1).at(s * 25.7, 0, -0.85).mat("plain", "#13284a", 0.05, 0.25))
    for y in (-10.6, 10.6):
        p.add(box(40, 1.25, 1.25).at(s * 25.7, y, -1.2).mat("stonewall", (0.72, 0.74, 0.80), 0.9))
    p.add(box(0.7, 21.2, 1.25).at(s * 5.5, 0, -1.14).mat("stonewall", (0.80, 0.80, 0.84), 0.9))
    for k in range(9):
        p.add(cyl(0.10, 0.75, 5).at(s * 5.55, -9.6 + k * 2.4, 0.1).mat(*OLD))
    for z in (0.36, 0.70):
        for y0, y1 in ((-9.8, -2.4), (0, 9.8)) if s < 0 else ((-9.8, 9.8),):  # 左は、朱の橋の入り口をあける
            p.add(tube([(s * 5.55, y0, z), (s * 5.55, y1, z)], 0.035, 5).mat("rope", (0.9, 0.75, 0.5), 0.9))
    r = random.Random(21 + s)
    for k in range(18):  # はすの葉
        x, y, w = s * r.uniform(6.6, 20), r.choice((-1, 1)) * r.uniform(5.2, 9.4), r.uniform(0.3, 0.62)
        p.add(Part([(w * math.sin(i), -w * math.cos(i), 0) for i in [j * 0.9 for j in range(7)]], [tuple(range(7))]).at(x, y, -0.725).mat("plain", ("#2f6b4a", "#3f8258")[k % 2], 0.6))
        if k % 4 == 0:
            for q in range(5):
                p.add(cyl(0.10, 0.34, 4, 0.0).rx(-32).at(0, 0.06, 0.0).rz(q * 72).at(x, y, -0.70).mat("plain", "#ff9ac0", 0.6, 0, 0.35))
    for k in range(22):  # 水にうつる明かり
        p.add(box(0.05, r.uniform(0.4, 1.3), 0.004).at(s * (6.2 + 22 * r.random() ** 1.3), r.uniform(-8.5, 8.5), -0.742).mat("plain", ("#ffb050", "#ffd890", "#6f8cff")[k % 3], 0.3, 0, 0.6))

for i, cs in enumerate((("#ffb95a", "#ff9a3c", "#ffd48a"), ("#ffa84e", "#ff7f5a", "#ffd48a"))):  # 水にうかぶ灯ろうの むれ (8 m 四方)
    p = Prop(f"f_floats{i + 1}", ao=0.3, ground=False)
    r = random.Random(50 + i)
    for k in range(20):
        a, d = k * 2.4, 0.95 * k ** 0.5
        x, y, t = math.cos(a) * d + r.uniform(-0.2, 0.2), math.sin(a) * d + r.uniform(-0.2, 0.2), r.uniform(0, 90)
        big = 1.25 if k % 5 == 0 else 1.0
        b = box(0.34 * big, 0.34 * big, 0.44 * big).at(0, 0, 0.05).mat("washi", cs[k % 3], 0.7, 0, 0.62)
        b.keep = True
        p.add(b.rz(t).at(x, y, 0), box(0.5 * big, 0.5 * big, 0.06).rz(t).at(x, y, 0).mat(*PINE), box(0.38 * big, 0.38 * big, 0.04).at(0, 0, 0.48 * big).rz(t).at(x, y, 0).mat("plain", "#6a4026", 0.7))
        if k % 2 == 0:
            p.glow((x, y, 0.28), cs[k % 3], 0.85)

# 池の中の、六角の あずまや
p = Prop("f_ukimido", ao=1.2)
p.add(cyl(3.1, 0.3, 6).at(0, 0, 0.7).mat("planks", (0.72, 0.50, 0.36), 0.8))
for k in range(6):
    a = k * PI / 3
    p.add(cyl(0.16, 1.9, 7).at(2.5 * math.sin(a), -2.5 * math.cos(a), -1.1).mat("log", (0.5, 0.4, 0.34), 0.9), cyl(0.13, 2.9, 8).at(2.35 * math.sin(a), -2.35 * math.cos(a), 1.0).mat(*RED))
    if k != 3:
        p.add(*[q.rz(k * 60 + 30) for q in (lattice(-1.3, 1.3, 7, 1.0, 0.62, -2.42, 0.07, 0.05).mat("plain", VERM, 0.5, 0, 0.08), box(2.7, 0.09, 0.09).at(0, -2.4, 1.6).mat(*RED))])
    p.add(*[q.at(3.0 * math.sin(a), -3.0 * math.cos(a), 3.85) for q in paper(0.24, 0.6, "#ff6a34", 0.9, 8)])
    p.glow((3.0 * math.sin(a), -3.0 * math.cos(a), 3.5), "#ff8a40", 0.9)
rf = lathe([(3.9, 0.06), (3.8, 0.16), (2.6, 0.75), (1.2, 1.75), (0.15, 2.9)], 6, False, sharp=20).at(0, 0, 3.7)
p.add(rf.mat("kawara", (0.62, 0.68, 0.84), 0.6), cyl(3.7, 0.12, 6).at(0, 0, 3.68).mat(*OLD), lathe([(0.2, 0), (0.28, 0.2), (0.10, 0.4), (0.20, 0.65), (0, 1.0)], 8, False).at(0, 0, 6.5).mat("plain", GOLD, 0.3, 0.6, 0.15))
p.add(cyl(0.9, 0.06, 6).at(0, 0, 1.55).mat(*PINE), cyl(0.12, 0.6, 6).at(0, 0, 1.0).mat(*PINE))
p.light((0, 0, 3.0), (1.0, 0.58, 0.26), 5.0)

# 池へ のびる、丸くそった朱の橋 (長手が Y、12 m)
p = Prop("f_taiko", ao=0.8)
arc = lambda t: Vector((0, -6 + 12 * t, 0.05 + 1.7 * math.sin(PI * t)))
p.add(fit_normals(sheet(lambda u, v: arc(v) + Vector(((u - 0.5) * 2.2, 0, 0)), 1, 12, thick=0.26, w=2.2, h=13), (0, 0, 1)).mat("planks", (1.0, 0.16, 0.06), 0.5, 0, 0.08))
for s in (-1, 1):
    for z in (0.45, 0.88):
        p.add(tube([arc(k / 12) + Vector((s * 1.05, 0, z)) for k in range(0, 13, 2)], 0.06, 5).mat(*RED, 0.0, 0.08))
    for k in range(7):
        c = arc((k + 0.5) / 7)
        p.add(box(0.14, 0.14, 1.0).at(c.x + s * 1.05, c.y, c.z - 0.05).mat(*RED), ball(0.10, 6, 4).at(c.x + s * 1.05, c.y, c.z + 1.0).mat("plain", GOLD, 0.3, 0.6, 0.1))
    for t in (0.3, 0.7):
        c = arc(t)
        p.add(cyl(0.15, c.z + 1.1, 7).at(s * 0.85, c.y, -1.2).mat(*RED))

# やなぎ
p = Prop("f_willow", ao=1.2)
p.add(tube([(0, 0, -0.2), (0.15, 0, 1.6), (-0.1, 0.1, 3.2), (0.1, 0, 4.4)], [0.32, 0.24, 0.20, 0.10], 8).mat("cedarbark", (0.8, 0.72, 0.64), 0.95))
r = random.Random(14)
for k in range(9):
    a = k * 0.698
    tipv = Vector((math.cos(a) * 1.9, math.sin(a) * 1.9, 4.6 + 0.3 * (k % 2)))
    p.add(tube([(0, 0, 3.4 + 0.1 * k), tuple(tipv)], [0.08, 0.03], 4).mat("cedarbark", (0.8, 0.72, 0.64), 0.95))
    for j in range(3):
        c = tipv * (0.55 + 0.25 * j) + Vector((0, 0, 5.4 * (0.45 - 0.25 * j)))
        w = Vector((-math.sin(a), math.cos(a), 0)) * 0.95
        p.card("cedarbranch", [c - w - Vector((0, 0, 3.2)), c + w - Vector((0, 0, 3.2)), c + w + Vector((0, 0, 0.4)), c - w + Vector((0, 0, 0.4))], lambda v: Vector((v.x, v.y, 2.0)), (0.62, 0.95, 0.42), (1, 1, 0.1, 0.1))

# --- 盆おどりの広場 ---------------------------------------------------------------

p = Prop("f_bigyagura", ao=1.8)
for x in (-2.2, 2.2):
    for y in (-2.2, 2.2):
        p.add(box(0.26, 0.26, 8.0).at(x, y, 0).mat(*PINE))
for z, w in ((2.6, 5.6), (5.0, 5.2)):
    p.add(box(w, w, 0.2).at(0, 0, z).mat("planks", (0.92, 0.70, 0.50), 0.8))
for a in (0, 1, 3):  # うしろは見えない
    q = Prop("tmp", ao=0)
    stripes(q, -2.7, 2.7, -2.78, 1.55, 1.05, 12, emit=0.24, sag=0.2)
    stripes(q, -2.5, 2.5, -2.6, 4.2, 0.80, 10, "#22366e", "#fff6ea", 0.24)
    q.add(box(5.3, 0.10, 0.12).at(0, -2.72, 3.5).mat(*PINE), lattice(-2.6, 2.6, 13, 2.8, 0.7, -2.74, 0.07, 0.06).mat(*PINE), box(5.0, 0.10, 0.12).at(0, -2.5, 5.85).mat(*PINE), lattice(-2.4, 2.4, 11, 5.2, 0.65, -2.52, 0.07, 0.06).mat(*PINE))
    for k in range(6):
        q.add(*[g.at(-2.4 + k * 0.96, -3.0, 7.75) for g in mini(0.25, 0.62, ("lantern_red", "lantern_white")[k % 2])])
    del REGISTRY["tmp"]
    p.add(*[g.rz(a * 90) for g in q.parts])
    p.glow((3.0 * math.sin(a * PI / 2), -3.0 * math.cos(a * PI / 2), 7.4), "#ff8a40", 2.2)
p.add(*hip(7.4, 7.4, 7.8, 10.2, 0.5, 0.5, 0.45, 4, 2), lathe([(0.3, 0), (0.36, 0.25), (0.12, 0.5), (0.22, 0.8), (0, 1.2)], 8, False).at(0, 0, 10.1).mat("plain", GOLD, 0.3, 0.6, 0.15))
drum(p, 0, -1.2, 6.35, 0.85, 1.2)
for s in (-1, 1):
    drum(p, s * 1.5, -2.3, 5.75, 0.36, 0.5)
for k in range(8):  # はしご
    p.add(box(0.8, 0.10, 0.08).at(0, -3.3 + 0.07 * k, 0.25 + k * 0.32).mat(*PINE))
p.light((0, -4.2, 5.4), (1.0, 0.52, 0.22), 6.4).light((4.0, 0, 3.6), (1.0, 0.52, 0.22), 5.4)

p = Prop("f_strings", ao=0.3, ground=False)  # やぐらの上から、四方へ のびる ちょうちん
for k in range(8):
    a = PI / 8 + k * PI / 4
    A, B = Vector((2.2 * math.sin(a), -2.2 * math.cos(a), 7.4)), Vector((7.6 * math.sin(a), -7.6 * math.cos(a), 4.6))
    p.add(rope(A, B, 0.016, 0.5, 5, 3).mat("plain", INK, 0.8), cyl(0.07, 4.7, 6).at(B.x, B.y, 0).mat(*PINE))
    for i in range(1, 5):
        t = i / 5
        c = A.lerp(B, t) - Vector((0, 0, 0.5 * 4 * t * (1 - t)))
        p.add(*[q.at(c.x, c.y, c.z) for q in paper(0.20, 0.46, ("#ff5a2e", "#ffdca4")[i % 2], 0.9, 7, False)])
        p.glow((c.x, c.y, c.z - 0.25), ("#ff7a34", "#ffc987")[i % 2], 0.55)

FREE = {"f_river", "f_bridge", "f_yakata", "f_barge", "f_niagara", "f_pool", "f_take1", "f_take2", "f_furin", "f_pond", "f_floats1", "f_floats2", "f_ukimido", "f_taiko", "f_bigyagura", "f_strings", "f_post", "f_seats"}  # まわりから見える物
for n in list(REGISTRY):
    if n.startswith("f_") and n != "f_line":
        trim(REGISTRY[n], None if n in FREE or n.startswith(("f_dance", "f_cheer", "f_sit", "f_toro", "f_torii", "f_yagura", "f_n_", "f_mast", "f_fence")) else 0.93)
        lean(REGISTRY[n])
        if len(REGISTRY[n].lights) > 1 and n.startswith(("f_takoyaki", "f_wataame", "f_kingyo", "f_ringo", "f_omen", "f_kakigori", "f_yakisoba", "f_ramune", "f_bridge")):  # 光の数をへらす: 1 軒に 1 つ
            L = REGISTRY[n].lights
            REGISTRY[n].lights = [(sum((a for a, _, _ in L), Vector()) / len(L), L[0][1], L[0][2] * 1.3)]
        if n in ("f_takoyaki", "f_wataame", "f_kingyo", "f_ringo", "f_omen", "f_kakigori", "f_yakisoba", "f_ramune", "f_torii"):
            REGISTRY[n].fine = 0
REGISTRY["gate_festival"].fine = 0
del REGISTRY["f_yagura"]
