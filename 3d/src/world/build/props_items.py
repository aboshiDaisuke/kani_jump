"""拾える物。中心が原点、半径はだいたい 0.45。どの背景でも沈まない明るい色にする。"""
from shapes import *


def hotate(sgn, R=0.43, ribs=7):
    """ほたて。下のちょうつがいから、丸いふちへ放射状にひだが走る。u = 左右、v = 根もと → ふち"""
    def fn(u, v):
        a = (u - 0.5) * math.radians(158)
        rib = math.cos((u - 0.5) * ribs * 2 * PI)
        reach = 2 * R * max(0.0, math.cos(a)) ** 0.62 * (1 + 0.035 * rib) * v ** 0.9
        fat = 0.30 * R * 2 * math.sin(PI * min(1, 0.04 + v * 0.96)) ** 0.75 * max(0, 1 - (abs(u - 0.5) * 2) ** 3)
        return Vector((math.sin(a) * reach, -sgn * fat * (0.80 + 0.20 * rib), math.cos(a) * reach - R))
    q = sheet(fn, 28, 4, w=1, h=1)  # ひだ 1 本に 4 点。たくさん並ぶので、これ以上は細かくしない
    q.sharp = 180
    return fit_normals(q, (0, -sgn, 0))


def shell_color(p):
    d = Vector((p.x, 0, p.z + 0.43))
    a = math.atan2(d.x, d.z)
    rib = 0.5 + 0.5 * math.cos(a / math.radians(158) * 7 * 2 * PI)
    t = min(1, d.length / (0.86 * max(0.05, math.cos(a)) ** 0.62))
    base = [x + (y - x) * min(1, t * 1.25) for x, y in zip((1.0, 0.62, 0.50), (1.0, 0.13, 0.28))]
    ring = 0.10 * max(0.0, math.sin(t * 26)) * min(1, t * 1.6)  # 育った跡の、うすいしま
    c = [x + (1.0 - x) * (0.62 if t > 0.94 else 0.42 * (1 - rib) + ring) for x in base]
    return (c[0], c[1] * 0.96, c[2] * 0.97)


p = Prop("item_shell", ao=0.2, ground=False, ao_power=0.35)
for s in (1, -1):
    p.add(hotate(s).mat("plain", (1, 1, 1), 0.16, 0.0, 0.22).grade(shell_color))
for s in (-1, 1):
    p.add(upright([(0, 0), (s * 0.22, 0.02), (s * 0.20, 0.17), (0, 0.17)][::s], 0.10, 0.02).at(0, 0, -0.44).mat("plain", (1.0, 0.45, 0.42), 0.2, 0, 0.2))

for key, rim in (("mi", "#ffd84a"), ("ku", "#ffd84a"), ("chi", "#ffd84a"), ("ya", "#ffd84a"), ("n", "#ffd84a")):
    p = Prop(f"item_letter_{key}", ao=0.2, ground=False, ao_power=0.6)
    p.add(lathe([(0.40, -0.075), (0.47, -0.05), (0.485, 0), (0.47, 0.05), (0.40, 0.075)], 28, False).rx(90).mat("plain", rim, 0.22, 0.55, 0.22))
    for s in (0, 180):
        n = 28
        v = [(0, -0.07, 0)] + [(0.41 * math.sin(2 * PI * i / n), -0.07, 0.41 * math.cos(2 * PI * i / n)) for i in range(n)]
        q = Part(v, [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)])
        q.uv = [[((v[i][0] / 0.86 + 0.5), (v[i][2] / 0.86 + 0.5)) for i in f] for f in q.f]
        p.add(fit_normals(wrap(q, f"L_{key}", (1, 1)), (0, -1, 0)).rz(s).mat("plain", (1, 1, 1), 0.4, 0, 0.35))

p = Prop("item_magnet", ao=0.25, ground=False, ao_power=0.5)
pts = [(-0.25, 0, 0.10)] + [(-0.25 * math.cos(a / 10 * PI), 0, -0.10 - 0.25 * math.sin(a / 10 * PI)) for a in range(11)] + [(0.25, 0, 0.10)]
p.add(tube(pts, 0.135, 10).mat("plain", "#f0141f", 0.22, 0, 0.25))
for s in (-1, 1):
    p.add(cyl(0.14, 0.2, 12, None, 0.025).at(s * 0.25, 0, 0.09).mat("plain", "#f7fafc", 0.2, 0.2, 0.25))
    bolt = upright([(-0.06, 0), (0.02, 0.0), (-0.02, -0.1), (0.09, 0.06), (0.015, 0.06), (0.05, 0.17), (-0.04, 0.17)], 0.05).at(s * 0.25, 0, 0.42)
    p.add(bolt.mat("plain", "#ffd61f", 0.3, 0, 0.8))

p = Prop("item_bubble", ao=0.3, ground=False, ao_power=0.5)
p.add(ball(0.22, 14, 10).mat("plain", "#7fe9ff", 0.15, 0, 0.45))
st = [(0.17 * (1 if i % 2 == 0 else 0.45) * math.sin(i * PI / 5), 0.17 * (1 if i % 2 == 0 else 0.45) * math.cos(i * PI / 5)) for i in range(10)]
p.add(upright(st, 0.5, 0.03).at(0, 0, 0).mat("plain", "#ffffff", 0.2, 0, 0.6))

p = Prop("item_double", ao=0.2, ground=False, ao_power=0.6)
n = 12
gear = [((0.49 if i % 2 == 0 else 0.42) * math.sin(i * PI / n), (0.49 if i % 2 == 0 else 0.42) * math.cos(i * PI / n)) for i in range(2 * n)]
p.add(upright(gear, 0.13, 0.03).mat("plain", "#ff5a2a", 0.3, 0, 0.3))
for s in (0, 180):
    m = 24
    v = [(0, -0.075, 0)] + [(0.37 * math.sin(2 * PI * i / m), -0.075, 0.37 * math.cos(2 * PI * i / m)) for i in range(m)]
    q = Part(v, [(0, 1 + (i + 1) % m, 1 + i) for i in range(m)])
    q.uv = [[((v[i][0] / 0.78 + 0.5), (v[i][2] / 0.78 + 0.5)) for i in f] for f in q.f]
    p.add(fit_normals(wrap(q, "x2", (1, 1)), (0, -1, 0)).rz(s).mat("plain", (1, 1, 1), 0.4, 0, 0.4))

# にじスター: ふっくらした星
p = Prop("item_fever", ao=0.25, ground=False, ao_power=0.6)


def hsv(h):
    import colorsys
    return tuple(c ** 2.2 for c in colorsys.hsv_to_rgb(h % 1, 0.78, 1))


for s in (1, -1):
    def star(u, v, s=s):
        a = u * 2 * PI
        k = 0.5 + 0.5 * math.cos(a * 5)
        r = (0.27 + 0.24 * k ** 1.3) * v
        return Vector((math.sin(a) * r, -s * 0.17 * (1 - v ** 2.2) ** 0.7, math.cos(a) * r))
    q = sheet(star, 40, 5, w=3, h=0.5)
    q.sharp = 180
    p.add(fit_normals(q, (0, -s, 0)).mat("plain", (1, 1, 1), 0.2, 0, 0.42).grade(lambda v: hsv(math.atan2(v.x, v.z) / (2 * PI) + 0.5)))
for s in (-1, 1):
    p.add(ball(0.045, 8, 6).scale(0.8, 0.5, 1.4).at(s * 0.085, -0.155, 0.04).mat("plain", "#2a1a14", 0.2))

# おまもり: 赤い布の袋に白いひも。まんなかに、みくちゃんの顔
p = Prop("item_charm", ao=0.25, ground=False, ao_power=0.6)
p.add(upright([(-0.30, -0.46), (0.30, -0.46), (0.33, 0.14), (0.17, 0.36), (-0.17, 0.36), (-0.33, 0.14)], 0.16, 0.045).mat("plain", "#e0202c", 0.45, 0, 0.3))
p.add(upright([(-0.335, 0.06), (0.335, 0.06), (0.33, 0.14), (-0.33, 0.14)], 0.185, 0.015).mat("plain", "#ffd24a", 0.25, 0.4, 0.3))
p.add(upright([(-0.31, -0.42), (0.31, -0.42), (0.312, -0.36), (-0.312, -0.36)], 0.185, 0.012).mat("plain", "#ffd24a", 0.25, 0.4, 0.3))
loop = [(0.13 * math.sin(a / 14 * 2 * PI), 0, 0.50 - 0.13 * math.cos(a / 14 * 2 * PI)) for a in range(15)]
p.add(tube(loop, 0.03, 7).mat("plain", "#fffaf0", 0.4, 0, 0.35))
for s in (-1, 1):
    p.add(ball(0.085, 10, 7).scale(1.25, 0.8, 0.75).at(s * 0.10, -0.10, 0.29).mat("plain", "#fffaf0", 0.4, 0, 0.35))
    p.add(ball(0.05, 9, 7).at(s * 0.10, 0.10, 0.29).mat("plain", "#fffaf0", 0.4, 0, 0.35))
    for f in (-1, 1):
        p.add(ball(0.19, 14, 10).scale(1, 0.35, 0.92).at(0, f * 0.085, -0.17).mat("plain", "#ff9fb0", 0.6, 0, 0.4)) if s == 1 else None
        p.add(ball(0.062, 10, 8).scale(1, 0.6, 1).at(s * 0.075, f * 0.13, -0.03).mat("plain", "#ffffff", 0.2, 0, 0.4))
        p.add(ball(0.03, 8, 6).scale(1, 0.5, 1).at(s * 0.07, f * 0.165, -0.03).mat("plain", "#2a1a14", 0.2))

# けいとだま: ボスに なげかえす。巻いた糸の すじが見える
p = Prop("item_yarn", ao=0.3, ground=False, ao_power=0.7)
p.add(ball(0.38, 18, 12).mat("plain", "#ff7a1f", 0.6, 0, 0.35))
for k, (ax, az, c) in enumerate(((0, 0, "#ffc02e"), (62, 25, "#ff9a2e"), (-58, 70, "#ffd86a"), (20, 115, "#ff9a2e"))):
    for off in (-0.13, 0, 0.13):
        r = math.sqrt(0.39 ** 2 - off ** 2)
        ring = [(r * math.cos(a / 20 * 2 * PI), r * math.sin(a / 20 * 2 * PI), off) for a in range(21)]
        p.add(tube(ring, 0.034, 5).rx(ax).rz(az).mat("plain", c, 0.6, 0, 0.35))
