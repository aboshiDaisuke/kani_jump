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

# ちびおばけ
p = Prop("festival_critter", ao=0.3)
n = 24
prof = [(0.40, 0.10), (0.41, 0.22), (0.38, 0.42), (0.31, 0.62), (0.18, 0.76), (0, 0.80)]
g = lathe(prof, n, False, sharp=180)
def hem(v):
    a = math.atan2(v.x, -v.y)
    if v.z < 0.12:
        k = 1 + 0.10 * math.cos(a * 6)
        return Vector((v.x * k, v.y * k + 0.04, 0.05 + 0.05 * math.cos(a * 6 + PI)))
    return v
p.add(g.warp(hem).mat("plain", "#eaf6ff", 0.35, 0, 0.62))
u = lathe([(0.0, 0.24), (0.36, 0.16)], n, False, sharp=180)
p.add(u.mat("plain", "#6f9fd0", 0.8, 0, 0.4))
for s in (-1, 1):
    p.add(ball(0.065, 10, 7).scale(0.8, 0.5, 1.25).at(s * 0.125, -0.355, 0.47).mat("plain", "#1a1420", 0.15), ball(0.02, 6, 4).at(s * 0.125 - 0.02, -0.395, 0.515).mat("plain", "#ffffff", 0.2, 0, 1))
    p.add(ball(0.05, 8, 5).scale(1.2, 0.4, 0.7).at(s * 0.225, -0.33, 0.39).mat("plain", "#ff8fb0", 0.6, 0, 0.5))
    p.add(tube([(s * 0.34, -0.05, 0.42), (s * 0.50, -0.16, 0.44), (s * 0.54, -0.24, 0.36)], [0.085, 0.07, 0.04], 7).mat("plain", "#eaf6ff", 0.35, 0, 0.62))
p.add(ball(0.05, 8, 6).scale(1.1, 0.5, 0.9).at(0, -0.375, 0.375).mat("plain", "#c8324a", 0.4, 0, 0.3), ball(0.05, 7, 5).scale(0.8, 0.5, 1.1).at(0.0, -0.40, 0.345).mat("plain", "#ff6f86", 0.4, 0, 0.5))
p.add(upright([(-0.12, 0), (0.12, 0), (0, 0.2)], 0.02).rx(-22).at(0, -0.285, 0.62).mat("washi", (1, 1, 1), 0.7, 0, 0.7))
for s in (-1, 1):
    p.add(blob(0.075, s + 4, 0.2, 3, 1, (0.8, 0.8, 1.5)).at(s * 0.5, 0.1, 0.72).mat("plain", "#4ad0ff", 0.3, 0, 1.0))
    p.glow((s * 0.5, 0.1, 0.72), "#3ab8ff", 0.42)
p.glow((0, 0, 0.42), "#7fb8e8", 0.85)

# 世界の境目に渡す敷石 (となりの世界の地面との継ぎ目をかくす)
p = Prop("festival_sill", ao=0.2, ground=False)
for k in range(12):
    p.add(box(0.93, 0.62, 0.30, 0.02).at((k - 5.5) * 0.95, 0, -0.27).mat(*("granite", (0.80, 0.78, 0.74), 0.9), turn=True))
