"""ゆきのくにの小物と障害物。"""
from shapes import *

SNOW = ("snow", (1.0, 1.0, 1.0), 0.75)
OLD = ("planks", (0.60, 0.47, 0.37), 0.9)
DARK = ("darkwood", (0.80, 0.64, 0.50), 0.85)


def lump(w, d, h, seed=0, sub=2):
    """地面にのった雪の山"""
    return blob(1.0, seed, 0.14, 1.6, sub, (w / 2, d / 2, h)).mat(*SNOW)


def lit_window(p, x, y, z, w, h, rot=0, sign="shoji", emit=0.85, frame="#3c2a1e"):
    q = [plate(sign, w, h).at(0, -0.02, 0).mat("plain", (1, 1, 1), 0.6, 0, emit)]
    for a, b, c, d in ((0, -0.07, w + 0.14, 0.07), (0, h, w + 0.14, 0.07), (-w / 2 - 0.035, 0, 0.07, h), (w / 2 + 0.035, 0, 0.07, h), (0, 0, 0.05, h)):
        q.append(box(c, 0.08, d).at(a, -0.03, b).mat("plain", frame, 0.8))
    q.append(snowcap(w + 0.2, 0.16, 0.08, int(x * 10), 0.02, 3, 2).at(0, -0.06, -0.07))
    p.add(*[k.rz(rot).at(x, y, z) for k in q])


def gassho(name, w, d, seed, sign="shoji"):
    """合掌造りの家。妻 (三角の面) が正面 -Y。幅 w、奥行き d"""
    r = random.Random(seed)
    p = Prop(name, ao=2.0, fine=2.2)
    wall, ridge = 2.7, w * 0.92 + 1.4
    p.add(box(w, d, wall).at(0, d / 2, 0).mat(*OLD))
    for x in [(-0.5 + k / 4) * (w - 0.1) for k in range(5)]:
        p.add(box(0.18, 0.12, wall).at(x, -0.03, 0).mat(*DARK))
    p.add(box(w + 0.1, 0.16, 0.2).at(0, -0.03, wall - 0.2).mat(*DARK, turn=True), box(w * 0.98, 1.0, 0.14).at(0, -0.45, 0.42).mat(*OLD))
    # 妻壁
    p.add(fit_normals(Part([(-w / 2, 0.25, wall), (w / 2, 0.25, wall), (0, 0.25, ridge - 0.35)], [(0, 1, 2)]), (0, -1, 0)).mat(*OLD))
    for z, hw in ((wall + 1.9, 0.62), (wall + 3.7, 0.30)):
        t = 1 - (z - wall) / (ridge - wall)
        p.add(box(w * t, 0.16, 0.16).at(0, 0.18, z).mat(*DARK, turn=True), fit_normals(sheet(lambda u, v, t=t, z=z: Vector(((u - 0.5) * w * t, 0.2 - 0.32 * (1 - v), z + 0.1 + 0.12 * v)), 4, 1, w=w * t, h=0.4), (0, -0.4, 1)).mat(*SNOW))
    # 明かりのともった障子
    n = 3
    for k in range(n):
        lit_window(p, (k - 1) * w * 0.29, -0.02, 0.85, w * 0.21, 1.35, sign=sign)
    for x in (-w * 0.13, w * 0.13):
        lit_window(p, x, 0.2, wall + 0.55, w * 0.17, 1.05, sign=sign)
    lit_window(p, 0, 0.2, wall + 2.45, w * 0.16, 0.9, sign=sign)
    for s in (-1, 1):
        for y in (d * 0.28, d * 0.68):
            lit_window(p, s * (w / 2 + 0.01), y, 1.0, 1.7, 1.1, 90 * s, sign=sign)
    # かやぶきの大屋根と、その上の雪
    ex, ez = w / 2 + 1.05, wall - 0.95
    for s in (-1, 1):
        def slope(u, v, s=s, lift=0.0):
            t = 1 - v
            sag = -0.18 * math.sin(PI * v)
            return Vector((s * ex * t, -0.95 + (d + 1.7) * u, ez + (ridge - ez) * v + sag))
        q = sheet(slope, 6, 5, thick=0.55, w=d, h=ridge)
        p.add(fix_roof(q, s).mat("thatch", (0.72, 0.60, 0.46), 1.0))
        ph = r.uniform(0, 6)
        def snowy(u, v, s=s):
            low = 0.05 + 0.05 * math.sin(u * 13 + ph) + 0.03 * math.sin(u * 29 + ph)
            t = low + (1 - low) * v
            b = slope(u, t)
            nx, nz = s * (ridge - ez), ex
            m = math.hypot(nx, nz)
            th = 0.34 * min(1, (0.25 + v * 6)) * (1 if 0.02 < u < 0.98 else 0.55)
            return b + Vector((nx / m * th, 0, nz / m * th))
        p.add(fit_normals(sheet(snowy, 10, 6, w=d, h=ridge), (s, 0, 0.6)).mat(*SNOW))
        # 雪の厚み (のき側のふち)
        def lip(u, v, s=s):
            a, b = snowy(u, 0), slope(u, 0.05 + 0.05 * math.sin(u * 13 + ph) + 0.03 * math.sin(u * 29 + ph))
            return b.lerp(a, v)
        p.add(fit_normals(sheet(lip, 10, 1, w=d, h=0.3), (s, 0, -0.3)).mat(*SNOW))
        for e in (0, 1):
            def side(u, v, s=s, e=e):
                a, b = snowy(e, u), slope(e, 0.05 + 0.95 * u)
                return b.lerp(a, v)
            p.add(fit_normals(sheet(side, 6, 1, w=ridge, h=0.3), (0, -1 if e == 0 else 1, 0)).mat(*SNOW))
    p.add(tube([(0, -1.05, ridge + 0.28), (0, d * 0.5, ridge + 0.34), (0, d + 0.85, ridge + 0.28)], 0.42, 8).mat(*SNOW))
    for k in range(9):
        y = r.uniform(-0.8, d + 0.6)
        for s in (-1, 1):
            l = r.uniform(0.3, 0.8)
            p.add(cyl(0.045, l, 5, 0.004).rx(180).at(s * (ex - 0.03), y, ez - 0.05).mat("plain", "#cfe6f7", 0.08, 0, 0.12))
    p.light((0, -1.6, 1.7), (1.0, 0.58, 0.24), 3.4).light((-w / 2 - 1.6, d * 0.45, 1.6), (1.0, 0.58, 0.24), 2.4).light((w / 2 + 1.6, d * 0.45, 1.6), (1.0, 0.58, 0.24), 2.4)
    p.glow((0, -0.4, 1.5), "#ffb45e", 2.6).glow((0, -0.1, wall + 1.0), "#ffb45e", 1.6)
    # 軒下の道具
    for k in range(4):
        p.add(cyl(0.1, 0.95, 7).ry(90).at(-w * 0.5 + 0.02, -0.35 + 0.0 * k, 0.65 + k * 0.17).mat("log", (1, 0.9, 0.8), 0.95))
    return p


def fix_roof(q, s):
    """屋根の板の表が外を向くようにそろえる (thick つきの sheet は表と裏が 1 組)"""
    n = newell([q.v[i] for i in q.f[0]])
    if n.x * s < 0:
        q.f, q.uv = [tuple(reversed(g)) for g in q.f], [list(reversed(g)) for g in q.uv]
    return q


gassho("s_house1", 7.6, 9.0, 1)
gassho("s_house2", 6.2, 7.5, 2)

# 雪をかぶった納屋
p = Prop("s_barn", ao=1.4, fine=1.6)
p.add(box(4.2, 3.4, 2.6).at(0, 1.7, 0).mat("planks", (0.66, 0.50, 0.40), 0.9))
p.add(box(1.7, 0.1, 2.0).at(-0.8, -0.03, 0).mat(*DARK))
lit_window(p, 1.1, 0, 1.15, 0.9, 0.8)
for s in (-1, 1):
    rf = lambda u, v, s=s: Vector(((u - 0.5) * 5.2, 1.7 + s * 2.35 * (1 - v), 2.35 + 1.75 * v))
    p.add(fit_normals(sheet(rf, 3, 2, thick=0.14, w=5.2, h=2.8), (0, s, 1)).mat("planks", (0.5, 0.4, 0.33), 0.9))
    sn = lambda u, v, s=s: Vector(((u - 0.5) * 5.3, 1.7 + s * 2.42 * (1 - v), 2.35 + 1.75 * v + 0.42 * min(1, 0.45 + v * 3) * (1 if 0.02 < u < 0.98 else 0.4) + 0.04 * math.sin(u * 17)))
    p.add(fit_normals(sheet(sn, 9, 4, w=5.3, h=2.8), (0, s, 1)).mat(*SNOW))
    p.add(fit_normals(sheet(lambda u, v, s=s: sn(u, 0, s) - Vector((0, s * 0.06, 0.24 * (1 - v))), 9, 1, w=5, h=0.25), (0, s, -0.2)).mat(*SNOW))
p.add(fit_normals(Part([(-2.1, 0, 2.6), (2.1, 0, 2.6), (2.1, 0, 2.62), (-2.1, 0, 2.62)], [(0, 1, 2, 3)]), (0, -1, 0)).mat("planks", (0.66, 0.5, 0.4), 0.9))
for s in (-1, 1):
    p.add(fit_normals(Part([(s * 2.1, 0, 2.58), (s * 2.1, 3.4, 2.58), (s * 2.1, 1.7, 3.95)], [(0, 1, 2)]), (s, 0, 0)).mat("planks", (0.66, 0.5, 0.4), 0.9))
p.light((1.1, -1, 1.5), (1.0, 0.58, 0.24), 1.6)

# 雪をかぶった針葉樹
for i, (h, w) in enumerate(((8.5, 4.4), (11.5, 5.6), (6.0, 3.4))):
    p = Prop(f"s_fir{i + 1}", ao=1.2)
    p.add(cyl(0.2, h * 0.2, 7, 0.14).at(0, 0, -0.1).mat("cedarbark", (0.8, 0.72, 0.68), 0.95))
    p.cross("firsnow", 0, 0, 0.0, w, h, 3, i * 0.6, (1.12, 1.12, 1.12), 0.18, 0.35)
p = Prop("s_forest", ao=0.1)
r = random.Random(8)
for i in range(6):
    x = -6.5 + i * 2.6
    h = r.uniform(6.5, 10.5)
    y = r.uniform(-1.2, 1.2)
    p.card("firsnow", [(x - h * 0.27, y, -0.4), (x + h * 0.27, y, -0.4), (x + h * 0.27, y, h), (x - h * 0.27, y, h)], (0, -0.75, 0.65), (0.98, 1.0, 1.05), (0, 0, 0.15, 0.15))

# 木の柵 (3 m) と、つもった雪
p = Prop("s_fence", ao=0.6)
for x in (-1.5, 0):
    p.add(cyl(0.075, 1.15, 7).at(x, 0, -0.1).mat("log", (0.95, 0.88, 0.82), 0.95), ball(0.105, 7, 5).scale(1, 1, 0.75).at(x, 0, 1.07).mat(*SNOW))
for z in (0.42, 0.82):
    p.add(tube([(-1.5, -0.06, z), (0, -0.05, z + 0.02), (1.5, -0.06, z)], 0.05, 6).mat("log", (0.95, 0.88, 0.82), 0.95), tube([(-1.42, -0.05, z + 0.065), (-0.7, -0.06, z + 0.085), (0, -0.05, z + 0.075), (0.8, -0.05, z + 0.09), (1.42, -0.05, z + 0.065)], [0.03, 0.055, 0.045, 0.055, 0.03], 5).mat(*SNOW))

# 雪見灯ろう
p = Prop("s_toro", ao=0.7, fine=0.8)
g = ("granite", (0.80, 0.82, 0.86), 0.9)
p.add(box(0.8, 0.8, 0.22, 0.03).mat(*g), cyl(0.16, 0.6, 9, 0.14).at(0, 0, 0.2).mat(*g), cyl(0.2, 0.16, 6, 0.36).at(0, 0, 0.78).mat(*g), cyl(0.25, 0.36, 6).at(0, 0, 0.94).mat(*g))
for k in range(6):
    p.add(plate("shoji", 0.18, 0.24).at(0, -0.225, 1.0).rz(k * 60 + 30).mat("plain", (1, 0.9, 0.7), 0.6, 0, 1.0))
p.add(lathe([(0.52, 0), (0.54, 0.05), (0.2, 0.22)], 6).at(0, 0, 1.3).mat(*g), lathe([(0.55, 0), (0.56, 0.12), (0.42, 0.27), (0.2, 0.36), (0, 0.38)], 12, False, sharp=180).at(0, 0, 1.33).mat(*SNOW))
p.glow((0, 0, 1.12), "#ffb45e", 0.8).light((0, -0.1, 1.15), (1.0, 0.58, 0.24), 1.6)

# 街灯
p = Prop("s_lamp", ao=0.7)
p.add(cyl(0.06, 3.1, 8).mat(*DARK), box(0.08, 0.75, 0.08).at(0, -0.3, 3.0).mat(*DARK), tube([(0, 0, 2.6), (0, -0.4, 3.0)], 0.025, 5).mat(*DARK))
p.add(box(0.3, 0.3, 0.04).at(0, -0.6, 2.42).mat(*DARK), lathe([(0.27, 0), (0.05, 0.16)], 4).rz(45).at(0, -0.6, 2.86).mat(*DARK), lathe([(0.29, 0.03), (0.28, 0.12), (0.12, 0.24), (0, 0.26)], 10, False, sharp=180).at(0, -0.6, 2.87).mat(*SNOW))
for k in range(4):
    p.add(plate("window_lit", 0.24, 0.4).at(0, -0.12, 2.46).rz(k * 90).at(0, -0.6, 0).mat("plain", (1, 0.95, 0.85), 0.5, 0, 1.0))
p.add(lump(0.7, 0.7, 0.2, 3))
p.glow((0, -0.6, 2.66), "#ffb45e", 1.0).light((0, -0.6, 2.5), (1.0, 0.6, 0.26), 2.6)

# かまくら
p = Prop("s_kamakura", ao=1.0, fine=1.0)
R = 1.5
out = blob(R, 6, 0.05, 1.5, 3, (1, 1, 1.1)).at(0, 0, 0)
out.sharp = 180
p.add(out.mat(*SNOW))
arch = [(-0.55, 0), (0.55, 0), (0.55, 0.62), (0.42, 0.95), (0.2, 1.12), (0, 1.16), (-0.2, 1.12), (-0.42, 0.95), (-0.55, 0.62)]
p.add(upright(arch, 0.06).at(0, -1.50, 0).mat("snow", (1.0, 0.52, 0.20), 0.9, 0, 0.9))
ring = [Vector((x * 1.12, -1.53, z * 1.08)) for x, z in arch[1:] + arch[:1]]
p.add(tube(ring, 0.13, 7).mat(*SNOW))
p.add(box(0.5, 0.3, 0.2, 0.02).at(0, -1.62, 0).mat("hinoki", (0.7, 0.45, 0.26)), cyl(0.07, 0.08, 8).at(0, -1.66, 0.2).mat("plain", "#c8302a", 0.4), ball(0.05, 6, 4).scale(1, 1, 1.6).at(0, -1.66, 0.36).mat("plain", "#fff0b0", 0.3, 0, 1.0))
p.glow((0, -1.7, 0.5), "#ffa04a", 1.5).light((0, -2.1, 0.7), (1.0, 0.52, 0.2), 2.2)

# 雪の山、まき、そり、道しるべ、雪かき、たる
for i, (w, d, h) in enumerate(((2.6, 1.6, 0.75), (1.4, 1.2, 0.5), (4.2, 2.2, 1.1))):
    p = Prop(f"s_mound{i + 1}", ao=0.8)
    q = lump(w, d, h, i + 5, 3 if i == 2 else 2)
    q.sharp = 180
    p.add(q)
p = Prop("s_wood", ao=0.6)
for row in range(4):
    for k in range(7 - row % 2):
        x = -1.05 + k * 0.33 + (row % 2) * 0.165
        p.add(cyl(0.16, 0.95, 8).rx(90).at(x, 0.47, 0.17 + row * 0.28).mat("log", (1.05, 0.95, 0.85), 0.95), cyl(0.145, 0.96, 8).rx(90).at(x, 0.475, 0.17 + row * 0.28).mat("hinoki", (0.95, 0.76, 0.54), 0.85))
p.add(snowcap(2.5, 1.1, 0.34, 4, 0.05, 8, 4).at(0, 0, 1.14))
for s in (-1, 1):
    p.add(box(0.09, 0.09, 1.6).at(s * 1.28, 0, 0).mat(*DARK))
p = Prop("s_sled", ao=0.5)
for s in (-1, 1):
    p.add(tube([(s * 0.26, 0.65, 0.05), (s * 0.26, -0.5, 0.05), (s * 0.26, -0.72, 0.14), (s * 0.26, -0.78, 0.34)], 0.028, 5).mat("plain", "#c9302a", 0.4))
    for y in (-0.35, 0.4):
        p.add(box(0.05, 0.05, 0.22).at(s * 0.26, y, 0.05).mat("hinoki", (0.9, 0.66, 0.42)))
for k in range(4):
    p.add(box(0.13, 1.15, 0.03).at(-0.225 + k * 0.15, 0.02, 0.27).mat("hinoki", (0.95, 0.72, 0.46), 0.7))
p.add(box(0.44, 0.34, 0.3, 0.02).at(0, 0.3, 0.3).mat("plain", "#2f7a4a", 0.6), box(0.46, 0.07, 0.31).at(0, 0.3, 0.3).mat("plain", "#f4c23a", 0.5), snowcap(0.42, 0.32, 0.08, 2, 0.02, 4, 3).at(0, 0.3, 0.6))
p = Prop("s_sign", ao=0.5)
p.add(cyl(0.07, 2.1, 7).mat("log", (0.95, 0.88, 0.8), 0.95), box(1.7, 0.09, 0.5, 0.01).ry(-3).at(0, -0.09, 1.4).mat(*OLD, turn=True), plate("arch_snow", 1.6, 0.4).ry(-3).at(0, -0.14, 1.45).mat("plain", (1, 1, 1), 0.7, 0, 0.15), snowcap(1.75, 0.2, 0.13, 7, 0.02, 7, 3).ry(-3).at(0, -0.09, 1.89))
p.add(lump(0.8, 0.7, 0.22, 3))
for n in ("n_hot",):
    p = Prop("s_nobori", ao=0.5)
    p.add(cyl(0.024, 2.9, 6).mat("plain", "#f2f0ea", 0.4), tube([(0, 0, 2.8), (0.58, 0, 2.8)], 0.012, 4).mat("plain", "#f2f0ea", 0.4), flag(n, 0.54, 2.05, 0.05, 4, 6, emit=0.05).at(0.02, 0, 2.79), lump(0.5, 0.5, 0.16, 4))
p = Prop("s_man", ao=0.5)
q = [blob(0.42, 3, 0.04, 2, 2, (1, 1, 0.92)).at(0, 0, 0.34), blob(0.29, 4, 0.04, 2, 2).at(0, 0, 0.92)]
p.add(*[k.mat(*SNOW) for k in q])
p.add(cyl(0.045, 0.24, 7, 0.005).rx(90).at(0, -0.26, 0.92).mat("plain", "#ff8a2a", 0.5), lathe([(0.2, 0), (0.17, 0.26)], 10).at(0, 0, 1.13).mat("plain", "#c9302a", 0.5))
for s in (-1, 1):
    p.add(ball(0.035, 6, 4).at(s * 0.1, -0.27, 1.0).mat("plain", "#15120f", 0.4), tube([(s * 0.35, 0, 0.5), (s * 0.7, -0.05, 0.8)], [0.02, 0.01], 4).mat("log", (0.7, 0.6, 0.5), 0.9))

# 入り口の門
p = Prop("gate_snow", ao=1.4, fine=1.6)
for s in (-1, 1):
    p.add(cyl(0.27, 6.3, 10, 0.22).at(s * 4.8, 0, -0.1).mat("log", (0.95, 0.85, 0.76), 0.95), box(0.24, 1.6, 0.24).at(s * 4.8, 0, 5.6).mat(*DARK), tube([(s * 4.8, 0, 4.4), (s * 3.7, 0, 5.7)], 0.09, 6).mat(*DARK))
    p.add(lump(1.6, 1.5, 0.55, 5 + s).at(s * 4.8, 0, 0))
    p.add(*[q.at(s * 3.0, -0.35, 5.5) for q in lantern(0.3, 0.8, "lantern_white", 12, 0, 0.9)])
    p.glow((s * 3.0, -0.6, 5.05), "#ffb45e", 1.2).light((s * 3.0, -0.6, 4.9), (1.0, 0.58, 0.24), 3)
p.add(tube([(-5.7, 0, 5.75), (0, 0, 5.85), (5.7, 0, 5.75)], 0.2, 9).mat("log", (0.95, 0.85, 0.76), 0.95), box(3.9, 0.12, 1.05, 0.02).at(0, -0.2, 4.55).mat(*OLD, turn=True), plate("arch_snow", 3.7, 0.92).at(0, -0.275, 4.62).mat("plain", (1, 1, 1), 0.7, 0, 0.3), snowcap(4.0, 0.3, 0.24, 9, 0.03, 12, 3).at(0, -0.2, 5.6))
for s in (-1, 1):
    fn = lambda u, v, s=s: Vector(((u - 0.5) * 11.8, s * 1.15 * (1 - v), 5.95 + 0.75 * v))
    p.add(fit_normals(sheet(fn, 4, 1, thick=0.1, w=11.8, h=1.4), (0, s, 1)).mat("planks", (0.5, 0.4, 0.33), 0.9))
    fs = lambda u, v, s=s: Vector(((u - 0.5) * 12, s * 1.22 * (1 - v), 5.95 + 0.75 * v + (0.36 + 0.06 * math.sin(u * 23)) * min(1, 0.5 + v * 2)))
    p.add(fit_normals(sheet(fs, 14, 3, w=12, h=1.4), (0, s, 1)).mat(*SNOW))
    p.add(fit_normals(sheet(lambda u, v, s=s: fs(u, 0, s) - Vector((0, s * 0.04, 0.26 * (1 - v))), 14, 1, w=12, h=0.26), (0, s, -0.1)).mat(*SNOW))

def snowball(r, seed, n=28, m=18, amp=0.05, squash=(1, 1, 1), grain=2.4):
    """手で丸めた雪。模様に継ぎ目が出ないよう緯度経度の玉から作り、ゆるくへこませる"""
    q = ball(r, n, m)
    off = Vector((seed * 7.1, seed * 3.7, seed * 1.3))

    def pat(v):
        d = v.normalized()
        k = 1 + amp * noise.noise(d * 1.5 + off) + amp * 0.35 * noise.noise(d * 3.6 + off)
        return Vector((v.x * squash[0], v.y * squash[1], v.z * squash[2])) * k
    q.warp(pat)
    q.uv = [[(u * grain, w * grain) for u, w in f] for f in q.uv]
    q.sharp = 180
    # くぼみと下がわは、うっすら青く
    lo = min(v.z for v in q.v)
    hi = max(v.z for v in q.v)
    return q.grade(lambda v: tuple(c * (1.12 + 0.22 * min(1, (v.z - lo) / (hi - lo) * 1.5)) for c in (0.97, 1.0, 1.06)))


# --- 障害物 -----------------------------------------------------------------

# 雪のつもった丸太。切り口 (年輪) がこちらを向く
p = Prop("snow_low", ao=0.4)
stack = [(-0.70, 0.235, 0.235), (-0.235, 0.23, 0.23), (0.235, 0.235, 0.235), (0.70, 0.23, 0.23), (-0.46, 0.63, 0.215), (0.0, 0.635, 0.22), (0.46, 0.63, 0.215)]
for k, (x, z, r) in enumerate(stack):
    p.add(cyl(r, 0.84, 14).rx(90).at(x, 0.42, z).mat("cedarbark", (1.5, 1.05, 0.8), 0.95))
    for i, (q, c) in enumerate(((0.93, "#f9d6a4"), (0.70, "#dc9f60"), (0.60, "#f9d6a4"), (0.36, "#dc9f60"), (0.26, "#fbdcb0"))):
        d = lathe([(r * q, 0), (0, 0)], 14).rx(90).at(x, -0.425 - 0.004 * i, z)
        p.add(d.mat("plain", c, 0.75, 0, 0.10))
for x, w in ((-0.46, 0.5), (0.0, 0.52), (0.46, 0.5)):
    q = snowcap(w, 0.84, 0.15, int(x * 10) + 5, 0.03, 7, 5).at(x, 0, 0.77)
    q.sharp = 180
    p.add(q.mat("snow", (1.15, 1.15, 1.18), 0.7))
for s in (-1, 1):
    q = snowcap(0.34, 0.8, 0.12, 3 + s, 0.02, 5, 4).at(s * 0.80, 0, 0.42)
    q.sharp = 180
    p.add(q.mat("snow", (1.15, 1.15, 1.18), 0.7))
p.add(lump(2.1, 1.0, 0.12, 7))

# つららのアーチ
p = Prop("snow_bar", ao=0.6)
rng = random.Random(12)
for s in (-1, 1):
    p.add(cyl(0.12, 3.4, 9, 0.11).at(s * 1.08, 0, -0.05).mat("log", (1.0, 0.82, 0.68), 0.95), lump(0.62, 0.62, 0.26, 4 + s).at(s * 1.08, 0, 0))
    p.add(tube([(s * 1.08, 0, 2.5), (s * 0.62, 0, 3.05)], 0.06, 6).mat("log", (1.0, 0.82, 0.68), 0.95))
p.add(cyl(0.15, 2.75, 10).ry(90).at(-1.375, 0, 3.12).mat("log", (1.0, 0.82, 0.68), 0.95, turn=True))
sc = snowcap(2.75, 0.34, 0.34, 5, 0.06, 14, 5).at(0, 0, 3.2)
sc.sharp = 180
p.add(sc)
ICE = "#8fd4f7"
for k in range(9):
    x = -0.92 + k * 0.23
    l = (1.95, 1.55, 2.08, 1.7, 2.12, 1.6, 2.05, 1.5, 1.95)[k]
    r = 0.115 + 0.02 * (k % 2)
    y = 0.05 * (-1) ** k
    pts = [(r, 0), (r * 0.92, l * 0.25), (r * 0.7, l * 0.55), (r * 0.42, l * 0.8), (0.0, l)]
    q = lathe(pts, 8, False).rx(180).at(x, y, 3.05)
    q.grade(lambda v: (0.62, 0.86, 1.0) if v.z > 2.2 else (0.30, 0.68, 1.0))
    p.add(q.mat("plain", ICE, 0.05, 0, 0.32))
for k in range(8):
    x, l = -0.8 + k * 0.23, rng.uniform(0.5, 0.95)
    p.add(cyl(0.06, l, 6, 0.003).rx(180).at(x, -0.12, 3.05).mat("plain", "#d8f1ff", 0.05, 0, 0.3))

# 大きな雪だるま
p = Prop("snow_wall", ao=1.0, fine=0.7)
b1 = snowball(1.02, 2, 24, 14, 0.07, (0.98, 1.13, 0.92)).at(0, -0.1, 0.84)
b2 = snowball(0.72, 3, 22, 13, 0.06).at(0, -0.25, 2.12)
for q in (b1, b2):
    q.sharp = 180
    p.add(q.mat("snow", (1.25, 1.25, 1.28), 0.75))
q = lump(2.05, 3.3, 0.55, 9, 3)
q.sharp = 180
p.add(q)
q = lump(1.9, 1.6, 1.5, 3, 3).at(0, 0.85, 0)
q.sharp = 180
p.add(q)
p.add(lathe([(0.15, 0), (0.135, 0.10), (0.108, 0.24), (0.082, 0.38), (0.045, 0.53), (0.0, 0.60)], 14, False, sharp=180).rx(90).at(0, -0.90, 2.16).mat("plain", "#ff8420", 0.55))
for s in (-1, 1):
    p.add(ball(0.105, 16, 10).at(s * 0.25, -0.90, 2.36).mat("plain", "#17130f", 0.3), ball(0.03, 5, 4).at(s * 0.25 - 0.03, -1.0, 2.4).mat("plain", "#ffffff", 0.2, 0, 0.5))
    p.add(ball(0.1, 8, 5).scale(1.3, 0.4, 0.8).at(s * 0.42, -0.83, 2.10).mat("plain", "#ff8fa0", 0.7))
    p.add(tube([(s * 0.72, -0.2, 1.4), (s * 1.0, -0.4, 1.75), (s * 1.12, -0.5, 2.15)], [0.055, 0.045, 0.025], 6).mat("log", (0.8, 0.62, 0.5), 0.95), tube([(s * 1.02, -0.42, 1.8), (s * 1.22, -0.5, 1.92)], [0.03, 0.015], 5).mat("log", (0.8, 0.62, 0.5), 0.95))
    p.add(ball(0.13, 14, 9).scale(1, 0.8, 1.2).at(s * 1.13, -0.51, 2.24).mat("plain", "#e8322a", 0.85))
for k in range(5):
    a = (k - 2) * 0.27
    p.add(ball(0.045, 6, 4).at(math.sin(a) * 0.36, -0.93 + 0.05 * abs(k - 2), 1.95 - math.cos(a) * 0.13 + 0.05).mat("plain", "#17130f", 0.4))
for z in (0.75, 1.1, 1.42):
    p.add(ball(0.075, 12, 8).at(0, -1.24 + 0.11 * abs(z - 0.9) * 2 + (0.18 if z > 1.3 else 0), z).mat("plain", "#17130f", 0.4))
sc = lathe([(0.65, -0.01), (0.72, 0.03), (0.75, 0.10), (0.72, 0.17), (0.65, 0.21)], 30, False, sharp=180).at(0, -0.22, 1.48)
p.add(sc.mat("fabric", "#e8322a", 0.95), box(0.26, 0.1, 0.8, 0.03).rx(6).ry(6).at(0.34, -0.98, 0.86).mat("fabric", "#e8322a", 0.95), box(0.265, 0.104, 0.1).rx(6).ry(6).at(0.36, -0.985, 0.90).mat("fabric", "#fff4e4", 0.95))
p.add(lathe([(0.47, 0), (0.40, 0.04), (0.52, 0.66), (0.50, 0.68)], 28).at(0, -0.22, 2.72).mat("plain", "#3f78c8", 0.35, 0.2), lathe([(0.515, 0.62), (0.55, 0.65), (0.515, 0.69)], 28, False).at(0, -0.22, 2.72).mat("plain", "#6fa3e0", 0.35, 0.3), lathe([(0.5, 0), (0.42, 0.13), (0.2, 0.2), (0, 0.21)], 24, False, sharp=180).at(0, -0.22, 3.37).mat(*SNOW))

# ころがる雪玉
p = Prop("snow_mover", ao=0.3, ground=False)
q = snowball(0.70, 5, 22, 14, 0.10).ry(90)  # 転がる軸が X なので、玉の極も横へ向ける
# 転がっているのが分かる、巻きとった雪のすじ
p.add(q.mat("snow", (1, 1, 1), 0.8).grade(lambda v: tuple(c * (0.86 + 0.26 * (0.5 + 0.5 * math.sin(math.atan2(v.z, v.y) * 3 + v.x * 5))) for c in (0.93, 1.0, 1.10))))
r = random.Random(2)
for k in range(9):
    d = Vector((r.uniform(-0.8, 0.8), r.uniform(-1, 1), r.uniform(-1, 1))).normalized()
    t = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))).normalized()
    p.add(tube([d * 0.62, d * 0.76 + t * 0.06, d * 0.86 + t * 0.2], [0.04, 0.03, 0.012], 5).mat("log", (0.62, 0.42, 0.3), 0.95))
    e = Vector((r.uniform(-0.8, 0.8), r.uniform(-1, 1), r.uniform(-1, 1))).normalized()
    p.add(ball(0.09, 6, 4).scale(1.4, 0.5, 1).at(e.x * 0.70, e.y * 0.70, e.z * 0.70).mat("plain", ("#3f7a3a", "#d9482a", "#5a3a24")[k % 3], 0.8))

# ミニ雪だるま (毛糸の帽子)
p = Prop("snow_critter", ao=0.3)
q = snowball(0.36, 2, 16, 10, 0.05, (1.05, 1, 0.85)).at(0, 0, 0.26)
h = snowball(0.27, 3, 16, 9, 0.04).at(0, -0.02, 0.60)
for t in (q, h):
    t.sharp = 180
    p.add(t.mat("snow", (1.25, 1.25, 1.28), 0.7, 0, 0.04))
p.add(lathe([(0.262, 0), (0.29, 0.035), (0.262, 0.08)], 16, False).at(0, -0.02, 0.68).mat("fabric", "#fff4e4", 0.95), lathe([(0.255, 0), (0.245, 0.1), (0.15, 0.2), (0, 0.235)], 16, False, sharp=180).at(0, -0.02, 0.73).mat("rope", "#ff3a2a", 0.95), blob(0.085, 4, 0.2, 4, 1).at(0, -0.02, 0.99).mat("fabric", "#fff4e4", 0.95))
p.add(cyl(0.045, 0.22, 7, 0.004).rx(90).at(0, -0.26, 0.59).mat("plain", "#ff8420", 0.5))
for s in (-1, 1):
    p.add(ball(0.04, 7, 5).at(s * 0.1, -0.27, 0.655).mat("plain", "#17130f", 0.25), ball(0.035, 6, 4).scale(1.3, 0.5, 0.8).at(s * 0.17, -0.235, 0.565).mat("plain", "#ff8fa0", 0.7))
    p.add(tube([(s * 0.3, 0, 0.34), (s * 0.55, -0.06, 0.52)], [0.022, 0.012], 5).mat("log", (0.7, 0.5, 0.38), 0.95), ball(0.06, 7, 5).at(s * 0.56, -0.06, 0.54).mat("fabric", "#2f9ad8", 0.95))
p.add(lathe([(0.25, 0), (0.295, 0.02), (0.305, 0.05), (0.29, 0.085), (0.24, 0.10)], 22, False, sharp=180).at(0, -0.01, 0.405).mat("fabric", "#2f9ad8", 0.95), box(0.1, 0.05, 0.2, 0.015).rx(-8).at(0.14, -0.345, 0.26).mat("fabric", "#2f9ad8", 0.95))

# 世界の境目に渡す敷石 (となりの世界の地面との継ぎ目をかくす)
p = Prop("snow_sill", ao=0.2, ground=False)
for k in range(12):
    p.add(box(0.93, 0.62, 0.30, 0.02).at((k - 5.5) * 0.95, 0, -0.27).mat(*("log", (0.95, 0.86, 0.78), 0.95), turn=True))
