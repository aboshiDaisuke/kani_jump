"""にぎやか商店街の小物と障害物。店の正面は -Y、間口は 6 m。"""
from shapes import *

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
for k, n in enumerate(("poster1", "poster3", "poster2")):
    p.add(quad(n, 0.5, 0.7, 0.1).at((-2.05, 0.68, 2.05)[k], 0.07, 1.4))
for k in range(5):
    p.add(box(0.4, 0.34, 0.26 + 0.05 * (k % 2), 0.01).at(1.05 + (k % 3) * 0.44, -0.3 - 0.0 * k, (k // 3) * 0.3).mat("plain", ["#58a9dc", "#f2efe6", "#f08ba8", "#f6c945", "#7cc48a"][k], 0.6))
for x in (-1.75, 0, 1.75):
    window(p, x, 0, 4.75, 1.3, 1.15, x < 0, "#f4f6f6")
p.add(box(W, 0.35, 0.35).at(0, 0.12, 6.7).mat("tiles", (0.75, 0.84, 0.80), 0.6))

p = base("t_soba", "stucco", (0.93, 0.89, 0.80), 5.4)
inside(p, "g_bakery", emit=0.42)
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
inside(p, "g_sundries", emit=0.45)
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
inside(p, "g_sundries", emit=0.35)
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
p.add(quad("poster2", 0.5, 0.7).at(-1.7, 0.12, 1.2), quad("poster1", 0.5, 0.7).at(-1.15, 0.12, 1.15))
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

# おそうじロボット
p = Prop("town_critter", ao=0.35)
p.add(lathe([(0.40, 0.03), (0.47, 0.07), (0.48, 0.24), (0.44, 0.32), (0.32, 0.37), (0, 0.39)], 24).mat("plain", "#f7f8f8", 0.25))
p.add(lathe([(0.483, 0.12), (0.49, 0.15), (0.483, 0.2)], 24, False).mat("plain", "#2fc3d6", 0.3, 0, 0.7))
p.add(lathe([(0.27, 0.33), (0.27, 0.42), (0.235, 0.64), (0.15, 0.74), (0, 0.765)], 20).mat("plain", "#ffffff", 0.22))
def vis(u, v):
    a = (u - 0.5) * 2.0
    r = 0.272 - 0.03 * v
    return Vector((math.sin(a) * r, -math.cos(a) * r, 0.44 + v * 0.2))
q = fit_normals(sheet(vis, 8, 2, w=0.46, h=0.2), (0, -1, 0))
p.add(wrap(q, "face_robot", (0.46, 0.2)).mat("plain", (1, 1, 1), 0.08, 0, 0.9))
p.add(cyl(0.012, 0.14, 5).at(0, 0, 0.76).mat("plain", "#c5cacd", 0.3, 0.8), ball(0.045, 9, 6).at(0, 0, 0.92).mat("plain", "#ff5a3a", 0.3, 0, 0.9))
for s in (-1, 1):
    p.add(tube([(s * 0.26, 0, 0.5), (s * 0.42, -0.1, 0.44), (s * 0.45, -0.28, 0.42)], [0.04, 0.035, 0.03], 6).mat("plain", "#2fc3d6", 0.3))
    for k in range(9):
        a = k / 9 * 2 * PI
        p.add(box(0.03, 0.2, 0.05).at(0, -0.12, 0).rz(math.degrees(a)).at(s * 0.32, -0.36, 0.0).mat("plain", "#ffb81f", 0.8))
# 右手のほうき
p.add(cyl(0.014, 0.72, 5).ry(8).at(0.45, -0.3, 0.12).mat("hinoki", (0.95, 0.75, 0.5)), box(0.2, 0.07, 0.17).at(0.44, -0.3, 0.0).mat("bamboo", (1, 0.85, 0.5), 0.9))

# 世界の境目に渡す敷石 (となりの世界の地面との継ぎ目をかくす)
p = Prop("town_sill", ao=0.2, ground=False)
for k in range(12):
    p.add(box(0.93, 0.62, 0.30, 0.02).at((k - 5.5) * 0.95, 0, -0.27).mat(*("granite", (0.92, 0.90, 0.87), 0.85), turn=True))
