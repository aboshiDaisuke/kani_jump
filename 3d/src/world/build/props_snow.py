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

# 世界の境目に渡す敷石 (となりの世界の地面との継ぎ目をかくす)
p = Prop("snow_sill", ao=0.2, ground=False)
for k in range(12):
    p.add(box(0.93, 0.62, 0.30, 0.02).at((k - 5.5) * 0.95, 0, -0.27).mat(*("log", (0.95, 0.86, 0.78), 0.95), turn=True))


# === 名所と、道ぞいの店 =========================================================
# 名所 (駅・湖・温泉・雪まつり・水車・神社・氷の谷・ゲレンデ) は、1 周に 1 回だけ出る。

WARM = (1.0, 0.58, 0.24)
CREAM, REDW = "#fff2dc", "#c23a2c"
STONE = ("stonewall", (0.80, 0.84, 0.92), 0.9)
LOGS = ("log", (1.0, 0.86, 0.74), 0.95)


def shed(q, hidden):
    """見えない面を捨てて軽くする。hidden(面の向き) → 捨てるか"""
    q._bake_uv()
    keep = [k for k, f in enumerate(q.f) if not hidden(newell([q.v[i] for i in f]).normalized())]
    q.f, q.uv = [q.f[k] for k in keep], [q.uv[k] for k in keep]
    return q


def word(p, s, h, at, color=CREAM, emit=0.5, rz=0.0, d=0.05):
    """板から少し浮かせた文字。正面だけ (ふちの面は遠くから見えず、とても重い)"""
    p.add(shed(text(s, h, d, color, emit), lambda n: n.y > -0.9).rz(rz).at(*at))


def roof(p, w, d, y0, z0, rise, over=0.6, end=0.5, ridge="x", mat=OLD, th=0.34, seed=0, x=0.0, wall=None, ice=0, nu=8):
    """雪のつもった切妻の屋根。ridge = 棟の向き。wall を渡すと、妻の三角のかべも作る"""
    r = random.Random(seed)
    L, H = (w, d) if ridge == "x" else (d, w)
    drop = rise * over / (H / 2)
    ph = r.uniform(0, 6)
    n = Vector((0, rise, H / 2)).normalized()  # (よこ, 外むき, 上)

    def place(a, c, z):
        return Vector((x + a, y0 + d / 2 + c, z)) if ridge == "x" else Vector((x + c, y0 + d / 2 + a, z))
    for s in (-1, 1):
        flip = (s > 0) == (ridge == "x")  # 面の表が上を向く並び

        def board(u, v, lift=0.0, grow=0.0):
            u = 1 - u if flip else u
            a, c = (u - 0.5) * (L + 2 * end + grow), s * (H / 2 + over + grow / 3) * (1 - v)
            return place(a, c + s * n.y * lift, z0 - drop + (rise + drop) * v + n.z * lift)

        def snowy(u, v):
            low = 0.03 + 0.03 * math.sin(u * 15 + ph) + 0.02 * math.sin(u * 31 + ph)
            t = low + (1 - low) * v
            edge = 0.55 if u < 0.01 or u > 0.99 else 1.0
            return board(u, t, 0.05 + th * edge * min(1, 0.55 + v * 2) * (0.92 + 0.08 * math.sin(u * 19 + v * 4 + ph)), 0.10)
        p.add(sheet(board, 2, 1, thick=0.14, w=L, h=H * 0.7).mat(*mat))
        q = sheet(snowy, nu, 3, thick=th * 0.85, w=L, h=H * 0.7)
        q.sharp = 75
        p.add(shed(q, lambda m: m.z < -0.5).mat(*SNOW))
        if ice:
            for _ in range(ice):
                u, l = r.uniform(0.03, 0.97), r.uniform(0.25, 0.75)
                e = board(u, 0)
                p.add(lathe([(0.05, 0), (0, l)], 4, False).rx(180).at(e.x, e.y, e.z - 0.03).mat("plain", "#cfe6f7", 0.08, 0, 0.14))
    a = L / 2 + end + 0.05
    p.add(tube([place(-a, 0, z0 + rise + th * 0.86), place(0, 0, z0 + rise + th * 0.98), place(a, 0, z0 + rise + th * 0.86)], th * 0.8, 6).mat(*SNOW))
    if wall:
        for s in (-1, 1):
            t = [place(s * L / 2, -H / 2, z0), place(s * L / 2, H / 2, z0), place(s * L / 2, 0, z0 + rise)]
            p.add(fit_normals(Part(t, [(0, 1, 2)]), (s, 0, 0) if ridge == "x" else (0, s, 0)).mat(*wall))


def pane(p, x, y, z, w, h, rot=0.0, sign="window_lit", emit=0.9, frame="#4a2f1e", cap=True, bars=1):
    """明かりのついた窓。軽い作り"""
    q = [box(w + 0.18, 0.1, h + 0.18).at(0, 0, -0.09).mat("plain", frame, 0.8), plate(sign, w, h).at(0, -0.06, 0).mat("plain", (1, 1, 1), 0.6, 0, emit)]
    for k in range(bars):
        q.append(shed(box(0.06, 0.04, h), lambda m: m.y > -0.9).at((k + 1) * w / (bars + 1) - w / 2, -0.07, 0).mat("plain", frame, 0.8))
    if cap:
        q.append(snowcap(w + 0.3, 0.18, 0.12, int(abs(x) * 7 + z), 0.02, 3, 2).at(0, -0.09, -0.12))
    p.add(*[k.rz(rot).at(x, y, z) for k in q])


def logwall(p, w, d, h, y=0.0, x=0.0, mat=LOGS, r=0.2, z=0.0):
    """丸太を組んだ、かべ (正面と両わき)"""
    p.add(box(w - 0.1, d - 0.1, h + 0.9).at(x, y + d / 2, z - 0.9).mat("planks", (0.62, 0.45, 0.33), 0.9))
    n = round(h / (r * 1.75))
    for k in range(n):
        zz = z + (k + 0.5) * h / n
        p.add(shed(cyl(r, w + 0.6, 6), lambda q: q.y > 0.9 or q.x > 0.8).ry(90).at(x - w / 2 - 0.3, y + 0.02, zz).mat(*mat))
        for s in (-1, 1):
            p.add(cyl(r, d + 0.5, 6).rx(90).at(x + s * (w / 2 - 0.02), y + d + 0.1, zz + r * 0.5).mat(*mat))


def flagpole(p, x, y, h, colors, k=0):
    p.add(cyl(0.035, h, 5).at(x, y, 0).mat("plain", "#eef1f3", 0.4, 0.2))
    q = flag("", 0.9, 0.55, 0.06, 4, 2, k).at(x + 0.03, y, h - 0.05)
    p.add(q.mat("fabric", colors, 0.85))


# --- どこにでも置く、小さな物 ------------------------------------------------------

# かさをかぶった、お地蔵さん
p = Prop("s_jizo", ao=0.7)
p.add(box(2.6, 0.9, 0.3, 0.03).at(0, 0.1, 0).mat(*STONE), snowcap(2.6, 0.9, 0.1, 3, 0.02, 6, 3).at(0, 0.1, 0.29))
for k, (h, c) in enumerate(((0.95, REDW), (1.15, "#d9682e"), (0.88, REDW))):
    x = (k - 1) * 0.82
    p.add(lathe([(0.24, 0), (0.27, h * 0.35), (0.2, h * 0.72), (0.1, h * 0.78)], 10).at(x, 0, 0.3).mat(*g), ball(0.21, 10, 7).at(x, 0, 0.3 + h * 0.93).mat(*g))
    p.add(lathe([(0.29, h * 0.42), (0.25, h * 0.66), (0.13, h * 0.8)], 10, False).at(x, 0, 0.3).mat("fabric", c, 0.95))
    p.add(lathe([(0.42, 0), (0.22, 0.13), (0, 0.24)], 12).at(x, 0, 0.3 + h * 1.02).mat("thatch", (0.95, 0.80, 0.56), 1.0), lathe([(0.39, 0.03), (0.3, 0.15), (0.14, 0.25), (0, 0.28)], 10, False, sharp=180).at(x, 0, 0.3 + h * 1.04).mat(*SNOW))
    for s in (-1, 1):
        p.add(box(0.075, 0.02, 0.018).at(x + s * 0.075, -0.2, 0.3 + h * 0.95).mat("plain", "#3d4148", 0.8))

# 氷の灯ろう (ろうそくの明かりが、中からもれる)
p = Prop("s_candle", ao=0.4)
for x, y, k in ((-0.55, 0.05, 1.0), (0, -0.1, 1.25), (0.55, 0.08, 0.9)):
    p.add(lathe([(0.2 * k, 0), (0.17 * k, 0.44 * k), (0.12 * k, 0.44 * k), (0.11 * k, 0.36 * k), (0, 0.36 * k)], 9, False).at(x, y, 0).mat("plain", "#ffcf96", 0.12, 0, 0.75), lathe([(0.205 * k, 0), (0.2 * k, 0.12)], 9, False).at(x, y, 0.02).mat("plain", "#bfe2ff", 0.1, 0, 0.35))
    p.glow((x, y - 0.06, 0.62 * k), "#ffae56", 0.4 * k)
p.light((0, -0.3, 0.5), WARM, 1.7)

# 電球をまいた、もみの木
p = Prop("s_xmas", ao=1.2)
h, w = 6.4, 3.7
p.add(cyl(0.2, h * 0.2, 7, 0.14).at(0, 0, -0.1).mat("cedarbark", (0.8, 0.72, 0.68), 0.95))
p.cross("firsnow", 0, 0, 0.0, w, h, 3, 0.4, (1.12, 1.12, 1.12), 0.12, 0.35)
bulbs = ("#ffd35a", "#ff5a48", "#5ad0ff", "#8aff8a", "#ff9ad8")
for k in range(27):
    t = k / 27
    a, rr = t * 5.2 * 2 * PI, 1.52 * (1 - t) ** 0.9 + 0.1
    q = ball(0.085, 5, 4).at(math.cos(a) * rr, math.sin(a) * rr, 1.0 + t * 4.9).mat("plain", bulbs[k % 5], 0.3, 0, 1.0)
    q.keep = True
    p.add(q)
    if k % 4 == 0:
        p.glow((math.cos(a) * rr, math.sin(a) * rr, 1.0 + t * 4.9), bulbs[k % 5], 0.42)
st = []
for k in range(10):
    a = PI / 2 + k * PI / 5
    st.append(((0.42 if k % 2 == 0 else 0.18) * math.cos(a), (0.42 if k % 2 == 0 else 0.18) * math.sin(a)))
q = upright(st, 0.1).at(0, 0, 6.5).mat("plain", "#ffd64a", 0.3, 0, 1.0)
q.keep = True
p.add(q)
p.glow((0, -0.1, 6.5), "#ffd64a", 1.1).light((0, -1.4, 1.5), (1.0, 0.66, 0.34), 2.4)

# 雪にうもれた、小さな車
p = Prop("s_car", ao=0.7)
p.add(box(1.7, 3.3, 0.7, 0.16, 2).at(0, 0, 0.32).mat("plain", "#3f8fc4", 0.3), box(1.5, 1.7, 0.62, 0.2, 2).at(0, 0.3, 0.98).mat("plain", "#22343f", 0.1), box(1.72, 0.12, 0.2, 0.04).at(0, -1.62, 0.36).mat("plain", "#e9edee", 0.4))
q = [snowcap(1.5, 1.85, 0.42, 3, 0.05, 7, 6).at(0, 0.3, 1.52), snowcap(1.6, 1.0, 0.26, 5, 0.03, 6, 4).at(0, -1.05, 0.98)]
for k in q:
    k.sharp = 180
    p.add(k)
for s in (-1, 1):
    p.add(cyl(0.13, 0.05, 10).rx(90).at(s * 0.58, -1.64, 0.72).mat("plain", "#fff4d0", 0.2, 0, 0.7))
    for y in (-1.0, 1.05):
        for q in wheel(0.33, 0.2, "#dfe4e6"):
            p.add(q.at(s * 0.76, y, 0))
p.add(lump(2.6, 3.6, 0.3, 8))

# おみやげや おしるこの、小さな店。正面が大きく開いている
def stall(name, w, title, tone, board, roofmat, goods, seed):
    p = Prop(name, ao=1.4)
    r = random.Random(seed)
    d, h = 3.4, 2.75
    p.add(box(w, d - 1.1, h + 0.6).at(0, 1.1 + (d - 1.1) / 2, -0.6).mat("planks", tone, 0.9))
    for s in (-1, 1):
        p.add(box(0.24, 1.2, h + 0.6).at(s * (w / 2 - 0.12), 0.6, -0.6).mat("planks", tone, 0.9), box(0.26, 0.26, h).at(s * (w / 2 - 0.13), 0, 0).mat(*DARK))
    p.add(box(w - 0.4, 0.05, 1.6).at(0, 1.07, 1.0).mat("plain", "#ffc97a", 0.8, 0, 0.55), box(w - 0.1, 0.62, 1.0).at(0, 0.18, -0.02).mat("planks", tuple(c * 1.15 for c in tone), 0.85), box(w + 0.1, 0.86, 0.1).at(0, 0.16, 0.98).mat("hinoki", (1.0, 0.82, 0.6), 0.6))
    for z in (1.62, 2.12):  # おくの たな
        p.add(box(w - 0.6, 0.28, 0.05).at(0, 0.92, z).mat("hinoki", (0.8, 0.58, 0.4)))
        for k in range(6):
            c = goods[(k + int(z * 3)) % len(goods)]
            p.add((ball(0.13, 6, 4).at((k - 2.5) * w * 0.135, 0.88, z + 0.16) if (k + seed) % 2 else box(0.24, 0.16, 0.26).at((k - 2.5) * w * 0.135, 0.88, z + 0.05)).mat("plain", c, 0.5, 0, 0.12))
    if name == "s_stall1":  # おしるこ。大なべと、おわん
        p.add(cyl(0.42, 0.42, 14, 0.46).at(-0.9, 0.12, 1.08).mat("plain", "#30363c", 0.4, 0.6), cyl(0.41, 0.03, 14).at(-0.9, 0.12, 1.47).mat("plain", "#5a1f22", 0.3))
        for k in range(3):
            p.add(ball(0.1, 7, 4).scale(1, 1, 0.5).at(-1.06 + k * 0.16, 0.05 + 0.1 * (k % 2), 1.5).mat("plain", "#fffaf0", 0.6), lathe([(0.07, 0), (0.17, 0.13), (0.15, 0.13), (0, 0.09)], 10, False).at(0.2 + k * 0.45, 0.0, 1.08).mat("plain", "#b32a22", 0.3))
        for k in range(4):
            p.glow((-0.9 + 0.1 * math.sin(k * 2), 0.0, 1.75 + k * 0.33), "#3a3634", 0.4 + k * 0.12)
    elif name == "s_stall2":  # おみやげ。ミトンと ぼうし
        for k in range(5):
            c = goods[k % len(goods)]
            p.add(lathe([(0.17, 0), (0.18, 0.09), (0.14, 0.2), (0, 0.27)], 9, False).at(-1.4 + k * 0.7, 0.02, 1.08).mat("rope", c, 1.0), ball(0.07, 6, 4).at(-1.4 + k * 0.7, 0.02, 1.38).mat("plain", "#ffffff", 0.9))
    else:  # やきいもと、つつみ
        p.add(box(1.3, 0.66, 0.36, 0.04).at(-0.7, 0.12, 1.08).mat("rust", (0.9, 0.72, 0.62), 0.8), box(1.1, 0.5, 0.04).at(-0.7, 0.12, 1.42).mat("plain", "#ff7a2a", 0.8, 0, 0.7))
        for k in range(5):
            p.add(ball(0.1, 7, 5).scale(2.0, 0.9, 0.8).rz(k * 37).at(-1.1 + k * 0.2, 0.06 + 0.1 * (k % 2), 1.5).mat("plain", "#8a2f4a", 0.7))
        for k in range(3):
            p.add(box(0.3, 0.2, 0.3).at(0.5 + k * 0.4, 0.1, 1.08).mat("plain", ("#f4e7c8", "#e6c78f")[k % 2], 0.8))
    p.add(box(w - 0.2, 0.12, 0.74, 0.02).at(0, -0.72, 2.62).mat("plain", board, 0.6, 0, 0.12))
    word(p, title, 0.62, (0, -0.79, 2.66), CREAM, 0.75)
    roof(p, w, d + 0.2, -0.1, h + 0.62, 1.15, 0.45, 0.35, "x", roofmat, 0.32, seed, wall=("planks", tone, 0.9), ice=5)
    p.add(*[q.at(-w / 2 + 0.25, -0.72, 2.62) for q in lantern(0.22, 0.56, "lantern_red", 10, 0, 0.85, 6)])
    p.glow((-w / 2 + 0.25, -0.9, 2.3), "#ff9a50", 0.6).light((0, -0.8, 1.9), WARM, 3.0).glow((0, -0.1, 1.9), "#ffb45e", 1.4)
    return p


stall("s_stall1", 4.4, "おしるこ", (0.72, 0.42, 0.32), "#a62a20", ("planks", (0.5, 0.33, 0.28), 0.9), ("#b32a22", "#fff3dc", "#2f7a4a"), 2)
stall("s_stall2", 5.0, "おみやげ", (0.42, 0.56, 0.62), "#1f5f7a", ("planks", (0.36, 0.42, 0.48), 0.9), ("#e2453a", "#f4c23a", "#4aa3d8", "#ffffff", "#62b26f"), 3)
stall("s_stall3", 4.0, "やきいも", (0.80, 0.62, 0.36), "#b8641c", ("planks", (0.52, 0.42, 0.33), 0.9), ("#8a2f4a", "#f4c23a", "#fff3dc"), 4)

# 火の見やぐら (とおくに立つ)
p = Prop("s_yagura", ao=1.6)
for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
    p.add(tube([(a * 1.7, b * 1.7, -1.5), (a * 0.95, b * 0.95, 10.4)], 0.15, 5).mat(*DARK))
for k in range(4):
    z = 0.6 + k * 2.6
    t, t2 = 1.7 - 0.0635 * (z + 1.5), 1.7 - 0.0635 * (z + 4.1)
    for r90 in range(4):
        p.add(tube([(-t, -t, z), (t2, -t2, z + 2.6)], 0.07, 4).rz(r90 * 90).mat(*DARK), box(2 * t, 0.14, 0.14).at(0, -t, z).rz(r90 * 90).mat(*DARK))
p.add(box(3.1, 3.1, 0.2).at(0, 0, 10.2).mat(*OLD))
for r90 in range(4):
    p.add(box(3.1, 0.1, 0.12).at(0, -1.5, 11.2).rz(r90 * 90).mat(*DARK), box(0.14, 0.14, 2.7).at(-1.45, -1.45, 10.4).rz(r90 * 90).mat(*DARK), box(3.0, 0.05, 0.6).at(0, -1.48, 10.45).rz(r90 * 90).mat(*OLD))
p.add(lathe([(0.42, 0), (0.36, 0.2), (0.3, 0.55), (0, 0.72)], 12, False).at(0, 0, 11.7).mat("plain", "#c89a3a", 0.35, 0.7))
p.add(lathe([(2.5, 0), (0.9, 1.1), (0, 1.7)], 4).rz(45).at(0, 0, 13.0).mat(*OLD), lathe([(2.55, 0.05), (2.3, 0.4), (1.0, 1.4), (0, 2.0)], 4, False).rz(45).at(0, 0, 13.05).mat(*SNOW))
p.glow((0, 0, 12.0), "#ffb45e", 2.0)

# 丘の上の、大きなホテル (とおく)
p = Prop("s_hotel", ao=2.4)
p.add(box(17, 8, 13.5).at(0, 4, -2).mat("stucco", (0.94, 0.86, 0.74), 0.9), box(17.3, 8.3, 3.4).at(0, 4, -2).mat(*STONE))
for f in range(3):
    z = 2.2 + f * 3.1
    p.add(box(17.6, 0.9, 0.16).at(0, -0.4, z - 0.5).mat(*DARK), box(17.6, 0.08, 0.7).at(0, -0.82, z - 0.36).mat(*OLD), snowcap(17.6, 0.2, 0.16, f, 0.03, 10, 2).at(0, -0.82, z + 0.33))
    for k in range(6):
        if (k * 5 + f * 3) % 7:
            pane(p, -7 + k * 2.8, -0.03, z, 1.6, 1.7, cap=False)
    for s in (-1, 1):
        for y in (2, 5.6):
            pane(p, s * 8.53, y, z, 1.6, 1.5, 90 * s, cap=False)
for k in range(7):
    p.add(box(0.22, 0.2, 10.6).at(-8.4 + k * 2.8, -0.03, 1.0).mat(*DARK))
roof(p, 17, 8, 0, 11.5, 5.0, 1.0, 0.9, "x", DARK, 0.5, 5, wall=("stucco", (0.94, 0.86, 0.74), 0.9), nu=12)
for x in (-4.6, 4.6):
    p.add(box(2.4, 2.4, 2.2).at(x, 1.4, 12.4).mat("stucco", (0.94, 0.86, 0.74), 0.9))
    pane(p, x, 0.18, 12.9, 1.3, 1.3, cap=False)
    roof(p, 2.4, 2.6, 0.1, 14.5, 1.2, 0.3, 0.3, "y", DARK, 0.3, 2, x=x, wall=("stucco", (0.94, 0.86, 0.74), 0.9), nu=4)
p.glow((-4, -1.4, 5), "#ffb45e", 5).glow((4, -1.4, 5), "#ffb45e", 5)

# 雪をかぶった、とがった岩山 (とおく)
def crag(name, w, h, seed, n=20, m=9):
    p = Prop(name, ao=0, ground=False)
    ph = Vector((seed * 5.3, seed * 2.1, 0))
    v, f, tint = [], [], []
    for j in range(m + 1):
        for i in range(n + 1):
            x, y = (i / n - 0.5) * w, j / m * w * 0.42
            ridge = 1 - abs(noise.noise(Vector((x * 0.085, y * 0.1, 0)) + ph)) * 1.5
            fall = max(0, 1 - (abs(x) / (w / 2)) ** 1.7)
            z = h * fall * math.sin(min(1, j / m * 1.05) * PI / 2) * (0.42 + 0.58 * ridge) - 2.0
            v.append(Vector((x, y, z)))
        if j:
            b = j * (n + 1)
            f += [(b + i - n - 1, b + i - n, b + i + 1, b + i) for i in range(n)]
    q = fit_normals(Part(v, f, None, 24), (0, -0.4, 1))
    steep = [k for k, g_ in enumerate(q.f) if newell([q.v[i] for i in g_]).normalized().z < 0.50]
    r_ = q.copy()
    r_.f, r_.uv = [q.f[k] for k in steep], [q.uv[k] for k in steep]
    q.f, q.uv = [g_ for k, g_ in enumerate(q.f) if k not in set(steep)], [g_ for k, g_ in enumerate(q.uv) if k not in set(steep)]
    p.add(q.mat(*SNOW))
    if r_.f:
        p.add(r_.mat("rock", (0.62, 0.70, 0.84), 0.95))
    return p


crag("s_crag", 40, 21, 3)

# --- 4 スキー場 -----------------------------------------------------------------------

p = Prop("s_lodge", ao=1.8)
p.add(box(11.4, 8.4, 1.9).at(0, 4.1, -1.2).mat(*STONE))
logwall(p, 10.6, 7.6, 3.1, 0.2, z=0.6)
p.add(box(10.4, 7.4, 2.4).at(0, 4.1, 3.7).mat("planks", (0.80, 0.56, 0.38), 0.9))
p.add(box(11.4, 1.7, 0.2).at(0, -0.6, 3.6).mat("planks", (0.7, 0.5, 0.36), 0.85), box(11.4, 0.1, 0.1).at(0, -1.4, 4.65).mat(*DARK), snowcap(11.4, 0.2, 0.16, 3, 0.03, 10, 2).at(0, -1.4, 4.74))
for k in range(9):
    p.add(box(0.1, 0.08, 0.9).at(-5.4 + k * 1.35, -1.4, 3.78).mat(*DARK))
for x in (-5.4, -1.8, 1.8, 5.4):
    p.add(cyl(0.16, 3.7, 7).at(x, -1.3, 0).mat(*LOGS))
p.add(box(2.2, 0.14, 2.5).at(0, -0.02, 0.6).mat("plain", "#7a3a22", 0.7))
pane(p, 0, -0.1, 1.0, 1.7, 1.9, cap=False, bars=1)
for x in (-3.4, 3.4):
    pane(p, x, -0.12, 1.35, 2.3, 1.5, bars=3)
for x in (-3.4, 0, 3.4):
    pane(p, x, 0.34, 4.1, 1.8, 1.5, bars=1, cap=False)
for s in (-1, 1):
    for y in (2.2, 5.4):
        pane(p, s * 5.5, y, 1.5, 1.7, 1.4, 90 * s)
roof(p, 10.4, 7.8, 0.2, 6.0, 4.1, 1.3, 1.6, "y", ("planks", (0.62, 0.28, 0.22), 0.85), 0.46, 7, wall=("planks", (0.80, 0.56, 0.38), 0.9), ice=8, nu=10)
p.add(box(4.6, 0.14, 1.1, 0.03).at(0, 0.1, 7.0).mat("plain", "#1f4f78", 0.5, 0, 0.15))
word(p, "スキー ロッジ", 0.80, (0, 0.02, 7.12), "#ffffff", 0.7)
for s in (-1, 1):  # かべに かざった、スキーの板
    q = [box(0.15, 0.05, 2.2, 0.02).ry(s * 24).at(s * -0.45, 0.12, 8.2).mat("plain", ("#e2392c", "#2f8fd8")[s > 0], 0.35)]
    p.add(*q)
p.add(box(1.0, 1.0, 3.2).at(3.6, 5.6, 7.4).mat(*STONE), snowcap(1.1, 1.1, 0.3, 2, 0.05, 4, 4).at(3.6, 5.6, 10.6))
for k in range(4):
    p.glow((3.6 + k * 0.18, 5.6, 11.2 + k * 0.6), "#33323a", 0.7 + k * 0.25)
p.light((-3.4, -1.8, 1.8), WARM, 3.4).light((3.4, -1.8, 1.8), WARM, 3.4).glow((0, -0.5, 2.0), "#ffb45e", 2.4)

# 谷をわたる、ゴンドラの索道。ささえの塔は、道の両がわと 山の上
p = Prop("s_ropeway", ao=1.4)
for x, z0 in ((-13, 0), (13, 0), (-42, 4), (42, 4)):
    H = 13.0
    for a in (-1, 1):
        for b in (-1, 1):
            p.add(tube([(x + a * 0.8, b * 0.8, z0 - 1), (x + a * 0.32, b * 0.32, H)], 0.09, 4, False).mat("plain", "#c8452f", 0.5, 0.2))
    n = 5 if abs(x) < 20 else 0
    for k in range(n):
        za, zb = z0 + (H - z0) * k / n, z0 + (H - z0) * (k + 1) / n
        ta, tb = 0.8 - 0.48 * k / n, 0.8 - 0.48 * (k + 1) / n
        for r90 in range(4):
            p.add(tube([(-ta, -ta, za), (tb, -tb, zb)], 0.045, 3, False).rz(r90 * 90).at(x, 0, 0).mat("plain", "#c8452f", 0.5, 0.2))
    p.add(box(0.5, 5.6, 0.34, 0.03).at(x, 0, H).mat("plain", "#c8452f", 0.5, 0.2), snowcap(0.6, 5.6, 0.22, int(x), 0.03, 3, 6).at(x, 0, H + 0.34))
    for b in (-1, 1):
        for k in (-1, 1):
            p.add(cyl(0.2, 0.12, 10).rx(90).at(x + k * 0.5, b * 2.4 + 0.06, H + 0.02).mat("plain", "#30363c", 0.5, 0.4))
        p.add(box(1.4, 0.08, 0.1).at(x, b * 2.4, H + 0.05).mat("plain", "#30363c", 0.5, 0.4))
    p.add(lump(2.6, 2.6, 0.7, 5).at(x, 0, z0 - 0.1))
for b in (-1, 1):
    for x0, x1 in ((-80, -42), (-42, -13), (-13, 13), (13, 42), (42, 80)):
        p.add(rope((x0, b * 2.4, 13.22), (x1, b * 2.4, 13.22), 0.035, 0.0, 1, 4).mat("plain", "#2c3238", 0.6))


def gondola(p, x, c):
    """つりさげた、丸いゴンドラ。ロープの高さが z = 0"""
    p.add(tube([(x, 0, 0), (x, 0.28, -0.35), (x, 0, -0.95)], 0.05, 4).mat("plain", "#30363c", 0.5, 0.4))
    p.add(lathe([(0.55, -2.9), (0.92, -2.55), (0.98, -1.95), (0.9, -1.25), (0.5, -0.95), (0, -0.92)], 9, True, sharp=180).at(x, 0, 0).mat("plain", c, 0.3, 0.1))
    p.add(lathe([(0.99, -1.98), (0.96, -1.38)], 9, False).at(x, 0, 0).mat("plain", "#ffe2a4", 0.15, 0, 0.55))
    for k in range(4):
        p.add(box(0.1, 0.06, 0.66).at(0, -0.98, -2.0).rz(45 + k * 90).at(x, 0, 0).mat("plain", c, 0.3, 0.1))
    p.add(lathe([(0.75, -1.08), (0.6, -0.86), (0, -0.74)], 8, False, sharp=180).at(x, 0, 0).mat(*SNOW))


for name, sgn in (("s_gondola1", 1), ("s_gondola2", -1)):  # 20 m おきに ならぶ。1 台ぶん進んだら はじめに もどるので、切れ目なく流れて見える
    p = Prop(name, ao=0.3, ground=False)
    for k in range(6):
        gondola(p, sgn * (34 + k * 20), ("#e2392c", "#f4b41e", "#2f8fd8")[k % 3])

# 圧雪車
p = Prop("s_cat", ao=0.9)
for s in (-1, 1):
    tr = [(-1.7, 0.25), (-1.35, 0.0), (1.35, 0.0), (1.7, 0.25), (1.6, 0.75), (1.2, 0.92), (-1.2, 0.92), (-1.6, 0.75)]
    p.add(upright(tr, 0.72).rz(90).at(s * 0.95, 0, 0).mat("plain", "#23282d", 0.8))
    for k in range(9):
        p.add(box(0.8, 0.09, 0.07).at(s * 0.95, -1.4 + k * 0.35, 0.92).mat("plain", "#8d969c", 0.5, 0.5))
    for k in range(4):
        p.add(cyl(0.3, 0.06, 10).ry(90).at(s * 1.31 - 0.03, -1.05 + k * 0.7, 0.42).mat("plain", "#c4ccd0", 0.4, 0.5))
p.add(box(1.7, 2.9, 0.66, 0.08).at(0, 0.1, 0.66).mat("plain", "#d9342a", 0.3), box(1.7, 1.5, 1.15, 0.16, 2).at(0, -0.4, 1.3).mat("plain", "#24343f", 0.08), box(1.76, 1.56, 0.16, 0.06).at(0, -0.4, 2.42).mat("plain", "#d9342a", 0.3))
for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
    p.add(box(0.12, 0.12, 1.15).at(a * 0.79, -0.4 + b * 0.69, 1.3).mat("plain", "#d9342a", 0.3))
p.add(box(3.3, 0.12, 0.85, 0.03).rx(-12).at(0, -2.2, 0.12).mat("plain", "#f4b41e", 0.4, 0.2), box(0.2, 0.9, 0.16).at(-0.5, -1.8, 0.5).mat("plain", "#6d777d", 0.5, 0.4), box(0.2, 0.9, 0.16).at(0.5, -1.8, 0.5).mat("plain", "#6d777d", 0.5, 0.4), snowcap(1.7, 1.5, 0.2, 4, 0.03, 5, 4).at(0, -0.4, 2.57), box(1.3, 0.8, 0.5, 0.05).at(0, 1.05, 1.3).mat("plain", "#f2f2ee", 0.4))
for s in (-1, 1):
    p.add(cyl(0.12, 0.08, 9).rx(90).at(s * 0.55, -1.2, 2.32).mat("plain", "#fff2c0", 0.2, 0, 1.0))
    p.glow((s * 0.55, -1.35, 2.36), "#ffeab0", 0.7)
p.light((0, -3, 1.4), "#ffeab0", 2.6)

# スキーの板かけ、旗のついた門
p = Prop("s_skis", ao=0.6)
for s in (-1, 1):
    p.add(box(0.1, 0.7, 0.1).at(s * 1.3, 0, 0).mat(*DARK), box(0.1, 0.1, 1.15).at(s * 1.3, 0, 0).mat(*DARK))
p.add(box(2.8, 0.12, 0.12).at(0, 0, 1.1).mat(*DARK))
for k in range(8):
    c = ("#e2392c", "#2f8fd8", "#f4c23a", "#5ab86a", "#ff7ab0")[k % 5]
    q = tube([(0, 0, 0), (0, 0.05, 1.5), (0, -0.05, 1.75)], [0.06, 0.06, 0.03], 4).scale(1.1, 0.35, 1).rx(-9).at(-1.1 + k * 0.31, -0.24, 0)
    p.add(q.mat("plain", c, 0.35), box(0.12, 0.09, 0.2).rx(-9).at(-1.1 + k * 0.31, -0.18, 0.62).mat("plain", "#22262a", 0.6))
p.add(lump(3.0, 1.0, 0.18, 6))
p = Prop("s_gate", ao=0.4)
for i, c in enumerate(("#e2392c", "#2f7fd8")):
    x = i * 2.4 - 1.2
    p.add(cyl(0.03, 1.7, 5).at(x, 0, -0.2).mat("plain", c, 0.4), cyl(0.03, 1.7, 5).at(x + 0.75, 0, -0.2).mat("plain", c, 0.4))
    q = sheet(lambda u, v: Vector((x + u * 0.75, 0.03 * math.sin(u * 6), 0.65 + v * 0.75)), 3, 1, two=True).mat("fabric", c, 0.85, 0, 0.08)
    q.keep = True
    p.add(q)

# --- 5 山の駅 -----------------------------------------------------------------------------
# 道の上を、石のめがね橋がこえる。その上を小さな列車が走る。けた下 5 m 以上

p = Prop("s_viaduct", ao=2.4, fine=0)
TOP, SPAN, PIER = 6.7, 11.6, 1.7
x0 = -(SPAN / 2 + 3 * (SPAN + PIER))
# 1 枚の多角形のままだと面が細長くなるので、アーチごとに分ける
for k in range(7):
    a = x0 + k * (SPAN + PIER)
    arch_ = [(a + SPAN / 2 - SPAN / 2 * math.cos(PI * i / 10), 2.9 + 3.14 * math.sin(PI * i / 10)) for i in range(11)]
    p.add(upright(arch_ + [(a + SPAN, TOP), (a, TOP)], 3.5).mat(*STONE))
    ring = [((a + SPAN / 2 - (SPAN / 2 - 0.05) * math.cos(PI * i / 10)), 2.9 + 2.95 * math.sin(PI * i / 10)) for i in range(11)]
    out_ = [((a + SPAN / 2 - (SPAN / 2 + 0.5) * math.cos(PI * i / 10)), 2.9 + 3.46 * math.sin(PI * i / 10)) for i in range(11)]
    p.add(upright(ring + out_[::-1], 3.74).mat("granite", (0.84, 0.88, 0.96), 0.85))
    if k < 6:
        p.add(box(PIER, 3.5, TOP + 3.5).at(a + SPAN + PIER / 2, 0, -3.5).mat(*STONE), box(PIER + 0.3, 3.9, 0.35).at(a + SPAN + PIER / 2, 0, 2.6).mat("granite", (0.84, 0.88, 0.96), 0.85), snowcap(PIER + 0.4, 0.5, 0.16, k, 0.03, 4, 2).at(a + SPAN + PIER / 2, -1.85, 2.94))
        p.add(lump(2.6, 4.6, 0.8, k).at(a + SPAN + PIER / 2, 0, 0))
L = -2 * x0
p.add(box(L, 4.1, 0.3).at(0, 0, TOP).mat("granite", (0.84, 0.88, 0.96), 0.85))
for s in (-1, 1):
    for k in range(7):
        a = x0 + k * L / 7
        p.add(box(L / 7 - 0.04, 0.36, 0.62).at(a + L / 14, s * 1.86, TOP + 0.3).mat(*STONE))
        q = snowcap(L / 7 - 0.02, 0.44, 0.24, k + s, 0.04, 8, 2).at(a + L / 14, s * 1.86, TOP + 0.9)
        q.keep = True
        p.add(q)
    p.add(box(L, 0.08, 0.1).at(0, s * 0.55, TOP + 0.34).mat("rust", (0.7, 0.66, 0.66), 0.5, 0.5))
    for k in range(26 if s < 0 else 0):
        l = 0.3 + 0.5 * abs(math.sin(k * 2.7 + s))
        p.add(lathe([(0.055, 0), (0, l)], 4, False).rx(180).at(-16 + k * 1.28, s * 2.02, TOP + 0.02).mat("plain", "#cfe6f7", 0.08, 0, 0.14))
p.add(box(L, 2.4, 0.06).at(0, 0, TOP + 0.29).mat(*SNOW))
# 左の、高いホーム (手前がわ)
p.add(box(15, 3.0, 0.3).at(-16.5, -3.4, TOP + 0.35).mat("planks", (0.74, 0.56, 0.42), 0.9), snowcap(15, 0.7, 0.12, 2, 0.02, 10, 2).at(-16.5, -4.5, TOP + 0.64))
for k in range(4):
    x = -23.4 + k * 4.6
    p.add(box(0.26, 0.26, TOP + 3).at(x, -4.6, -2.6).mat(*DARK), tube([(x, -4.6, TOP - 1.6), (x, -2.6, TOP + 0.3)], 0.1, 4).mat(*DARK), box(0.2, 0.2, 2.7).at(x, -2.9, TOP + 0.6).mat(*DARK))
roof(p, 14.4, 2.6, -4.4, TOP + 3.3, 0.8, 0.3, 0.3, "x", OLD, 0.3, 5, x=-16.5, ice=6)
p.add(box(15, 0.08, 0.1).at(-16.5, -4.85, TOP + 1.6).mat(*DARK), box(15, 0.08, 0.1).at(-16.5, -4.85, TOP + 1.1).mat(*DARK))
p.add(box(4.4, 0.1, 1.05, 0.02).at(-13.6, -4.95, TOP + 1.95).mat("plain", "#f7f4ea", 0.5, 0, 0.3), box(4.4, 0.03, 0.14).at(-13.6, -5.02, TOP + 2.02).mat("plain", "#c8322a", 0.5, 0, 0.3))
word(p, "ゆきのえき", 0.74, (-13.6, -5.03, TOP + 2.2), "#2a2f36", 0.0)
p.light((-13, -5.6, TOP + 2), WARM, 4).light((-19, -5.6, TOP + 2), WARM, 4)
p.light((-3.4, -0.4, 5.0), WARM, 3.2).light((3.4, -0.4, 5.0), WARM, 3.2)
for s in (-1, 1):
    p.add(box(0.26, 0.26, 0.36).at(s * 5.55, -2.02, 3.6).mat("plain", "#ffd898", 0.4, 0, 1.0), box(0.36, 0.36, 0.08).at(s * 5.55, -2.02, 3.96).mat(*DARK))
    p.glow((s * 5.55, -2.2, 3.78), "#ffb45e", 0.9)

# 赤い 2 両の山の列車
p = Prop("s_train", ao=0.5, ground=False)
for c in (-1, 1):
    x = c * 5.1
    p.add(box(9.7, 2.3, 1.1, 0.1).at(x, 0, 0.6).mat("plain", "#c8281e", 0.3, 0.1), box(9.7, 2.3, 1.35, 0.1).at(x, 0, 1.62).mat("plain", "#fff0d2", 0.35), box(9.1, 1.7, 0.6).at(x, 0, 0.05).mat("plain", "#2a2e33", 0.8))
    p.add(box(9.9, 2.44, 0.16, 0.05).at(x, 0, 2.92).mat("plain", "#7a2018", 0.5), snowcap(9.6, 2.2, 0.3, c + 3, 0.04, 12, 5).at(x, 0, 3.06))
    for s in (-1, 1):
        for k in range(6):
            p.add(box(1.02, 0.03, 0.82).at(x - 3.7 + k * 1.48, s * 1.155, 1.86).mat("plain", "#ffd98c", 0.2, 0, 0.75))
        p.add(box(9.5, 0.03, 0.1).at(x, s * 1.16, 1.28).mat("plain", "#ffd24a", 0.4))
        for k in (-3.4, -2.3, 2.3, 3.4):
            p.add(cyl(0.36, 0.1, 10).rx(90).at(x + k, s * 0.8 + 0.05, 0.36).mat("plain", "#3a4046", 0.5, 0.4))
    e = x + c * 4.87
    for y in (-0.62, 0.62):
        p.add(box(0.04, 0.9, 0.85).at(e, y, 1.84).mat("plain", "#24343f", 0.1), cyl(0.17, 0.08, 10).ry(90).at(e - 0.04 + c * 0.02, y * 1.1, 1.0).mat("plain", "#fff2c0", 0.2, 0, 1.0))
    p.add(upright([(0, 0), (0.9, 0), (0, 0.8)], 2.2).scale(c, 1, 1).at(e, 0, 0.05).mat("plain", "#f4b41e", 0.4, 0.1))
p.add(box(0.8, 1.5, 2.0).at(0, 0, 0.7).mat("plain", "#2a2e33", 0.8))

# 駅の、木の建物。大きな時計
p = Prop("s_station", ao=1.8)
p.add(box(9.4, 6.4, 1.2).at(0, 3.1, -0.9).mat(*STONE))
logwall(p, 9.0, 6.0, 3.0, 0.1, z=0.3)
p.add(box(2.6, 0.16, 2.6).at(0, -0.06, 0.3).mat("plain", "#1f5a4a", 0.6))
for x in (-0.62, 0.62):
    pane(p, x, -0.16, 0.95, 0.95, 1.7, frame="#1f5a4a", cap=False)
for x in (-3.1, 3.1):
    pane(p, x, -0.14, 1.1, 1.9, 1.5, bars=3, frame="#1f5a4a")
for s in (-1, 1):
    for y in (1.8, 4.3):
        pane(p, s * 4.72, y, 1.2, 1.5, 1.3, 90 * s, frame="#1f5a4a")
RED = ("planks", (0.74, 0.22, 0.18), 0.8)
roof(p, 9.0, 6.2, 0, 3.4, 2.7, 1.1, 0.9, "x", RED, 0.42, 9, wall=("planks", (0.80, 0.56, 0.38), 0.9), ice=9, nu=10)
p.add(box(3.4, 1.8, 2.5).at(0, 0.6, 3.4).mat("planks", (0.80, 0.56, 0.38), 0.9))
roof(p, 3.4, 3.4, -0.4, 5.6, 1.7, 0.6, 0.6, "y", RED, 0.38, 4, wall=("planks", (0.80, 0.56, 0.38), 0.9), nu=6)
p.add(cyl(0.78, 0.14, 20).rx(90).at(0, -0.3, 5.15).mat("plain", "#1f5a4a", 0.5), cyl(0.68, 0.05, 20).rx(90).at(0, -0.42, 5.15).mat("plain", "#fffbe8", 0.4, 0, 0.7), box(0.07, 0.03, 0.5).at(0, -0.49, 5.12).mat("plain", "#20242a", 0.5), box(0.36, 0.03, 0.07).at(0.15, -0.49, 5.12).mat("plain", "#20242a", 0.5))
p.add(box(4.6, 0.14, 0.9, 0.02).at(0, -0.8, 3.38).mat("plain", "#f7f4ea", 0.5, 0, 0.25))
word(p, "ゆきのえき", 0.80, (0, -0.88, 3.42), "#1f5a4a", 0.0)
p.light((0, -1.4, 2.0), WARM, 3.6).light((-3.4, -1.2, 1.6), WARM, 2.6).light((3.4, -1.2, 1.6), WARM, 2.6).glow((0, -0.4, 1.8), "#ffb45e", 2.0)

# --- 6 こおった湖 --------------------------------------------------------------------------

p = Prop("s_lake", ao=0, ground=False)
r = random.Random(31)
N = 26
edge = []
for k in range(N):
    a = 2 * PI * k / N
    edge.append((13.2 * math.cos(a) * (1 + 0.06 * math.sin(a * 3)), 12.0 * math.sin(a) * (1 + 0.05 * math.sin(a * 2 + 1))))
# 中ほどは青く、岸へ行くほど白い氷
rings = [0.0, 0.45, 0.8, 1.0]
v, f, tint = [Vector((0, 0, 0))], [], [srgb("#7fb9dc")]
for j, k in enumerate(rings[1:]):
    for x, y in edge:
        v.append(Vector((x * k, y * k, 0)))
        tint.append(srgb(("#86bfe0", "#a9d3ea", "#eef7fd")[j]))
for i in range(N):
    f.append((0, 1 + i, 1 + (i + 1) % N))
    for j in range(2):
        a, b = 1 + j * N, 1 + (j + 1) * N
        f.append((a + i, b + i, b + (i + 1) % N, a + (i + 1) % N))
q = Part(v, f, None, 180)
q.tint = tint
p.add(q.mat("plain", (1, 1, 1), 0.12, 0.0))
for k in range(11):  # ひびわれ
    x, y, a = r.uniform(-9, 9), r.uniform(-8, 8), r.uniform(0, 6.28)
    pts = [Vector((x, y, 0.012))]
    for _ in range(4):
        a += r.uniform(-0.5, 0.5)
        pts.append(pts[-1] + Vector((math.cos(a), math.sin(a), 0)) * r.uniform(0.9, 1.7))
    for a_, b_ in zip(pts, pts[1:]):
        n = (b_ - a_).cross(Vector((0, 0, 1))).normalized() * 0.035
        p.add(fit_normals(Part([a_ - n, b_ - n, b_ + n, a_ + n], [(0, 1, 2, 3)]), (0, 0, 1)).mat("plain", "#ffffff", 0.5))
for k in range(7):
    a = k * 0.9 + 0.4
    q = lump(r.uniform(2.0, 3.6), r.uniform(1.4, 2.2), 0.28, k + 3)
    p.add(q.at(math.cos(a) * 9.5, math.sin(a) * 8.6, -0.06))

for i, (c, c2) in enumerate((("#f08a24", "#ffd98a"), ("#2f7fc0", "#a8dcff"), ("#d8433a", "#ffc0a0"))):
    p = Prop(f"s_tent{i + 1}", ao=0.9)
    R, H = 1.45, 1.95
    for k in range(6):  # 6 枚の布の、まるいテント。中の明かりで すけて見える
        def fn(u, v, k=k):
            a = (k + u) * PI / 3
            b = math.sin(v * PI / 2)
            rr = R * math.cos(v * PI / 2) ** 0.8 * (1 - 0.10 * math.sin(u * PI))
            return Vector((math.sin(a) * rr, -math.cos(a) * rr, H * b))
        if k == 5:
            continue
        p.add(fit_normals(sheet(fn, 3, 5, w=1.4, h=2.4), (math.sin((k + 0.5) * PI / 3), -math.cos((k + 0.5) * PI / 3), 0.4)).mat("fabric", (c, c2)[k % 2], 0.85, 0, 0.3))
        rib = [fn(0, v / 5) * 1.01 for v in range(6)]
        p.add(tube(rib, 0.03, 4, False).mat("plain", "#f2f2ee", 0.5))
    fr = lambda u, v: Vector((math.sin(-PI / 3 + u * PI / 3) * R * 0.72 * math.cos(v * PI / 2) ** 0.8, -math.cos(-PI / 3 + u * PI / 3) * R * 0.72 * math.cos(v * PI / 2) ** 0.8, H * 0.9 * math.sin(v * PI / 2)))
    p.add(fit_normals(sheet(fr, 2, 4), (-0.5, -0.8, 0.2)).mat("plain", "#ffd08a", 0.8, 0, 0.8))
    p.add(snowcap(0.9, 0.9, 0.16, i, 0.02, 4, 4).at(0, 0, H - 0.06))
    p.glow((-0.6, -1.2, 0.8), "#ffb45e", 1.2).light((-0.8, -1.7, 0.8), WARM, 2.2)

# 氷の穴と、つりざお、いす、バケツの魚
p = Prop("s_fishing", ao=0.5)
p.add(cyl(0.3, 0.02, 14).at(0, 0, 0).mat("plain", "#16405e", 0.05), lathe([(0.3, 0), (0.34, 0.07), (0.5, 0.05), (0.6, 0)], 12, False).mat(*SNOW))
p.add(tube([(0.75, 0.5, 0.45), (0.3, 0.15, 0.95), (0.02, 0.0, 1.0)], [0.025, 0.018, 0.008], 4).mat("plain", "#f4c23a", 0.4), tube([(0.02, 0, 1.0), (0.0, 0, 0.02)], 0.006, 3, False).mat("plain", "#ffffff", 0.4))
p.add(box(0.5, 0.42, 0.07, 0.02).at(0.95, 0.75, 0.42).mat("fabric", "#c8322a", 0.9), box(0.5, 0.05, 0.4).at(0.95, 0.96, 0.46).mat("fabric", "#c8322a", 0.9))
for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
    p.add(cyl(0.02, 0.44, 4).at(0.95 + a * 0.2, 0.75 + b * 0.17, 0).mat("plain", "#c4ccd0", 0.4, 0.6))
p.add(lathe([(0.17, 0), (0.22, 0.34), (0.2, 0.34), (0.18, 0.26)], 11, False).at(-0.65, 0.35, 0).mat("plain", "#4aa3d8", 0.4), cyl(0.185, 0.02, 10).at(-0.65, 0.35, 0.25).mat("plain", "#9ed2ea", 0.1))
for k in range(3):
    q = ball(0.09, 7, 5).scale(0.5, 0.45, 2.1).ry(16 - k * 16).at(-0.7 + k * 0.06, 0.3 + 0.05 * k, 0.4)
    p.add(q.mat("plain", "#dfe8ec", 0.2, 0.4), box(0.12, 0.02, 0.09).at(-0.65 + (k - 1) * 0.1, 0.3 + 0.05 * k, 0.56).mat("plain", "#b8c8d0", 0.3, 0.3))

# 木のさんばしと、こおりついた小舟
p = Prop("s_pier", ao=0.9)
for k in range(12):
    p.add(box(1.9, 0.44, 0.1).at(0, -k * 0.5, 0.36).mat("planks", (0.72, 0.56, 0.42), 0.9, turn=True))
for s in (-1, 1):
    for k in range(4):
        p.add(cyl(0.12, 1.5, 7).at(s * 0.92, -k * 1.85, -0.6).mat(*LOGS), ball(0.15, 7, 5).scale(1, 1, 0.7).at(s * 0.92, -k * 1.85, 0.92).mat(*SNOW))
p.add(snowcap(1.5, 3.4, 0.12, 4, 0.03, 5, 8).at(0.1, -2.9, 0.44))
q = [hull(3.4, 1.35, 0.55, thick=0.06).mat("planks", (0.36, 0.55, 0.62), 0.7), box(1.0, 0.24, 0.06).at(0, 0.3, 0.38).mat("hinoki", (0.9, 0.7, 0.5)), snowcap(0.9, 2.1, 0.26, 7, 0.02, 6, 7).at(0, 0.1, 0.18)]
p.add(*[k.rx(3).rz(28).at(2.3, -3.6, 0.02) for k in q])

# つりの小屋
p = Prop("s_boathouse", ao=1.6)
p.add(box(6.4, 4.6, 3.6).at(0, 2.3, -0.8).mat("planks", (0.40, 0.56, 0.60), 0.9))
for k in range(5):
    p.add(box(0.16, 0.12, 2.8).at(-3.1 + k * 1.55, -0.04, 0).mat("plain", "#eef1ee", 0.7))
p.add(box(1.4, 0.12, 2.1).at(-1.55, -0.05, 0).mat("plain", "#c8452f", 0.7))
pane(p, 1.5, -0.08, 0.95, 2.2, 1.1, bars=2, frame="#eef1ee")
for s in (-1, 1):
    pane(p, s * 3.23, 2.3, 1.0, 1.5, 1.1, 90 * s, frame="#eef1ee")
roof(p, 6.4, 4.8, 0, 2.8, 2.0, 0.8, 0.6, "x", ("planks", (0.42, 0.36, 0.36), 0.9), 0.4, 6, wall=("planks", (0.40, 0.56, 0.60), 0.9), ice=7)
p.add(box(4.2, 0.12, 0.8, 0.02).at(0.2, -0.86, 2.42).mat("plain", "#23507a", 0.5, 0, 0.15))
word(p, "わかさぎ つり", 0.64, (0.2, -0.93, 2.48), "#ffffff", 0.7)
fish = [(-0.55, 0), (-0.2, 0.2), (0.3, 0.16), (0.55, 0.02), (0.82, 0.2), (0.82, -0.2), (0.55, -0.02), (0.3, -0.16), (-0.2, -0.2)]
p.add(upright(fish[::-1], 0.1).scale(1.5).at(0, -0.3, 4.3).mat("plain", "#bfe4f4", 0.3, 0.2, 0.25), cyl(0.05, 0.05, 6).rx(90).at(-0.5, -0.4, 4.36).mat("plain", "#15181c", 0.4), box(0.1, 0.1, 1.0).at(0, -0.2, 3.4).mat(*DARK))
p.light((1.2, -1.4, 1.7), WARM, 3.2).glow((1.5, -0.4, 1.5), "#ffb45e", 1.4)

# --- 7 温泉宿 --------------------------------------------------------------------------------

p = Prop("s_ryokan", ao=2.0)
PL = ("stucco", (0.96, 0.90, 0.80), 0.9)
p.add(box(15.2, 8.6, 1.2).at(0, 4.2, -0.9).mat(*STONE), box(14.6, 8, 3.2).at(0, 4.2, 0.2).mat(*PL), box(13.2, 7, 3.0).at(0, 4.6, 3.9).mat(*PL), box(9.0, 6, 2.9).at(0, 4.8, 7.4).mat(*PL))
for z, w, y, n in ((0.3, 14.6, 0.2, 9), (3.9, 13.2, 1.1, 8), (7.4, 9.0, 1.8, 5)):
    step = w / n
    for k in range(n + 1):
        p.add(box(0.2, 0.18, 3.0).at(-w / 2 + k * step, y - 0.05, z).mat(*DARK))
    p.add(box(w + 0.1, 0.2, 0.2).at(0, y - 0.05, z + 2.55).mat(*DARK, turn=True), box(w + 0.1, 0.2, 0.2).at(0, y - 0.05, z + 0.5).mat(*DARK, turn=True))
    for k in range(n):
        x = -w / 2 + (k + 0.5) * step
        if z < 1 and abs(x) < 1.8:
            continue
        p.add(plate("shoji", step - 0.24, 1.75).at(x, y - 0.03, z + 0.72).mat("plain", (1, 1, 1), 0.6, 0, 0.95 if (k * 3 + int(z)) % 5 else 0.25))
    for s in (-1, 1):
        for k in range(2):
            pane(p, s * (w / 2 + 0.02), y + 2.0 + k * 2.6, z + 0.8, 1.7, 1.4, 90 * s, "shoji", 0.8, cap=False)
for z, w, y in ((3.7, 14.2, 0.35), (7.2, 10.4, 1.25)):  # ぬれ縁と、赤い手すり
    p.add(box(w, 1.2, 0.14).at(0, y + 0.3, z).mat("hinoki", (0.7, 0.46, 0.3), 0.8), box(w, 0.09, 0.09).at(0, y - 0.24, z + 0.95).mat("plain", "#b0402a", 0.6), box(w, 0.07, 0.07).at(0, y - 0.24, z + 0.55).mat("plain", "#b0402a", 0.6), snowcap(w, 0.16, 0.13, int(z), 0.02, 12, 2).at(0, y - 0.24, z + 1.03))
    for k in range(11):
        p.add(box(0.08, 0.08, 1.0).at(-w / 2 + k * w / 10, y - 0.24, z).mat("plain", "#b0402a", 0.6))
for z, w, y in ((3.3, 15.2, 0.2), (6.7, 13.8, 1.1)):  # 階の間の、短い屋根
    q = sheet(lambda u, v: Vector(((u - 0.5) * (w + 0.8), y - 1.15 * (1 - v), z - 0.25 + 0.55 * v)), 3, 1, thick=0.12, w=w, h=1.3)
    p.add(q.mat("kawara", (0.8, 0.85, 0.95), 0.6))
    q = sheet(lambda u, v: Vector(((u - 0.5) * (w + 0.95), y - 1.24 * (1 - v) - 0.02, z + 0.02 + 0.55 * v + 0.05 * math.sin(u * 40))), 14, 1, thick=0.24, w=w, h=1.3)
    p.add(q.mat(*SNOW))
roof(p, 9.4, 6.4, 1.6, 10.3, 3.0, 1.2, 0.9, "x", ("kawara", (0.8, 0.85, 0.95), 0.6), 0.5, 4, wall=PL, ice=8, nu=10)
for s in (-1, 1):  # 2 階の両はしの屋根
    roof(p, 2.4, 7.0, 1.1, 6.9, 1.1, 0.4, 0.6, "y", ("kawara", (0.8, 0.85, 0.95), 0.6), 0.36, 3, x=s * 5.6, wall=PL, nu=6)
# 玄関
for s in (-1, 1):
    p.add(box(0.3, 0.3, 2.9).at(s * 1.9, -1.7, 0.2).mat(*DARK))
roof(p, 4.4, 2.6, -2.0, 3.1, 1.3, 0.5, 0.4, "y", ("kawara", (0.8, 0.85, 0.95), 0.6), 0.4, 8, wall=("darkwood", (0.95, 0.76, 0.6), 0.85), nu=6)
p.add(box(3.2, 0.1, 2.3).at(0, 0.12, 0.3).mat("plain", "#ffc878", 0.8, 0, 0.7), *[q.at(0, -1.5, 2.75) for q in noren("noren", 3.2, 0.9, 3, emit=0.15)])
p.add(box(4.0, 0.14, 0.86, 0.02).at(0, -2.02, 2.95).mat(*OLD, turn=True))
word(p, "ゆきみの湯", 0.70, (0, -2.1, 3.02), "#ffe9b8", 0.8)
for s in (-1, 1):
    for q in lantern(0.36, 0.95, "lantern_white", 12, 0, 0.95, 6):
        p.add(q.at(s * 2.7, -1.6, 3.0))
    p.glow((s * 2.7, -1.9, 2.4), "#ffb45e", 1.3)
    p.light((s * 5, -1.6, 2.0), WARM, 4)
p.add(box(3.4, 1.8, 0.24).at(0, -1.0, 0).mat("granite", (0.84, 0.88, 0.96), 0.85))
p.light((0, -2.6, 2.4), WARM, 4).glow((0, -1.2, 1.6), "#ffb45e", 2.4)

# 露天ぶろ。岩のふちと、湯けむり、湯につかる おさる
p = Prop("s_roten", ao=1.0)
r = random.Random(5)
p.add(cyl(1, 0.02, 22).scale(3.1, 2.3, 1).at(0, 0, 0.42).mat("plain", "#6fd0cc", 0.04, 0, 0.16))
for k in range(17):
    a = 2 * PI * k / 17
    s = r.uniform(0.5, 0.85)
    p.add(blob(s, k, 0.22, 1.4, 1, (1.1, 0.9, 0.85)).at(math.cos(a) * 3.35, math.sin(a) * 2.5, 0.22).mat("rock", (0.66, 0.68, 0.74), 0.9))
    if k % 2:
        p.add(snowcap(s * 1.4, s * 1.1, 0.26, k, 0.02, 4, 3).at(math.cos(a) * 3.4, math.sin(a) * 2.55, 0.22 + s * 0.62))


def monkey(p, x, y, z, rot, k=1.0, towel=True):
    FUR, FACE = "#8d6a4c", "#f0a08c"
    q = [ball(0.34, 9, 6).at(0, 0, 0.62).mat("plain", FUR, 0.95), ball(0.42, 9, 6).scale(1, 0.85, 1).at(0, 0.04, 0.1).mat("plain", FUR, 0.95)]
    q += [ball(0.24, 9, 6).scale(1.05, 0.5, 1).at(0, -0.24, 0.6).mat("plain", FACE, 0.8), ball(0.1, 8, 5).scale(1.4, 0.7, 0.9).at(0, -0.36, 0.52).mat("plain", "#f7b8a4", 0.8)]
    for s in (-1, 1):
        q += [ball(0.1, 7, 5).scale(0.6, 0.6, 1).at(s * 0.34, 0, 0.64).mat("plain", FACE, 0.8), box(0.11, 0.02, 0.025).at(s * 0.1, -0.368, 0.67).mat("plain", "#3a231a", 0.6)]
        q += [ball(0.05, 6, 4).at(s * 0.17, -0.34, 0.56).mat("plain", "#ff7a70", 0.8)]
    if towel:
        q += [box(0.36, 0.3, 0.1).at(0, 0, 0.93).mat("fabric", "#ffffff", 0.95), box(0.1, 0.31, 0.104).at(0.08, 0, 0.93).mat("fabric", "#4aa3d8", 0.95)]
    p.add(*[shed(a, lambda n: n.z < -0.55 or n.y > 0.8).scale(k).rz(rot).at(x, y, z) for a in q])


monkey(p, -1.2, 0.5, 0.42, -12)
monkey(p, 0.1, 0.9, 0.42, 6, 0.9)
monkey(p, 1.5, 0.2, 0.42, 30, 1.05)
monkey(p, 0.7, -0.6, 0.40, -30, 0.66, False)
p.add(tube([(2.6, 2.4, 1.8), (2.3, 1.7, 1.6), (2.0, 1.2, 1.3)], 0.13, 6).mat("bamboo", (0.8, 0.9, 0.6), 0.6), tube([(2.0, 1.2, 1.28), (1.9, 1.05, 0.9), (1.88, 1.02, 0.43)], [0.05, 0.06, 0.09], 5).mat("plain", "#c9f2f0", 0.05, 0, 0.25), box(0.3, 0.3, 1.8).at(2.6, 2.4, 0).mat(*DARK))
p.add(lathe([(0.17, 0), (0.2, 0.2), (0.17, 0.2), (0.15, 0.06)], 10, False).at(-2.5, -2.0, 0.75).mat("hinoki", (1, 0.8, 0.55)))
for k in range(12):
    a = k * 2.4
    p.glow((math.cos(a) * 1.9, math.sin(a) * 1.3, 0.9 + (k % 4) * 0.62), ("#3f3a3c", "#37383e")[k % 2], 0.95 + (k % 4) * 0.28)
p.light((0, -1.2, 1.6), (1.0, 0.7, 0.42), 2.8)

# 足湯。屋根つき
p = Prop("s_ashiyu", ao=1.0)
p.add(box(4.0, 1.9, 0.5).at(0, 0, -0.1).mat("hinoki", (0.86, 0.62, 0.42), 0.7), box(3.4, 0.8, 0.02).at(0, 0, 0.4).mat("plain", "#6fd0cc", 0.04, 0, 0.16))
for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
    p.add(box(0.16, 0.16, 2.5).at(a * 1.95, b * 0.9, 0).mat(*DARK))
roof(p, 4.0, 2.0, -1.0, 2.5, 0.8, 0.35, 0.3, "x", OLD, 0.3, 3, ice=4)
p.add(box(1.7, 0.08, 0.5, 0.01).at(0, -1.02, 2.0).mat("plain", "#23507a", 0.6, 0, 0.1))
word(p, "あしゆ", 0.36, (0, -1.07, 2.07), "#ffffff", 0.7)
for k in range(6):
    p.glow((-1.4 + k * 0.56, 0, 0.75 + (k % 3) * 0.4), "#38383c", 0.6 + (k % 3) * 0.14)
p.light((0, -0.6, 1.8), WARM, 2.4)

# --- 8 雪まつり --------------------------------------------------------------------------------

SNW = ("snow", (1.12, 1.12, 1.16), 0.8)


def lights(p, w, y, z, colors, n=8):
    """台の下から、色の明かりで照らす"""
    for k in range(n):
        x = (k - (n - 1) / 2) * w / n
        p.add(box(0.26, 0.2, 0.16).at(x, y, z).mat("plain", colors[k % len(colors)], 0.4, 0, 1.0))
        if k % 2 == 0:
            p.glow((x, y - 0.1, z + 0.15), colors[k % len(colors)], 0.6)


def plinth(p, w, d, h, title, tone="#2b6ea8"):
    p.add(box(w, d, h + 0.8, 0.08).at(0, d / 2, -0.8).mat(*SNW), box(w - 1.2, 0.08, h * 0.62, 0.02).at(0, -0.02, h * 0.2).mat("plain", tone, 0.5, 0, 0.15))
    word(p, title, h * 0.60, (0, -0.08, h * 0.24), "#ffffff", 0.8)


# 雪のお城
p = Prop("s_castle", ao=1.8, fine=5)
plinth(p, 13.4, 8, 1.3, "ゆきまつり")
p.add(box(10, 5, 3.4).at(0, 5, 1.3).mat(*SNW), box(5.2, 4, 3.4).at(0, 5.4, 4.7).mat(*SNW))
arch2 = [(-0.95, 0), (0.95, 0), (0.95, 1.3), (0.67, 1.97), (0, 2.25), (-0.67, 1.97), (-0.95, 1.3)]
p.add(upright(arch2, 0.1).at(0, 2.46, 1.3).mat("plain", "#4aa8ff", 0.3, 0, 0.7), tube([(x * 1.12, 2.42, 1.3 + z * 1.06) for x, z in arch2[1:] + arch2[:1]], 0.17, 6).mat(*SNW))
for x, y, rr, h, c in ((-5.2, 3.0, 1.15, 5.4, "#ff8ac0"), (5.2, 3.0, 1.15, 5.4, "#ff8ac0"), (-2.7, 3.6, 0.8, 8.0, "#7ad0ff"), (2.7, 3.6, 0.8, 8.0, "#7ad0ff"), (0, 5.4, 1.35, 10.4, "#b79aff")):
    p.add(cyl(rr * 1.08, h, 12, rr).at(x, y, 1.3).mat(*SNW), lathe([(rr * 1.3, 0), (rr * 1.3, 0.5), (rr * 1.0, 0.5)], 12, False).at(x, y, 1.3 + h - 0.5).mat(*SNW))
    q = lathe([(rr * 1.34, 0), (rr * 0.72, rr * 1.2), (rr * 0.26, rr * 2.3), (0, rr * 2.9)], 12, True, sharp=60).at(x, y, 1.3 + h)
    p.add(q.mat("plain", c, 0.3, 0, 0.32), ball(0.2, 7, 5).at(x, y, 1.3 + h + rr * 2.95).mat("plain", "#fff0b0", 0.3, 0, 1.0))
    p.glow((x, y, 1.3 + h + rr * 2.95), "#ffe69a", 0.9)
    for z in (h * 0.45, h * 0.72):
        p.add(upright([(-0.24, 0), (0.24, 0), (0.24, 0.5), (0, 0.8), (-0.24, 0.5)], 0.08).at(x, y - rr * 1.04, 1.3 + z).mat("plain", "#ffd27a", 0.4, 0, 0.9))
for w, y, z in ((10, 2.5, 4.7), (5.2, 3.4, 8.1)):
    n = round(w / 0.9)
    for k in range(n):
        p.add(box(0.5, 0.5, 0.55, 0.05).at((k - (n - 1) / 2) * w / n, y + 0.2, z).mat(*SNW))
for k in range(5):
    p.add(box(2.6 - 0.1 * k, 0.4, 0.26).at(0, 0.9 + k * 0.4, 1.3 + k * 0.0).mat(*SNW))
lights(p, 12.6, -0.25, 0.0, ("#4aa8ff", "#b46aff", "#ff6ab0"), 9)
p.light((-3.6, 0.6, 2.2), (0.35, 0.6, 1.0), 4.6).light((3.6, 0.6, 2.2), (1.0, 0.45, 0.75), 4.6).light((0, 1.6, 5.4), (0.6, 0.5, 1.0), 4.6)

# 雪の大ガニ
p = Prop("s_snowcrab", ao=1.4)
plinth(p, 8.4, 5.4, 1.1, "おおきな カニ", "#c23a5a")


def lumpy(rx, ry, rz_, seed, sub=3):
    q = blob(1.0, seed, 0.03, 1.4, sub, (rx, ry, rz_))
    q.sharp = 180
    return q.mat(*SNW)


p.add(lumpy(2.35, 1.6, 1.75, 3).at(0, 2.7, 2.9))
for s in (-1, 1):
    p.add(tube([(s * 0.75, 2.0, 4.2), (s * 0.85, 1.9, 5.0)], 0.26, 8).mat(*SNW), lumpy(0.62, 0.6, 0.62, 4, 2).at(s * 0.9, 1.85, 5.4))
    p.add(ball(0.24, 10, 7).scale(1, 0.5, 1.2).at(s * 0.86, 1.28, 5.42).mat("plain", "#20262e", 0.3))
    p.add(tube([(s * 1.9, 2.4, 3.2), (s * 3.0, 2.0, 3.5), (s * 3.3, 1.8, 4.3)], [0.42, 0.36, 0.42], 8).mat(*SNW))
    p.add(lumpy(0.95, 0.6, 0.75, 6 + s, 2).at(s * 3.3, 1.7, 5.0))
    for k in (-1, 1):  # はさみ
        p.add(tube([(s * 3.3 + k * 0.5, 1.7, 5.3), (s * 3.3 + k * 0.72, 1.6, 6.0), (s * 3.3 + k * 0.22, 1.55, 6.6)], [0.42, 0.34, 0.08], 7).mat(*SNW))
    for k in range(3):
        p.add(tube([(s * 1.5, 2.6 + k * 0.4, 2.2), (s * (2.7 + 0.2 * k), 2.2 + k * 0.7, 2.3), (s * (3.0 + 0.3 * k), 1.9 + k * 0.8, 1.15)], [0.34, 0.28, 0.18], 7).mat(*SNW))
    p.add(ball(0.3, 9, 6).scale(1.2, 0.4, 0.8).at(s * 1.25, 1.42, 3.1).mat("plain", "#ff9ab0", 0.8, 0, 0.15))
sm = [(0.62 * math.sin(a), 1.02 + 0.06 * abs(math.sin(a)) ** 2, 2.95 - 0.36 * math.cos(a)) for a in [(-1 + k / 4) * 1.15 for k in range(9)]]
p.add(tube(sm, 0.07, 5).mat("plain", "#4a5a70", 0.7))
lights(p, 7.8, -0.25, 0.0, ("#ff6ab0", "#ffb03a"), 6)
p.light((-2, 0.2, 2.4), (1.0, 0.45, 0.6), 3.8).light((2, 0.2, 2.4), (1.0, 0.65, 0.35), 3.8)

# 雪うさぎと、ペンギンの小さな像
p = Prop("s_bunny", ao=0.9, fine=1.2)
p.add(box(2.7, 2.0, 1.3, 0.06).at(0, 0.3, -0.5).mat(*SNW))
p.add(lumpy(0.95, 0.72, 0.68, 7, 3).at(0, 0.3, 1.3))
for s in (-1, 1):
    p.add(ball(0.2, 9, 6).scale(1, 0.45, 2.7).ry(s * 14).rx(20).at(s * 0.3, 0.42, 2.2).mat("plain", "#5fae52", 0.6), ball(0.1, 8, 6).at(s * 0.32, -0.36, 1.5).mat("plain", "#d8241c", 0.25, 0, 0.3))
lights(p, 2.4, -0.82, 0.02, ("#ffb03a", "#7ad0ff"), 3)
p.light((0, -1, 0.9), (1.0, 0.7, 0.4), 1.8)

# 道をまたぐ、電球のひも
p = Prop("s_garland", ao=0.3, ground=False)
for s in (-1, 1):
    p.add(cyl(0.09, 7.3, 7).at(s * 5.4, 0, -0.3).mat(*LOGS), ball(0.16, 7, 5).at(s * 5.4, 0, 7.05).mat(*SNOW), lump(0.8, 0.8, 0.4, 4 + s).at(s * 5.4, 0, 0))
for j, (za, sag) in enumerate(((6.9, 0.9), (6.3, 0.55))):
    pts = [Vector((-5.4 + 10.8 * i / 16, 0.0, za - sag * (1 - (i / 8 - 1) ** 2))) for i in range(17)]
    p.add(tube(pts, 0.014, 3, False).mat("plain", "#2a2f36", 0.8))
    for i, c in enumerate(pts[1:-1]):
        q = ball(0.115, 5, 4).at(c.x, c.y, c.z - 0.13).mat("plain", bulbs[(i + j * 2) % 5], 0.3, 0, 1.0)
        q.keep = True
        p.add(q)
        if i % 3 == 1:
            p.glow((c.x, -0.05, c.z - 0.13), bulbs[(i + j * 2) % 5], 0.55)

# --- 9 水車小屋と、小川 ---------------------------------------------------------------------------

p = Prop("s_stream", ao=0, ground=False)
for s in (-1, 1):
    q = sheet(lambda u, v: Vector((s * (5.2 + 40 * (u if s > 0 else 1 - u)), (v - 0.5) * 5.2, 0)), 5, 1, w=40, h=5)
    p.add(fit_normals(q, (0, 0, 1)).mat("plain", "#2f6f92", 0.05, 0.1))
r = random.Random(4)
for k in range(26):
    s = r.choice((-1, 1))
    x, y = s * r.uniform(5.8, 26), r.uniform(-2.1, 2.1)
    if k % 3:
        p.add(fit_normals(Part([(x - 0.7, y, 0.015), (x, y - 0.05, 0.015), (x + 0.8, y, 0.015), (x, y + 0.05, 0.015)], [(0, 1, 2, 3)]), (0, 0, 1)).mat("plain", "#bfe2f2", 0.2, 0, 0.1))
    else:
        t = r.uniform(0.45, 0.9)
        p.add(blob(t, k, 0.2, 1.4, 1, (1.1, 0.9, 0.5)).at(x, y, 0.02).mat("rock", (0.66, 0.70, 0.78), 0.9), snowcap(t * 1.6, t * 1.3, 0.3, k, 0.03, 5, 4).at(x, y, t * 0.32))

p = Prop("s_bridge", ao=0, ground=False)
for s in (-1, 1):
    p.add(box(0.5, 9.0, 0.95).at(s * 4.75, 0, -0.25).mat(*STONE), box(0.5, 6.4, 2.75).at(s * 4.75, 0, -3.0).mat(*STONE))
    q = snowcap(0.6, 9.0, 0.26, 3 + s, 0.05, 4, 12).at(s * 4.75, 0, 0.69)
    p.add(q)
    for y in (-4.6, 4.6):
        p.add(box(0.8, 0.8, 1.2, 0.05).at(s * 4.85, y, -0.1).mat("granite", (0.84, 0.88, 0.96), 0.85), snowcap(0.9, 0.9, 0.3, int(y), 0.05, 4, 4).at(s * 4.85, y, 1.08))

p = Prop("s_mill", ao=1.6)
p.add(box(6.2, 5.6, 2.4).at(0, 2.8, -1.6).mat(*STONE), box(5.8, 5.2, 4.0).at(0, 2.8, 0.7).mat(*PL))
for x in (-2.85, -0.95, 0.95, 2.85):
    p.add(box(0.22, 0.16, 4.0).at(x, 0.16, 0.7).mat(*DARK))
for z in (0.7, 2.3, 4.5):
    p.add(box(5.9, 0.16, 0.2).at(0, 0.15, z).mat(*DARK, turn=True))
pane(p, 1.9, 0.12, 1.2, 1.3, 0.9, sign="shoji")
pane(p, 0, 0.12, 2.6, 1.3, 0.9, sign="shoji")
p.add(box(1.5, 0.12, 2.1).at(-1.9, 0.12, 0.1).mat("darkwood", (1.0, 0.7, 0.5), 0.85))
pane(p, -3.0, 2.6, 1.5, 1.6, 1.1, -90, "shoji")
roof(p, 5.8, 5.4, 0.1, 4.75, 2.9, 0.8, 0.8, "x", ("thatch", (0.72, 0.60, 0.46), 1.0), 0.46, 12, wall=PL, ice=7)
# 水車。右のかべの外で回る (軸は X)
R = 2.35
wx, wy, wz = 4.0, 2.6, 0.7
q = []
for sx in (-0.42, 0.42):
    for rr in (R, R * 0.8):
        ring = [Vector((sx, rr * math.cos(a), rr * math.sin(a))) for a in [2 * PI * k / 20 for k in range(21)]]
        q.append(tube(ring, 0.085, 4, False).mat("planks", (0.62, 0.42, 0.30), 0.9))
    for k in range(4):
        q.append(box(0.1, 2 * R, 0.16).at(0, 0, -0.08).rx(k * 45 + 11).at(sx, 0, 0).mat("planks", (0.56, 0.38, 0.27), 0.9))
for k in range(16):
    a = k * 22.5
    q.append(box(0.9, 0.05, 0.55).at(0, 0, R * 0.8).rx(a).mat("planks", (0.74, 0.52, 0.37), 0.9))
    if 60 < (a + 90) % 360 < 200 and k % 2 == 0:
        q.append(snowcap(0.9, 0.4, 0.16, k, 0.02, 3, 2).at(0, R * math.cos(math.radians(a)), R * math.sin(math.radians(a)) + 0.03))
q.append(cyl(0.22, 1.9, 8).ry(90).at(-0.95, 0, 0).mat(*LOGS))
p.add(*[k.at(wx, wy, wz) for k in q])
for k in range(9):
    a = 2 * PI * k / 9 + 0.2
    if math.sin(a) > -0.75:
        p.add(lathe([(0.05, 0), (0, 0.35 + 0.3 * (k % 3))], 4, False).rx(180).at(wx + 0.45 * (-1) ** k, wy + R * math.cos(a), wz + R * math.sin(a)).mat("plain", "#cfe6f7", 0.08, 0, 0.14))
p.add(box(0.7, 5.4, 0.16).at(wx, 6.0, wz + R + 0.1).mat("planks", (0.7, 0.52, 0.38), 0.9), *[box(0.1, 5.4, 0.3).at(wx + s * 0.35, 6.0, wz + R + 0.1).mat("planks", (0.7, 0.52, 0.38), 0.9) for s in (-1, 1)])
p.add(fit_normals(sheet(lambda u, v: Vector((wx - 0.28 + 0.56 * u, 3.3 - 1.1 * math.sin(v * 1.5), wz + R + 0.16 - 2.1 * v * v)), 1, 4), (0, -1, 0)).mat("plain", "#cdeef8", 0.05, 0, 0.3))
for y in (5.0, 8.4):
    p.add(box(0.16, 0.16, 5.4).at(wx, y, wz + R - 5.3).mat(*DARK))
p.light((0.6, -1.0, 1.8), WARM, 3.2).glow((1.9, -0.2, 1.6), "#ffb45e", 1.2)

# --- 10 きつねの神社 ----------------------------------------------------------------------------------

VER = "#d8351f"


def torii(p, w, h, r=0.2, x=0.0, y=0.0, snow=True, gaku=None):
    for s in (-1, 1):
        p.add(cyl(r, h, 10, r * 0.9).at(x + s * w / 2, y, 0).mat("plain", VER, 0.45), cyl(r * 1.25, h * 0.08, 10).at(x + s * w / 2, y, -0.05).mat("plain", "#1d1a1a", 0.5))
    p.add(box(w + r * 5, r * 1.3, r * 1.4).at(x, y, h * 0.80).mat("plain", VER, 0.45))
    e = w / 2 + r * 5
    for z, hh, dd, c in ((h, r * 1.5, r * 1.7, VER), (h + r * 1.5, r * 1.1, r * 2.4, "#1d1a1a")):
        q = sheet(lambda u, v: Vector((x + (u - 0.5) * 2 * (e + (r if c != VER else 0)), y - dd / 2, z + v * hh + 1.6 * r * abs(u * 2 - 1) ** 2.5)), 8, 1, thick=dd, w=w, h=hh)
        p.add(q.mat("plain", c, 0.45))
    if snow:
        q = sheet(lambda u, v: Vector((x + (u - 0.5) * 2 * (e + r), y + (v - 0.5) * r * 2.8, z + hh + 1.6 * r * abs(u * 2 - 1) ** 2.5 + r * (1.0 if 0.01 < u < 0.99 else 0.3) * (0.5 + 2 * v * (1 - v)))), 14, 4, thick=r * 0.5, w=w * 1.3, h=0.6)
        q.sharp = 180
        q.keep = True
        p.add(q.mat(*SNOW))
    p.add(box(r * 1.6, r * 1.0, h * 0.2).at(x, y, h * 0.83).mat("plain", VER, 0.45))
    if gaku:
        p.add(box(1.5, 0.16, h * 0.17, 0.03).rx(-8).at(x, y - r * 1.2, h * 0.83).mat("plain", "#1d1a1a", 0.5), box(1.32, 0.05, h * 0.17 - 0.16).rx(-8).at(x, y - r * 1.2 - 0.09, h * 0.83 + 0.08).mat("plain", "#e8b83a", 0.35, 0.4, 0.15))
        word(p, gaku, 0.46, (x, y - r * 1.2 - 0.18, h * 0.83 + 0.22), "#1d1a1a", 0.0)


p = Prop("s_bigtorii", ao=1.6)  # 道をまたぐ、大きな鳥居
torii(p, 10.6, 7.6, 0.36, gaku="ゆききつね")
for s in (-1, 1):
    p.add(lump(1.9, 1.9, 0.6, 5 + s).at(s * 5.3, 0, 0.2))
p = Prop("s_torii", ao=0.9, fine=0)  # 小さな鳥居。何本も ならべる
torii(p, 2.5, 3.0, 0.13)

p = Prop("s_shrine", ao=1.6)
p.add(box(7.4, 6.4, 1.8).at(0, 3.2, -0.5).mat(*STONE), box(7.6, 6.6, 0.14).at(0, 3.2, 1.3).mat("granite", (0.84, 0.88, 0.96), 0.85))
for k in range(5):
    p.add(box(2.9, 0.42, 0.27).at(0, -0.2 - 0.4 * (4 - k) + 0.0, k * 0.27 - 0.02).mat("granite", (0.84, 0.88, 0.96), 0.85))
p.add(box(4.6, 3.4, 2.7).at(0, 3.6, 1.44).mat("plain", "#f7f0e2", 0.8), box(1.8, 0.1, 2.0).at(0, 1.86, 1.5).mat("plain", "#ffbf6a", 0.8, 0, 0.7))
for x in (-2.35, -1.0, 1.0, 2.35):
    p.add(cyl(0.15, 2.8, 8).at(x, 1.85, 1.44).mat("plain", VER, 0.45))
for s in (-1, 1):
    p.add(cyl(0.16, 2.8, 8).at(s * 1.6, 0.5, 1.44).mat("plain", VER, 0.45), box(0.12, 3.4, 0.7).at(s * 3.0, 3.2, 1.44).mat("plain", VER, 0.45))
    for k in range(3):
        p.add(box(0.07, 0.1, 1.7).at(s * 1.68 + (k - 1) * 0.35, 1.86, 1.9).mat("plain", VER, 0.5))
p.add(box(5.2, 0.2, 0.3).at(0, 1.85, 4.05).mat("plain", VER, 0.45), box(3.7, 0.2, 0.28).at(0, 0.5, 4.05).mat("plain", VER, 0.45))
roof(p, 5.0, 4.4, 1.4, 4.3, 2.1, 1.1, 0.8, "x", ("thatch", (0.55, 0.46, 0.38), 1.0), 0.42, 5, wall=("plain", "#f7f0e2", 0.8), ice=6)
roof(p, 3.6, 2.4, -0.2, 4.3, 1.2, 0.5, 0.3, "y", ("thatch", (0.55, 0.46, 0.38), 1.0), 0.34, 6, wall=("plain", VER, 0.5), nu=6)
p.add(tube([(-1.5, 0.3, 3.75), (-0.7, 0.28, 3.5), (0, 0.28, 3.44), (0.7, 0.28, 3.5), (1.5, 0.3, 3.75)], [0.08, 0.13, 0.17, 0.13, 0.08], 7).mat("rope", (1.0, 0.86, 0.6), 1.0))
for x in (-0.8, 0, 0.8):
    p.add(box(0.2, 0.02, 0.5).at(x, 0.12, 2.95).mat("washi", (1, 1, 1), 0.9))
p.add(box(1.5, 0.6, 0.6, 0.03).at(0, 0.7, 1.44).mat(*OLD))
p.light((0, -0.4, 3.0), WARM, 3.6).glow((0, 1.2, 2.4), "#ffb45e", 1.7)

# 白いきつねの石像 (赤い前かけ)
p = Prop("s_fox", ao=0.8, fine=0)
W_ = ("plain", "#f6f7fa", 0.7)
p.add(box(1.0, 1.3, 0.8, 0.04).mat(*STONE), box(1.15, 1.45, 0.14, 0.02).at(0, 0, 0.8).mat("granite", (0.84, 0.88, 0.96), 0.85))
p.add(lathe([(0.36, 0), (0.38, 0.25), (0.26, 0.7), (0.17, 1.0)], 11, True, sharp=180).at(0, 0.12, 0.94).mat(*W_), ball(0.25, 11, 8).scale(1, 0.95, 0.9).at(0, 0.02, 2.05).mat(*W_), cyl(0.15, 0.36, 9, 0.035).rx(90).at(0, -0.12, 1.98).mat(*W_), ball(0.045, 6, 4).at(0, -0.48, 1.99).mat("plain", "#22181a", 0.4))
for s in (-1, 1):
    p.add(cyl(0.1, 0.36, 4, 0.0).scale(1, 0.5, 1).at(s * 0.15, 0.06, 2.2).mat(*W_), cyl(0.06, 0.24, 4, 0.0).scale(1, 0.4, 1).at(s * 0.15, 0.02, 2.22).mat("plain", "#e2503a", 0.7), box(0.12, 0.02, 0.03).ry(s * 24).at(s * 0.12, -0.2, 2.1).mat("plain", "#c22a1e", 0.5))
    p.add(cyl(0.085, 0.75, 7).at(s * 0.13, -0.26, 0.94).mat(*W_), ball(0.11, 7, 5).scale(1, 1.3, 0.7).at(s * 0.13, -0.32, 0.99).mat(*W_))
p.add(tube([(0, 0.42, 1.05), (0.1, 0.72, 1.35), (0.06, 0.66, 1.95), (0, 0.42, 2.5)], [0.1, 0.2, 0.2, 0.02], 9).mat(*W_))
p.add(lathe([(0.27, 0), (0.32, -0.02), (0.26, 0.12)], 10, False).at(0, 0.05, 1.66).mat("fabric", "#d8241c", 0.9), upright([(-0.24, 0), (0.24, 0), (0.17, -0.42), (0, -0.5), (-0.17, -0.42)][::-1], 0.04).rx(-12).at(0, -0.26, 1.74).mat("fabric", "#d8241c", 0.9))
p.add(snowcap(0.4, 0.3, 0.14, 3, 0.02, 4, 3).at(0, 0.0, 2.24), lump(1.7, 1.9, 0.24, 7))

# 絵馬かけと、手水
p = Prop("s_ema", ao=0.8, fine=0)
for s in (-1, 1):
    p.add(box(0.14, 0.14, 2.0).at(s * 1.4, 0, 0).mat("plain", VER, 0.45))
for z in (0.7, 1.15, 1.6):
    p.add(box(2.8, 0.07, 0.07).at(0, 0, z).mat("plain", VER, 0.45))
    for k in range(6):
        p.add(upright([(-0.17, 0), (0.17, 0), (0.17, 0.2), (0, 0.29), (-0.17, 0.2)], 0.03).ry((k * 37 % 11) - 5).at(-1.05 + k * 0.42, -0.07, z - 0.3).mat("hinoki", (1.0, 0.84, 0.6), 0.7), ball(0.05, 5, 4).scale(1, 0.3, 1).at(-1.05 + k * 0.42, -0.1, z - 0.18).mat("plain", ("#d8241c", "#2f7fc0", "#e8a02a")[k % 3], 0.6))
roof(p, 2.8, 0.8, -0.4, 2.0, 0.4, 0.2, 0.25, "x", OLD, 0.22, 2, nu=6)

# --- 11 氷の谷 -------------------------------------------------------------------------------------------

def cliff(name, w, h, seed):
    """つららの下がった、岩のかべ。正面が -Y"""
    p = Prop(name, ao=2.2)
    ph = Vector((seed * 3.1, seed * 1.7, 0))
    r = random.Random(seed)

    def fn(u, v):
        x = (u - 0.5) * w
        ledge = 0.9 * math.floor(v * 4) + 0.7 * min(1, (v * 4 % 1) * 4)
        n1 = noise.noise(Vector((x * 0.28, v * 2.2, 0)) + ph)
        n2 = noise.noise(Vector((x * 0.75, v * 5, 3)) + ph)
        top = h * (0.86 + 0.24 * noise.noise(Vector((x * 0.22, 0, 7)) + ph))
        side = 2.4 * abs(u * 2 - 1) ** 6
        return Vector((x, ledge * 0.55 + n1 * 2.3 + n2 * 0.7 + side, -1.0 + (top + 1) * v))
    q = fit_normals(sheet(fn, 19, 11, w=w, h=h), (0, -1, 0.1))
    q.sharp = 34
    up = {k for k, f in enumerate(q.f) if newell([q.v[i] for i in f]).normalized().z > 0.52}
    s = q.copy()
    s.f, s.uv = [q.f[k] for k in up], [q.uv[k] for k in up]
    q.f, q.uv = [f for k, f in enumerate(q.f) if k not in up], [f for k, f in enumerate(q.uv) if k not in up]
    p.add(q.mat("rock", (0.52, 0.62, 0.80), 0.9))
    if s.f:
        p.add(s.mat(*SNOW))
    # 上に つもった雪
    crest = [fn(k / 12, 1) for k in range(13)]
    p.add(tube([c + Vector((0, 0.5, 0.05)) for c in crest], [0.8 + 0.2 * math.sin(k * 1.7) for k in range(13)], 7).mat(*SNOW))
    back = fit_normals(sheet(lambda u, v: fn(u, 1) + Vector((0, 0.4 + 9 * v, 0.6 + 1.2 * v)), 12, 2), (0, 0, 1))
    p.add(back.mat(*SNOW))
    # つらら。太い物と細い物を、かたまりで下げる
    for g_ in range(6):
        u0, v0 = (g_ + 0.5) / 6 + r.uniform(-0.05, 0.05), r.choice((0.72, 0.86, 0.97))
        for k in range(7):
            c = fn(min(0.98, max(0.02, u0 + (k - 3) * 0.017)), v0)
            l = r.uniform(0.35, 0.7) * h * 0.55 * (1 - abs(k - 3) * 0.16)
            rr = 0.14 + 0.05 * (3 - abs(k - 3))
            q = lathe([(rr, 0), (rr * 0.85, l * 0.3), (rr * 0.5, l * 0.7), (0, l)], 5, False).rx(180).at(c.x, c.y - 0.28, c.z + 0.15)
            q.grade(lambda v, c=c, l=l: tuple(a + (b - a) * min(1, max(0, (c.z - v.z) / l)) for a, b in zip((0.80, 0.93, 1.0), (0.34, 0.68, 0.98))))
            p.add(q.mat("plain", "#ffffff", 0.06, 0, 0.26))
    # こおった滝
    c = fn(0.5, 0.95)
    for k in range(9):
        x = c.x + (k - 4) * 0.42
        zt = c.z - 0.2 * abs(k - 4)
        q = tube([(x, c.y - 0.2, zt), (x * 1.02, c.y - 0.75, zt * 0.6), (x * 1.05, c.y - 1.15 - 0.2 * (k % 2), zt * 0.25), (x * 1.08, c.y - 1.35, -0.6)], [0.24, 0.32, 0.38, 0.5], 5, False)
        q.grade(lambda v: tuple(a + (b - a) * min(1, max(0, v.z / h)) for a, b in zip((0.42, 0.74, 1.0), (0.85, 0.95, 1.0))))
        p.add(q.mat("plain", "#ffffff", 0.08, 0, 0.24))
    p.light((c.x - 3, -2.6, 2.4), (0.35, 0.7, 1.0), 4.2).light((c.x + 3, -2.6, 2.4), (0.35, 0.7, 1.0), 4.2)
    return p


cliff("s_cliff1", 17, 11, 3)

# 道をまたぐ、氷のアーチ。下は 5 m 以上あく
p = Prop("s_icearch", ao=1.6)
r = random.Random(6)
for y, k in ((-0.9, 1.0), (0.4, 1.1), (1.6, 0.94)):
    pts, rs = [], []
    for i in range(17):
        a = PI * i / 16
        pts.append(Vector((-math.cos(a) * 6.5 * k + 0.2 * math.sin(i * 2.1), y + 0.35 * math.sin(i * 1.3 + k * 9), -0.6 + 7.6 * k * math.sin(a) ** 0.72)))
        rs.append(0.62 + 0.42 * abs(math.cos(a)) + 0.1 * math.sin(i * 2.7 + y))
    q = tube(pts, rs, 9)
    q.sharp = 40
    q.grade(lambda v: tuple(a + (b - a) * min(1, max(0, v.z / 7.5)) for a, b in zip((0.30, 0.62, 0.98), (0.80, 0.94, 1.0))))
    p.add(q.mat("plain", "#ffffff", 0.07, 0, 0.22))
sn = sheet(lambda u, v: Vector((-math.cos(0.75 + u * (PI - 1.5)) * 6.6, -1.2 + 3.2 * v, 0.25 + 7.5 * math.sin(0.75 + u * (PI - 1.5)) ** 0.72 + 0.35 * math.sin(v * PI))), 14, 3, thick=0.3, w=11, h=3)
sn.sharp = 180
p.add(sn.mat(*SNOW))
for k in range(17):
    x = -4.6 + k * 0.575
    a = math.acos(max(-1, min(1, x / 6.5)))
    z = -0.6 + 7.6 * math.sin(a) ** 0.72 - 0.55
    l = min(z - 4.95, r.uniform(0.5, 1.3))
    if l > 0.25:
        p.add(lathe([(0.13, 0), (0.09, l * 0.5), (0, l)], 6, False).rx(180).at(x, -1.0 + 0.5 * (k % 3), z).mat("plain", "#bfe6ff", 0.06, 0, 0.35))
p.light((-3.8, -0.8, 4.2), (0.35, 0.7, 1.0), 4.0).light((3.8, -0.8, 4.2), (0.35, 0.7, 1.0), 4.0)

# 光る氷の結晶
for i in range(2):
    p = Prop(f"s_crystal{i + 1}", ao=0.6)
    r = random.Random(i + 20)
    c = ("#7ad4ff", "#a8b8ff")[i]
    for k in range(7):
        h = (2.3, 1.6, 1.3, 1.0, 1.4, 0.8, 0.7)[k] * (1 - 0.18 * i)
        a = k * 2.4
        rr = 0.0 if k == 0 else r.uniform(0.3, 0.6)
        w = 0.10 + h * 0.10
        q = lathe([(w * 0.8, 0), (w, h * 0.72), (0, h)], 6, False, sharp=20).rx(r.uniform(-22, 22) if k else 4).ry(r.uniform(-24, 24) if k else 6).at(math.cos(a) * rr, math.sin(a) * rr * 0.7, -0.1)
        q.grade(lambda v, h=h, c=c: tuple(a_ * (0.55 + 0.6 * min(1, max(0, v.z / h))) for a_ in srgb(c)))
        p.add(q.mat("plain", c, 0.05, 0, 0.5))
    p.add(lump(1.7, 1.3, 0.3, 5))
    p.glow((0, -0.2, 0.9), ("#2f7fb0", "#4a55b0")[i], 1.5).light((0, -0.8, 0.9), (0.4, 0.75, 1.0), 2.2)


# うらの面と、床の下の面は、どこからも見えない。捨てて軽くする
for n in ("s_lodge", "s_station", "s_ryokan", "s_boathouse", "s_mill", "s_stall1", "s_stall2", "s_stall3", "s_shrine", "s_hotel", "s_castle", "s_snowcrab", "s_bunny", "s_ema", "s_yagura", "s_ashiyu", "s_viaduct", "s_jizo", "s_skis", "s_car", "s_cat", "s_lake"):
    P_ = REGISTRY[n]
    for q in P_.parts:
        if q.sign is None and len(q.f) > 1 and not (n == "s_viaduct" and max(v.x for v in q.v) - min(v.x for v in q.v) > 8):
            low = min(v.z for v in q.v) < 2.4
            shed(q, lambda m: m.y > 0.9 or (low and m.z < -0.9))
            if len(q.f) < 6 and len(q.v) == 8:  # 細い棒の、はしの小さな面
                keep = [k for k, f in enumerate(q.f) if newell([q.v[i] for i in f]).length > 0.045]
                q.f, q.uv = [q.f[k] for k in keep], [q.uv[k] for k in keep]
    P_.parts = [q for q in P_.parts if q.f]
