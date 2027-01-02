"""にぎやか商店街の小物と障害物。店の正面は -Y、間口は 6 m。"""
from shapes import *
from shops import barber_room, poster, soba_room, yarn_room

W = 6.0
rng = random.Random(21)


def quad(name, w, h, emit=0.0, tint=(1, 1, 1), rough=0.5):
    return plate(name, w, h).mat("plain", tint, rough, 0, emit)


def window(p, x, y, z, w, h, lit=False, frame="#e9e6de", sill=True, rail=None):
    """2 階の窓。枠・引き違いのさん・窓台・手すり"""
    p.add(quad("window_lit" if lit else "window_dark", w, h, 0.55 if lit else 0.04, (1, 1, 1), 0.12).at(x, y - 0.005, z))
    f = 0.055
    for a, b, c, d in ((x, z - f, w + 2 * f, f), (x, z + h, w + 2 * f, f)):
        p.add(box(c, 0.09, d).at(a, y - 0.03, b).mat("plain", frame, 0.5))
    for a in (x - w / 2 - f / 2, x, x + w / 2 + f / 2):
        p.add(box(f, 0.08, h).at(a, y - 0.03, z).mat("plain", frame, 0.5))
    if sill:
        p.add(box(w + 0.24, 0.17, 0.05).at(x, y - 0.07, z - f - 0.05).mat("concrete", (0.9, 0.9, 0.88), 0.9))
    if rail:
        for k in range(9):
            p.add(box(0.022, 0.022, 0.5).at(x - w / 2 + k * w / 8, y - 0.28, z - 0.05).mat("plain", rail, 0.5))
        for zz in (-0.05, 0.44):
            p.add(box(w + 0.05, 0.035, 0.035).at(x, y - 0.28, z + zz).mat("plain", rail, 0.5))
        for s in (-1, 1):
            p.add(box(0.03, 0.28, 0.03).at(x + s * w / 2, y - 0.14, z + 0.44).mat("plain", rail, 0.5))


def aircon(p, x, y, z):
    p.add(box(0.78, 0.3, 0.56, 0.02).at(x, y - 0.2, z).mat("plain", "#dcdcd6", 0.6))
    p.add(cyl(0.2, 0.02, 12).rx(90).at(x - 0.12, y - 0.35, z + 0.28).mat("plain", "#3b3e42", 0.6))
    p.add(tube([(x + 0.36, y - 0.08, z + 0.1), (x + 0.46, y - 0.04, z - 0.1), (x + 0.46, y - 0.04, z - 1.4)], 0.03, 5, False).mat("plain", "#cfcabd", 0.7))


def awning(p, y, z, w, depth, c1, c2, stripes=12, drop=0.55, val=0.2):
    n = stripes
    for k in range(n):
        x0 = -w / 2 + w * k / n
        c = c1 if k % 2 == 0 else c2
        def fn(u, v, x0=x0):
            return Vector((x0 + u * w / n, y - depth * v, z - drop * v - 0.03 * math.sin(v * PI)))
        q = fit_normals(sheet(fn, 1, 2, w=w / n, h=depth), (0, 0, 1)).mat("fabric", c, 0.9)
        p.add(q)
        u = q.copy().mat("fabric", tuple(t * 0.75 for t in srgb(c)), 0.95)
        u.f = [tuple(reversed(g)) for g in u.f]
        u.uv = [list(reversed(g)) for g in u.uv]
        p.add(u.at(0, 0, -0.02))
        p.add(upright([(x0, 0), (x0 + w / n, 0), (x0 + w / n, -val * 0.75), (x0 + w / n / 2, -val), (x0, -val * 0.75)][::-1], 0.012).at(0, y - depth, z - drop).mat("fabric", c, 0.9))
    for s in (-1, 1):
        p.add(tube([(s * w / 2, y, z - drop - 0.25), (s * w / 2, y - depth, z - drop - 0.02)], 0.018, 4).mat("plain", "#d8d8d4", 0.5))


def kawara_roof(p, w, y0, y1, z0, z1, over=0.35, two=None):
    """かわら屋根の片流れ。y0 (軒先, z0) から y1 (棟, z1) へ"""
    n = max(4, round((w + 2 * over) / 0.6))
    def fn(u, v):
        return Vector(((u - 0.5) * (w + 2 * over), y0 + (y1 - y0) * v, z0 + (z1 - z0) * v + 0.10 * (v - 0.5) ** 2 - 0.02))
    p.add(fit_normals(sheet(fn, n, 4, thick=0.12, w=w + 2 * over, h=math.hypot(y1 - y0, z1 - z0)), (0, -0.4, 1)).mat("kawara", (1.0, 1.0, 1.0), 0.5))
    # 軒先の丸がわら
    m = round((w + 2 * over) / 0.3)
    for k in range(m):
        p.add(cyl(0.062, 0.1, 6).rx(90).at((k + 0.5 - m / 2) * 0.3, y0 + 0.02, z0 - 0.02).mat("plain", "#50565e", 0.5))


def base(name, wall, tint, h=6.6, depth=5.5, corner=None, fine=2.2):
    """店 1 軒の箱。1 階の正面 (x -2.75..2.75, z 0.12..2.75) が開いている"""
    p = Prop(name, ao=1.6, fine=fine)
    c = corner or wall
    for s in (-1, 1):
        p.add(box(0.28, depth, h).at(s * (W / 2 - 0.14), depth / 2, 0).mat(wall, tint, 0.85))
    p.add(box(W - 0.56, 0.3, h - 2.75).at(0, 0.15, 2.75).mat(wall, tint, 0.85))
    p.add(box(W - 0.56, 2.4, 0.12).at(0, 1.2, 0).mat("concrete", (0.72, 0.70, 0.68), 0.9))
    p.add(box(W - 0.56, 2.3, 0.05).at(0, 1.2, 2.72).mat("plain", "#f4ead8", 0.8, 0, 0.25))
    for s in (-1, 1):
        p.add(box(0.04, 2.2, 2.65).at(s * (W / 2 - 0.30), 1.15, 0.1).mat("plain", "#e8dcc6", 0.8, 0, 0.12))
    return p


def inside(p, name, y=1.9, w=5.44, z=0.12, h=2.62, emit=0.62):
    p.add(quad(name, w, h, emit, (1, 1, 1), 0.8).at(0, y, z))
    p.light((0, -0.7, 2.2), (1.0, 0.72, 0.42), 2.6)


def room(p, fill):
    """棚の絵のかわりに、shops.py の中身を入れる"""
    fill(p, 0, 1.9, 0.12, 5.44, 2.6, 1.7)
    p.light((0, -0.7, 2.2), (1.0, 0.72, 0.42), 2.6)


def glass_front(p, frame="#3a3f45", door=1, y=0.12, z=0.12, h=2.4, low=0.0, low_mat=("tiles", (0.9, 0.9, 0.9))):
    """サッシの枠。door 番目の区画が入り口"""
    n = 4
    w = 5.44 / n
    for k in range(n + 1):
        p.add(box(0.07, 0.08, h).at(-2.72 + k * w, y, z).mat("plain", frame, 0.4, 0.4))
    p.add(box(5.5, 0.09, 0.08).at(0, y, z + h).mat("plain", frame, 0.4, 0.4), box(5.5, 0.09, 0.07).at(0, y, z).mat("plain", frame, 0.4, 0.4))
    if low:
        for k in range(n):
            if k != door:
                p.add(box(w - 0.06, 0.12, low).at(-2.72 + (k + 0.5) * w, y, z).mat(low_mat[0], low_mat[1], 0.5))
    x = -2.72 + (door + 0.5) * w
    p.add(box(0.05, 0.05, 0.5).at(x + w * 0.36, y - 0.07, z + 0.9).mat("plain", "#cfd3d6", 0.25, 0.8))


def board(p, name, z=2.86, w=5.4, h=1.2, y=-0.14, edge="#efece4", lit=0.28):
    p.add(box(w + 0.16, 0.2, h + 0.12, 0.02).at(0, y + 0.1, z - 0.06).mat("plain", edge, 0.5))
    p.add(quad(name, w, h, lit, (1, 1, 1), 0.45).at(0, y - 0.008, z))


def side_sign(p, name, x, z=3.5, h=2.2, edge="#d9d6cf"):
    """道へ突き出した、縦の看板 (両面)"""
    w = h / 4
    p.add(box(0.16, w + 0.08, h + 0.08, 0.02).at(x, -0.25 - w / 2, z - 0.04).mat("plain", edge, 0.45))
    for s in (-1, 1):
        p.add(quad(name, w, h, 0.3, (1, 1, 1), 0.45).rz(-90 * s).at(x + s * -0.085, -0.25 - w / 2, z))
    for zz in (z + 0.3, z + h - 0.3):
        p.add(box(0.06, 0.3, 0.06).at(x, -0.1, zz).mat("plain", "#8d9195", 0.5, 0.5))


def crate(p, x, y, z, color, goods, w=0.62, d=0.44, tilt=14, seed=0):
    r = random.Random(seed)
    b = [box(w, d, 0.05).at(0, 0, 0), box(w, 0.03, 0.2).at(0, -d / 2, 0), box(w, 0.03, 0.2).at(0, d / 2, 0), box(0.03, d, 0.2).at(-w / 2, 0, 0), box(0.03, d, 0.2).at(w / 2, 0, 0)]
    for q in b:
        p.add(q.rx(tilt).at(x, y, z).mat("hinoki", color, 0.8))
    kind, tone = goods
    for i in range(3):
        for j in range(3):
            # 見えるのは上半分だけ
            q = lathe([(0.105, 0), (0.08, 0.06), (0, 0.095)], 5, False, sharp=180)
            if kind == "long":
                q.scale(0.75, 1.5, 0.8)
            q.at((i - 1) * w * 0.305 + r.uniform(-0.015, 0.015), (j - 1) * d * 0.29, 0.16 + r.uniform(0, 0.03))
            p.add(q.rx(tilt).at(x, y, z).mat("plain", tone, 0.35))


def pot(p, x, y, r, cell, w, h, color, tint=(1, 1, 1), z=0.0, n=2, seed=0):
    p.add(lathe([(r * 0.72, 0), (r, r * 1.5), (r * 1.1, r * 1.5), (r * 1.1, r * 1.75), (r * 0.9, r * 1.75), (0, r * 1.5)], 10, False).at(x, y, z).mat("plain", color, 0.7))
    p.cross(cell, x, y, z + r * 1.35, w, h, n, seed * 0.7, tint, 0.35, 0.6)


# --- 店 ---------------------------------------------------------------------

p = base("t_fruit", "stucco", (0.98, 0.93, 0.82))
inside(p, "g_greengrocer")
board(p, "fruit")
awning(p, -0.16, 2.84, 5.6, 1.35, "#2f8f46", "#f7f5ec")
tones = [("ball", "#e2372b"), ("ball", "#f59a23"), ("ball", "#7fb53a"), ("long", "#f3d23c"), ("ball", "#8c3f8f"), ("ball", "#f0c13c"), ("long", "#3f8a35"), ("ball", "#d93a4e")]
for k in range(8):
    row = k // 4
    crate(p, -2.0 + (k % 4) * 0.72, -0.75 + row * 0.5, 0.42 + row * 0.24, (1, 0.9, 0.72), tones[k], seed=k)
p.add(box(2.9, 0.95, 0.4).at(-0.92, -0.5, 0).mat("planks", (0.75, 0.62, 0.48), 0.85))
for k in range(2):
    p.add(box(0.5, 0.4, 0.3, 0.01).at(1.6 + 0.15 * k, -0.45 + 0.1 * k, k * 0.31).mat("plain", ("#d9b98c", "#c9a472")[k], 0.9))
window(p, -1.4, 0, 4.75, 1.6, 1.15, False, "#8a5a3a", True, "#8a5a3a")
window(p, 1.4, 0, 4.75, 1.6, 1.15, True, "#8a5a3a", True, "#8a5a3a")
kawara_roof(p, W, -0.75, 2.4, 6.45, 7.7)

p = base("t_bread", "brick", (1.0, 0.92, 0.86), 6.9)
inside(p, "g_bakery", emit=0.75)
glass_front(p, "#7a4a2c", 2, low=0.7, low_mat=("hinoki", (0.62, 0.42, 0.28)))
board(p, "bread", edge="#7a4a2c")
awning(p, -0.16, 2.84, 5.6, 1.15, "#c9552e", "#fbf0dc", 14)
for x in (-1.75, 0, 1.75):
    window(p, x, 0, 4.7, 1.05, 1.35, x == 0, "#f5efe2")
p.add(box(W + 0.1, 0.5, 0.3, 0.03).at(0, 0.1, 6.75).mat("concrete", (0.95, 0.92, 0.86), 0.85))
for s in (-1, 1):
    pot(p, s * 2.55, -0.42, 0.2, "broadleaf", 0.75, 0.85, "#e8dfce", seed=s)
p.add(box(0.5, 0.05, 0.75).rx(-12).at(1.45, -0.62, 0).mat("darkwood", (0.9, 0.8, 0.7)), quad("menu", 0.44, 0.5).rx(-12).at(1.45, -0.66, 0.2))

p = base("t_cafe", "mosaic", (0.50, 0.34, 0.26), 6.4)
inside(p, "g_bakery", emit=0.5)
glass_front(p, "#3a2417", 0, low=0.95, low_mat=("darkwood", (0.85, 0.7, 0.55)))
board(p, "cafe", edge="#2e1b10", lit=0.35)
awning(p, -0.16, 2.84, 5.6, 0.8, "#5b2f1d", "#5b2f1d", 8, 0.4, 0.22)
side_sign(p, "v_cafe", 2.75, 3.6, 2.3, "#c08a4a")
window(p, -1.3, 0, 4.55, 1.9, 1.2, True, "#3a2417")
window(p, 1.2, 0, 4.55, 1.5, 1.2, False, "#3a2417")
p.add(box(W + 0.05, 0.42, 0.22).at(0, 0.1, 6.3).mat("concrete", (0.7, 0.62, 0.55), 0.85))
for s in (-1, 1):
    p.add(tube([(s * 2.6, -0.02, 2.35), (s * 2.6, -0.28, 2.5)], 0.02, 5).mat("plain", "#2b2b2b", 0.4), ball(0.12, 9, 7).at(s * 2.6, -0.3, 2.38).mat("plain", "#ffd89a", 0.4, 0, 0.9))
    p.glow((s * 2.6, -0.32, 2.38), "#ffb860", 0.35)
pot(p, 2.3, -0.5, 0.22, "leafA", 1.0, 1.15, "#4d5a50", seed=2)
p.add(box(0.5, 0.05, 0.8).rx(-12).at(-0.2, -0.7, 0).mat("darkwood", (0.9, 0.8, 0.7)), quad("menu", 0.44, 0.55).rx(-12).at(-0.2, -0.74, 0.2))

p = base("t_book", "concrete", (0.92, 0.93, 0.95), 7.4)
inside(p, "g_books")
board(p, "book", edge="#c9ccd0", lit=0.35)
awning(p, -0.16, 2.84, 5.6, 1.0, "#27569b", "#27569b", 8, 0.4, 0.2)
side_sign(p, "v_book", -2.75, 3.7, 2.6)
for k in range(3):
    x = -1.8 + k * 1.5
    p.add(box(1.25, 0.5, 0.75).at(x, -0.4, 0).mat("planks", (0.62, 0.48, 0.36), 0.85))
    for i in range(6):
        p.add(box(0.17, 0.3, 0.035 + 0.02 * (i % 3)).at(x - 0.5 + i * 0.2, -0.42, 0.75).mat("plain", ["#e9574c", "#f3c33d", "#4ba3d8", "#f6f1e6", "#62b26f", "#d86fa0"][(i + k) % 6], 0.6))
for x in (-1.45, 1.45):
    window(p, x, 0, 4.85, 2.1, 1.25, x > 0, "#c9ccd0")
aircon(p, 0, 0, 4.7)
p.add(box(W + 0.04, 0.38, 0.6).at(0, 0.13, 7.3).mat("concrete", (0.85, 0.86, 0.88), 0.9))

p = base("t_drug", "tiles", (0.93, 0.96, 0.95), 6.8)
inside(p, "g_sundries", emit=0.8)
glass_front(p, "#dfe3e5", 1)
board(p, "drug", edge="#d93a35", lit=0.45)
side_sign(p, "v_drug", 2.75, 3.6, 2.4)
p.add(quad("poster3", 0.5, 0.7, 0.1).at(0.68, 0.07, 1.4))
for x, n in ((-2.05, "aki_ito"), (2.05, "icho")):
    poster(p, x, 0.07, 1.4, 0.5, 0.7, n)
for k in range(5):
    p.add(box(0.4, 0.34, 0.26 + 0.05 * (k % 2), 0.01).at(1.05 + (k % 3) * 0.44, -0.3 - 0.0 * k, (k // 3) * 0.3).mat("plain", ["#58a9dc", "#f2efe6", "#f08ba8", "#f6c945", "#7cc48a"][k], 0.6))
for x in (-1.75, 0, 1.75):
    window(p, x, 0, 4.75, 1.3, 1.15, x < 0, "#f4f6f6")
p.add(box(W, 0.35, 0.35).at(0, 0.12, 6.7).mat("tiles", (0.75, 0.84, 0.80), 0.6))

p = base("t_soba", "stucco", (0.93, 0.89, 0.80), 5.4)
room(p, soba_room)
for k in range(24):
    x = -2.72 + (k + 0.5) * 5.44 / 24
    if not -0.5 < x < 0.9:
        p.add(box(0.05, 0.06, 2.5).at(x, 0.1, 0.12).mat("darkwood", (0.85, 0.66, 0.48), 0.8))
for z in (0.12, 0.95, 2.5):
    for a, b in ((-2.72, -0.5), (0.9, 2.72)):
        p.add(box(b - a, 0.09, 0.09).at((a + b) / 2, 0.1, z).mat("darkwood", (0.75, 0.58, 0.42), 0.8))
p.add(*[q.at(0.2, 0.02, 2.62) for q in noren("noren", 1.5, 0.6, 3)])
kawara_roof(p, W, -1.05, 0.35, 2.85, 3.45, 0.2)
p.add(quad("soba", 3.6, 0.9, 0.2).rx(-8).at(-0.6, -0.42, 3.42), box(3.76, 0.09, 1.04).rx(-8).at(-0.6, -0.33, 3.35).mat("darkwood", (0.7, 0.55, 0.4)))
side_sign(p, "v_soba", 2.7, 3.35, 1.7, "#3a2b20")
for x in (-1.5, 1.4):
    window(p, x, 0, 4.42, 1.5, 0.75, x > 0, "#5a4030", True)
kawara_roof(p, W, -0.75, 2.6, 5.5, 6.9)
p.add(*[q.at(-0.95, -0.55, 2.62) for q in lantern(0.2, 0.52, "lantern_red", 12, 0, 0.75)])
p.glow((-0.95, -0.6, 2.3), "#ff8a4a", 0.5)
pot(p, 2.4, -0.4, 0.2, "tuft", 0.9, 0.9, "#37414a", (0.7, 1.0, 0.7), seed=4)

p = base("t_yarn", "stucco", (1.0, 0.86, 0.88), 6.6)
room(p, yarn_room)
glass_front(p, "#f6f2ea", 3, low=0.62, low_mat=("hinoki", (1.0, 0.94, 0.86)))
board(p, "yarn", edge="#f7f1e8", lit=0.3)
awning(p, -0.16, 2.84, 5.6, 1.15, "#c0518f", "#fdf3ee", 14)
side_sign(p, "v_yarn", -2.75, 3.6, 2.3)
yc = ["#f28aa8", "#ffd23f", "#e2342b", "#8fd0c4", "#f7f2ea", "#a98bd6", "#f59a4a"]
for k in range(11):
    p.add(blob(0.17, k + 3, 0.16, 4, 2).at(-2.45 + (k % 6) * 0.72, 0.42 + 0.12 * (k % 2), 0.92 + (k // 6) * 0.36).mat("rope", yc[k % 7], 1.0))
p.add(box(4.2, 0.4, 0.05).at(-0.65, 0.45, 0.72).mat("hinoki", (1, 0.95, 0.88)))
for k in range(4):
    p.add(blob(0.21, k + 30, 0.14, 4, 2).at(1.0 + (k % 2) * 0.36 + (k // 3) * 0.18, -0.5 + 0.1 * (k % 2), 0.2 + (k // 3) * 0.3).mat("rope", yc[(k * 2 + 1) % 7], 1.0))
window(p, -1.35, 0, 4.7, 1.7, 1.25, True, "#ffffff", True, "#ffffff")
window(p, 1.35, 0, 4.7, 1.7, 1.25, False, "#ffffff", True, "#ffffff")
p.add(box(W + 0.05, 0.4, 0.25, 0.03).at(0, 0.1, 6.5).mat("stucco", (1, 0.96, 0.93), 0.85))

p = base("t_flower", "planks", (0.80, 0.92, 0.88), 6.3)
inside(p, "g_greengrocer", emit=0.4)
board(p, "flower", edge="#ffffff", lit=0.28)
awning(p, -0.16, 2.84, 5.6, 1.35, "#f08fb0", "#fdf6f2", 14)
fc = [(1, 1, 1), (1.0, 0.75, 0.85), (1.1, 0.95, 0.6), (0.85, 0.85, 1.2)]
for k in range(12):
    row = k // 5
    pot(p, -2.35 + (k % 5) * 0.72 + row * 0.1, -0.95 + row * 0.46, 0.15, "flowers", 0.62, 0.55, ("#b9643c", "#8fa3ad", "#f2efe8")[k % 3], fc[k % 4], 0.0 + 0.24 * row, seed=k)
for r in range(1, 3):
    p.add(box(3.7, 0.44, 0.24 * r).at(-0.75, -0.95 + r * 0.46, 0).mat("planks", (0.95, 0.92, 0.86), 0.85))
pot(p, 2.1, -0.6, 0.24, "leafB", 1.2, 1.5, "#5c6d73", seed=9)
window(p, 0, 0, 4.65, 2.6, 1.15, True, "#ffffff", True)
for s in (-1, 1):
    p.cross("flowers", s * 0.8, -0.12, 4.5, 1.0, 0.45, 1, 0, (1, 1, 1), 0.2)
kawara_roof(p, W, -0.6, 2.4, 6.25, 7.3)

p = base("t_barber", "tiles", (0.96, 0.97, 1.0), 6.5)
room(p, barber_room)
glass_front(p, "#f2f4f6", 2, low=0.85, low_mat=("tiles", (0.62, 0.78, 0.92)))
board(p, "barber", edge="#dfe5ea", lit=0.4)
side_sign(p, "v_barber", -2.75, 3.6, 2.1)
p.add(cyl(0.16, 0.14, 12).at(2.45, -0.3, 0.55).mat("plain", "#d5d9dc", 0.3, 0.6), cyl(0.16, 0.14, 12).at(2.45, -0.3, 1.75).mat("plain", "#d5d9dc", 0.3, 0.6), box(0.05, 0.3, 0.05).at(2.45, -0.15, 1.8).mat("plain", "#d5d9dc", 0.3, 0.6))
for k in range(9):
    p.add(lathe([(0.12, 0), (0.12, 0.118)], 12, False).at(2.45, -0.3, 0.69 + k * 0.118).mat("plain", ("#e23b3b", "#ffffff", "#2f62b8")[k % 3], 0.2, 0, 0.35))
for x in (-1.6, 1.2):
    window(p, x, 0, 4.7, 1.8, 1.15, x > 0, "#dfe5ea")
aircon(p, -0.15, 0, 4.0)
p.add(box(W + 0.04, 0.38, 0.5).at(0, 0.13, 6.3).mat("tiles", (0.62, 0.78, 0.92), 0.6))

p = base("t_toy", "stucco", (0.99, 0.90, 0.62), 6.8)
inside(p, "g_sundries", emit=0.85)
board(p, "toy", edge="#e84f3d", lit=0.35)
awning(p, -0.16, 2.84, 5.6, 1.1, "#e84f3d", "#ffd84a", 12)
for k in range(8):
    c = ["#e84f3d", "#3f9fe0", "#5fbf62", "#ffd23f", "#f28ab0", "#8a6fd0"][k % 6]
    p.add((ball(0.17, 10, 7).at(-2.2 + (k % 4) * 0.45, -0.55, 0.62 + (k // 4) * 0.28) if k % 3 else box(0.3, 0.3, 0.3, 0.03).at(-2.2 + (k % 4) * 0.45, -0.5, 0.45 + (k // 4) * 0.3)).mat("plain", c, 0.3))
p.add(box(2.1, 0.6, 0.45).at(-1.5, -0.45, 0).mat("planks", (0.4, 0.6, 0.85), 0.7))
for k in range(2):
    p.add(box(0.46, 0.46, 1.25, 0.02).at(1.3 + k * 0.55, -0.35, 0).mat("plain", ("#e84f3d", "#3f9fe0")[k], 0.4), box(0.36, 0.02, 0.42).at(1.3 + k * 0.55, -0.59, 0.72).mat("plain", "#cfeaf5", 0.15, 0, 0.3), cyl(0.05, 0.05, 8).rx(90).at(1.3 + k * 0.55, -0.58, 0.5).mat("plain", "#e8e8e8", 0.3, 0.6))
window(p, -1.35, 0, 4.7, 1.8, 1.25, False, "#ffffff")
window(p, 1.35, 0, 4.7, 1.8, 1.25, True, "#ffffff")
p.add(box(W + 0.05, 0.4, 0.28, 0.03).at(0, 0.1, 6.7).mat("stucco", (0.93, 0.48, 0.38), 0.85))

# 休みの店 (シャッター) と、住まい
p = base("t_closed", "concrete", (0.86, 0.84, 0.80), 7.2)
p.add(box(5.44, 0.08, 2.65).at(0, 0.18, 0.1).mat("shutter", (0.80, 0.86, 0.86), 0.5, 0.15))
board(p, "laundry", edge="#cfd8dc", lit=0.12)
poster(p, -1.7, 0.12, 1.2, 0.5, 0.7, "icho", 0)
poster(p, -1.15, 0.12, 1.15, 0.5, 0.7, "aki_ito", 0)
window(p, -1.4, 0, 4.7, 1.7, 1.2, False, "#9a9d9c", True, "#7f8486")
window(p, 1.4, 0, 4.7, 1.7, 1.2, True, "#9a9d9c", True, "#7f8486")
aircon(p, 0, 0, 4.7)
p.add(box(0.5, 0.35, 0.4, 0.01).at(2.2, -0.3, 0).mat("plain", "#3d7fc2", 0.5), box(0.5, 0.35, 0.4, 0.01).at(2.15, -0.32, 0.41).mat("plain", "#e8c33a", 0.5))
p.add(box(W + 0.04, 0.38, 0.45).at(0, 0.13, 7.1).mat("concrete", (0.8, 0.78, 0.74), 0.9))

p = Prop("t_house", ao=1.6, fine=1.8)
p.add(box(5.6, 5, 5.2).at(0, 2.6, 0).mat("stucco", (0.90, 0.86, 0.78), 0.9))
p.add(box(5.7, 0.08, 1.3).at(0, 0.08, 0).mat("darkwood", (0.95, 0.75, 0.56), 0.85, turn=True))
p.add(box(1.7, 0.12, 2.2).at(-1.5, 0.06, 0).mat("darkwood", (0.7, 0.55, 0.42), 0.8))
p.add(quad("shoji", 1.4, 1.5, 0.4).at(-1.5, -0.01, 0.6))
window(p, 1.3, 0.1, 1.45, 1.7, 1.0, False, "#6a4a34", True)
window(p, -1.3, 0.1, 3.75, 1.7, 1.0, True, "#6a4a34", True, "#6a4a34")
window(p, 1.3, 0.1, 3.75, 1.7, 1.0, False, "#6a4a34", True, "#6a4a34")
kawara_roof(p, 5.6, -0.7, 0.4, 2.75, 3.2, 0.15)
kawara_roof(p, 5.6, -0.6, 2.7, 5.1, 6.5)
for k in range(3):
    pot(p, 0.2 + k * 0.55, -0.35, 0.16, ("broadleaf", "flowers", "tuft")[k], 0.7, 0.7, ("#b9643c", "#4d6a78", "#d9d2c4")[k], seed=k)


def midrise(name, w, d, floors, wall, tint, seed, balcony=False, top=None):
    """商店街の後ろに立つ中層の建物"""
    r = random.Random(seed)
    p = Prop(name, ao=2.5, fine=4.5)
    h = 3.4 + floors * 3.0
    p.add(box(w, d, h).at(0, d / 2, 0).mat(wall, tint, 0.85))
    for f in range(floors):
        z = 3.9 + f * 3.0
        n = max(2, round(w / 2.6))
        for k in range(n):
            x = (k + 0.5 - n / 2) * w / n
            lit = r.random() < 0.3
            p.add(quad("window_lit" if lit else "window_dark", w / n * 0.66, 1.5, 0.45 if lit else 0.03, rough=0.12).at(x, -0.01, z + 0.35))
            if not balcony:
                p.add(box(w / n * 0.74, 0.18, 0.08).at(x, -0.05, z + 0.24).mat("concrete", (0.9, 0.88, 0.84)))
        if balcony:
            p.add(box(w * 0.96, 0.9, 0.14).at(0, -0.45, z - 0.35).mat("concrete", (0.88, 0.86, 0.82)), box(w * 0.96, 0.08, 0.95).at(0, -0.88, z - 0.25).mat("stucco", tuple(min(1, t * 1.12) for t in tint), 0.8))
            if f % 2 == 0:
                for k in range(5):
                    p.add(box(0.42, 0.02, 0.62).at(-w * 0.32 + k * 0.5, -0.62, z + 0.75).mat("fabric", r.choice(["#ffffff", "#8fc3e8", "#f3b6c4", "#ffe39a", "#d8e8d0"]), 0.9))
                p.add(box(w * 0.7, 0.03, 0.03).at(0, -0.62, z + 1.38).mat("plain", "#c8ccd0", 0.4))
        m = 2
        for s in (-1, 1):
            for k in range(m):
                lit = r.random() < 0.25
                p.add(quad("window_lit" if lit else "window_dark", 1.3, 1.3, 0.45 if lit else 0.03, rough=0.12).rz(90 * s).at(s * (w / 2 + 0.01), (k + 0.5) * d / m, z + 0.45))
    p.add(box(w + 0.2, d + 0.2, 0.4).at(0, d / 2, h).mat("concrete", (0.86, 0.84, 0.80)))
    if top == "tank":
        for x in (-0.7, 0.7):
            for y in (-0.7, 0.7):
                p.add(box(0.1, 0.1, 1.2).at(x + w * 0.2, d / 2 + y, h + 0.4).mat("plain", "#8d9296", 0.6))
        p.add(cyl(1.15, 1.9, 14, None, 0.12).at(w * 0.2, d / 2, h + 1.6).mat("plain", "#cfd6d6", 0.6))
    if top == "sign":
        p.add(box(w * 0.86, 0.2, 1.5).at(0, 0.3, h + 0.9).mat("plain", "#d9dcdc", 0.5), quad("arch_town", w * 0.82, 1.4, 0.4).at(0, 0.18, h + 0.95))
        for s in (-1, 1):
            p.add(box(0.12, 0.12, 1.0).at(s * w * 0.3, 0.45, h + 0.2).mat("plain", "#8d9296", 0.6))
    p.add(tube([(-w * 0.3, d * 0.6, h + 0.3), (-w * 0.3, d * 0.6, h + 3.2)], 0.03, 4).mat("plain", "#7c8084", 0.5))
    return p


midrise("t_mid1", 9, 8, 3, "tiles", (0.82, 0.70, 0.58), 1, True, "tank")
midrise("t_mid2", 7.5, 8, 4, "stucco", (0.86, 0.84, 0.82), 2, False, "tank")
midrise("t_mid3", 8.5, 8, 2, "concrete", (0.80, 0.82, 0.86), 3, False, "sign")
midrise("t_mid4", 7, 8, 5, "mosaic", (0.92, 0.90, 0.84), 4, True)

# --- 通りの小物 --------------------------------------------------------------

p = Prop("t_pole", ao=1.2)
p.add(cyl(0.17, 9.2, 10, 0.12).mat("concrete", (0.86, 0.85, 0.83), 0.9))
p.add(lathe([(0.175, 0), (0.175, 1.7)], 10, False).at(0, 0, 0.4).scale(1.03, 1.03, 1).mat("plain", "#17150f", 0.7).grade(lambda v: srgb("#f2b90f") if math.sin(v.z * 11 + math.atan2(v.x, v.y)) > 0 else srgb("#17150f")))
for z, l in ((8.7, 1.1), (8.1, 1.3)):
    p.add(box(0.09, l * 2, 0.09).at(0, 0, z).mat("rust", (0.75, 0.75, 0.75), 0.7, 0.2))
    for y in (-l * 0.85, -l * 0.4, l * 0.4, l * 0.85):
        p.add(cyl(0.045, 0.14, 7).at(0, y, z + 0.09).mat("plain", "#eceae2", 0.3))
p.add(cyl(0.3, 0.95, 12, None, 0.04).at(0.0, -0.45, 6.5).mat("plain", "#a9b0b2", 0.5, 0.3), box(0.1, 0.7, 0.08).at(0, -0.25, 6.4).mat("plain", "#8d9294", 0.5, 0.4))
p.add(tube([(0, 0, 5.4), (0, -0.7, 5.75), (0, -1.15, 5.7)], 0.03, 5).mat("plain", "#9aa0a3", 0.5, 0.5), box(0.2, 0.5, 0.1, 0.03).at(0, -1.25, 5.63).mat("plain", "#e8e6de", 0.5), box(0.15, 0.4, 0.02).at(0, -1.25, 5.62).mat("plain", "#ffe0a8", 0.4, 0, 0.9))
p.add(box(0.34, 0.02, 0.5).at(0, -0.17, 2.4).mat("plain", "#2f7fc0", 0.5))
# 30 m 先の電柱まで渡る電線 (X が道の向き)
for y, z, sag in ((-0.94, 8.95, 0.55), (-0.44, 8.95, 0.6), (0.44, 8.95, 0.5), (0.94, 8.95, 0.58), (-1.1, 8.32, 0.7), (0.52, 8.32, 0.62), (0.05, 7.2, 0.8), (0.12, 6.9, 0.75)):
    p.add(rope((0, y, z), (30, y, z), 0.016 if z > 8 else 0.024, sag, 12, 3).mat("plain", "#26282b", 0.7))
p.add(rope((0, 0, 7.0), (4, 7.0, 6.2), 0.016, 0.3, 6, 3).mat("plain", "#26282b", 0.7), rope((0, 0, 7.0), (13.5, 7.0, 6.4), 0.016, 0.5, 8, 3).mat("plain", "#26282b", 0.7))

for i in (1, 2):
    p = Prop(f"t_vend{i}", ao=0.8)
    c = ("#d9332c", "#1f5fb0")[i - 1]
    p.add(box(1.05, 0.75, 1.86, 0.03).at(0, 0.38, 0.05).mat("plain", c, 0.35), box(0.95, 0.65, 0.06).at(0, 0.38, 0).mat("plain", "#2a2c2e", 0.7))
    p.add(quad(f"vend{i}", 0.93, 1.80, 0.6).at(0, -0.006, 0.08))
    p.light((0, -0.6, 1.3), "#dfeaff", 1.4)

p = Prop("t_bike", ao=0.6)
for y in (-0.52, 0.52):
    p.add(tube([(0, y + 0.31 * math.cos(a / 14 * 2 * PI), 0.33 + 0.31 * math.sin(a / 14 * 2 * PI)) for a in range(15)], 0.022, 5, False).mat("plain", "#1f2022", 0.8))
    for k in range(4):
        a = k * PI / 4
        p.add(tube([(0, y - 0.3 * math.cos(a), 0.33 - 0.3 * math.sin(a)), (0, y + 0.3 * math.cos(a), 0.33 + 0.3 * math.sin(a))], 0.005, 3, False).mat("plain", "#c5c9cc", 0.3, 0.8))
red = "#c93a34"
for a, b in (((0, -0.42, 0.78), (0, 0.08, 0.36)), ((0, 0.08, 0.36), (0, 0.2, 0.84)), ((0, -0.4, 0.68), (0, 0.18, 0.74)), ((0, 0.08, 0.34), (0, 0.52, 0.33)), ((0, 0.18, 0.72), (0, 0.52, 0.33)), ((0, -0.38, 0.95), (0, -0.52, 0.33))):
    p.add(tube([a, b], 0.02, 6).mat("plain", red, 0.35))
p.add(tube([(-0.27, -0.24, 1.0), (-0.22, -0.4, 1.02), (0, -0.4, 0.96), (0.22, -0.4, 1.02), (0.27, -0.24, 1.0)], 0.014, 5).mat("plain", "#c5c9cc", 0.3, 0.8))
p.add(ball(0.12, 8, 5).scale(0.8, 1.3, 0.35).at(0, 0.24, 0.88).mat("plain", "#4a2f20", 0.6))
for q in (box(0.36, 0.02, 0.24).at(0, -0.74, 0.74), box(0.36, 0.02, 0.24).at(0, -0.46, 0.74), box(0.02, 0.28, 0.24).at(-0.17, -0.6, 0.74), box(0.02, 0.28, 0.24).at(0.17, -0.6, 0.74), box(0.34, 0.28, 0.02).at(0, -0.6, 0.74)):
    p.add(q.mat("bamboo", (0.85, 0.75, 0.6), 0.8))
p.add(tube([(0.08, 0.5, 0.3), (0.14, 0.62, 0.0)], 0.012, 4).mat("plain", "#c5c9cc", 0.3, 0.8))

p = Prop("t_planter", ao=0.6)
p.add(box(1.5, 0.46, 0.42, 0.03).mat("concrete", (0.92, 0.88, 0.82), 0.9), box(1.36, 0.34, 0.02).at(0, 0, 0.42).mat("plain", "#4a3627", 1.0))
for k in range(5):
    p.cross(("flowers", "broadleaf", "flowers", "tuft", "flowers")[k], -0.56 + k * 0.28, 0.04 * (k % 2), 0.38, 0.62, 0.55, 2, k, [(1, 1, 1), (1, 1, 1), (1.1, 0.75, 0.9), (0.9, 1, 0.8), (1.1, 1, 0.6)][k], 0.5)

p = Prop("t_tree", ao=1.2)
p.add(box(1.1, 1.1, 0.1, 0.02).mat("granite", (0.9, 0.88, 0.85), 0.9), box(0.9, 0.9, 0.03).at(0, 0, 0.09).mat("plain", "#4a3627", 1.0))
p.add(tube([(0, 0, 0), (0.04, 0.02, 1.3), (-0.03, 0, 2.6), (0.03, 0.04, 3.7)], [0.12, 0.09, 0.075, 0.04], 7).mat("cedarbark", (0.95, 0.92, 0.88), 0.95))
r = random.Random(8)
C = Vector((0, 0, 3.7))
for i in range(5):
    a = i * 1.26
    p.add(tube([(0, 0, 2.3 + 0.2 * i), (math.cos(a) * 0.6, math.sin(a) * 0.6, 3.1 + 0.2 * i)], [0.04, 0.015], 4).mat("cedarbark", (0.95, 0.92, 0.88), 0.95))
for i in range(26):
    a, b = r.uniform(0, 2 * PI), math.acos(r.uniform(-0.75, 1))
    d = Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b)))
    c = C + Vector((d.x * 1.05, d.y * 1.05, d.z * 1.25)) * r.uniform(0.72, 1.0)
    s = r.uniform(0.62, 0.85)
    u = Vector((-math.sin(a), math.cos(a), r.uniform(-0.4, 0.4))).normalized()
    w = d.cross(u).normalized()
    if w.z < 0:
        w = -w
    k = 1.0 + 0.6 * max(0, d.z) + r.uniform(-0.1, 0.1)
    p.card("leafA" if i % 3 else "leafB", [c - u * s - w * s, c + u * s - w * s, c + u * s + w * s, c - u * s + w * s], lambda v: (v - C) + Vector((0, 0, 0.5)), (k, k, k), (0.4, 0.4, 0.7, 0.7))

p = Prop("t_lamp", ao=0.8)
p.add(lathe([(0.16, 0), (0.13, 0.1), (0.07, 0.35), (0.05, 0.5), (0.045, 3.6)], 9).mat("plain", "#28403a", 0.45, 0.3))
p.add(tube([(0, 0, 3.6), (0, -0.25, 4.0), (0, -0.62, 4.0), (0, -0.72, 3.75)], 0.03, 6).mat("plain", "#28403a", 0.45, 0.3))
p.add(lathe([(0.05, 0.2), (0.24, 0.05), (0.26, 0)], 10, False).at(0, -0.72, 3.55).mat("plain", "#28403a", 0.45, 0.3), ball(0.15, 10, 7).at(0, -0.72, 3.5).mat("plain", "#ffedc8", 0.3, 0, 0.95))
p.add(flag("n_sale", 0.42, 1.68, 0.03, 3, 4).at(0.05, 0, 3.2), box(0.5, 0.025, 0.025).at(0.25, 0, 3.2).mat("plain", "#28403a", 0.45, 0.3))
p.glow((0, -0.74, 3.5), "#ffd9a0", 0.7).light((0, -0.72, 3.4), "#ffdca8", 2.4)

p = Prop("t_aboard", ao=0.4)
for s in (1, -1):
    q = [box(0.62, 0.035, 0.95).rx(-11).at(0, -0.2, 0).mat("hinoki", (0.62, 0.44, 0.3), 0.7), quad("menu", 0.54, 0.62).rx(-11).at(0, -0.226, 0.26)]
    p.add(*[k.rz(0 if s > 0 else 180) for k in q])

p = Prop("t_nobori", ao=0.5)
p.add(cyl(0.18, 0.12, 10).mat("plain", "#e9e7e0", 0.6), cyl(0.018, 2.5, 5).mat("plain", "#f2f0ea", 0.4), tube([(0, 0, 2.42), (0.52, 0, 2.42)], 0.011, 4).mat("plain", "#f2f0ea", 0.4), flag("n_sale", 0.48, 1.8, 0.05, 4, 6).at(0.02, 0, 2.41))

p = Prop("t_post", ao=0.6)
p.add(cyl(0.2, 0.2, 14).mat("plain", "#7a1b16", 0.5), cyl(0.22, 1.05, 16, None, 0.02).at(0, 0, 0.2).mat("plain", "#d5231c", 0.35), lathe([(0.27, 0), (0.27, 0.05), (0.2, 0.13), (0, 0.17)], 16).at(0, 0, 1.24).mat("plain", "#d5231c", 0.35), box(0.24, 0.03, 0.05).at(0, -0.215, 1.02).mat("plain", "#1a0d0c", 0.6), box(0.2, 0.02, 0.16).at(0, -0.215, 0.72).mat("plain", "#f7f3ea", 0.5))

p = Prop("t_crates", ao=0.5)
for k, (x, y, z, c) in enumerate(((0, 0, 0, "#3d7fc2"), (0.02, 0.02, 0.32, "#e8c33a"), (0.52, 0.05, 0, "#e84f3d"))):
    p.add(box(0.48, 0.36, 0.3, 0.015).rz(k * 5 - 4).at(x, y, z).mat("plain", c, 0.5), box(0.42, 0.3, 0.02).rz(k * 5 - 4).at(x, y, z + 0.29).mat("plain", "#20242a", 0.9))

p = Prop("t_cone", ao=0.4)
p.add(box(0.36, 0.36, 0.04, 0.01).mat("plain", "#e4572a", 0.6))
for a, b, c in ((0, 0.26, "#f4602a"), (0.26, 0.4, "#f7f7f2"), (0.4, 0.5, "#f4602a"), (0.5, 0.6, "#f7f7f2"), (0.6, 0.7, "#f4602a")):
    p.add(lathe([(0.145 - 0.155 * a, a), (0.145 - 0.155 * b, b)], 12, b == 0.7).at(0, 0, 0.03).mat("plain", c, 0.5))

p = Prop("t_bench", ao=0.5)
for s in (-1, 1):
    p.add(box(0.07, 0.45, 0.42, 0.01).at(s * 0.65, 0, 0).mat("plain", "#28403a", 0.5, 0.3))
for k in range(4):
    p.add(box(1.6, 0.095, 0.035, 0.008).at(0, -0.17 + k * 0.115, 0.42).mat("hinoki", (0.95, 0.78, 0.58), 0.6))

# 車止めの柵 (3 m)
p = Prop("t_rail", ao=0.5)
for x in (-1.0, 1.0):
    p.add(cyl(0.045, 0.82, 8).at(x, 0, 0).mat("plain", "#f3f1ea", 0.45))
for z in (0.42, 0.78):
    p.add(tube([(-1.15, 0, z), (1.15, 0, z)], 0.036, 7).mat("plain", "#f3f1ea", 0.45))

p = Prop("t_mirror", ao=0.6)
p.add(cyl(0.05, 2.9, 8).mat("plain", "#f08a24", 0.45), cyl(0.38, 0.06, 18).rx(90).at(0, -0.02, 2.65).mat("plain", "#f08a24", 0.45), lathe([(0.33, 0), (0.2, 0.05), (0, 0.075)], 18, False).rx(90).at(0, -0.08, 2.65).mat("plain", "#dfeaf2", 0.03, 1.0))

# 道をまたぐ飾り旗 (x が道を横切る)
p = Prop("t_bunting", ao=0.3, ground=False)
pts = [Vector((x, 0, 7.6 - 0.6 * (1 - (x / 6.4) ** 2))) for x in [-6.4 + i * 0.8 for i in range(17)]]
p.add(tube(pts, 0.012, 3, False).mat("plain", "#3b3b3b", 0.8))
cc = ["#ef4d5a", "#ffc93a", "#ffffff", "#3fa9dd", "#59b96a", "#f59fc0"]
for i in range(16):
    a, b = pts[i], pts[i + 1]
    for k in range(2):
        u, v = a.lerp(b, k / 2 + 0.03), a.lerp(b, k / 2 + 0.47)
        m = (u + v) / 2 - Vector((0, 0.04, 0.42))
        q = Part([u, m, v], [(0, 1, 2)], [[(0, 0.4), (0.2, 0), (0.4, 0.4)]])
        p.add(fit_normals(q, (0, -1, 0)).mat("fabric", cc[(i * 2 + k) % 6], 0.85))
        q.sway = [0, -0.24, 0]  # ひもは動かず、先だけ ひるがえる
        q.keep = True
        r2 = q.copy()
        r2.f, r2.uv = [tuple(reversed(g)) for g in r2.f], [list(reversed(g)) for g in r2.uv]
        p.add(r2)

# 商店街の入り口の門
p = Prop("gate_town", ao=1.5, fine=1.5)
for s in (-1, 1):
    p.add(box(0.7, 0.7, 0.6, 0.03).at(s * 4.75, 0, 0).mat("granite", (0.9, 0.88, 0.86), 0.85))
    p.add(cyl(0.2, 6.2, 14).at(s * 4.75, 0, 0.6).mat("plain", "#d23a34", 0.4, 0.1), cyl(0.24, 0.12, 14).at(s * 4.75, 0, 2.6).mat("plain", "#f2c23d", 0.35, 0.4), cyl(0.24, 0.12, 14).at(s * 4.75, 0, 5.2).mat("plain", "#f2c23d", 0.35, 0.4))
    p.add(ball(0.26, 14, 9).at(s * 4.75, 0, 6.98).mat("plain", "#fff1cc", 0.3, 0, 0.9))
    p.glow((s * 4.75, -0.1, 6.98), "#ffdc9a", 1.0)
arc = [Vector((x, 0, 6.5 - 0.055 * x * x * 0.7)) for x in [-4.75 + i * 0.95 for i in range(11)]]
p.add(tube(arc, 0.1, 8).mat("plain", "#d23a34", 0.4, 0.1), tube([v - Vector((0, 0, 1.75 - 0.03 * v.x * v.x * 0)) for v in arc], 0.08, 8).mat("plain", "#d23a34", 0.4, 0.1))
def face(sgn):
    x, y, w, h = SIGN["cells"]["arch_town"]
    s = SIGN["size"]
    n = 10
    v, f, uv = [], [], []
    for i in range(n + 1):
        t = i / n
        X = (t - 0.5) * 7.0
        top = 6.42 - 0.0385 * X * X
        for z in (top - 1.6, top):
            v.append((X, -0.14 * sgn, z))
        if i:
            b = i * 2
            q = [b - 2, b, b + 1, b - 1]
            g = [((x + w * (k if sgn > 0 else 1 - k)) / s, 1 - (y + h * (1 - zz)) / s) for k, zz in (((i - 1) / n, 0), (t, 0), (t, 1), ((i - 1) / n, 1))]
            f.append(tuple(q)); uv.append(g)
    o = Part(v, f, uv)
    o.sign = "arch_town"
    return fit_normals(o, (0, -sgn, 0)).mat("plain", (1, 1, 1), 0.5, 0, 0.45)
p.add(face(1), face(-1))
for i in range(9):
    x = -3.6 + i * 0.9
    p.add(ball(0.09, 8, 6).at(x, -0.16, 4.62 - 0.0385 * x * x).mat("plain", "#ffe6a8", 0.3, 0, 1.0))
    p.glow((x, -0.2, 4.62 - 0.0385 * x * x), "#ffcf7a", 0.3)

# --- 障害物 -----------------------------------------------------------------

# 工事のバリケード
p = Prop("town_low", ao=0.5)
for s in (-1, 1):
    for y in (-1, 1):
        p.add(tube([(s * 0.8, y * 0.34, 0), (s * 0.8, 0, 0.95)], 0.028, 6).mat("plain", "#f4b81d", 0.4))
    p.add(box(0.04, 0.6, 0.04).at(s * 0.8, 0, 0.2).mat("plain", "#f4b81d", 0.4))
    p.add(cyl(0.075, 0.11, 10).at(s * 0.8, 0, 0.93).mat("plain", "#ff3a22", 0.25, 0, 1.0))
    p.glow((s * 0.8, -0.05, 0.99), "#ff5a3a", 0.32)


def striped(p, x0, x1, z0, z1, y, d, a="#ffc414", b="#17150f", n=9, lean=0.6, emit=0.15):
    """ななめのしま。面を分けて作るので、遠くでもにじまない"""
    h = z1 - z0
    p.add(box(x1 - x0, d * 0.96, h).at((x0 + x1) / 2, y, z0).mat("plain", b, 0.45))
    step = (x1 - x0 + h * lean) / n
    for k in range(n):
        if k % 2:
            continue
        a0 = x0 - h * lean + k * step
        poly = []
        for zz, sh in ((0, 0), (1, h * lean)):
            for e in ((a0, a0 + step) if zz == 0 else (a0 + step, a0)):
                poly.append((e + sh, z0 + zz * h))
        poly = clip_x(poly, x0, x1)
        if len(poly) > 2:
            for s in (1, -1):
                q = Part([(px, y - s * d / 2, pz) for px, pz in poly], [tuple(range(len(poly)))])
                p.add(fit_normals(q, (0, -s, 0)).mat("plain", a, 0.4, 0, emit))


def clip_x(poly, a, b):
    for lim, keep in ((a, 1), (b, -1)):
        out = []
        for i, q in enumerate(poly):
            r = poly[i - 1]
            iq, ir = (q[0] - lim) * keep >= -1e-9, (r[0] - lim) * keep >= -1e-9
            if iq != ir:
                t = (lim - r[0]) / (q[0] - r[0])
                out.append((lim, r[1] + (q[1] - r[1]) * t))
            if iq:
                out.append(q)
        poly = out
    return poly


striped(p, -0.98, 0.98, 0.58, 0.88, -0.09, 0.05)
striped(p, -0.98, 0.98, 0.22, 0.44, -0.20, 0.05, "#ffffff", "#e23a22", 9)

# 踏切の遮断機。上の標識から下がった 2 本の棒の下をくぐる
p = Prop("town_bar", ao=0.6)
for s in (-1, 1):
    for k in range(9):
        p.add(lathe([(0.065, 0), (0.065, 0.4)], 10, k in (0, 8)).at(s * 1.08, 0, k * 0.4).mat("plain", ("#17150f", "#ffc414")[k % 2], 0.4))
    p.add(box(0.26, 0.26, 0.12, 0.02).at(s * 1.08, 0, 0).mat("concrete", (0.85, 0.85, 0.83)))
striped(p, -1.12, 1.12, 0.90, 1.14, 0, 0.13, n=11, emit=0.25)
striped(p, -1.12, 1.12, 1.62, 1.82, 0, 0.11, "#ffffff", "#e23a22", n=11, emit=0.25)
for k in range(7):
    p.add(box(0.02, 0.02, 0.5).at(-0.9 + k * 0.3, 0, 1.13).mat("plain", "#e8e8e4", 0.5))
p.add(box(2.1, 0.12, 0.95, 0.03).at(0, 0.02, 2.4).mat("plain", "#23262b", 0.5))
for s in (-1, 1):
    p.add(cyl(0.3, 0.1, 18).rx(90).at(s * 0.7, -0.03, 2.87).mat("plain", "#0d0e10", 0.5), lathe([(0.21, 0), (0.12, 0.05), (0, 0.06)], 16, False).rx(90).at(s * 0.7, -0.12, 2.87).mat("plain", "#ff2a1c", 0.2, 0, 1.0))
    p.glow((s * 0.7, -0.25, 2.87), "#ff4a2a", 0.6)
p.add(plate("crossbuck", 0.95, 0.95).at(0, -0.10, 2.4).mat("plain", (1, 1, 1), 0.4, 0, 0.3))

# とまっているトラック (後ろから見える)
p = Prop("town_wall", ao=1.0, fine=0.9)
p.add(box(2.02, 2.75, 2.5, 0.07, 2).at(0, -0.22, 0.95).mat("plain", "#f6f4ee", 0.32))
# 荷台のふち: 四隅の銀の枠、横のレール、後ろのとびらの枠と合わせ目
for s in (-1, 1):
    p.add(box(0.07, 0.05, 2.40, 0.015).at(s * 0.965, -1.585, 1.0).mat("plain", "#c3c9cd", 0.3, 0.7))
    for z in (1.02, 3.32):
        p.add(box(0.03, 2.62, 0.07, 0.012).at(s * 1.012, -0.22, z).mat("plain", "#c3c9cd", 0.3, 0.7))
    for y in (-1.42, 0.98):
        p.add(box(0.03, 0.07, 2.32, 0.012).at(s * 1.012, y, 1.04).mat("plain", "#c3c9cd", 0.3, 0.7))
    p.add(box(0.30, 0.02, 0.44, 0.01).at(s * 0.80, -0.38, 0.12).mat("plain", "#26282b", 0.8))  # どろよけ
    p.add(box(0.05, 1.50, 0.26, 0.02).at(s * 0.985, 0.14, 0.42).mat("plain", "#c3c9cd", 0.35, 0.6))  # 横の巻きこみよけ
for z in (0.985, 3.36):
    p.add(box(1.98, 0.05, 0.07, 0.015).at(0, -1.585, z).mat("plain", "#c3c9cd", 0.3, 0.7))
p.add(box(0.016, 0.02, 2.32).at(0, -1.592, 1.04).mat("plain", "#54595e", 0.7))
p.add(plate("truck", 1.86, 1.0).at(0, -1.605, 2.1).mat("plain", (1, 1, 1), 0.4, 0, 0.1))
for s in (-1, 1):
    p.add(plate("truck", 2.2, 1.19).rz(90 * s).at(s * 1.018, -0.22, 1.70).mat("plain", (1, 1, 1), 0.4))
    # とびらのかんぬき。絵と文字をかくさないよう、下半分だけ
    p.add(cyl(0.020, 1.04, 8).at(s * 0.20, -1.63, 1.02).mat("plain", "#aeb5ba", 0.25, 0.8))
    for z in (1.10, 1.52, 1.96):
        p.add(box(0.085, 0.05, 0.05, 0.01).at(s * 0.20, -1.615, z).mat("plain", "#878e93", 0.35, 0.7))
    p.add(box(0.24, 0.028, 0.045, 0.01).at(s * 0.31, -1.655, 1.50).mat("plain", "#aeb5ba", 0.25, 0.8))
    for z in (1.25, 1.95, 3.12):
        p.add(box(0.15, 0.045, 0.075, 0.015).at(s * 0.90, -1.605, z).mat("plain", "#878e93", 0.35, 0.7))
    p.add(box(0.34, 0.06, 0.15, 0.01).at(s * 0.78, -1.62, 0.74).mat("plain", "#ff2418", 0.25, 0, 0.7), box(0.12, 0.062, 0.15, 0.01).at(s * 0.54, -1.62, 0.74).mat("plain", "#ff9d1c", 0.25, 0, 0.5))
    for q in wheel(0.42, 0.26, "#d9dde0"):
        p.add(q.at(s * 0.82, -0.85, 0))
    for q in wheel(0.42, 0.26, "#d9dde0"):
        p.add(q.at(s * 0.82, 1.15, 0))
    p.add(cyl(0.04, 0.02, 8).rx(90).at(s * 0.95, -1.6, 3.3).mat("plain", "#ff5a2a", 0.3, 0, 0.8))
p.add(box(1.9, 3.0, 0.22).at(0, 0, 0.55).mat("plain", "#3a3f45", 0.6))
striped(p, -0.98, 0.98, 0.42, 0.62, -1.6, 0.08, "#ffffff", "#e23a22", 11, 0.6, 0.1)
p.add(quad("plate", 0.42, 0.21).at(0, -1.66, 0.68))
cab = box(1.95, 0.75, 1.75, 0.14, 2).at(0, 1.28, 0.6)
p.add(cab.mat("plain", "#f2789f", 0.3))

# 走ってくる小さな車 (正面が -Y)
p = Prop("town_mover", ao=0.6)
L = 1.05
side = [(-L, 0.26), (-L, 0.62), (-L + 0.07, 0.72), (-0.60, 0.82), (-0.28, 1.27), (-0.12, 1.33), (0.78, 1.33), (0.93, 1.22), (L, 0.80), (L, 0.26)]
body = slab([(y, z) for y, z in side], 1.62, 0.09)
body.warp(lambda v: Vector((v.z - 0.81, v.x, v.y)))
body.warp(lambda v: Vector((v.x * (1 - 0.17 * max(0, v.z - 0.8) / 0.5), v.y, v.z)))
c0 = sum((v for v in body.v), Vector()) / len(body.v)
if sum(newell([body.v[i] for i in f]).dot(sum((body.v[i] for i in f), Vector()) / len(f) - c0) for f in body.f) < 0:
    body.f, body.uv = [tuple(reversed(f)) for f in body.f], [list(reversed(f)) for f in body.uv]
body.sharp = 35
p.add(body.mat("plain", "#ff4f7d", 0.16, 0.0, 0.06))


def pane(pts, ref, color="#1d2b38"):
    return fit_normals(Part(pts, [tuple(range(len(pts)))]), ref).mat("plain", color, 0.04, 0.0)


p.add(pane([(-0.66, -0.615, 0.86), (0.66, -0.615, 0.86), (0.585, -0.325, 1.255), (-0.585, -0.325, 1.255)], (0, -1, 0.5)))
p.add(pane([(-0.52, -0.585, 0.90), (-0.30, -0.585, 0.90), (-0.12, -0.35, 1.225), (-0.34, -0.35, 1.225)], (0, -1, 0.5), "#7f9fb5").at(0, -0.008, 0.006))
p.add(pane([(-0.60, 1.00, 0.88), (0.60, 1.00, 0.88), (0.54, 0.93, 1.2), (-0.54, 0.93, 1.2)], (0, 1, 0.2)).at(0, 0.015, 0))
for s in (-1, 1):
    x = lambda z: s * (0.812 * (1 - 0.17 * max(0, z - 0.8) / 0.5) + 0.004)
    for a in ([(-0.50, 0.87), (0.14, 0.87), (0.14, 1.23), (-0.24, 1.23)], [(0.21, 0.87), (0.84, 0.87), (0.78, 1.23), (0.21, 1.23)]):
        p.add(pane([(x(z), y, z) for y, z in a], (s, 0, 0)))
    p.add(box(0.006, 0.013, 0.5).at(s * 0.815, 0.175, 0.32).mat("plain", "#b02a50", 0.4), box(0.02, 0.13, 0.03).at(s * 0.818, 0.06, 0.72).mat("plain", "#eceff1", 0.2, 0.8))
    for y in (-0.62, 0.64):
        for q in wheel(0.265, 0.2, "#f2f2ee"):
            p.add(q.at(s * 0.74, y, 0))
    # まるい目のようなヘッドライト
    p.add(cyl(0.165, 0.06, 18).rx(90).at(s * 0.53, -1.03, 0.58).mat("plain", "#f4f6f7", 0.2, 0.8), lathe([(0.135, 0), (0.08, 0.035), (0, 0.045)], 16, False).rx(90).at(s * 0.53, -1.088, 0.58).mat("plain", "#fff6d8", 0.1, 0, 0.95))
    p.glow((s * 0.53, -1.16, 0.58), "#fff0c0", 0.42)
    p.add(ball(0.085, 9, 6).scale(0.8, 0.6, 1).at(s * 0.86, -0.42, 0.92).mat("plain", "#ff4f7d", 0.2))
    p.add(box(0.2, 0.03, 0.06).at(s * 0.6, 1.055, 0.62).mat("plain", "#ff2a1c", 0.3, 0, 0.6))
p.add(box(1.56, 0.1, 0.15, 0.03).at(0, -1.06, 0.26).mat("plain", "#f4f4ef", 0.35), box(0.56, 0.02, 0.1, 0.01).at(0, -1.065, 0.53).mat("plain", "#1a1c1f", 0.5))
p.add(quad("plate", 0.32, 0.16).at(0, -1.12, 0.26))
p.add(box(1.2, 0.6, 0.03, 0.01).at(0, 0.3, 1.34).mat("plain", "#fdf4f0", 0.3))

# 世界の境目に渡す敷石 (となりの世界の地面との継ぎ目をかくす)
p = Prop("town_sill", ao=0.2, ground=False)
for k in range(12):
    p.add(box(0.93, 0.62, 0.30, 0.02).at((k - 5.5) * 0.95, 0, -0.27).mat(*("granite", (0.92, 0.90, 0.87), 0.85), turn=True))


# === 名所と、足した店 ==========================================================
# 踏切の駅・銭湯・神社・公園・川と橋・小学校・団地・アーケードは、1 周に 1 回だけ出る。
# ここから下は town だけで使う (上の t_… は 五反田も使うので、形を変えない)。

WOOD = ("darkwood", (0.95, 0.75, 0.56), 0.85)
CONC = ("concrete", (0.92, 0.90, 0.86), 0.9)
STONE = ("granite", (0.90, 0.88, 0.85), 0.85)
TILE = ("kawara", (1.0, 1.0, 1.0), 0.5)
WARM = (1.0, 0.72, 0.42)


def shed(q, hidden):
    """見えない面を捨てて軽くする。hidden(面の向き) → 捨てるか"""
    q._bake_uv()
    keep = [k for k, f in enumerate(q.f) if not hidden(newell([q.v[i] for i in f]).normalized())]
    q.f, q.uv = [q.f[k] for k in keep], [q.uv[k] for k in keep]
    return q


def word(p, s, h, at, color="#ffffff", emit=0.3, rz=0.0):
    """板から少し浮かせた文字。正面だけ"""
    p.add(shed(text(s, h, 0.03, color, emit), lambda n: n.y > -0.9).rz(rz).at(*at))


def tate(p, s, h, at, color="#ffffff", emit=0.3, rz=0.0):
    """縦書き。at は いちばん上の文字の、上のふち"""
    for k, c in enumerate(s):
        p.add(shed(text({"ー": "｜"}.get(c, c), h, 0.03, color, emit), lambda n: n.y > -0.9).at(0, 0, -(k + 1) * h * 1.12).rz(rz).at(*at))


def gable(p, w, d, y0, z0, rise, over=0.6, end=0.4, ridge="x", mat=TILE, x=0.0, wall=None, sag=0.12, trim="#50565e"):
    """切妻の屋根。ridge = 棟の向き。のきへ向かって少しそる。wall を渡すと妻のかべも作る"""
    L, H = (w, d) if ridge == "x" else (d, w)
    drop = rise * over / (H / 2)

    def place(a, c, z):
        return Vector((x + a, y0 + d / 2 + c, z)) if ridge == "x" else Vector((x + c, y0 + d / 2 + a, z))
    for s in (-1, 1):
        flip = (s > 0) == (ridge == "x")

        def fn(u, v):
            u = 1 - u if flip else u
            return place((u - 0.5) * (L + 2 * end), s * (H / 2 + over) * (1 - v), z0 - drop + (rise + drop) * v - sag * math.sin(PI * v))
        p.add(sheet(fn, 2, 3, thick=0.16, w=L + 2 * end, h=math.hypot(H / 2 + over, rise + drop)).mat(*mat))
    a = L / 2 + end + 0.06
    p.add(box(*((2 * a, 0.34, 0.3) if ridge == "x" else (0.34, 2 * a, 0.3))).at(x, y0 + d / 2, z0 + rise - 0.04).mat("plain", trim, 0.5))
    for s in (-1, 1):
        q = place(s * a, 0, z0 + rise)
        p.add(box(0.5, 0.5, 0.5, 0.08).at(q.x, q.y, q.z - 0.1).mat("plain", trim, 0.5))
        if wall:
            t = [place(s * L / 2, -H / 2, z0), place(s * L / 2, H / 2, z0), place(s * L / 2, 0, z0 + rise)]
            p.add(fit_normals(Part(t, [(0, 1, 2)]), (s, 0, 0) if ridge == "x" else (0, s, 0)).mat(*wall))


def pane(p, x, y, z, w, h, lit=False, rz=0.0, frame="#e9e6de", bars=1):
    """かるい窓"""
    q = [box(w + 0.16, 0.1, h + 0.16).at(0, 0, -0.08).mat("plain", frame, 0.5), quad("window_lit" if lit else "window_dark", w, h, 0.5 if lit else 0.04, rough=0.12).at(0, -0.06, 0)]
    for k in range(bars):
        q.append(shed(box(0.055, 0.04, h), lambda n: n.y > -0.9).at((k + 1) * w / (bars + 1) - w / 2, -0.07, 0).mat("plain", frame, 0.5))
    p.add(*[k.rz(rz).at(x, y, z) for k in q])


def leafball(p, c, r, n, seed, tone=1.0, squash=0.85, size=(0.9, 1.25)):
    """葉の板を、まるく集めた しげみ"""
    rr = random.Random(seed)
    C = Vector(c)
    for i in range(n):
        a, b = rr.uniform(0, 2 * PI), math.acos(rr.uniform(-0.6, 1))
        d = Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b)))
        m = C + Vector((d.x * r, d.y * r, d.z * r * squash)) * rr.uniform(0.7, 1.0)
        s = rr.uniform(*size)
        u = Vector((-math.sin(a), math.cos(a), rr.uniform(-0.4, 0.4))).normalized()
        w = d.cross(u).normalized()
        w = -w if w.z < 0 else w
        k = tone * (1.0 + 0.6 * max(0, d.z) + rr.uniform(-0.1, 0.1))
        p.card("leafA" if i % 3 else "leafB", [m - u * s - w * s, m + u * s - w * s, m + u * s + w * s, m - u * s + w * s], lambda v: (v - C) + Vector((0, 0, r * 0.4)), (k, k, k), (0.4, 0.4, 0.7, 0.7))


# 建物へ引きこむ線のない電柱 (川・公園など、左に建物のない所に)
P_ = Prop("t_pole2", ao=1.2)
P_.parts = [q.copy() for q in REGISTRY["t_pole"].parts[:-2]]

# --- 足した店 (間口 6 m) ---------------------------------------------------------------

def shop(name, title, back, ink, wall, tint, h, rows, seed, stripes=None):
    """かるい作りの店。開いた正面、台の上の品物、2 階の窓"""
    p = Prop(name, ao=1.6)
    p.add(box(W, 4.2, h - 2.75).at(0, 2.1, 2.75).mat(wall, tint, 0.85), box(W - 0.5, 0.1, 2.7).at(0, 1.6, 0).mat("plain", "#ffe2b0", 0.8, 0, 0.35), box(W, 2.0, 0.1).at(0, 1.0, 0).mat(*CONC))
    for s in (-1, 1):
        p.add(box(0.3, 2.2, 2.8).at(s * (W / 2 - 0.15), 1.1, 0).mat(wall, tint, 0.85))
    p.add(box(W + 0.02, 0.2, 1.1, 0.02).at(0, -0.06, 2.9).mat("plain", back, 0.5, 0, 0.12))
    word(p, title, 0.86, (0, -0.18, 3.02), ink, 0.35)
    if stripes:
        awning(p, -0.16, 2.86, 5.6, 1.2, stripes[0], stripes[1], 8, 0.5)
    for x in (-1.45, 1.45):
        pane(p, x, -0.02, 4.75, 1.7, 1.2, x * (seed % 2 - 0.5) > 0, frame="#8a5a3a")
        p.add(box(1.9, 0.3, 0.08).at(x, -0.14, 4.6).mat("plain", "#8a5a3a", 0.6))
    gable(p, W, 4.4, 0, h, 1.5, 0.7, 0.1, wall=(wall, tint, 0.85))
    p.light((0, -0.7, 2.2), WARM, 2.8)
    rows(p)
    return p


def fish(p, x, y, z, l, c, belly="#e9eef0", rz=0.0):
    q = [shed(ball(0.5, 6, 5), lambda n: n.z < -0.5).scale(l, l * 0.42, l * 0.2).mat("plain", c, 0.25, 0.3), Part([(l * 0.42, 0, 0.02), (l * 0.72, l * 0.2, 0.02), (l * 0.62, 0, 0.02), (l * 0.72, -l * 0.2, 0.02)], [(0, 1, 2), (0, 2, 3)]).mat("plain", c, 0.25, 0.3)]
    fit_normals(q[1], (0, 0, -1)).f.reverse() if False else fit_normals(q[1], (0, 0, 1))
    p.add(*[k.rx(16).rz(rz).at(x, y, z) for k in q])


def fishshop(p):
    for row_ in range(2):
        y, z = -0.95 + row_ * 0.62, 0.62 + row_ * 0.22
        p.add(box(4.6, 0.62, z).at(-0.4, y, 0).mat("plain", "#3d8fc2", 0.5), box(4.5, 0.56, 0.06).rx(8).at(-0.4, y, z).mat("plain", "#eaf6fb", 0.25))
        for k in range(6):
            fish(p, -2.25 + k * 0.74, y, z + 0.13, 0.56, ("#4f7fa8", "#e8644a", "#9fb4be", "#e8644a", "#5a90b8", "#c8ccc4")[(k + row_ * 2) % 6], rz=68)
    p.add(cyl(0.34, 0.5, 12, 0.4).at(2.35, -0.6, 0).mat("plain", "#f2f4f4", 0.4), cyl(0.38, 0.03, 12).at(2.35, -0.6, 0.44).mat("plain", "#6fb6d8", 0.08))
    for k in range(3):  # たこ
        a = k * 2.1
        p.add(tube([(2.35 + 0.2 * math.cos(a), -0.6 + 0.2 * math.sin(a), 0.5), (2.35 + 0.42 * math.cos(a), -0.6 + 0.42 * math.sin(a), 0.62), (2.35 + 0.5 * math.cos(a), -0.6 + 0.5 * math.sin(a), 0.4)], [0.07, 0.055, 0.03], 5).mat("plain", "#d8503c", 0.4))
    p.add(ball(0.2, 9, 6).at(2.35, -0.6, 0.6).mat("plain", "#d8503c", 0.4))
    q = [ball(0.5, 10, 7).scale(1.9, 0.5, 0.8).mat("plain", "#e8513c", 0.35), upright([(0.85, 0), (1.5, 0.45), (1.35, 0), (1.5, -0.45)], 0.12).mat("plain", "#e8513c", 0.35), ball(0.09, 7, 5).at(-0.55, -0.22, 0.1).mat("plain", "#ffffff", 0.3), ball(0.05, 6, 4).at(-0.57, -0.3, 0.1).mat("plain", "#15181c", 0.3), upright([(-0.3, 0.34), (0.35, 0.34), (0.2, 0.62), (-0.1, 0.6)], 0.08).mat("plain", "#f08a5a", 0.4)]
    p.add(*[k.at(0, -0.55, 6.1) for k in q], box(0.1, 0.5, 0.1).at(0, -0.3, 6.05).mat("plain", "#50565e", 0.5))


shop("t_fish", "さかな", "#1f5f9c", "#ffffff", "tiles", (0.88, 0.94, 0.98), 6.2, fishshop, 1, ("#2f7fc0", "#f7f5ec"))


def dango(p):
    p.add(box(4.4, 0.7, 0.95).at(0.3, -0.35, 0).mat(*WOOD), box(4.5, 0.8, 0.07).at(0.3, -0.35, 0.95).mat("hinoki", (1.0, 0.84, 0.62), 0.6))
    for k in range(6):  # 3 色だんごの くし
        x = -1.4 + k * 0.62
        p.add(shed(cyl(0.02, 0.62, 4), lambda n: abs(n.z) > 0.9).rx(-62).at(x, -0.55, 1.08).mat("hinoki", (1, 0.9, 0.7)))
        for j, c in enumerate(("#8cbf5a", "#fff8ec", "#ff9ab8") if k % 2 else ("#c8762e", "#d8893a", "#c8762e")):
            p.add(ball(0.125, 7, 5).at(x, -0.44 - 0.0 + j * 0.2 * 0.88 - 0.18, 1.14 + j * 0.2 * 0.47).mat("plain", c, 0.4))
    for s in (-1, 1):  # 赤い もうせんの いす
        p.add(box(1.7, 0.5, 0.1).at(s * 1.75, -1.35, 0.4).mat("fabric", "#c8281e", 0.95), *[box(0.1, 0.4, 0.4).at(s * 1.75 + a * 0.7, -1.35, 0).mat(*WOOD) for a in (-1, 1)])
    p.add(*[q.at(-0.6, -0.1, 2.84) for q in noren("noren", 3.4, 0.6, 3)])
    q = [ball(0.42, 10, 7).at(0, 0, k * 0.74).mat("plain", c, 0.45) for k, c in enumerate(("#8cbf5a", "#fff8ec", "#ff9ab8"))]
    p.add(*[k.at(0, -0.62, 4.75) for k in q], cyl(0.05, 2.9, 6).at(0, -0.62, 3.95).mat("hinoki", (1, 0.86, 0.6)))


shop("t_dango", "だんご", "#5a3522", "#ffe9b8", "stucco", (0.94, 0.86, 0.72), 6.0, dango, 2)

# --- ふつうの民家 (間口 6 m)。店の間にはさむ ----------------------------------------------------

p = Prop("t_ie1", ao=1.6)  # 板べいの奥の、2 階だて
I_ = ("stucco", (0.97, 0.90, 0.76), 0.9)
p.add(box(5.6, 4.0, 5.2).at(0, 3.2, 0).mat(*I_), box(5.7, 4.1, 0.9).at(0, 3.2, 0).mat("planks", (0.80, 0.62, 0.48), 0.9))
gable(p, 5.6, 4.2, 1.1, 5.2, 1.7, 0.7, 0.35, wall=I_)
p.add(sheet(lambda u, v: Vector(((u - 0.5) * 5.8, 0.1 + 1.2 * v, 2.7 + 0.6 * v)), 1, 1, thick=0.14, w=5.8, h=1.4).mat(*TILE))
pane(p, -1.2, 1.18, 3.8, 1.9, 1.15, True, frame="#7a5236")
pane(p, 1.5, 1.18, 3.8, 1.3, 1.15, False, frame="#7a5236")
pane(p, -1.4, 1.18, 1.1, 1.9, 1.3, True, frame="#7a5236")
p.add(box(1.5, 0.1, 2.2).at(1.3, 1.16, 0).mat(*WOOD), box(1.24, 0.04, 1.8).at(1.3, 1.09, 0.2).mat("plain", "#ffe6b4", 0.5, 0, 0.45))
for x, l in ((-1.55, 2.9), (2.55, 0.9)):
    p.add(box(l, 0.16, 1.15).at(x, 0.1, 0).mat("planks", (0.72, 0.56, 0.44), 0.9), box(l + 0.1, 0.36, 0.1).at(x, 0.1, 1.15).mat("plain", "#5a6068", 0.6))
p.add(box(0.36, 0.3, 0.3).at(2.55, -0.06, 0.62).mat("plain", "#c8382a", 0.4))
for k, x in enumerate((-2.4, -1.6, -0.8)):
    p.cross("broadleaf", x, 0.55, 0.7, 1.0, 0.9, 2, k, (0.95, 1.05, 0.8), 0.4)
p.light((1.3, 0.6, 2.3), WARM, 2.0)

p = Prop("t_ie2", ao=1.6)  # 1 階が車庫の、四角い家
J_ = ("tiles", (0.80, 0.88, 0.84), 0.8)
p.add(box(5.8, 4.8, 7.0).at(0, 2.5, 0).mat(*J_), box(6.0, 5.0, 0.3).at(0, 2.5, 7.0).mat(*CONC), box(2.9, 0.08, 2.3).at(-1.2, 0.08, 0).mat("shutter", (0.86, 0.90, 0.88), 0.6), box(3.2, 0.3, 0.3).at(-1.2, 0.02, 2.3).mat("plain", "#4f7f72", 0.5))
p.add(box(1.0, 0.08, 2.1).at(1.7, 0.08, 0.1).mat("plain", "#a8502e", 0.5), box(1.7, 0.9, 0.14).at(1.7, -0.25, 2.45).mat("plain", "#4f7f72", 0.5), box(1.4, 0.5, 0.12).at(1.7, -0.12, 0).mat(*CONC))
p.add(box(5.4, 0.9, 0.16).at(0, -0.3, 3.2).mat(*CONC), box(5.4, 0.08, 0.9).at(0, -0.7, 3.3).mat("plain", "#f2ead2", 0.6), *[box(0.08, 0.8, 0.9).at(s * 2.66, -0.3, 3.3).mat("plain", "#f2ead2", 0.6) for s in (-1, 1)])
pane(p, -1.3, 0.08, 3.4, 2.2, 1.8, True)
pane(p, 1.5, 0.08, 3.4, 1.6, 1.8, False)
pane(p, -1.4, 0.08, 5.5, 1.5, 1.0, False)
pane(p, 1.4, 0.08, 5.5, 1.5, 1.0, True)
p.add(box(1.2, 0.2, 0.86, 0.05).at(-1.0, -0.72, 3.66).mat("fabric", "#8fc8f0", 0.95), box(0.8, 0.2, 0.6, 0.05).at(1.2, -0.72, 3.9).mat("fabric", "#ffffff", 0.95))
p.light((1.7, -0.4, 2.2), WARM, 2.0)

# --- 駅前の、色のあるビル (間口はそれぞれ)。1 階は店、横に つき出した看板 ---------------------------------

def bldg(name, w, fl, wall, trim, title, back, ink, sign, sback, seed, bars=False):
    p = Prop(name, ao=1.8)
    h = 3.6 + fl * 3.0
    p.add(box(w, 6.5, h - 3.5).at(0, 3.25, 3.5).mat(*wall), box(w + 0.3, 6.8, 0.4).at(0, 3.25, h).mat("plain", trim, 0.6), box(w + 0.1, 0.5, 0.3).at(0, 0.0, 3.4).mat("plain", trim, 0.6))
    p.add(box(w - 0.4, 0.1, 3.4).at(0, 0.9, 0).mat("plain", "#ffe2b0", 0.7, 0, 0.45), box(w, 1.0, 0.1).at(0, 0.5, 0).mat(*CONC), *[box(0.4, 1.2, 3.5).at(s * (w / 2 - 0.2), 0.6, 0).mat("plain", trim, 0.6) for s in (-1, 1)])
    r = random.Random(seed)
    for k in range(2):
        for j in range(3):
            x = (-0.26 + k * 0.52) * w
            p.add(box(w * 0.34, 0.4, 0.07).at(x, 0.7, 0.5 + j * 0.75).mat(*WOOD))
            if name in ("t_bld1", "t_bld2"):  # たいやき・とけい
                for i in range(3):
                    X, Y, Z = x + (i - 1) * w * 0.1, 0.56, 0.57 + j * 0.75
                    if name == "t_bld1":
                        p.add(upright([(-0.26, 0.16), (-0.1, 0.04), (0.1, 0.06), (0.28, 0.0), (0.22, 0.17), (0.28, 0.34), (0.1, 0.28), (-0.1, 0.3)], 0.1).at(X, Y, Z).mat("plain", ("#c8782e", "#b8662a", "#d88a3a")[i], 0.6))
                    else:
                        p.add(shed(cyl(0.21, 0.1, 10), lambda n: n.z < -0.9).rx(90).at(X, Y, Z + 0.22).mat("plain", ("#fffdf0", "#ffe08a", "#ffd0d8")[(i + j) % 3], 0.4, 0, 0.2), box(0.03, 0.02, 0.15).at(X, Y - 0.115, Z + 0.21).mat("plain", "#20242a"), box(0.11, 0.02, 0.03).at(X + 0.05, Y - 0.115, Z + 0.21).mat("plain", "#20242a"))
                continue
            for i in range(4):
                p.add(shed(box(w * 0.06, 0.24, r.uniform(0.24, 0.44)), lambda n: n.y > 0.9 or n.z < -0.9).at(x + (i - 1.5) * w * 0.08, 0.64, 0.57 + j * 0.75).mat("plain", r.choice(["#e84f3d", "#ffc93a", "#3f9fe0", "#5fbf62", "#fff4e0", "#ff9ab8"]), 0.5))
    p.add(box(w - 0.1, 0.24, 1.0, 0.03).at(0, -0.2, 2.6).mat("plain", back, 0.5, 0, 0.15))
    word(p, title, 0.74, (0, -0.34, 2.74), ink, 0.35)
    n = max(2, round(w / 1.9))
    for f in range(fl):
        z = 4.3 + f * 3.0
        if bars:
            p.add(box(w - 0.5, 0.06, 1.9).at(0, -0.02, z - 0.16).mat("plain", trim, 0.5), box(w, 0.36, 0.16).at(0, -0.1, z - 0.42).mat("plain", "#fff6e4", 0.6))
        for k in range(n):
            lit = r.random() < 0.35
            p.add(quad("window_lit" if lit else "window_dark", (w - 0.9) / n - 0.24, 1.7, 0.45 if lit else 0.04, rough=0.12).at((k - (n - 1) / 2) * (w - 0.9) / n, -0.08, z - 0.06))
        for s in (-1, 1):
            pane(p, s * (w / 2 + 0.02), 2.4, z, 1.2, 1.4, r.random() < 0.3, 90 * s, bars=0)
    H = len(sign) * 1.02 + 0.5
    x = w / 2 - 0.5
    p.add(box(0.34, 1.35, H, 0.04).at(x, -0.85, 3.9).mat("plain", sback, 0.5, 0, 0.25), box(0.42, 1.5, 0.12).at(x, -0.85, 3.9 + H).mat("plain", trim, 0.6))
    for s in (-1, 1):
        tate(p, sign, 0.88, (x + s * 0.2, -0.85, 3.9 + H - 0.2), "#ffffff", 0.45, 90 * s)
    p.light((0, -0.9, 2.3), WARM, 2.8)
    return p, h


bldg("t_bld1", 6.0, 3, ("stucco", (1.0, 0.66, 0.52), 0.9), "#8a3f32", "たいやき", "#7a2a22", "#ffe9b8", "カラオケ", "#d8322a", 3)
p, h = bldg("t_bld2", 7.0, 2, ("tiles", (0.50, 0.86, 0.84), 0.7), "#f4f1e6", "とけいてん", "#1f6f78", "#ffffff", "はいしゃ", "#1f7fb8", 5, True)
p, h = bldg("t_bld3", 5.0, 4, ("brick", (1.15, 0.86, 0.50), 0.85), "#4a3a30", "ゲーム", "#4a2f8c", "#ffe04a", "ボウリング", "#6a3fb0", 8)
q = [lathe([(0.42, 0), (0.62, 0.7), (0.6, 1.2), (0.3, 2.1), (0.26, 2.5), (0.38, 2.95), (0.3, 3.3), (0, 3.45)], 12, sharp=180).mat("plain", "#fffaf0", 0.35, 0, 0.15), lathe([(0.315, 2.12), (0.285, 2.3)], 12, False).mat("plain", "#e02f26", 0.4), lathe([(0.29, 2.4), (0.3, 2.56)], 12, False).mat("plain", "#e02f26", 0.4)]
p.add(*[k.scale(1.25).at(-0.4, 1.4, h + 0.4) for k in q], ball(0.85, 14, 10).at(1.35, 1.2, h + 1.2).mat("plain", "#2f5fc8", 0.25))
p, h = bldg("t_bld4", 11.0, 3, ("plain", "#fbf0d8", 0.8), "#c8503c", "ぽんぽんデパート", "#c8322a", "#ffffff", "大売出し", "#e8862a", 11, True)
for k, (z, a) in enumerate(((0, 1.3), (1.35, 1.0))):  # 屋上の、赤と白の アドバルーン
    pass
B_ = Vector((-2.6, 2.2, h + 6.6))
p.add(ball(1.35, 16, 12).at(*B_).mat("plain", "#ffffff", 0.4).grade(lambda v: srgb("#ec3b2e") if math.sin(math.atan2(v.y - B_.y, v.x - B_.x) * 4) > 0 else srgb("#fffaf0")), tube([(B_.x, B_.y, h + 0.3), (B_.x, B_.y, B_.z - 1.3)], 0.03, 4).mat("plain", "#4a4a4a", 0.6), box(1.0, 0.05, 4.2).at(B_.x, B_.y - 0.06, h + 0.9).mat("fabric", "#fff6e0", 0.9, 0, 0.1))
tate(p, "はつうり", 0.8, (B_.x, B_.y - 0.12, h + 4.9), "#d8322a", 0.0)

p = Prop("t_tower", ao=2.4)  # 遠くの、12 階のマンション
p.add(box(9, 9, 34).at(0, 4.5, 0).mat("plain", "#ffffff", 0.9), box(4, 4, 2.6).at(1.5, 4.5, 34).mat("plain", "#e8e4da", 0.8), box(9.4, 9.4, 0.4).at(0, 4.5, 34).mat("plain", "#d8d0c0", 0.8))
for f in range(11):
    z = 1.6 + f * 3.0
    p.add(box(9.1, 0.5, 0.9).at(0, -0.1, z - 0.4).mat("plain", "#fff8ea", 0.7))
    for k in range(4):
        lit = (f * 3 + k * 5) % 7 < 2
        p.add(quad("window_lit" if lit else "window_dark", 1.7, 1.3, 0.4 if lit else 0.04).at((k - 1.5) * 2.15, -0.03, z + 0.55))
    for s in (-1, 1):
        for k in range(2):
            p.add(quad("window_dark", 1.4, 1.3, 0.04).rz(90 * s).at(s * 4.52, 2.6 + k * 3.8, z + 0.4))

# --- 市場: 色とりどりの布の屋根と、山づみの台 ------------------------------------------------------------

def heap(p, x, y, z, w, d, h, cols, seed):
    """箱に山もりの やさい・くだもの"""
    r = random.Random(seed)
    p.add(box(w, d, 0.26).at(x, y, z).mat("planks", (1.0, 0.84, 0.62), 0.9))
    for j in range(3):
        for i in range(4):
            p.add(shed(ball(w * 0.15, 6, 4), lambda n: n.z < -0.3).at(x + (i - 1.5) * w * 0.235 + (j % 2 - 0.5) * 0.05, y + (j - 1) * d * 0.3, z + 0.28 + h * (1 - abs(j - 1) * 0.5) * (1 - abs(i - 1.5) * 0.3) + r.uniform(0, 0.03)).mat("plain", r.choice(cols), 0.4))


def ichi(name, title, back, c1, c2, seed, goods):
    p = Prop(name, ao=1.0)
    for s in (-1, 1):
        p.add(box(0.1, 0.1, 2.9).at(s * 2.6, 0.0, 0).mat("plain", "#e8e4da", 0.5), box(0.1, 0.1, 3.6).at(s * 2.6, 2.6, 0).mat("plain", "#e8e4da", 0.5))
    for k in range(6):
        q = sheet(lambda u, v, k=k: Vector((-2.8 + (k + u) * 0.934, -0.7 + 3.6 * v, 2.75 + 0.95 * v - 0.10 * math.sin(PI * v))), 1, 3, thick=0.05, w=0.93, h=3.6)
        p.add(q.mat("fabric", (c1, c2)[k % 2], 0.9, 0, 0.12), box(0.9, 0.04, 0.4).at(-2.33 + k * 0.934, -0.72, 2.36).mat("fabric", (c1, c2)[k % 2], 0.9, 0, 0.12))
    p.add(box(5.2, 1.0, 0.6).at(0, 0.6, 0).mat("planks", (0.8, 0.66, 0.5), 0.9), box(5.2, 0.9, 1.05).at(0, 1.5, 0).mat("planks", (0.8, 0.66, 0.5), 0.9), box(5.2, 0.1, 2.9).at(0, 2.7, 0).mat("plain", "#ffe8c0", 0.8, 0, 0.3))
    for j in range(2):
        for i in range(4):
            heap(p, -1.92 + i * 1.28, 0.55 + j * 0.95, 0.6 + j * 0.45, 1.12, 0.8, 0.2, goods[(i + j * 2) % len(goods)], seed + i + j * 7)
    p.add(box(3.4, 0.1, 0.8, 0.02).at(0, -0.4, 3.1).mat("plain", back, 0.5, 0, 0.15))
    word(p, title, 0.6, (0, -0.47, 3.2), "#ffffff", 0.35)
    for x in (-1.6, 1.6):
        p.add(ball(0.13, 7, 5).at(x, 0.2, 2.3).mat("plain", "#fff1cc", 0.3, 0, 1.0))
    p.light((0, -0.1, 2.2), WARM, 3.0)


ichi("t_ichi1", "やさい", "#2f7a3a", "#3fa04a", "#fff8e8", 1, [["#e8432e"], ["#5fae3a", "#7cc24a"], ["#f28a26"], ["#7a3fa0", "#5f2f86"], ["#f4e08a", "#fff3c0"]])
ichi("t_ichi2", "くだもの", "#d8482e", "#f0503a", "#ffe04a", 4, [["#ffd23a"], ["#e02f3a", "#f04a4a"], ["#ff9a2a"], ["#8fcf4a"], ["#ff9ab0", "#ffb8a0"]])
ichi("t_ichi3", "けいと玉", "#8a3f9c", "#c86ac0", "#fff0fa", 9, [["#ff8fb0", "#ffb8d0"], ["#5fc8c8"], ["#ffd23f"], ["#8f7fe0", "#b0a0f0"], ["#ff7a5a"]])

p = Prop("t_sail", ao=0.3, ground=False)  # 道の上にわたした 色の布。下は 4.7 m あく
for s in (-1, 1):
    for y in (0, 7.2):
        p.add(tube([(s * 5.0, y, 0), (s * 5.0, y, 6.1)], 0.08, 6).mat("plain", "#f4f1e6", 0.5))
for y in (0, 7.2):
    p.add(rope((-5, y, 6.0), (5, y, 6.0), 0.02, 0.5, 8, 3).mat("plain", "#4a4038", 0.8))
for k, c in enumerate(("#ff7a4a", "#ffd24a", "#5fc8b8", "#ff9ac0", "#7fb8f0")):
    q = sheet(lambda u, v, k=k: Vector((-4.7 + (k + 0.06 + 0.88 * u) * 1.88, 0.1 + 7.0 * v, 5.95 - 0.5 * (1 - ((k + u) / 2.5 - 1) ** 2) - 0.45 * math.sin(PI * v))), 2, 5, two=True, w=1.7, h=7).mat("fabric", c, 0.9, 0, 0.35)
    p.add(q)

p = Prop("t_ichiname", ao=0.5, ground=False)
p.add(box(5.6, 0.2, 1.35, 0.05).at(0, 0, 5.0).mat("plain", "#1f7a4a", 0.5, 0, 0.12), box(5.9, 0.14, 0.12).at(0, -0.02, 6.35).mat("plain", "#ffd23a", 0.5), box(5.9, 0.14, 0.12).at(0, -0.02, 4.9).mat("plain", "#ffd23a", 0.5))
word(p, "けいと市場", 0.92, (0, -0.13, 5.2), "#ffffff", 0.45)
for s in (-1, 1):
    p.add(tube([(s * 5.0, 0.05, 0), (s * 5.0, 0.05, 6.4)], 0.1, 7).mat("plain", "#1f7a4a", 0.5), box(2.3, 0.1, 0.1).at(s * 3.9, 0.05, 5.7).mat("plain", "#1f7a4a", 0.5))
    p.add(*[k.at(s * 4.45, -0.02, 4.72) for k in lantern(0.3, 0.72, "lantern_red", 9, 0, 0.8, 5)])

# --- 住宅の通り: 石がきの上の、色のちがう家 ---------------------------------------------------------------------

p = Prop("t_ie3", ao=1.6)  # 洋風の家。急な屋根と、まるい窓
K_ = ("plain", "#fff6e6", 0.85)
p.add(box(5.8, 5, 4.6).at(0, 3.6, 0).mat(*K_), box(5.9, 5.1, 0.7).at(0, 3.6, 0).mat("brick", (1, 0.9, 0.84), 0.9), box(2.6, 1.6, 4.4).at(-1.4, 0.7, 0).mat(*K_))
gable(p, 5.8, 5, 1.1, 4.6, 2.9, 0.5, 0.35, wall=K_, trim="#ffffff", mat=("kawara", (1.5, 0.62, 0.44), 0.55), sag=0)
gable(p, 2.6, 2.6, -0.1, 4.4, 1.7, 0.35, 0.3, "y", ("kawara", (1.5, 0.62, 0.44), 0.55), wall=K_, trim="#ffffff", sag=0)
p.add(cyl(0.5, 0.1, 14).rx(90).at(-1.4, -0.12, 5.05).mat("plain", "#ffe2a0", 0.2, 0, 0.5))
pane(p, -1.4, -0.12, 0.9, 1.7, 1.7, True, bars=2)
pane(p, -1.4, -0.12, 2.9, 1.5, 1.0, False)
pane(p, 1.6, 1.08, 2.7, 1.7, 1.2, True)
p.add(box(1.1, 0.1, 2.1).at(1.2, 1.06, 0).mat("plain", "#3f8f6a", 0.5), box(2.6, 1.1, 0.14).at(1.5, 0.5, 2.3).mat("plain", "#ffffff", 0.6))
for k in range(4):
    p.cross("sakura", -2.4 + k * 1.55, -0.6, 0.0, 1.1, 0.9, 2, k, ((1.15, 0.5, 0.2), (1.15, 0.95, 0.25), (1.1, 0.75, 0.3), (1.15, 0.9, 0.2))[k], 0.3)
p.light((1.4, 0.4, 2.0), WARM, 2.0)

p = Prop("t_wall", ao=1.0)  # 石がきと 植えこみ。いちょうの秋なので、花はない。長さ 6 m、高さ 1.5 m
p.add(box(6.0, 5.6, 1.5).at(0, 2.8, 0).mat("stonewall", (0.95, 0.88, 0.80), 0.9), box(6.0, 0.5, 0.14).at(0, 0.25, 1.5).mat(*CONC))
r = random.Random(12)
for k in range(9):
    x = -2.7 + k * 0.675
    p.cross("broadleaf", x, 0.7, 1.45, 1.1, 0.95, 2, k, (0.8, 1.0, 0.6), 0.3)

G_ = ("granite", (0.86, 0.85, 0.82), 0.85)
p = Prop("t_steps", ao=1.0)  # 石がきの間の 石だん
for k in range(6):
    p.add(shed(box(2.2, 0.42, 0.25 * (k + 1)), lambda n: n.y > 0.9 or n.z < -0.9).at(0, 0.2 + k * 0.42, 0).mat(*G_))
for s in (-1, 1):
    p.add(tube([(s * 0.95, 0.1, 0), (s * 0.95, 0.1, 1.0), (s * 0.95, 2.5, 2.4)], 0.04, 5).mat("plain", "#4f8f5a", 0.45), box(0.3, 2.7, 1.62).at(s * 1.25, 1.4, 0).mat("stonewall", (0.95, 0.88, 0.80), 0.9))

p = Prop("t_icho", ao=1.4)  # 黄色い いちょう
p.add(tube([(0, 0, -0.1), (0.05, 0, 2.2), (0, 0.05, 6.4)], [0.27, 0.19, 0.05], 8).mat("cedarbark", (0.8, 0.72, 0.66), 0.95), box(1.2, 1.2, 0.1).mat("plain", "#5a4632", 1.0))
r = random.Random(4)
for k in range(30):
    z = 2.5 + 4.9 * (k / 29) ** 0.9
    R0 = 1.75 * math.sin(PI * min(1, (z - 1.6) / 6.6)) ** 0.8
    a = k * 2.4
    m = Vector((math.cos(a) * R0 * 0.72, math.sin(a) * R0 * 0.72, z))
    u = Vector((-math.sin(a), math.cos(a), r.uniform(-0.3, 0.3))).normalized()
    v = Vector((-math.cos(a) * 0.35, -math.sin(a) * 0.35, 1)).normalized()
    w = r.uniform(0.95, 1.25)
    t = r.uniform(0.86, 1.1)
    p.card("sakura", [m - u * w - v * w, m + u * w - v * w, m + u * w + v * w, m - u * w + v * w], lambda q, z=z: Vector((q.x, q.y, 0.7)).normalized(), (1.15 * t, 1.0 * t, 0.2), (0.3, 0.3, 0.6, 0.6))

# --- 4 踏切と、小さな駅 --------------------------------------------------------------------
# 道を横切る線路。道の上は、板とレールだけ (高さ 3 cm)

# --- ふみきり。線路は道を まっすぐ横切る。TR = 線路の真ん中の道のり (layout/town.js の RAILS と同じ) ---
TR = 15.2
GATE = 2.75  # 線路の真ん中から 遮断機まで
RUST, STEEL, MAST = ("plain", "#6b4a38", 0.8, 0.1), ("plain", "#c9c6c0", 0.25, 0.7), ("plain", "#6f8580", 0.5, 0.3)
YEL, BLK = "#ffc414", "#17150f"

p = Prop("t_track", ao=0, ground=False)
for s in (-1, 1):
    p.add(shed(box(87, 3.5, 0.17), lambda n: n.z < -0.9).at(s * 48.4, TR, 0.02).mat("stonewall", (0.62, 0.56, 0.52), 1.0))
    for o in (-1, 1):
        p.add(shed(box(87, 0.2, 0.3), lambda n: n.z < -0.9).at(s * 48.4, TR + o * 1.85, 0.02).mat("concrete", (0.80, 0.78, 0.74), 0.9))
        p.add(shed(box(87, 0.2, 0.05), lambda n: n.z < -0.9).at(s * 48.4, TR + o * 0.62, 0.25).mat(*RUST), shed(box(87, 0.08, 0.1), lambda n: n.z < -0.9).at(s * 48.4, TR + o * 0.62, 0.29).mat(*STEEL))
    for k in range(34):  # まくら木
        p.add(shed(box(0.24, 2.3, 0.09), lambda n: n.z < -0.9).at(s * (5.35 + k * 0.72), TR, 0.17).mat("planks", (0.52, 0.42, 0.34), 0.95))
    for o in (-1, 1):  # 線路にそった さく
        y = TR + o * 2.3
        for k in range(12):
            p.add(shed(box(0.1, 0.1, 1.05), lambda n: n.z < -0.9).at(s * (6.0 + k * 1.7), y, 0.1).mat("plain", "#f3f1e8", 0.5))
        for z in (0.5, 0.98):
            p.add(shed(box(18.8, 0.06, 0.1), lambda n: abs(n.x) > 0.9).at(s * 15.35, y, z).mat("plain", "#f3f1e8", 0.5))
        for k in range(4):  # さくの はしの しましま
            p.add(box(0.18, 0.18, 0.3).at(s * 5.7, y, 0.1 + k * 0.3).mat("plain", (BLK, YEL)[k % 2], 0.45))
        for k in range(5):
            p.cross("tuft", s * (6.9 + k * 3.1 + (o > 0) * 1.3), y - o * 0.25, 0.12, 0.7, 0.5, 2, k * 37, (1.1, 0.95, 0.5), 0.3)
    for x in (10.5, 34):  # 架線の柱
        p.add(cyl(0.13, 7.4, 8).at(s * x, TR + 2.05, 0).mat(*MAST), box(0.5, 0.5, 0.35).at(s * x, TR + 2.05, 0).mat(*CONC))
        p.add(box(0.09, 2.5, 0.09).at(s * x, TR + 0.95, 6.8).mat(*MAST), tube([(s * x, TR + 2.0, 6.0), (s * x, TR + 0.2, 6.75)], 0.035, 4).mat(*MAST))
        p.add(*[cyl(0.09, 0.05, 8).at(s * x, TR, 6.56 + j * 0.08).mat("plain", "#f4efe2", 0.3) for j in range(3)])
# 道の上: ゴムの板を しきつめた わたり板。レールの みぞだけ ほそく あく
p.add(box(9.7, 3.3, 0.012).at(0, TR, 0).mat("plain", "#191a1c", 0.9))
for k in range(8):
    x = -4.2 + k * 1.2
    for y, w in ((0, 1.04), (-1.12, 0.82), (1.12, 0.82)):
        p.add(shed(box(1.16, w, 0.02), lambda n: n.z < 0.9).at(x, TR + y, 0.012).mat("plain", ("#54575a", "#4b4e51")[(k + (y != 0)) % 2], 0.85))
for o in (-1, 1):
    p.add(shed(box(9.7, 0.07, 0.03), lambda n: n.z < 0.9).at(0, TR + o * 0.62, 0.005).mat(*STEEL))
    p.add(shed(box(9.7, 0.2, 0.02), lambda n: n.z < 0.9).at(0, TR + o * 1.66, 0.012).mat("plain", "#e9b92a", 0.7))
    p.add(shed(box(7.3, 0.42, 0.012), lambda n: n.z < 0.9).at(0, TR + o * 3.75, 0.006).mat("plain", "#f4f2ea", 0.7))  # とまれの線
    for s in (-1, 1):
        p.add(shed(box(0.14, 3.3, 0.02), lambda n: n.z < 0.9).at(s * 4.3, TR, 0.03).mat("plain", "#f4f2ea", 0.7))
p.add(tube([(-90, TR, 6.12), (90, TR, 6.12)], 0.022, 3, False).mat("plain", "#2a2d30", 0.6))
MS = [-90, -70, -52, -34, -23, -10.5, -5, 0, 5, 10.5, 23, 34, 52, 70, 90]
sag = lambda x: 6.42 + 0.34 * min(1, abs(min((abs(abs(x) - m) for m in (10.5, 34)), default=0) - 11) / 11) if abs(x) > 10.5 else 6.42 + 0.34 * (abs(x) / 10.5) ** 2
p.add(tube([(x, TR, sag(x)) for x in MS], 0.022, 3, False).mat("plain", "#2a2d30", 0.6))
for x in (-20, -15, -7.5, -3.7, 0, 3.7, 7.5, 15, 20):
    p.add(box(0.025, 0.025, sag(x) - 6.12).at(x, TR, 6.12).mat("plain", "#2a2d30", 0.6))
p.add(box(1.2, 0.7, 1.6, 0.04).at(-6.7, TR + 3.2, 0.1).mat("plain", "#b9c2c2", 0.45, 0.3), box(0.5, 0.03, 1.2).at(-6.95, TR + 2.84, 0.3).mat("plain", "#9aa5a6", 0.45, 0.3), box(0.5, 0.03, 1.2).at(-6.43, TR + 2.84, 0.3).mat("plain", "#9aa5a6", 0.45, 0.3))

# ランプ。[x, 線路からの y, 高さ, 大きさ]。2 つで 1 組。光る面は t_blink_a・t_blink_b が かわりばんこに出る (world.js)
LAMPS = [(s * 2.55, -3.28, 5.72, 0.30) for s in (-1, 1)] + [(s * 5.0, -3.28, 3.0, 0.24) for s in (-1, 1)] + [(s * 5.0, 3.0, 3.0, 0.24) for s in (-1, 1)]


def lamps(p, at, dy=0.0):
    """黒い板と ひさしのついた、消えた赤ランプの組"""
    x, y, z, r = at
    p.add(box(r * 5.0, 0.1, r * 2.7, r * 0.3).at(x, y + dy + 0.07, z - r * 1.35).mat("plain", "#1d1f22", 0.5))
    for a in (-1, 1):
        c = x + a * r * 1.25
        p.add(cyl(r * 1.06, 0.06, 18).rx(90).at(c, y + dy + 0.03, z).mat("plain", "#0c0d0f", 0.6), cyl(r * 0.86, 0.05, 16).rx(90).at(c, y + dy - 0.01, z).mat("plain", "#7c1a12", 0.2))
        n = 8
        hood = [Vector((c + math.cos(PI * k / n) * r * 1.06, y + dy, z + math.sin(PI * k / n) * r * 1.06)) for k in range(n + 1)]
        vs = [q for v in hood for q in (v, v + Vector((0, -r * 1.1, 0.02)))]
        fs = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n)]
        p.add(Part(vs + [v.copy() for v in vs], fs + [tuple(len(vs) + i for i in f[::-1]) for f in fs]).mat("plain", "#1d1f22", 0.5))


def crossbuck(p, x, y, z, l, w):
    """黄色と黒の、ばってんの しるし"""
    for a in (-1, 1):
        n = 5
        for j in range(n):
            d = l / n
            p.add(shed(box(d, 0.05, w), lambda m: m.y > 0.9).at((j - (n - 1) / 2) * d, 0, -w / 2).ry(a * 36).at(x, y - 0.03 * a, z).mat("plain", (YEL, BLK)[j % 2], 0.35, 0, 0.06))


def mast(p, x, y, top):
    p.add(cyl(0.34, 0.34, 12).at(x, y, 0).mat(*CONC))
    n = round((top - 0.34) / 0.62)
    for k in range(n):
        p.add(shed(cyl(0.11, (top - 0.34) / n, 12), lambda m: abs(m.z) > 0.9 and k < n - 1).at(x, y, 0.34 + k * (top - 0.34) / n).mat("plain", (BLK, YEL)[k % 2], 0.4))


# 手前がわ: 道をまたぐ 警報機。下は 5.3 m あく。スマホの縦の画面では カメラが高さ 4.9 m を通る。原点は 線路の真ん中
p = Prop("t_xgate", ao=0.5, ground=False)
for s in (-1, 1):
    mast(p, s * 5.0, -3.05, 7.2)
    crossbuck(p, s * 5.0, -3.24, 3.95, 1.5, 0.27)
    crossbuck(p, s * 2.55, -3.34, 7.05, 2.1, 0.36)
    p.add(cyl(0.2, 0.3, 12, 0.05).at(s * 5.0, -3.05, 7.2).mat("plain", "#8d9698", 0.35, 0.5))  # かねの スピーカー
    p.add(box(0.26, 0.18, 0.36, 0.03).at(s * 5.0, -3.22, 1.3).mat("plain", "#e23a26", 0.4), cyl(0.07, 0.04, 10).rx(90).at(s * 5.0, -3.31, 1.5).mat("plain", "#fff4d8", 0.4))  # 非常ボタン
for z in (6.15, 6.75):
    p.add(tube([(-5.0, -3.05, z), (5.0, -3.05, z)], 0.075, 8).mat("plain", YEL, 0.4))
for k in range(12):
    a, b = -4.8 + k * 0.8, -4.0 + k * 0.8
    p.add(tube([(a, -3.05, 6.17 if k % 2 else 6.73), (b, -3.05, 6.73 if k % 2 else 6.17)], 0.035, 5, False).mat("plain", BLK, 0.45))
p.add(box(2.5, 0.16, 0.85, 0.06).at(0, -3.24, 6.6).mat("plain", "#fff3c4", 0.4, 0, 0.12), box(2.62, 0.1, 0.97, 0.06).at(0, -3.19, 6.54).mat("plain", BLK, 0.45))
word(p, "ふみきり", 0.56, (0, -3.35, 6.78), "#20242a", 0.0)
p.add(box(2.3, 0.2, 0.72, 0.05).at(0, -3.22, 5.68).mat("plain", "#101215", 0.5))  # 電車の来る向き
ARROW = [(-0.75, -0.09), (0.25, -0.09), (0.25, -0.26), (0.8, 0), (0.25, 0.26), (0.25, 0.09), (-0.75, 0.09)]
p.add(upright(ARROW, 0.02).at(0, -3.34, 6.04).mat("plain", "#3a1512", 0.5))
for q in LAMPS[:4]:
    lamps(p, q)

# 向こうがわの 警報機 2 本
p = Prop("t_signal", ao=0.6, ground=False)
for s in (-1, 1):
    mast(p, s * 5.0, 3.2, 4.5)
    crossbuck(p, s * 5.0, 3.02, 3.95, 1.5, 0.27)
for q in LAMPS[4:]:
    lamps(p, q)

# 遮断機の 箱 4 つ
p = Prop("t_gatebox", ao=0.6, ground=False)
for s in (-1, 1):
    for o in (-1, 1):
        x, y = s * 5.05, o * GATE
        p.add(box(0.72, 0.62, 0.2).at(x, y, 0).mat(*CONC), box(0.52, 0.44, 0.98, 0.05).at(x, y, 0.2).mat("plain", "#f4b81d", 0.4), box(0.58, 0.5, 0.07, 0.02).at(x, y, 1.18).mat("plain", "#2b2d30", 0.5))
        for k in range(3):
            p.add(box(0.53, 0.45, 0.1).at(x, y, 0.3 + k * 0.24).mat("plain", BLK, 0.45))
        p.add(cyl(0.14, 0.72, 12).rx(90).at(s * 4.78, y + 0.36, 1.05).mat("plain", "#4a4f54", 0.4, 0.5))

# さお。下りた形で、原点は じく (x = ±4.78、高さ 1.05)。手前と向こうの 2 本が いっしょに動く
for s, n in ((-1, "t_arm_l"), (1, "t_arm_r")):
    p = Prop(n, ao=0, ground=False)
    for o in (-1, 1):
        y = o * (GATE + 0.3)
        for k in range(8):
            w = 0.15 - k * 0.007
            p.add(box(0.545, 0.07, w).at(-s * (0.27 + k * 0.545), y, -w / 2).mat("plain", (YEL, BLK)[k % 2], 0.35, 0, 0.05))
        for k in (2, 4, 6):
            p.add(cyl(0.085, 0.1, 10).rx(90).at(-s * (0.27 + k * 0.545), y + 0.05, 0).mat("plain", "#ff3a22", 0.3, 0, 0.45))
        p.add(cyl(0.07, 0.14, 8).at(-s * 4.3, y, 0.04).mat("plain", "#ff3a22", 0.3, 0, 0.8))
        p.add(box(0.75, 0.09, 0.12).at(s * 0.4, y, -0.06).mat("plain", "#4a4f54", 0.4, 0.4), box(0.3, 0.16, 0.42, 0.03).at(s * 0.72, y, -0.21).mat("plain", "#33373b", 0.5, 0.3))

for a, n in ((-1, "t_blink_a"), (1, "t_blink_b")):
    p = Prop(n, ao=0, ground=False)
    for x, y, z, r in LAMPS:
        c = x + a * r * 1.25
        p.add(shed(cyl(r * 0.9, 0.05, 16), lambda m: m.z < -0.9).rx(90).at(c, y - 0.03, z).mat("plain", "#ff2a14", 0.3, 0, 1.0), shed(cyl(r * 0.42, 0.03, 12), lambda m: m.z < -0.9).rx(90).at(c, y - 0.07, z).mat("plain", "#ffb49a", 0.3, 0, 1.0))
    p.add(upright(ARROW, 0.03).at(0, -3.36, 6.04).mat("plain", "#ff6a1e", 0.4, 0, 1.0))

# のりば (線路の向きに長い)
p = Prop("t_platform", ao=1.2, fine=0)
p.add(box(15, 2.6, 0.85).at(0, 0, 0).mat("concrete", (0.84, 0.82, 0.78), 0.9), box(15, 0.3, 0.03).at(0, 1.0, 0.85).mat("plain", "#f2c12c", 0.7))
for k in range(4):
    p.add(box(0.16, 0.16, 2.7).at(-5.4 + k * 3.6, -0.7, 0.85).mat("plain", "#3f6a58", 0.5, 0.2), tube([(-5.4 + k * 3.6, -0.7, 2.9), (-5.4 + k * 3.6, 0.4, 3.6)], 0.05, 4).mat("plain", "#3f6a58", 0.5, 0.2))
p.add(sheet(lambda u, v: Vector(((u - 0.5) * 13, -1.6 + 2.8 * v, 3.5 + 0.35 * v)), 1, 1, thick=0.12, w=13, h=2.8).mat("corrugated", (0.62, 0.78, 0.72), 0.6))
for x in (-3.6, 2.4):
    p.add(box(2.0, 0.45, 0.08).at(x, -0.5, 1.3).mat("hinoki", (0.95, 0.78, 0.58), 0.6), box(2.0, 0.07, 0.4).at(x, -0.74, 1.42).mat("hinoki", (0.95, 0.78, 0.58), 0.6), *[box(0.08, 0.4, 0.45).at(x + s * 0.8, -0.5, 0.85).mat("plain", "#3f6a58", 0.5) for s in (-1, 1)])
p.add(box(0.12, 2.5, 0.95, 0.02).at(7.0, -0.1, 2.3).mat("plain", "#fbf8ee", 0.5), box(0.13, 2.5, 0.2).at(7.0, -0.1, 2.4).mat("plain", "#e2562e", 0.5), *[box(0.1, 0.1, 2.3).at(7.0, y, 0.85).mat("plain", "#3f6a58", 0.5) for y in (-1.0, 0.8)])
word(p, "けいとまち", 0.46, (7.08, -0.1, 2.68), "#2a2f36", 0.0, 90)
p.add(box(2.6, 0.1, 0.95, 0.02).at(5.2, -0.9, 1.9).mat("plain", "#fbf8ee", 0.5), box(2.6, 0.03, 0.16).at(5.2, -0.97, 2.0).mat("plain", "#e2562e", 0.5))
word(p, "けいとまち", 0.5, (5.2, -0.98, 2.24), "#2a2f36", 0.0)
for s in (-1, 1):
    p.add(box(0.1, 0.1, 1.9).at(5.2 + s * 1.1, -0.85, 0.85).mat("plain", "#3f6a58", 0.5))

word(p, "けいとまち", 0.5, (5.2, -0.82, 2.24), "#2a2f36", 0.0, 180)
p.add(box(2.6, 0.03, 0.16).at(5.2, -0.83, 2.0).mat("plain", "#e2562e", 0.5))

# 3 両の電車。前は +X。t_densha = はしの車、t_densha2 = まんなかの車
CAR = 11.0
ORANGE, CREAM = ("plain", "#e2562e", 0.28), ("plain", "#fff1d4", 0.32)


def coach(name, head):
    p = Prop(name, ao=0.7)
    nose = 0.9 if head else 0.0
    x0, x1 = -CAR / 2 + 0.14, CAR / 2 - 0.14 - nose
    long, mid = x1 - x0, (x0 + x1) / 2
    side = lambda poly, m: p.add(upright(poly, long, 0.0).rz(90).at(mid, 0, 0).mat(*m))
    side([(-1.2, 0.72), (1.2, 0.72), (1.27, 0.95), (1.27, 1.8), (-1.27, 1.8), (-1.27, 0.95)], ORANGE)
    side([(-1.27, 1.8), (1.27, 1.8), (1.22, 3.05), (1.05, 3.3), (-1.05, 3.3), (-1.22, 3.05)], CREAM)
    side([(-1.08, 3.28), (1.08, 3.28), (0.8, 3.48), (0.35, 3.56), (-0.35, 3.56), (-0.8, 3.48)], ("plain", "#aeb7b8", 0.5, 0.2))
    for s in (-1, 1):
        p.add(box(long, 0.03, 0.12).at(mid, s * 1.28, 1.74).mat("plain", "#ffd24a", 0.4), box(long, 0.03, 0.07).at(mid, s * 1.25, 0.92).mat("plain", "#fff1d4", 0.4), box(long, 0.05, 0.05).at(mid, s * 1.17, 3.12).mat("plain", "#c9543a", 0.4))
        doors = (-3.9, 0.0, 3.3) if head else (-3.9, 0.0, 3.9)
        for d in doors:
            p.add(box(1.34, 0.03, 2.16).at(d, s * 1.265, 0.84).mat("plain", "#d9cfb8", 0.4), *[box(0.6, 0.04, 2.08).at(d + a * 0.315, s * 1.27, 0.87).mat("plain", "#f7c9a2", 0.35) for a in (-1, 1)])
            p.add(*[box(0.4, 0.04, 0.95).at(d + a * 0.315, s * 1.285, 1.8).mat("plain", "#3a4d58", 0.08) for a in (-1, 1)])
        for a, b in zip(doors, doors[1:]):
            c, w = (a + b) / 2, (b - a - 1.34 - 0.5) / 2
            for k in (-1, 1):
                x = c + k * (w / 2 + 0.07)
                p.add(box(w + 0.1, 0.03, 1.0).at(x, s * 1.25, 1.94).mat("plain", "#c8cccb", 0.3, 0.5), box(w, 0.04, 0.9).at(x, s * 1.26, 1.99).mat("plain", "#ffe2a6", 0.12, 0, 0.42), box(w, 0.05, 0.05).at(x, s * 1.26, 2.5).mat("plain", "#c8cccb", 0.3, 0.5))
        for c in (-3.5, 3.5):  # 台車と車輪
            p.add(box(2.3, 0.12, 0.26).at(c, s * 0.92, 0.36).mat("plain", "#4b5257", 0.5, 0.3), *[cyl(0.16, 0.12, 8).at(c + a * 0.32, s * 0.95, 0.4).mat("plain", "#6a7379", 0.4, 0.4) for a in (-1, 1)])
            p.add(*[cyl(0.37, 0.12, 14).rx(90).at(c + a * 0.78, s * 0.72 + 0.06, 0.42).mat("plain", "#59605f", 0.35, 0.6) for a in (-1, 1)])
        p.add(box(1.5, 0.5, 0.42, 0.03).at(-1.1, s * 0.85, 0.32).mat("plain", "#5b6468", 0.5, 0.2), box(1.1, 0.5, 0.36, 0.03).at(0.7, s * 0.85, 0.38).mat("plain", "#6d767a", 0.5, 0.2))
    p.add(box(CAR - 1.4, 1.5, 0.4).at(0, 0, 0.4).mat("plain", "#33383b", 0.7))
    p.add(box(2.3, 1.5, 0.34, 0.08).at(-2.2, 0, 3.48).mat("plain", "#d5dad8", 0.45, 0.1), box(2.3, 1.5, 0.34, 0.08).at(1.9, 0, 3.48).mat("plain", "#d5dad8", 0.45, 0.1))
    for e in ((-1,) if head else (-1, 1)):  # つなぎ目の ほろ
        for k in range(3):
            p.add(box(0.05, 1.5 - (k % 2) * 0.12, 2.3 - (k % 2) * 0.1).at(e * (CAR / 2 - 0.1 + k * 0.05), 0, 0.85).mat("plain", "#3b3f42", 0.8))
    if head:
        plan = lambda r, w, b: [(0, -w), (r * 0.45, -w * 0.97), (r * 0.8, -w * 0.78), (r, -w * 0.4), (r, w * 0.4), (r * 0.8, w * 0.78), (r * 0.45, w * 0.97), (0, w)]
        front = lambda z, h, r, w, m: p.add(slab(plan(r, w, 0), h).at(x1, 0, z).mat(*m))
        front(0.72, 1.08, nose, 1.27, ORANGE)
        front(1.8, 0.16, nose, 1.265, CREAM)
        front(1.96, 0.98, nose - 0.06, 1.22, ("plain", "#22323c", 0.06))
        front(2.94, 0.36, nose - 0.02, 1.2, CREAM)
        front(3.28, 0.2, nose - 0.2, 0.95, ("plain", "#aeb7b8", 0.5, 0.2))
        front(1.7, 0.1, nose + 0.02, 1.285, ("plain", "#ffd24a", 0.4))
        front(0.4, 0.34, nose - 0.1, 1.05, ("plain", "#4b5257", 0.5, 0.2))
        f = x1 + nose
        for y in (-0.5, 0.5):  # 窓の柱
            p.add(box(0.07, 0.09, 1.0).at(f - 0.05, y, 1.95).mat(*CREAM))
        for s in (-1, 1):
            p.add(cyl(0.2, 0.08, 16).ry(90).at(f - 0.1, s * 0.66, 1.36).mat("plain", "#d8dcda", 0.25, 0.6), cyl(0.15, 0.09, 14).ry(90).at(f - 0.07, s * 0.66, 1.36).mat("plain", "#fff6d4", 0.2, 0, 1.0))
            p.add(box(0.06, 0.2, 0.1).at(f - 0.04, s * 0.3, 1.31).mat("plain", "#ff3a24", 0.3, 0, 0.5))
        p.add(box(0.08, 1.1, 0.28, 0.02).at(f - 0.03, 0, 2.98).mat("plain", "#1b1e21", 0.4))
        word(p, "けいとまち", 0.2, (f + 0.02, 0, 3.04), "#ffc24a", 0.9, 90)
        p.add(box(0.5, 0.26, 0.22, 0.04).at(f + 0.05, 0, 0.55).mat("plain", "#33383b", 0.5, 0.4))
    else:
        for y in (-0.5, 0.5):  # パンタグラフ
            p.add(tube([(-0.2, y, 3.6), (0.85, y, 4.85), (-0.1, y, 6.18)], 0.035, 5).mat("plain", "#5a6266", 0.4, 0.5))
        p.add(box(0.14, 1.7, 0.06).at(-0.1, 0, 6.2).mat("plain", "#3b4246", 0.4, 0.5), box(1.3, 1.3, 0.1).at(0.1, 0, 3.56).mat("plain", "#5a6266", 0.5, 0.4), tube([(0.85, -0.5, 4.85), (0.85, 0.5, 4.85)], 0.03, 5).mat("plain", "#5a6266", 0.4, 0.5))
    return p


coach("t_densha", True)
coach("t_densha2", False)

p = Prop("t_eki", ao=1.6)  # 木の駅舎
p.add(box(7.4, 4.6, 3.3).at(0, 2.3, 0).mat("planks", (0.96, 0.90, 0.78), 0.85), box(7.5, 4.7, 1.0).at(0, 2.3, 0).mat(*WOOD))
p.add(box(2.4, 0.1, 2.4).at(0, -0.02, 0).mat("plain", "#ffe2b0", 0.8, 0, 0.45))
for x in (-1.25, 1.25):
    p.add(box(0.2, 0.2, 2.6).at(x, -0.08, 0).mat(*WOOD))
for s in (-1, 1):
    p.add(box(0.4, 0.5, 1.0, 0.03).at(s * 0.42, 0.0, 0).mat("plain", "#8fa3a0", 0.4, 0.4))
    pane(p, s * 2.5, -0.04, 1.2, 1.5, 1.2, True, frame="#6a4a34")
    pane(p, s * 3.74, 2.3, 1.2, 1.6, 1.2, True, 90 * s, frame="#6a4a34")
gable(p, 7.4, 4.8, 0, 3.3, 2.0, 0.9, 0.5, mat=("kawara", (1.25, 0.72, 0.56), 0.55), wall=("planks", (0.96, 0.90, 0.78), 0.85), trim="#8a4632")
gable(p, 3.4, 2.6, -1.3, 3.1, 1.2, 0.4, 0.3, "y", ("kawara", (1.25, 0.72, 0.56), 0.55), wall=("planks", (0.96, 0.90, 0.78), 0.85), trim="#8a4632")
for s in (-1, 1):
    p.add(box(0.2, 0.2, 3.1).at(s * 1.5, -1.15, 0).mat(*WOOD))
p.add(cyl(0.44, 0.1, 18).rx(90).at(0, -1.32, 3.62).mat("plain", "#6a4a34", 0.5), cyl(0.36, 0.05, 18).rx(90).at(0, -1.42, 3.62).mat("plain", "#fffbe8", 0.4, 0, 0.3), box(0.04, 0.02, 0.26).at(0, -1.48, 3.6).mat("plain", "#20242a"), box(0.2, 0.02, 0.04).at(0.08, -1.48, 3.6).mat("plain", "#20242a"))
p.add(box(3.4, 0.12, 0.7, 0.02).at(0, -1.36, 2.42).mat("plain", "#fbf8ee", 0.5))
word(p, "けいとまち駅", 0.52, (0, -1.44, 2.5), "#2a2f36", 0.0)
p.light((0, -1.2, 2.2), WARM, 2.8)

# --- 5 銭湯 -------------------------------------------------------------------------------------

p = Prop("t_sento", ao=1.8)
PLA = ("stucco", (0.97, 0.94, 0.86), 0.9)
p.add(box(13.4, 8, 4.4).at(0, 4.2, 0).mat(*PLA), box(13.6, 8.1, 1.2).at(0, 4.2, 0).mat("tiles", (0.42, 0.62, 0.72), 0.5))
for k in range(8):
    p.add(shed(box(0.2, 0.12, 4.4), lambda n: n.y > 0.9).at(-6.6 + k * 1.886, 0.16, 0).mat(*WOOD))
p.add(box(13.5, 0.14, 0.22).at(0, 0.15, 3.3).mat(*WOOD, turn=True))
for x in (-5.65, -3.77, 3.77, 5.65):
    pane(p, x, 0.16, 1.55, 1.45, 1.5, True, frame="#6a4a34", bars=2)
for s in (-1, 1):
    for y in (2.2, 5.6):
        pane(p, s * 6.74, y, 2.0, 1.8, 1.3, True, 90 * s, frame="#6a4a34")
gable(p, 13.4, 8.2, 0.1, 4.4, 3.2, 1.0, 0.7, "x", wall=PLA)
p.add(box(4.8, 3.2, 1.6).at(0, 3.0, 5.6).mat(*PLA))  # 屋根の上の 湯気ぬき
gable(p, 6.4, 4.4, -0.5, 6.4, 2.3, 1.0, 0.8, "y", wall=PLA)
p.add(upright([(-0.9, 0), (0.9, 0), (0, 0.7)], 0.1).at(0, -0.56, 7.0).mat(*WOOD))
# 玄関の、まるみのある屋根 (からはふ)
def karaha(u, v, lift=0.0):
    x = (u - 0.5) * 2
    return Vector((x * 3.3, -2.5 + 2.9 * v, 3.35 + 1.15 * math.exp(-(x * 1.9) ** 2) + 0.22 * abs(x) ** 3 + lift))
p.add(sheet(karaha, 14, 1, thick=0.22, w=7, h=3).mat(*TILE))
q = [karaha(k / 14, 0) + Vector((0, -0.05, -0.14)) for k in range(15)]
p.add(tube(q, 0.15, 5).mat("plain", "#7a5236", 0.7))
p.add(upright([(q[k].x, q[k].z - 0.1) for k in range(3, 12)][::-1] + [(q[3].x, 3.1), (q[11].x, 3.1)], 0.12).at(0, -2.3, 0).mat(*WOOD))
for s in (-1, 1):
    p.add(box(0.3, 0.3, 3.3).at(s * 2.6, -2.2, 0).mat(*WOOD), box(0.55, 0.55, 0.3).at(s * 2.6, -2.2, 0).mat(*STONE))
    p.add(*[k.at(s * 1.9, -2.5, 3.2) for k in lantern(0.26, 0.7, "lantern_white", 10, 0, 0.8, 6)])
    p.add(box(1.3, 0.5, 1.7).at(s * 2.2, -0.1, 0).mat("hinoki", (0.9, 0.7, 0.48), 0.7))  # げた箱
    for j in range(3):
        for k in range(3):
            p.add(shed(box(0.34, 0.03, 0.44), lambda n: n.y > -0.9).at(s * 2.2 + (k - 1) * 0.4, -0.37, 0.12 + j * 0.52).mat("hinoki", (1.05, 0.86, 0.64), 0.7))
p.add(box(3.0, 0.1, 2.7).at(0, 0.1, 0.1).mat("plain", "#ffdca0", 0.8, 0, 0.55))
for k in range(3):  # 大きな のれん
    c = sheet(lambda u, v, k=k: Vector(((k - 1.5 + 0.03 + u * 0.94) * 1.05, 0.03 * math.sin(u * 5 + k), -1.35 * (1 - v))), 3, 2, two=True).mat("fabric", "#1f4f9c", 0.9, 0, 0.1)
    p.add(c.wind(lambda v: 0.10 * max(0, -v.z)).at(0, -1.7, 3.05))
p.add(shed(text("ゆ", 1.15, 0.03, "#ffffff", 0.35), lambda n: n.y > -0.9).at(0, -1.76, 1.78))
p.add(box(3.6, 0.12, 0.8, 0.02).at(0, -2.62, 3.55).mat("hinoki", (0.62, 0.42, 0.28), 0.7))
word(p, "けいと湯", 0.64, (0, -2.7, 3.62), "#ffe9b8", 0.4)
p.light((0, -2.6, 2.4), WARM, 3.6).light((-4.7, -1.0, 2.2), WARM, 2.4).light((4.7, -1.0, 2.2), WARM, 2.4)

p = Prop("t_chimney", ao=1.6)  # 遠くからも見える、高いえんとつ
p.add(cyl(1.0, 19, 14, 0.68).mat("concrete", (0.94, 0.92, 0.88), 0.9), cyl(0.8, 0.5, 14).at(0, 0, 18.7).mat("plain", "#c8402e", 0.6), cyl(0.86, 0.6, 14, 0.84).at(0, 0, 12.6).mat("plain", "#c8402e", 0.6))
for k in range(13):
    p.add(shed(box(0.42, 0.05, 0.05), lambda n: n.y > 0.5).at(0.0, -0.98 + 0.0168 * k * 1.4, 1.0 + k * 1.4).mat("plain", "#6d777d", 0.6))
for r90 in (0, 90):  # 白い板に、青い字
    p.add(box(1.36, 0.12, 5.9, 0.03).at(0, -0.98, 6.6).rz(r90).mat("plain", "#fffaf0", 0.6, 0, 0.15))
    for k, c in enumerate("けいと湯"):
        p.add(shed(text(c, 1.12, 0.03, "#1f4f9c", 0.0), lambda n: n.y > -0.9).at(0, -1.06, 11.2 - k * 1.42).rz(r90))
for k in range(6):
    p.glow((0.3 * k * 0.5 + 0.12 * math.sin(k * 2), 0, 19.7 + k * 0.85), "#26262a", 0.9 + k * 0.32)

p = Prop("t_yusign", ao=0.6)
p.add(box(0.7, 0.7, 0.3).mat(*STONE), box(0.22, 0.22, 5.6).at(0, 0, 0.2).mat(*WOOD), box(1.9, 0.62, 2.2, 0.06).at(0, 0, 3.0).mat("plain", "#fff4d8", 0.5, 0, 0.5), box(2.1, 0.8, 0.14).at(0, 0, 5.2).mat(*WOOD), box(2.1, 0.8, 0.14).at(0, 0, 2.9).mat(*WOOD))
gable(p, 2.3, 1.0, -0.5, 5.36, 0.5, 0.16, 0.1, "y")
word(p, "ゆ", 1.75, (0, -0.33, 3.2), "#1f4f9c", 0.0)
p.light((0, -0.8, 3.6), WARM, 2.6)

p = Prop("t_oke", ao=0.6)  # おけと 牛乳びんの、つみ重ね
for k, (x, z) in enumerate(((-0.5, 0), (0, 0), (0.5, 0), (-0.25, 0.3), (0.25, 0.3), (0, 0.6))):
    p.add(lathe([(0.2, 0), (0.24, 0.28), (0.21, 0.28), (0.18, 0.1)], 10, False).at(x, 0, z).mat("plain", "#f4c22a", 0.45), shed(cyl(0.2, 0.02, 10), lambda n: n.z < 0.9).at(x, 0, z + 0.1).mat("plain", "#e0a81c", 0.5))
p.add(box(1.6, 0.6, 0.06).at(0, 0, -0.04).mat("planks", (0.8, 0.62, 0.46)))

# --- 6 神社と、大きな木 --------------------------------------------------------------------------------

p = Prop("t_torii", ao=1.4)
G = ("granite", (0.86, 0.85, 0.82), 0.85)
for s in (-1, 1):
    p.add(cyl(0.3, 5.0, 12, 0.25).at(s * 2.3, 0, 0).mat(*G), cyl(0.44, 0.4, 12).at(s * 2.3, 0, 0).mat(*G))
p.add(box(5.8, 0.34, 0.42).at(0, 0, 3.9).mat(*G))
q = sheet(lambda u, v: Vector(((u - 0.5) * 7.2, -0.3, 5.0 + 0.62 * v + 0.42 * abs(u * 2 - 1) ** 2.4)), 8, 1, thick=0.6, w=7.2, h=0.6)
p.add(q.mat(*G), box(0.9, 0.2, 0.9, 0.02).at(0, -0.24, 4.24).mat("plain", "#2f3a34", 0.5))
tate(p, "神社", 0.36, (0, -0.36, 5.06), "#ffe08a", 0.3)
p.add(tube([(-2.3, -0.1, 3.7), (-1.1, -0.12, 3.3), (0, -0.12, 3.2), (1.1, -0.12, 3.3), (2.3, -0.1, 3.7)], [0.09, 0.14, 0.17, 0.14, 0.09], 7).mat("rope", (1.0, 0.86, 0.6), 1.0))
for x in (-1.2, 0, 1.2):
    p.add(box(0.24, 0.02, 0.6).at(x, -0.16, 2.6).mat("washi", (1, 1, 1), 0.9))

p = Prop("t_ootorii", ao=1.0)
RED = ("plain", "#e0452c", 0.45, 0, 0.08)
for s in (-1, 1):
    p.add(cyl(0.42, 6.3, 14, 0.36).at(s * 5.0, 0, 0).mat(*RED), cyl(0.55, 0.9, 14, 0.52).at(s * 5.0, 0, 0).mat("plain", "#23262b", 0.6), cyl(0.6, 0.22, 14).at(s * 5.0, 0, 5.72).mat("plain", "#23262b", 0.6))
p.add(box(11.8, 0.4, 0.46).at(0, 0, 4.78).mat(*RED))
def kasagi(z, h, w, d):
    return sheet(lambda u, v: Vector(((u - 0.5) * w, -d / 2, z + h * v + 0.5 * abs(u * 2 - 1) ** 2.6)), 10, 1, thick=d, w=w, h=h)
p.add(kasagi(5.92, 0.46, 12.6, 0.62).mat(*RED), kasagi(6.38, 0.24, 13.2, 0.86).mat("plain", "#23262b", 0.6))
p.add(box(1.5, 0.24, 1.3, 0.03).at(0, -0.3, 4.95).mat("plain", "#23302a", 0.5), box(1.26, 0.04, 1.08).at(0, -0.44, 5.06).mat("plain", "#e8b83a", 0.4, 0.3))
word(p, "神社", 0.5, (0, -0.48, 5.35), "#23262b", 0.0)

p = Prop("t_jinja", ao=1.6)
p.add(box(8.4, 7.4, 1.0).at(0, 3.7, 0).mat("stonewall", (0.92, 0.90, 0.86), 0.9), box(8.7, 7.7, 0.16).at(0, 3.7, 1.0).mat(*G))
for k in range(4):
    p.add(box(3.0, 0.4, 0.29 * (k + 1)).at(0, -1.4 + k * 0.38, 0).mat(*G))
p.add(box(5.4, 4, 2.9).at(0, 4.4, 1.16).mat(*PLA), box(2.2, 0.08, 2.2).at(0, 2.36, 1.2).mat("plain", "#ffd08a", 0.8, 0, 0.45))
for x in (-2.7, -1.2, 1.2, 2.7):
    p.add(box(0.24, 0.24, 2.9).at(x, 2.36, 1.16).mat(*WOOD))
for s in (-1, 1):
    p.add(box(0.26, 0.26, 2.8).at(s * 1.7, 0.7, 1.16).mat(*WOOD))
    for k in range(4):
        p.add(shed(box(0.07, 0.05, 2.0), lambda n: n.y > 0.9).at(s * 1.95 + (k - 1.5) * 0.34, 2.3, 1.5).mat(*WOOD))
    p.add(box(0.1, 6.6, 0.1).at(s * 3.9, 3.7, 1.9).mat("plain", "#b8402e", 0.6), *[box(0.1, 0.1, 0.8).at(s * 3.9, 0.6 + k * 1.55, 1.16).mat("plain", "#b8402e", 0.6) for k in range(5)])
p.add(box(6.0, 0.26, 0.32).at(0, 2.34, 3.95).mat(*WOOD), box(3.9, 0.26, 0.32).at(0, 0.7, 3.9).mat(*WOOD))
COP = ("kawara", (0.55, 0.95, 0.82), 0.6)  # みどり色の 銅の屋根
gable(p, 6.2, 5.2, 1.8, 4.1, 2.7, 1.3, 0.8, "x", COP, wall=PLA, sag=0.3, trim="#3f7a68")
gable(p, 4.0, 2.6, 0.0, 4.1, 1.5, 0.6, 0.4, "y", COP, wall=WOOD, sag=0.14, trim="#3f7a68")
for s in (-1, 1):
    p.add(*[box(0.1, 0.1, 1.8).ry(a * 32).at(s * 3.6, 4.4, 6.7).mat(*WOOD) for a in (-1, 1)])
p.add(tube([(0, 0.55, 3.8), (0.02, 0.4, 2.6), (0, 0.45, 1.9)], 0.07, 6).mat("rope", (1.0, 0.5, 0.4), 1.0), ball(0.24, 10, 7).at(0, 0.55, 3.75).mat("plain", "#d8a83a", 0.35, 0.6), box(1.8, 0.7, 0.75, 0.03).at(0, 1.0, 1.16).mat(*WOOD))
p.light((0, 0.4, 2.8), WARM, 2.8)

p = Prop("t_koma", ao=0.7)  # こまいぬ
p.add(box(0.95, 1.2, 0.9, 0.04).mat(*G), box(1.1, 1.35, 0.14).at(0, 0, 0.9).mat(*G))
H_ = ("plain", "#b9b8ae", 0.9)
p.add(lathe([(0.36, 0), (0.38, 0.3), (0.28, 0.8)], 9, True, sharp=180).at(0, 0.14, 1.04).mat(*H_), ball(0.36, 9, 7).scale(1.05, 0.95, 0.9).at(0, -0.1, 2.0).mat(*H_), box(0.44, 0.24, 0.13, 0.03).at(0, -0.42, 1.92).mat(*H_), box(0.36, 0.2, 0.08, 0.02).at(0, -0.38, 1.76).mat(*H_), box(0.3, 0.12, 0.09).at(0, -0.36, 1.84).mat("plain", "#6a3a30", 0.8), box(0.13, 0.06, 0.08).at(0, -0.55, 2.0).mat("plain", "#3a3a34", 0.6), ball(0.24, 7, 5).at(0, 0.5, 1.6).mat(*H_))
for s in (-1, 1):
    p.add(cyl(0.1, 0.8, 7).at(s * 0.17, -0.3, 1.04).mat(*H_), *[ball(0.15, 6, 4).at(s * a, b_, z_).mat(*H_) for a, b_, z_ in ((0.36, 0.02, 1.98), (0.33, 0.02, 1.72), (0.2, 0.12, 2.3))], lathe([(0.11, 0), (0, 0.24)], 4).ry(s * 24).at(s * 0.26, -0.06, 2.24).mat(*H_), ball(0.055, 5, 4).at(s * 0.15, -0.4, 2.12).mat("plain", "#3a3a34", 0.6))

p = Prop("t_ookusu", ao=2.0)  # しめなわを巻いた、大きな くすのき
p.add(tube([(0, 0, -0.3), (0.1, 0, 1.4), (-0.1, 0.1, 3.2), (0.15, 0, 5.4)], [1.45, 0.95, 0.85, 0.6], 11).mat("cedarbark", (0.95, 0.90, 0.84), 0.95))
for k in range(6):
    a = k * 1.05
    p.add(tube([(math.cos(a) * 0.7, math.sin(a) * 0.7, 0.9), (math.cos(a) * 1.5, math.sin(a) * 1.5, 0.15), (math.cos(a) * 2.3, math.sin(a) * 2.3, -0.2)], [0.4, 0.3, 0.12], 6).mat("cedarbark", (0.95, 0.90, 0.84), 0.95))
    p.add(tube([(0, 0, 4.2 + 0.2 * k), (math.cos(a) * 1.6, math.sin(a) * 1.6, 6.2 + 0.25 * k), (math.cos(a) * 3.0, math.sin(a) * 3.0, 7.2 + 0.2 * k)], [0.36, 0.22, 0.08], 6).mat("cedarbark", (0.95, 0.90, 0.84), 0.95))
p.add(tube([(1.02 * math.cos(a), 1.02 * math.sin(a), 1.9 - 0.12 * math.sin(a)) for a in [2 * PI * k / 14 for k in range(15)]], 0.17, 6, False).mat("rope", (1.0, 0.86, 0.6), 1.0))
for k in range(5):
    a = -PI / 2 + (k - 2) * 0.55
    p.add(box(0.26, 0.02, 0.7).rz(math.degrees(a) + 90).at(1.18 * math.cos(a), 1.18 * math.sin(a), 1.2).mat("washi", (1, 1, 1), 0.9))
for k, (x, y, z, r) in enumerate(((0, 0, 9.6, 3.0), (-3.0, 0.4, 7.6, 2.3), (3.0, -0.3, 7.9, 2.4), (0.5, -2.6, 7.4, 2.1), (-0.6, 2.6, 7.8, 2.2))):
    leafball(p, (x, y, z), r, 20 if k == 0 else 15, k + 3, 0.92, 0.8, (1.2, 1.7))

# --- 7 公園。大きな タコの すべり台 ---------------------------------------------------------------------

p = Prop("t_lawn", ao=0, ground=False)
def lawn(u, v):
    return Vector(((u - 0.5) * 24, (v - 0.5) * 13, 0.02 + 0.10 * math.sin(PI * u) ** 0.5 * math.sin(PI * v) ** 0.5))
q = sheet(lawn, 12, 7, w=24, h=13)
q.grade(lambda v: (0.30 + 0.09 * math.sin(v.x * 1.3 + v.y), 0.44 + 0.08 * math.sin(v.x * 0.9 - v.y * 1.4), 0.13))
p.add(q.mat("sand", (1, 1, 1), 1.0))
p.add(cyl(4.6, 0.03, 26).scale(1.15, 0.86, 1).at(0.5, 0, 0.13).mat("sand", (1.0, 0.86, 0.62), 1.0))

p = Prop("t_tako", ao=1.4, fine=0)
R_ = "#e8553c"
q = lathe([(1.35, 1.6), (1.55, 2.4), (1.6, 3.2), (1.42, 4.1), (0.95, 4.8), (0.4, 5.1), (0, 5.15)], 15, False, sharp=180)
p.add(q.mat("plain", R_, 0.45), lathe([(1.0, 0), (1.05, 1.0), (1.4, 1.7)], 14, False, sharp=180).mat("plain", R_, 0.45))
for s in (-1, 1):
    p.add(ball(0.42, 12, 9).scale(1, 0.55, 1.15).at(s * 0.62, -1.42, 3.5).mat("plain", "#ffffff", 0.3), ball(0.2, 9, 7).scale(1, 0.5, 1.2).at(s * 0.58, -1.66, 3.46).mat("plain", "#20242a", 0.3), ball(0.2, 8, 6).scale(1.3, 0.4, 0.8).at(s * 1.1, -1.18, 2.95).mat("plain", "#ff9a86", 0.7))
p.add(lathe([(0.34, 0), (0.42, 0.34), (0.3, 0.42), (0.2, 0.2)], 12, False).rx(90).at(0, -1.35, 2.75).mat("plain", "#ff8a6a", 0.45))
p.add(tube([(1.28 * math.cos(a), 1.28 * math.sin(a), 4.5) for a in [2 * PI * k / 14 for k in range(15)]], 0.14, 6, False).mat("plain", "#ffffff", 0.8), tube([(0.9, -0.75, 4.6), (1.5, -1.1, 4.85), (1.35, -1.05, 4.35)], [0.12, 0.16, 0.05], 6).mat("plain", "#3f8fe0", 0.7))
# 足 = すべり台。みぞのある帯
for k, (a, l, tw) in enumerate(((-150, 5.0, 0.5), (-95, 4.4, -0.3), (-30, 5.0, -0.5), (35, 4.2, 0.4), (145, 4.2, -0.4))):
    a = math.radians(a)
    path = []
    for i in range(9):
        t = i / 8
        aa = a + tw * t
        rr = 0.9 + l * t
        path.append((Vector((math.cos(aa) * rr, math.sin(aa) * rr, 2.35 * (1 - t) ** 1.35 + 0.12 + 0.12 * (t > 0.95))), aa + PI / 2))
    def slide(u, v):
        i = min(8, round(v * 8))
        c, b = path[i]
        w = (u - 0.5) * 2
        return c + Vector((math.cos(b), math.sin(b), 0)) * w * 0.62 + Vector((0, 0, 0.36 * abs(w) ** 2.2))
    q = sheet(slide, 6, 8, thick=0.16, w=1.2, h=l)
    q.sharp = 80
    if newell([q.v[i] for i in q.f[2]]).z < 0:
        q.f, q.uv = [tuple(reversed(f)) for f in q.f], [list(reversed(f)) for f in q.uv]
        n_ = len(q.v) // 2
        q.v = [q.v[i] for i in range(n_)] + [q.v[i] - Vector((0, 0, 0.16)) for i in range(n_)]
    p.add(q.mat("plain", R_ if k % 2 else "#f06a4c", 0.4))
    for i in (2, 4, 6):  # きゅうばん
        c, b = path[i]
        d = Vector((math.cos(b), math.sin(b), 0))
        for s in (-1, 1):
            z = Vector((0, 0, 0.18))
            p.add(shed(cyl(0.16, 0.06, 9), lambda n: n.z < -0.9).rx(0).at(*(c + d * s * 0.6 + z + Vector((0, 0, 0.13)))).mat("plain", "#ffd0b8", 0.6))
# のぼる階段は うしろ
for k in range(6):
    p.add(box(1.1, 0.4, 0.14).at(0, 3.0 - k * 0.34, 0.3 + k * 0.36).mat("plain", "#ffd24a", 0.5))

p = Prop("t_swing", ao=0.8)
for s in (-1, 1):
    for y in (-0.9, 0.9):
        p.add(tube([(s * 2.0, y, 0), (s * 1.75, 0, 2.7)], 0.055, 6, False).mat("plain", "#3f9fe0", 0.4, 0.2))
p.add(tube([(-1.85, 0, 2.7), (1.85, 0, 2.7)], 0.06, 7).mat("plain", "#ffc93a", 0.4, 0.2))
for x, sw in ((-0.8, 0.0), (0.8, 0.5)):
    p.add(box(0.55, 0.24, 0.05).at(x, sw, 0.5 + 0.06 * (sw > 0)).mat("plain", "#e84f3d", 0.5), *[tube([(x + s * 0.24, 0, 2.7), (x + s * 0.24, sw, 0.55)], 0.014, 3, False).mat("plain", "#8d9294", 0.4, 0.5) for s in (-1, 1)])
p.add(*[tube([(x, -1.7, 0), (x, -1.7, 0.6)], 0.04, 5).mat("plain", "#ffffff", 0.5) for x in (-1.6, 0, 1.6)], tube([(-1.6, -1.7, 0.6), (1.6, -1.7, 0.6)], 0.04, 5).mat("plain", "#ffffff", 0.5))

p = Prop("t_gym", ao=0.8)  # ジャングルジム
for x in range(4):
    for y in range(4):
        if (x in (0, 3) or y in (0, 3)):
            p.add(tube([(x * 0.7 - 1.05, y * 0.7 - 1.05, 0), (x * 0.7 - 1.05, y * 0.7 - 1.05, 2.1)], 0.028, 4, False).mat("plain", "#5fbf62", 0.4, 0.2))
for j in range(1, 4):
    for x in range(4):
        c = ("#e84f3d", "#ffc93a", "#3f9fe0")[j - 1]
        p.add(tube([(x * 0.7 - 1.05, -1.05, j * 0.7), (x * 0.7 - 1.05, 1.05, j * 0.7)], 0.028, 4, False).mat("plain", c, 0.4, 0.2), tube([(-1.05, x * 0.7 - 1.05, j * 0.7), (1.05, x * 0.7 - 1.05, j * 0.7)], 0.028, 4, False).mat("plain", c, 0.4, 0.2))

p = Prop("t_sandbox", ao=0.6)
for s in (-1, 1):
    p.add(box(3.0, 0.24, 0.3, 0.03).at(0, s * 1.2, 0).mat("plain", "#f2efe6", 0.7), box(0.24, 2.4, 0.3, 0.03).at(s * 1.4, 0, 0).mat("plain", "#f2efe6", 0.7))
p.add(box(2.6, 2.2, 0.18).mat("sand", (1.0, 0.88, 0.66), 1.0), cyl(0.5, 0.4, 10, 0.2).at(-0.5, 0.2, 0.17).mat("sand", (1.0, 0.86, 0.62), 1.0), cyl(0.15, 0.24, 9, 0.19).at(0.5, -0.3, 0.17).mat("plain", "#e84f3d", 0.4), box(0.1, 0.5, 0.04).rz(30).at(0.9, 0.4, 0.2).mat("plain", "#3f9fe0", 0.4))

p = Prop("t_parkgate", ao=0.9)
for s in (-1, 1):
    p.add(box(0.7, 0.7, 1.3, 0.04).at(s * 1.9, 0, 0).mat("brick", (1.0, 0.92, 0.86), 0.85), box(0.82, 0.82, 0.12, 0.02).at(s * 1.9, 0, 1.3).mat(*CONC), ball(0.22, 10, 7).at(s * 1.9, 0, 1.62).mat("plain", "#fff1cc", 0.3, 0, 0.6))
    for k in range(4):
        p.add(tube([(s * (2.5 + k * 0.7), 0, 0), (s * (2.5 + k * 0.7), 0, 0.9)], 0.035, 5).mat("plain", "#4f8f5a", 0.45))
    for z in (0.35, 0.85):
        p.add(tube([(s * 2.3, 0, z), (s * 4.8, 0, z)], 0.03, 5).mat("plain", "#4f8f5a", 0.45))
    p.add(box(2.4, 0.5, 0.45).at(s * 3.6, 0.5, 0).mat("plain", "#3f6a2e", 1.0))
    for k in range(4):
        p.cross("broadleaf", s * (2.7 + k * 0.62), 0.5, 0.3, 0.9, 0.85, 2, k, (0.95, 1.05, 0.78), 0.4)
p.add(box(0.05, 1.2, 0.62).rz(90).at(0, 0, 0).at(-1.9, -0.4, 0.45).mat("plain", "#2f6f4a", 0.5))
word(p, "けいと公園", 0.24, (-1.9, -0.45, 0.62), "#ffffff", 0.2)

# --- 8 川と橋 ----------------------------------------------------------------------------------------------

p = Prop("t_river", ao=0, ground=False)
for s in (-1, 1):
    q = sheet(lambda u, v: Vector((s * (5.6 + 90 * (u if s > 0 else 1 - u)), (v - 0.5) * 17.4, 0)), 6, 1, w=54, h=12)
    p.add(fit_normals(q, (0, 0, 1)).mat("plain", "#3f8296", 0.05, 0.15))
r = random.Random(14)
for k in range(44):
    s = r.choice((-1, 1))
    x, y, l = s * r.uniform(6, 34), r.uniform(-7.4, 7.4), r.uniform(0.5, 1.3)
    p.add(fit_normals(Part([(x - l, y, 0.02), (x, y - 0.05, 0.02), (x + l, y, 0.02), (x, y + 0.05, 0.02)], [(0, 1, 2, 3)]), (0, 0, 1)).mat("plain", ("#c9e6ea", "#8fc4d0")[k % 2], 0.2))

p = Prop("t_bank", ao=1.0)  # 石の岸 (片側ぶん。水ぎわが -Y を向く)
p.add(box(54, 0.6, 3.5).at(0, 0.3, -3.35).mat("stonewall", (0.86, 0.84, 0.80), 0.9), box(54, 1.1, 0.16).at(0, 0.45, 0.06).mat(*G))
for k in range(28):
    p.add(shed(box(0.09, 0.09, 0.95), lambda n: abs(n.z) > 0.9).at(-26.5 + k * 1.95, 0.4, 0.2).mat("plain", "#4f7f72", 0.45, 0.2))
for z in (0.6, 1.1):
    p.add(shed(box(54, 0.07, 0.07), lambda n: n.z < -0.9).at(0, 0.4, z).mat("plain", "#4f7f72", 0.45, 0.2))

p = Prop("t_bridge", ao=1.0, fine=0)  # 赤いらんかんの橋 (道は まんなかを そのまま通る)
VER = ("plain", "#dc3c28", 0.42, 0, 0.1)
for s in (-1, 1):
    x = s * 4.8
    p.add(box(1.5, 19.0, 0.5).at(s * 4.95, 0, -0.5).mat(*G), upright([(-9.4, -2.9), (-8.0, -2.9), (-6.4, -1.75), (-3.4, -0.85), (0, -0.58), (3.4, -0.85), (6.4, -1.75), (8.0, -2.9), (9.4, -2.9), (9.4, -0.3), (-9.4, -0.3)], 0.4).rz(90).at(s * 5.4, 0, 0).mat("stonewall", (0.92, 0.90, 0.86), 0.9))
    for k in range(11):
        y = -9.0 + k * 1.8
        big = k % 5 == 0
        p.add(shed(box(0.3 if big else 0.2, 0.3 if big else 0.2, 1.75 if big else 1.35), lambda n: abs(n.z) > 0.9).at(x, y, 0).mat(*VER))
        p.add(lathe([(0.2, 0), (0.22, 0.1), (0.13, 0.18), (0.24, 0.36), (0.2, 0.5), (0, 0.72)], 8, sharp=180).at(x, y, 1.72).mat("plain", "#e0b040", 0.35, 0.5) if big else box(0.26, 0.26, 0.08).at(x, y, 1.33).mat("plain", "#2a2a2e", 0.5))
    p.add(box(0.2, 18.2, 0.17).at(x, 0, 1.08).mat(*VER), box(0.12, 18.2, 0.12).at(x, 0, 0.72).mat(*VER), box(0.12, 18.2, 0.12).at(x, 0, 0.32).mat(*VER))
    p.add(box(0.75, 0.75, 2.3, 0.04).at(s * 4.95, -9.9, -0.1).mat(*G), lathe([(0.52, 0), (0.54, 0.08), (0.1, 0.42)], 4).rz(45).at(s * 4.95, -9.9, 2.2).mat(*G))
    tate(p, "けいと橋", 0.42, (s * 4.95, -10.3, 2.06), "#2a2f36", 0.0)

p = Prop("t_boat", ao=0.6, ground=False)  # 屋形船。橋の下をくぐれる高さ (x の向きに走る)
q = hull(8.0, 2.4, 0.75, thick=0.1, nu=12, nv=6).mat("planks", (0.62, 0.40, 0.28), 0.7)
b = [q, box(1.95, 4.8, 0.1).at(0, 0.5, 0.5).mat("hinoki", (0.9, 0.7, 0.5))]
b.append(box(1.7, 4.4, 0.75).at(0, 0.5, 0.6).mat("plain", "#ffdf9e", 0.7, 0, 0.5))
for s in (-1, 1):
    for k in range(6):
        b.append(box(0.08, 0.08, 1.0).at(s * 0.88, -1.7 + k * 0.88, 0.5).mat(*WOOD))
    for k in range(5):
        b.append(ball(0.13, 7, 5).at(s * 1.08, -1.26 + k * 0.88, 1.28).mat("plain", ("#ff5a3a", "#fff0c8")[k % 2], 0.4, 0, 0.8))
b.append(sheet(lambda u, v: Vector(((u - 0.5) * 2.5, -2.0 + 5.0 * v, 1.42 + 0.26 * math.cos((u - 0.5) * PI))), 6, 1, thick=0.09, w=2.5, h=5).mat("kawara", (0.72, 0.8, 0.9), 0.6))
p.add(*[k.rz(90).at(0, 0, 0) for k in b])

p = Prop("t_willow", ao=1.2)  # しだれた 川べりの木
p.add(tube([(0, 0, -0.2), (0.15, 0, 1.6), (-0.1, 0.1, 3.2), (0.2, 0, 4.6)], [0.3, 0.22, 0.18, 0.1], 8).mat("cedarbark", (0.95, 0.92, 0.88), 0.95))
leafball(p, (0.1, 0, 4.9), 1.5, 12, 5, 1.15, 0.6, (0.8, 1.0))
r = random.Random(6)
for k in range(16):
    a = k * 0.393
    x, y = math.cos(a) * 1.55, math.sin(a) * 1.55
    dx, dy = -math.sin(a) * 0.5, math.cos(a) * 0.5
    z1, z0 = 5.3 + r.uniform(-0.2, 0.3), 2.0 + r.uniform(-0.3, 0.7)
    p.card("fern" if k % 2 else "leafA", [(x * 1.3 - dx, y * 1.3 - dy, z0), (x * 1.3 + dx, y * 1.3 + dy, z0), (x * 0.8 + dx, y * 0.8 + dy, z1), (x * 0.8 - dx, y * 0.8 - dy, z1)], (math.cos(a), math.sin(a), 0.5), (1.0, 1.2, 0.7), (1.0, 1.0, 0.1, 0.1))

# --- 9 小学校 ------------------------------------------------------------------------------------------------

p = Prop("t_school", ao=0.8)
CR = ("plain", "#f8e6bf", 0.9, 0, 0.12)
fl, d = 3.3, 7.0
p.add(box(18, d, 3 * fl).at(3.0, d / 2, 0).mat(*CR), box(18.3, d + 0.4, 0.4).at(3.0, d / 2, 3 * fl).mat("plain", "#c86a4a", 0.6), box(5.4, d + 1.4, 13.6).at(-8.6, d / 2 - 0.7, 0).mat("plain", "#f0bf82", 0.9, 0, 0.12))
gable(p, 5.4, d + 1.4, -1.4, 13.6, 2.6, 0.6, 0.5, "x", ("kawara", (1.3, 0.62, 0.46), 0.55), wall=("plain", "#f0bf82", 0.9), trim="#a84a32")
for f in range(3):
    z = f * fl
    p.add(box(17.2, 0.4, 0.14).at(3.2, -0.16, z + 0.86).mat("plain", "#ffffff", 0.6))
    for k in range(9):
        lit = (k * 2 + f * 3) % 5 == 0
        p.add(quad("window_lit" if lit else "window_dark", 1.66, 1.6, 0.4 if lit else 0.04, rough=0.12).at(-4.0 + k * 1.86, -0.03, z + 1.05))
    for k in range(2):
        pane(p, -11.32, 0.8 + k * 3.2, z + 1.1, 1.9, 1.5, f == 1, -90, bars=1)
for z in (4.3, 7.4):
    pane(p, -8.6, -1.42, z, 2.8, 1.8, True, bars=3)
p.add(box(4.2, 1.7, 0.3).at(-8.6, -2.2, 3.0).mat("plain", "#c86a4a", 0.6), *[box(0.3, 0.3, 3.0).at(-8.6 + s * 1.8, -2.8, 0).mat("plain", "#ffffff", 0.6) for s in (-1, 1)], box(3.0, 0.1, 2.5).at(-8.6, -1.42, 0.1).mat("plain", "#7fa8b4", 0.12, 0.2), *[box(0.1, 0.06, 2.5).at(-8.6 + x, -1.5, 0.1).mat("plain", "#ffffff", 0.5) for x in (-1.5, 0, 1.5)])
for rz_, at in ((0, (-8.6, -1.4, 11.6)), (-90, (-11.3, 2.8, 11.6))):  # 大きな時計。こちら向きと、道の向き
    q = [cyl(1.62, 0.16, 26).rx(90).mat("plain", "#a84a32", 0.5), cyl(1.42, 0.05, 26).rx(90).at(0, -0.15, 0).mat("plain", "#fffef4", 0.4, 0, 0.35), box(0.15, 0.03, 1.1).at(0, -0.22, -0.08).mat("plain", "#20242a"), box(0.8, 0.03, 0.15).at(0.34, -0.22, -0.07).mat("plain", "#20242a")]
    q += [shed(box(0.1, 0.02, 0.24), lambda n: n.y > -0.9).at(0, 0, 1.0).ry(k * 30).at(0, -0.21, 0).mat("plain", "#20242a") for k in range(12)]
    p.add(*[k.rz(rz_).at(*at) for k in q])
p.add(box(8.6, 0.12, 1.25).at(4.0, 0.0, 3 * fl + 0.5).mat("plain", "#2f7a9a", 0.5, 0, 0.1))
word(p, "よくあそべ", 0.95, (4.0, -0.08, 3 * fl + 0.64), "#ffffff", 0.3)

p = Prop("t_schoolgate", ao=1.0)
BR = ("brick", (1.0, 0.92, 0.86), 0.85)
for s in (-1, 1):
    p.add(box(0.9, 0.9, 2.1, 0.03).at(s * 2.7, 0, 0).mat(*BR), box(1.05, 1.05, 0.16, 0.02).at(s * 2.7, 0, 2.1).mat(*CONC), ball(0.24, 10, 7).at(s * 2.7, 0, 2.46).mat("plain", "#fff1cc", 0.3, 0, 0.6))
    p.add(box(6.0, 0.4, 0.9).at(s * 6.15, 0, 0).mat(*BR), box(6.0, 0.5, 0.1).at(s * 6.15, 0, 0.9).mat(*CONC))
    for k in range(9):
        p.add(shed(box(0.07, 0.07, 0.8), lambda n: abs(n.z) > 0.9 or n.y > 0.9).at(s * (3.5 + k * 0.68), 0, 1.0).mat("plain", "#4f8f5a", 0.45))
    p.add(shed(box(6.0, 0.08, 0.08), lambda n: n.y > 0.9 or n.z < -0.9).at(s * 6.15, 0, 1.76).mat("plain", "#4f8f5a", 0.45))
p.add(box(0.5, 0.06, 1.7, 0.01).at(-2.7, -0.46, 0.25).mat("plain", "#f7f3e6", 0.5))
tate(p, "けいと小学校", 0.23, (-2.7, -0.5, 1.86), "#2a2f36", 0.0)
for k in range(7):  # 開いている とびら
    p.add(shed(box(0.06, 0.06, 1.5), lambda n: abs(n.z) > 0.9).at(2.2, 0.5 + k * 0.32, 0.1).mat("plain", "#e8ece8", 0.4, 0.3))
p.add(box(0.07, 2.2, 0.08).at(2.2, 1.45, 1.55).mat("plain", "#e8ece8", 0.4, 0.3), box(0.07, 2.2, 0.08).at(2.2, 1.45, 0.2).mat("plain", "#e8ece8", 0.4, 0.3))

p = Prop("t_yard", ao=0, ground=False)  # 校庭。トラックの白線
p.add(box(26, 11, 0.04).at(0, 0, 0).mat("sand", (1.0, 0.86, 0.66), 1.0))
for rr in (3.0, 3.9):
    pts = [((3.4 if math.cos(a) > 0 else -3.4) + rr * math.cos(a), rr * math.sin(a)) for a in [-PI / 2 + PI * k / 12 for k in range(13)] + [PI / 2 + PI * k / 12 for k in range(13)]]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        a, b = Vector((*a, 0.055)), Vector((*b, 0.055))
        n = (b - a).cross(Vector((0, 0, 1))).normalized() * 0.05
        p.add(fit_normals(Part([a - n, b - n, b + n, a + n], [(0, 1, 2, 3)]), (0, 0, 1)).mat("plain", "#ffffff", 0.8))

p = Prop("t_goal", ao=0.7)  # サッカーゴールと、鉄ぼう
for s in (-1, 1):
    p.add(tube([(s * 1.5, 0, 0), (s * 1.5, 0, 1.9)], 0.06, 6).mat("plain", "#ffffff", 0.4), tube([(s * 1.5, 0, 1.9), (s * 1.5, 1.1, 0)], 0.035, 5).mat("plain", "#ffffff", 0.4))
p.add(tube([(-1.5, 0, 1.9), (1.5, 0, 1.9)], 0.06, 6).mat("plain", "#ffffff", 0.4))
for k in range(9):
    x = -1.4 + k * 0.35
    p.add(tube([(x, 0.02, 1.88), (x, 1.08, 0.02)], 0.01, 3, False).mat("plain", "#e8ecee", 0.7))
for k in range(5):
    t = (k + 0.5) / 5
    p.add(tube([(-1.5, 1.1 * t, 1.9 * (1 - t)), (1.5, 1.1 * t, 1.9 * (1 - t))], 0.01, 3, False).mat("plain", "#e8ecee", 0.7))
p.add(ball(0.22, 9, 7).at(0.5, -0.8, 0.22).mat("plain", "#f7f7f2", 0.5))

p = Prop("t_flags", ao=0.8)  # 校庭の 旗のさおと、万国旗
for k, c in enumerate(("#3fa9dd", "#ffffff", "#ff8a5a")):
    x = (k - 1) * 1.3
    p.add(cyl(0.05, 7.6 + 0.6 * (k == 1), 7).at(x, 0, 0).mat("plain", "#eef1f3", 0.6, 0, 0.15), ball(0.1, 7, 5).at(x, 0, 7.65 + 0.6 * (k == 1)).mat("plain", "#ffd24a", 0.3, 0.5))
    p.add(flag("", 1.15, 0.8, 0.08, 5, 2, k).at(x + 0.04, 0, 7.4 + 0.6 * (k == 1)).mat("fabric", c, 0.85))
p.add(box(4.0, 0.9, 0.35).mat(*CONC))

# --- 10 団地 ---------------------------------------------------------------------------------------------------

p = Prop("t_danchi", ao=2.2)
w, d, fl, n = 18.0, 8.0, 2.8, 5
WH = ("stucco", (0.97, 0.95, 0.90), 0.9)
p.add(box(w, d, n * fl + 0.3).at(0, d / 2 + 1.2, 0).mat(*WH), box(w + 0.4, d + 1.9, 0.35).at(0, d / 2 + 0.6, n * fl + 0.3).mat(*CONC))
r = random.Random(77)
for k in range(7):
    p.add(box(0.16, 1.3, n * fl + 0.3).at(-w / 2 + 0.08 + k * (w - 0.16) / 6, 0.65, 0).mat(*WH))
for f in range(n):
    z = 0.25 + f * fl
    p.add(box(w, 1.3, 0.16).at(0, 0.65, z - 0.1).mat(*CONC), box(w - 0.1, 0.09, 0.98).at(0, 0.04, z + 0.06).mat("plain", ("#8fc4d8", "#f2ead2")[f % 2], 0.5))
    p.add(shed(box(w, 0.13, 0.07), lambda m: m.y > 0.9).at(0, 0.04, z + 1.1).mat("plain", "#e6e8e6", 0.4, 0.3))
    for k in range(6):
        x = -w / 2 + (k + 0.5) * w / 6
        lit = r.random() < 0.3
        p.add(quad("window_lit" if lit else "window_dark", 2.2, 1.95, 0.45 if lit else 0.04, rough=0.14).at(x, 1.17, z + 0.1))
        t = r.random()
        if t < 0.42:  # ふとん
            c = r.choice(["#ffffff", "#ff9ab0", "#8fc8f0", "#ffe08a", "#a8dca0"])
            p.add(box(1.3, 0.26, 0.9, 0.06).at(x - 0.3, 0.02, z + 0.42).mat("fabric", c, 0.95))
            if t < 0.2:
                p.add(box(0.7, 0.24, 0.55, 0.06).at(x + 0.85, 0.02, z + 0.72).mat("fabric", "#ffffff", 0.95))
        elif t < 0.7:  # せんたく物
            p.add(shed(box(2.3, 0.03, 0.03), lambda m: m.y > -0.9).at(x, 0.45, z + 2.0).mat("plain", "#c8ccd0", 0.4))
            for j in range(4):
                p.add(shed(box(0.4, 0.02, 0.62), lambda m: abs(m.y) < 0.9).at(x - 0.75 + j * 0.5, 0.45, z + 1.38).mat("fabric", r.choice(["#ffffff", "#8fc3e8", "#f3b6c4", "#ffe39a", "#ff7a5a"]), 0.9))
for s in (-1, 1):  # 横のかべの、大きな番号
    p.add(cyl(1.3, 0.05, 22).rx(90).rz(90 * s).at(s * (w / 2 + 0.03), d / 2 + 1.2, n * fl - 2.4).mat("plain", "#3f8fb8", 0.6))
    p.add(shed(text("3", 1.7, 0.03, "#ffffff", 0.1), lambda m: m.y > -0.9).rz(90 * s).at(s * (w / 2 + 0.09), d / 2 + 1.2, n * fl - 3.3))
    for f in range(n):
        pane(p, s * (w / 2 + 0.01), d / 2 + 3.6, 0.9 + f * fl, 0.9, 1.1, f % 2 == 0, 90 * s, bars=0)

p = Prop("t_tank", ao=1.8)  # とっくりの形の、給水塔
p.add(lathe([(2.0, 0), (1.35, 1.2), (1.1, 5), (1.15, 11), (1.9, 13.4), (3.3, 15.4), (3.5, 16.6), (3.3, 18.4), (2.6, 19.2), (0, 19.8)], 18, False, sharp=40).mat("concrete", (0.96, 0.95, 0.92), 0.85), lathe([(3.53, 16.4), (3.55, 17.3)], 18, False).mat("plain", "#4aa3c8", 0.6))
for k in range(4):
    p.add(box(0.5, 0.1, 0.9).at(0, -1.17, 3.0 + k * 2.4).mat("plain", "#4b5c66", 0.2))
p.add(cyl(0.05, 2.2, 5).at(0.4, 0, 19.7).mat("plain", "#c84a3a", 0.5), box(1.0, 0.12, 2.0).at(0, -1.75, 0).mat("plain", "#4aa3c8", 0.6))

p = Prop("t_bikeport", ao=0.9)  # 自転車おき場の屋根
for x in (-2.2, 0, 2.2):
    p.add(box(0.12, 0.12, 2.3).at(x, 0.8, 0).mat("plain", "#8d9a9c", 0.5, 0.3), tube([(x, 0.8, 1.9), (x, -0.5, 2.4)], 0.05, 4).mat("plain", "#8d9a9c", 0.5, 0.3))
p.add(sheet(lambda u, v: Vector(((u - 0.5) * 5.6, -1.0 + 2.2 * v, 2.5 - 0.2 * v)), 1, 1, thick=0.08, w=5.6, h=2.2).mat("corrugated", (0.62, 0.86, 0.9), 0.5))

# --- 11 アーケードと映画館 -----------------------------------------------------------------------------------------

p = Prop("t_arcade", ao=0.9, ground=False)  # 道をまたぐ、明るい アーケード (長さ 7 m ぶん)。下は 4.7 m あく
RIB = [(4.75 * math.cos(a), 4.75 + 1.75 * math.sin(a)) for a in [PI * k / 12 for k in range(13)]]
for y in (0, 3.5):
    p.add(tube([(x, y, z) for x, z in RIB], 0.085, 6).mat("plain", "#f4f1e6", 0.4, 0.2))
    for s in (-1, 1):
        p.add(box(0.2, 0.2, 4.8).at(s * 4.75, y, 0).mat("plain", "#4fae94", 0.5, 0, 0.12), box(0.42, 0.42, 0.5, 0.03).at(s * 4.75, y, 0).mat(*G), box(0.34, 0.34, 0.12).at(s * 4.75, y, 4.7).mat("plain", "#ffc93a", 0.45))
        p.add(ball(0.17, 8, 6).at(s * 4.2, y - 0.02, 4.72).mat("plain", "#fff1cc", 0.3, 0, 0.9))
        if y:
            p.light((s * 4.0, y, 4.4), "#ffdca8", 2.4)
for k, c in ((1, "#ff9a5a"), (3, "#ffd65a"), (8, "#8fd0c4"), (10, "#ff9ab8")):  # 色のついた 明かりとりの屋根
    (x0, z0), (x1, z1) = RIB[k], RIB[k + 1]
    for y in (0.12, 3.62):
        q = Part([(x0, y, z0), (x1, y, z1), (x1, y + 3.26, z1), (x0, y + 3.26, z0)], [(0, 1, 2, 3)])
        fit_normals(q, (0, 0, -1)).mat("plain", c, 0.5, 0, 0.45)
        t = q.copy()
        t.f, t.uv = [tuple(reversed(f)) for f in t.f], [list(reversed(f)) for f in t.uv]
        p.add(q, t.at(0, 0, 0.02))
for x, z in (RIB[1], RIB[2], RIB[4], RIB[6], RIB[8], RIB[10], RIB[11]):
    p.add(shed(box(0.08, 7.0, 0.08), lambda n: abs(n.y) > 0.9).at(x, 3.5, z).mat("plain", "#f4f1e6", 0.4, 0.2))

p = Prop("t_arcname", ao=0.8, ground=False)  # 入口の看板
p.add(upright([(4.5 * math.cos(a), 4.95 + 1.9 * math.sin(a)) for a in [PI * k / 14 for k in range(15)]] + [(-4.5, 4.78), (4.5, 4.78)], 0.22).mat("plain", "#e84f3d", 0.45, 0, 0.12))
p.add(tube([(4.6 * math.cos(a), -0.02, 4.95 + 1.98 * math.sin(a)) for a in [PI * k / 14 for k in range(15)]], 0.11, 6).mat("plain", "#ffc93a", 0.4))
word(p, "ぽんぽん アーケード", 0.92, (0, -0.14, 5.18), "#ffffff", 0.5)
for k in range(13):
    a = PI * (k + 1) / 14
    q = ball(0.1, 6, 4).at(4.6 * math.cos(a), -0.14, 4.95 + 1.98 * math.sin(a)).mat("plain", "#fff1cc", 0.3, 0, 1.0)
    p.add(q)
q = [blob(0.62, 3, 0.10, 2, 2).mat("rope", "#ff8fb0", 1.0), blob(0.44, 5, 0.10, 2, 2).at(-0.86, 0, -0.16).mat("rope", "#ffd23f", 1.0), blob(0.44, 7, 0.10, 2, 2).at(0.86, 0, -0.16).mat("rope", "#8fd0c4", 1.0)]
for k in q:
    k.keep = True
    p.add(k.at(0, 0, 7.3))

p = Prop("t_cinema", ao=1.8)
w = 11.6
p.add(box(w, 8, 8.6).at(0, 4.0, 0).mat("tiles", (0.96, 0.82, 0.62), 0.8), box(w + 0.3, 8.3, 0.4).at(0, 4.0, 8.6).mat("plain", "#a8382e", 0.6), box(w - 1.4, 0.2, 2.9).at(0, -0.02, 0).mat("plain", "#ffdca0", 0.7, 0, 0.4))
for k in range(5):
    p.add(box(0.34, 0.34, 3.0).at(-w / 2 + 0.35 + k * (w - 0.7) / 4, -0.12, 0).mat("plain", "#a8382e", 0.45))
for k, c in enumerate(("#c8281e", "#1f4f8c", "#2f7a4a")):  # とびらと、まどぐち
    pass
p.add(box(2.0, 0.1, 2.5).at(-1.4, -0.16, 0).mat("plain", "#7a2a22", 0.5), box(0.8, 0.06, 1.6).at(-1.85, -0.22, 0.6).mat("plain", "#ffe6b0", 0.2, 0, 0.5), box(0.8, 0.06, 1.6).at(-0.95, -0.22, 0.6).mat("plain", "#ffe6b0", 0.2, 0, 0.5), box(2.0, 0.5, 1.05).at(1.4, -0.3, 0).mat("plain", "#a8382e", 0.5), box(1.6, 0.06, 0.9).at(1.4, -0.16, 1.3).mat("plain", "#ffe6b0", 0.2, 0, 0.6))
word(p, "きっぷ", 0.3, (1.4, -0.57, 0.5), "#ffe9b8", 0.3)
for s in (-1, 1):
    p.add(box(1.7, 0.08, 2.2).at(s * 4.0, -0.18, 0.5).mat("plain", "#d8a83a", 0.4, 0.4))
p.add(quad("poster3", 1.5, 2.0, 0.3).at(4.0, -0.24, 0.6))
poster(p, -4.0, -0.24, 0.6, 1.5, 2.0, "aki_ito", 0.3)
p.add(box(w + 0.2, 1.9, 0.5, 0.05).at(0, -0.9, 3.1).mat("plain", "#a8382e", 0.45))
for k in range(16):
    p.add(shed(ball(0.09, 5, 4), lambda n: n.z > 0.6).at(-w / 2 + 0.4 + k * (w - 0.8) / 15, -1.87, 3.35).mat("plain", "#fff1cc", 0.3, 0, 1.0))
# 大きな手がきの看板 (3 まい)。雪だるま・ロケット・おばけの絵
for k, (c, t) in enumerate((("#2f5fa8", "ゆきのたび"), ("#e8862a", "うちゅう"), ("#6a3f9a", "おばけだぞ"))):
    x = (k - 1) * 3.8
    p.add(box(3.6, 0.16, 3.6, 0.02).at(x, -0.12, 3.9).mat("plain", "#f7f1e2", 0.6), box(3.36, 0.04, 3.36).at(x, -0.21, 4.02).mat("plain", c, 0.6, 0, 0.12))
    word(p, t, 0.6, (x, -0.26, 4.14), "#ffffff", 0.35)
    disc = lambda rx, rz_, X, Z, col, y=-0.25: p.add(shed(cyl(1, 0.02, 16), lambda n: n.z < 0.9).rx(90).scale(rx, 1, rz_).at(x + X, y, Z).mat("plain", col, 0.6, 0, 0.1))
    if k == 0:
        disc(0.62, 0.6, 0, 5.5, "#ffffff"), disc(0.42, 0.42, 0, 6.3, "#ffffff", -0.262)
        for a in (-1, 1):
            disc(0.05, 0.06, a * 0.15, 6.38, "#20242a", -0.275)
        p.add(upright([(0, 0.05), (0, -0.06), (0.4, -0.03)], 0.02).at(x, -0.285, 6.26).mat("plain", "#ff8a2a", 0.6))
    elif k == 1:
        p.add(upright([(-0.36, 0), (0.36, 0), (0.42, 0.9), (0, 1.75), (-0.42, 0.9)], 0.03).ry(24).at(x - 0.1, -0.25, 5.1).mat("plain", "#ffffff", 0.6, 0, 0.1), upright([(-0.25, 0), (0, -0.6), (0.25, 0)], 0.03).ry(24).at(x - 0.1, -0.25, 5.08).mat("plain", "#ffe04a", 0.6, 0, 0.3))
        disc(0.2, 0.2, 0.3, 6.0, "#3fa9dd", -0.28), disc(0.32, 0.32, -1.1, 6.6, "#ffe9a0"), disc(0.07, 0.07, 1.2, 5.6, "#ffffff"), disc(0.07, 0.07, 1.0, 6.9, "#ffffff")
    else:
        disc(0.72, 0.8, 0, 6.0, "#fff6ff")
        p.add(upright([(-0.72, 0), (0.72, 0), (0.72, -0.85), (0.36, -0.55), (0, -0.85), (-0.36, -0.55), (-0.72, -0.85)][::-1], 0.02).at(x, -0.25, 6.0).mat("plain", "#fff6ff", 0.6, 0, 0.1))
        for a in (-1, 1):
            disc(0.1, 0.15, a * 0.26, 6.15, "#20242a", -0.275)
        disc(0.16, 0.2, 0, 5.75, "#e8506a", -0.275)
p.add(box(7.4, 0.3, 1.3, 0.05).at(0, 0.4, 8.9).mat("plain", "#1f2f5a", 0.5, 0, 0.1), *[box(0.14, 0.14, 0.6).at(s * 2.6, 0.5, 8.6).mat("plain", "#6d777d", 0.5) for s in (-1, 1)])
word(p, "ぽんぽん座", 1.05, (0, 0.22, 9.02), "#ffd65a", 0.8)
p.light((-2.8, -1.4, 2.4), WARM, 3.2).light((2.8, -1.4, 2.4), WARM, 3.2)

# うらの面と、床の下の面は、どこからも見えない。捨てて軽くする
for n in ("t_fish", "t_dango", "t_ie1", "t_ie2", "t_bld1", "t_bld2", "t_bld3", "t_bld4", "t_ie3", "t_wall", "t_tower", "t_eki", "t_sento", "t_jinja", "t_school", "t_schoolgate", "t_danchi", "t_cinema", "t_platform", "t_parkgate", "t_track"):
    P_ = REGISTRY[n]
    for q in P_.parts:
        if q.sign is None and len(q.f) > 1:
            low = min(v.z for v in q.v) < 2.0
            shed(q, lambda m: (m.y > 0.9 and n not in ("t_platform", "t_track", "t_parkgate")) or (low and m.z < -0.9))
            if len(q.f) < 6 and len(q.v) == 8 and q.layer != "fabric":  # 細い棒の、はしの小さな面
                keep = [k for k, f in enumerate(q.f) if newell([q.v[i] for i in f]).length > 0.045]
                q.f, q.uv = [q.f[k] for k in keep], [q.uv[k] for k in keep]
    P_.parts = [q for q in P_.parts if q.f]

p = Prop("t_sando", ao=0.6, ground=False)  # 神社の 石だたみの参道と、道にそった石のさく。正面 (-Y) が道の方
p.add(box(3.0, 11.0, 0.07).at(0, 5.5, 0).mat("granite", (0.92, 0.91, 0.88), 0.9), box(17, 10.6, 0.03).at(0, 5.4, 0).mat("sand", (0.82, 0.78, 0.70), 1.0))
for s in (-1, 1):
    p.add(box(4.6, 0.5, 0.4).at(s * 5.5, 0, 0).mat(*G), shed(box(4.6, 0.16, 0.14), lambda n: n.z < -0.9).at(s * 5.5, 0, 1.15).mat(*G))
    for k in range(10):
        p.add(shed(box(0.2, 0.2, 1.1), lambda n: n.z < -0.9 or n.y > 0.9).at(s * (3.35 + k * 0.48), -0.02, 0.4).mat(*G))
