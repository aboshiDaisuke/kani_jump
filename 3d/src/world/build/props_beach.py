"""なみうちビーチの小物と障害物。"""
from shapes import *

SAND = (0.92, 0.86, 0.76)
WET = (0.62, 0.53, 0.42)


def palm(name, height, lean, seed, fronds=15):
    rng = random.Random(seed)
    p = Prop(name, ao=1.5)
    pts = [Vector((lean * (t / 9) ** 1.8, 0.25 * math.sin(t * 0.7 + seed), height * t / 9)) for t in range(10)]
    rs = [0.30 if i == 0 else 0.21 - 0.085 * i / 9 for i in range(10)]
    p.add(tube(pts, rs, 9).mat("palmbark", (0.95, 0.9, 0.82), 0.9))
    top = pts[-1]
    for i in range(6):
        a = i * 1.05
        p.add(ball(0.13, 8, 6).at(top.x + math.cos(a) * 0.2, top.y + math.sin(a) * 0.2, top.z - 0.17).mat("plain", rng.choice(["#6d5a2a", "#7f7a34", "#54411f"]), 0.6))
    for i in range(fronds):
        a = i / fronds * 2 * PI + rng.uniform(-0.18, 0.18)
        ring = i % 3
        el = (1.05, 0.55, 0.12)[ring] + rng.uniform(-0.1, 0.1)
        frond(p, "palmA" if ring < 2 else "palmB", top + Vector((0, 0, 0.08)), a, el, rng.uniform(2.5, 3.1), 0.95, 1.5 + 0.35 * ring, n=6)
    return p


palm("b_palm1", 6.6, 1.2, 1)
palm("b_palm2", 8.0, -0.9, 2)
palm("b_palm3", 5.2, 1.8, 3, 13)

for i, (a, b) in enumerate((("#e8432e", "#fbf6ea"), ("#1f86c9", "#fbf6ea"), ("#f6b61e", "#ef6a3a"))):
    p = Prop(f"b_parasol{i + 1}", ao=1.6)
    parasol(p, 0, 0, 0, 1.45, 2.3, a, b, (6, -5))
    # パラソルの下の敷物と寝いす
    p.add(sheet(lambda u, v: Vector(((u - 0.5) * 1.0 - 0.95, (v - 0.5) * 1.9, 0.012 + 0.012 * math.sin(u * 9 + v * 7))), 5, 6, w=1, h=1.9).mat("fabric", ("#f7efe0", "#ffd9e0", "#d9f0f7")[i], 0.95))
    for k in range(4):
        p.add(sheet(lambda u, v, k=k: Vector(((u - 0.5) * 1.0 - 0.95, -0.72 + k * 0.46 + v * 0.16, 0.026 + 0.012 * math.sin(u * 9))), 5, 1).mat("fabric", (b if i != 2 else a, a)[k % 2], 0.95))
    x = 0.85
    for s in (-1, 1):
        p.add(box(0.05, 1.3, 0.05).at(x + s * 0.27, 0.05, 0.27).mat("hinoki", (1, 0.95, 0.88)))
        for y in (-0.5, 0.6):
            p.add(box(0.05, 0.05, 0.28).at(x + s * 0.27, y, 0).mat("hinoki", (1, 0.95, 0.88)))
    p.add(box(0.52, 1.0, 0.035).at(x, -0.1, 0.31).mat("fabric", a, 0.9))
    p.add(box(0.52, 0.85, 0.035).at(0, 0.42, 0).rx(42).at(x, 0.36, 0.32).mat("fabric", b, 0.9))
    if i == 1:
        p.add(box(0.55, 0.36, 0.36, 0.03).at(-0.2, -0.95, 0).mat("plain", "#3aa0d8", 0.35), box(0.58, 0.39, 0.07, 0.02).at(-0.2, -0.95, 0.36).mat("plain", "#f5f6f4", 0.35))
    if i == 0:
        p.add(ball(0.2, 12, 8).at(-0.3, -1.0, 0.2).mat("plain", "#ffd23f", 0.4))

# 海の家
p = Prop("b_hut", ao=2.0, fine=1.2)
W, D = 5.4, 3.4
p.add(box(W + 0.6, D + 1.0, 0.28).at(0, -0.3, 0).mat("planks", (0.78, 0.66, 0.52), 0.85, turn=False))
for x in (-W / 2, -W / 6, W / 6, W / 2):
    p.add(cyl(0.07, 2.5, 8).at(x, -D / 2, 0.28).mat("log", (1, 0.92, 0.82), 0.9))
p.add(box(W, 0.1, 2.5).at(0, D / 2, 0.28).mat("planks", (0.62, 0.74, 0.80), 0.85))
for x in (-W / 2, W / 2):
    p.add(box(0.1, D, 2.5).at(x, 0, 0.28).mat("planks", (0.62, 0.74, 0.80), 0.85))
p.add(box(W * 0.58, 0.5, 0.95, 0.02).at(-W * 0.18, -D / 2 + 0.35, 0.28).mat("bamboo", (1, 1, 1), 0.7))
p.add(box(W * 0.6, 0.62, 0.06).at(-W * 0.18, -D / 2 + 0.33, 1.23).mat("hinoki", (0.95, 0.85, 0.7), 0.6))
p.add(plate("g_sundries", W * 0.9, 1.3).at(0, D / 2 - 0.07, 1.25).mat("plain", (0.9, 0.9, 0.9), 0.7, 0, 0.1))
for k in range(5):
    c = ("#e84545", "#f8d53a", "#3fb56b", "#e84545", "#4aa8e0")[k]
    p.add(cyl(0.05, 0.2, 8, 0.03).at(-1.9 + k * 0.42, -D / 2 + 0.25, 1.29).mat("plain", c, 0.15))
for s in (-1, 1):
    def slope(u, v, s=s):
        x = (u - 0.5) * (W + 1.3)
        return Vector((x, s * (0.0 + (D / 2 + 0.75) * v) * 1.0, 4.15 - 1.55 * v ** 0.9 - 0.05 * math.sin(u * 21) * v))
    p.add(fit_normals(sheet(slope, 10, 5, thick=0.16, w=W + 1.3, h=2.8), (0, 0, 1)).mat("thatch", (1.0, 0.86, 0.62), 1.0))
p.add(tube([(-W / 2 - 0.7, 0, 4.17), (W / 2 + 0.7, 0, 4.17)], 0.13, 8).mat("bamboo", (1, 1, 1), 0.7))
for s in (-1, 1):
    p.add(fit_normals(Part([(s * W / 2, -D / 2, 2.78), (s * W / 2, D / 2, 2.78), (s * W / 2, 0, 4.05)], [(0, 1, 2)]), (s, 0, 0)).mat("planks", (0.62, 0.74, 0.80), 0.85))
p.add(*[q.at(-0.9, -D / 2 - 0.75, 2.62) for q in noren("noren", 2.4, 0.5, 4)])
p.add(flag("ice", 0.75, 0.75, 0.05).at(1.35, -D / 2 - 0.35, 2.55))
p.add(plate("arch_beach", 2.6, 0.62, 0).at(0, 0, 0).rx(-14).at(0, -D / 2 - 0.62, 2.95).mat("plain", (1, 1, 1), 0.7))
for k, c in enumerate(("#f3efe4", "#ef6a3a", "#28a0b5")):
    b = slab([(0.24 * math.sin(a / 12 * 2 * PI) * (1 - 0.25 * math.cos(a / 12 * 2 * PI)), 1.0 * math.cos(a / 12 * 2 * PI)) for a in range(12)][::-1], 0.06, 0.02).rx(82).at(W / 2 + 0.45, -0.9 + k * 0.62, 1.2).mat("plain", c, 0.25)
    p.add(b)
p.light((0, -0.6, 2.4), "#ffd9a0", 4)

# 砂丘の柵 (4 m)
p = Prop("b_fence", ao=0.6)
rng = random.Random(4)
for i in range(3):
    p.add(cyl(0.05, 1.25, 6).ry(rng.uniform(-5, 5)).at(-2 + i * 2, 0, -0.1).mat("log", (1.05, 1, 0.92), 0.95))
for i in range(27):
    h = rng.uniform(0.82, 1.05)
    p.add(box(0.045, 0.014, h).ry(rng.uniform(-5, 5)).at(-1.95 + i * 0.15, rng.uniform(-0.02, 0.02), rng.uniform(-0.06, 0.02)).mat("planks", (0.80, 0.72, 0.60), 0.95))
for z in (0.28, 0.76):
    p.add(rope((-2, -0.02, z), (2, -0.02, z), 0.012, 0.03, 5, 4).mat("plain", "#6b6358", 0.7))

# 岩場
for i, (r, sq, amp) in enumerate(((1.0, (1.2, 0.9, 0.62), 0.42), (0.6, (1.0, 1.1, 0.7), 0.5), (1.8, (1.3, 1.0, 0.7), 0.45))):
    p = Prop(f"b_rock{i + 1}", ao=1.2)
    b = blob(r, i + 3, amp, 1.3, 3 if i != 1 else 2, sq).at(0, 0, r * 0.28)
    p.add(b.mat("rock", (0.86, 0.86, 0.84), 0.9).grade(lambda v: (0.42, 0.44, 0.40) if v.z < 0.16 else (0.88, 0.88, 0.86)))
    if i == 2:
        for k in range(5):
            a = k * 1.3 + 0.4
            p.add(blob(0.4 + 0.12 * k % 0.3, k + 11, 0.4, 1.4, 1, (1.1, 0.9, 0.7)).at(math.cos(a) * 2.2, math.sin(a) * 1.7, 0.08).mat("rock", (0.7, 0.7, 0.68), 0.9))

# 流木
p = Prop("b_drift", ao=0.6)
p.add(tube([(-1.3, 0, 0.12), (-0.6, 0.06, 0.18), (0.2, -0.04, 0.16), (1.1, 0.12, 0.24), (1.6, 0.3, 0.42)], [0.13, 0.15, 0.13, 0.09, 0.03], 8).mat("log", (1.1, 1.08, 1.02), 0.95))
p.add(tube([(0.1, 0, 0.2), (0.5, -0.35, 0.42), (0.7, -0.6, 0.72)], [0.07, 0.045, 0.02], 6).mat("log", (1.1, 1.08, 1.02), 0.95))
p.add(tube([(-0.7, 0, 0.2), (-1.0, 0.3, 0.46)], [0.05, 0.02], 5).mat("log", (1.1, 1.08, 1.02), 0.95))

# 浜に引き上げた小舟
p = Prop("b_boat", ao=1.0)


def boat(p, L, W, D, bottom, side, trim, fine=12):
    p.add(fit_normals(hull(L, W, D, 0, -0.62, 0.62, fine, 4, 0.0), (0, 0, -1)).mat("planks", bottom, 0.45, turn=True))
    for a, b in ((-1, -0.62), (0.62, 1)):
        q = hull(L, W, D, 0, a, b, fine, 2, 0.0)
        p.add(fit_normals(q, (a + b, 0, -0.2)).mat("planks", side, 0.45, turn=True))
    inner = fit_normals(hull(L * 0.985, W, D, 0, -1, 1, fine, 6, 0.0, -0.035), (0, 0, 1))
    p.add(inner.mat("planks", (0.75, 0.62, 0.47), 0.8, turn=True))
    # ふち
    e = hull(L, W, D, 0, -1, 1, fine, 1, 0.0)
    n = fine + 1
    left, right = e.v[:n], e.v[n:n * 2]
    rim = left + right[::-1][1:]
    p.add(tube(rim, 0.035, 5).mat("plain", trim, 0.5))
    st = [Vector(q) for q in (left[0], right[0])]
    p.add(fit_normals(Part([st[0], st[1], st[1] * 1.0 - Vector((st[1].x * 0.55, 0, D * 0.9)), st[0] - Vector((st[0].x * 0.55, 0, D * 0.9))], [(0, 1, 2, 3)]), (0, 1, 0)).mat("planks", side, 0.5))
    p.add(fit_normals(Part([st[0] - Vector((0, 0.03, 0)), st[1] - Vector((0, 0.03, 0)), Vector((st[1].x * 0.45, st[1].y - 0.03, D * 0.1)), Vector((st[0].x * 0.45, st[0].y - 0.03, D * 0.1))], [(0, 1, 2, 3)]), (0, -1, 0)).mat("planks", (0.7, 0.58, 0.44), 0.8))


boat(p, 3.4, 1.35, 0.62, "#c9402c", "#f4efe2", "#2b6ea8")
for y in (0.55, -0.35):
    p.add(box(1.16, 0.24, 0.04).at(0, y, 0.40).mat("hinoki", (0.9, 0.8, 0.66)))
for s in (-1, 1):
    p.add(tube([(s * 0.25, 1.3, 0.5), (s * 0.4, -1.2, 0.62)], 0.022, 5).mat("hinoki", (1, 0.9, 0.75)))
for q in p.parts:
    q.ry(9).at(0, 0, -0.06)

# 監視台
p = Prop("b_tower", ao=1.6, fine=1.0)
for x in (-0.8, 0.8):
    for y in (-0.7, 0.7):
        p.add(tube([(x * 1.25, y * 1.25, 0), (x, y, 2.1)], 0.06, 6).mat("log", (1, 0.95, 0.88), 0.9))
        p.add(box(0.08, 0.08, 1.5).at(x, y, 2.1).mat("planks", "#f6f3ea", 0.7))
p.add(box(2.0, 1.8, 0.1).at(0, 0, 2.05).mat("planks", "#f6f3ea", 0.7))
p.add(box(1.9, 0.05, 0.8).at(0, 0.72, 2.15).mat("planks", "#e8432e", 0.7))
for s in (-1, 1):
    p.add(box(0.05, 1.5, 0.8).at(s * 0.82, 0, 2.15).mat("planks", "#e8432e", 0.7))
p.add(fit_normals(sheet(lambda u, v: Vector(((u - 0.5) * 2.5, (v - 0.5) * 2.3, 3.85 - 0.45 * abs(v - 0.5) * 2)), 4, 4, thick=0.07, w=2.5, h=2.3), (0, 0, 1)).mat("planks", "#fbf6ea", 0.7))
for k in range(7):
    p.add(box(0.6, 0.05, 0.05).at(0, -1.0 - 0.04 * (7 - k), 0.25 + k * 0.28).mat("planks", "#f6f3ea", 0.7))
ring = [Vector((math.cos(a / 12 * 2 * PI) * 0.26, 0, math.sin(a / 12 * 2 * PI) * 0.26)) for a in range(13)]
p.add(tube(ring, 0.07, 6, False).at(0, -0.9, 2.55).mat("plain", "#ff5a36", 0.4))

# 桟橋 (6 m ごとにつながる)
p = Prop("b_pier", ao=1.0, ground=False, fine=2.0)
for k in range(20):
    p.add(box(2.2, 0.27, 0.07).ry(0).at(0, -2.85 + k * 0.3, 0.75).mat("planks", (0.80, 0.70, 0.58), 0.9, turn=k % 2 == 0))
for s in (-1, 1):
    p.add(box(0.12, 6, 0.18).at(s * 0.85, 0, 0.56).mat("log", (0.9, 0.85, 0.78), 0.9))
    for y in (-2.6, 0.4):
        p.add(cyl(0.12, 3.2, 8).at(s * 1.05, y, -1.6).mat("log", (0.85, 0.82, 0.76), 0.95))
        p.add(cyl(0.125, 0.06, 8).at(s * 1.05, y, 1.6).mat("plain", "#f0ede4", 0.6))
    p.add(rope((s * 1.05, -2.6, 1.45), (s * 1.05, 0.4, 1.45), 0.022, 0.14, 6, 4).mat("rope", (0.86, 0.72, 0.48), 0.95))
    p.add(rope((s * 1.05, 0.4, 1.45), (s * 1.05, 3.4, 1.45), 0.022, 0.14, 6, 4).mat("rope", (0.86, 0.72, 0.48), 0.95))

# のぼりと、道ばたのロープ柵 (3 m)
p = Prop("b_nobori", ao=0.6)
p.add(cyl(0.022, 2.9, 6).mat("plain", "#f2f0ea", 0.4), tube([(0, 0, 2.8), (0.62, 0, 2.8)], 0.012, 4).mat("plain", "#f2f0ea", 0.4))
p.add(flag("n_beach", 0.58, 2.1, 0.05, 4, 6).at(0.02, 0, 2.79))
p = Prop("b_ropes", ao=0.4)
for y in (-1.5,):
    p.add(cyl(0.06, 0.62, 7, 0.05, 0.01).at(0, y, -0.02).mat("log", (1.15, 1.1, 1.02), 0.95))
p.add(rope((0, -1.5, 0.5), (0, 1.5, 0.5), 0.022, 0.12, 7, 5).mat("rope", (0.95, 0.80, 0.55), 0.95))

# 貝がら・ヒトデ
p = Prop("b_shells", ao=0.25)
rng = random.Random(9)
for k in range(5):
    r = rng.uniform(0.07, 0.13)
    for q in scallop(r, 5, 8, 2, 0.4, False)[:1]:
        p.add(q.rx(-72).rz(rng.uniform(0, 360)).at(rng.uniform(-0.7, 0.7), rng.uniform(-0.5, 0.5), r * 0.18).mat("plain", rng.choice(["#f4d9cc", "#f2b8a8", "#fbf2e6", "#d9a38a"]), 0.45))
star = [(0.17 * (1 if i % 2 == 0 else 0.42) * math.sin(i * PI / 5), 0.17 * (1 if i % 2 == 0 else 0.42) * math.cos(i * PI / 5)) for i in range(10)][::-1]
p.add(slab(star, 0.045, 0.02).at(0.25, -0.2, 0).mat("sand", (1.0, 0.42, 0.20), 0.9))
p.add(spiral_shell(0.09, 2.5, 6, 14).rx(75).at(-0.3, 0.1, 0.07).mat("plain", "#e9c9a6", 0.5))

# 沖のヨットと浮き玉
p = Prop("b_yacht", ao=2, ground=False)
p.add(hull(5.2, 1.7, 0.9, 0, -1, 1, 10, 6, 0.04).at(0, 0, -0.3).mat("plain", "#f7f6f2", 0.3))
p.add(cyl(0.05, 6.6, 6).at(0, -0.2, 0.4).mat("plain", "#d9dde0", 0.3))
for a, b, c, col in (((0, 0.0, 1.0), (0, 2.3, 1.1), (0, -0.1, 6.8), "#fdfcf6"), ((0, -0.4, 0.9), (0, -2.5, 0.8), (0, -0.3, 5.8), "#ff7a4d")):
    A, B, C = map(Vector, (a, b, c))
    p.add(sheet(lambda u, v, A=A, B=B, C=C: A.lerp(B, u).lerp(C, v) + Vector((0.45 * math.sin(PI * u) * math.sin(PI * min(1, v + 0.15)), 0, 0)), 5, 5, two=True, w=2, h=5).mat("fabric", col, 0.8))
p = Prop("b_buoy", ao=1, ground=False)
p.add(ball(0.22, 10, 8).mat("plain", "#ff6a2b", 0.4))

# 入り口の門 (丸太と看板)
p = Prop("gate_beach", ao=1.5)
for s in (-1, 1):
    p.add(tube([(s * 4.6, 0, -0.1), (s * 4.55, 0.05, 2.6), (s * 4.7, 0, 5.6)], [0.24, 0.2, 0.17], 9).mat("log", (1.1, 1.02, 0.92), 0.95))
    p.add(tube([(s * 4.95, 0.25, -0.1), (s * 4.7, 0.05, 3.6)], [0.14, 0.1], 7).mat("log", (1.05, 1, 0.9), 0.95))
    for z in (4.6, 4.75, 4.9):
        p.add(lathe([(0.225, 0), (0.25, 0.05), (0.225, 0.1)], 9, False).at(s * 4.65, 0, z).mat("rope", (0.95, 0.8, 0.55), 0.95))
p.add(tube([(-5.3, 0, 4.85), (-2, 0.05, 5.05), (2, 0, 5.0), (5.4, 0, 4.8)], [0.15, 0.19, 0.18, 0.13], 9).mat("log", (1.1, 1.02, 0.92), 0.95))
p.add(box(4.4, 0.12, 1.15, 0.02).at(0, -0.1, 3.55).mat("planks", (0.85, 0.75, 0.62), 0.9, turn=True), plate("arch_beach", 4.0, 0.95).at(0, -0.175, 3.65).mat("plain", (1, 1, 1), 0.8))
for s in (-1, 1):
    p.add(rope((s * 1.8, 0, 4.7), (s * 1.8, 0, 5.0), 0.02, 0, 1).mat("rope", (0.95, 0.8, 0.55), 0.95))
    for q in scallop(0.36, 7, 14, 3)[:1]:
        p.add(q.at(s * 2.9, -0.2, 4.95).mat("plain", "#f7b7a6", 0.4))
for k in range(12):
    x = -4.4 + k * 0.8
    p.add(ball(0.09, 7, 5).at(x, -0.1, 4.78 - 0.3 * (1 - (x / 4.6) ** 2)).mat("plain", ("#e94f5d", "#f7b733", "#fbf6ea", "#41a6d9")[k % 4], 0.3))

# --- 障害物 -----------------------------------------------------------------

p = Prop("beach_low", ao=0.5, fine=0.3)
wet = (0.80, 0.66, 0.50)
p.add(blob(1.0, 2, 0.10, 2, 3, (0.98, 0.44, 0.17)).at(0, 0, 0.02).mat("sand", wet, 0.95))


def tower(p, x, y, r, h, n=12, teeth=6, roof=False):
    p.add(lathe([(r * 1.12, 0), (r, h * 0.12), (r * 0.94, h * 0.86), (r * 1.12, h * 0.9), (r * 1.12, h), (r * 0.8, h)], n).at(x, y, 0.05).mat("sand", wet, 0.95))
    if roof:
        p.add(lathe([(r * 1.2, 0), (0, r * 2.1)], n).at(x, y, 0.05 + h).mat("sand", (0.86, 0.72, 0.54), 0.95))
    else:
        for k in range(teeth):
            a = k * 2 * PI / teeth
            p.add(box(r * 0.42, r * 0.3, r * 0.42).rz(math.degrees(a)).at(x + math.sin(a) * r * 0.94, y - math.cos(a) * r * 0.94, 0.04 + h).mat("sand", wet, 0.95))


tower(p, -0.72, -0.02, 0.2, 0.5)
tower(p, 0.72, -0.02, 0.2, 0.5)
tower(p, 0, 0.06, 0.27, 0.72, 14, 8)
tower(p, -0.36, 0.12, 0.13, 0.66, 10, 5, True)
tower(p, 0.36, 0.12, 0.13, 0.66, 10, 5, True)
p.add(box(1.4, 0.2, 0.36, 0.02).at(0, 0, 0.05).mat("sand", wet, 0.95))
for k in range(7):
    p.add(box(0.1, 0.22, 0.08).at(-0.6 + k * 0.2, 0, 0.41).mat("sand", wet, 0.95))
p.add(upright([(-0.1, 0), (0.1, 0), (0.1, 0.16), (0.06, 0.23), (-0.06, 0.23), (-0.1, 0.16)], 0.03).at(0, -0.215, 0.06).mat("sand", (0.35, 0.27, 0.19), 0.95))
for x, z in ((-0.5, 0.2), (-0.3, 0.27), (0.3, 0.27), (0.5, 0.2)):
    for q in scallop(0.075, 5, 8, 2, 0.4, False)[:1]:
        p.add(q.at(x, -0.115, z + 0.02).mat("plain", "#ff9fb0", 0.4))
for q in scallop(0.12, 5, 10, 2, 0.4, False)[:1]:
    p.add(q.at(0, -0.23, 0.47).mat("plain", "#fff1ea", 0.35))
p.add(cyl(0.012, 0.36, 5).at(0, 0.06, 0.78).mat("plain", "#8a5a33", 0.8))
p.add(flag("none", 0.3, 0.18, 0.02, 4, 1).at(0.01, 0.06, 1.13).mat("fabric", "#ff4d3a", 0.8))

p = Prop("beach_bar", ao=0.8)
for s in (-1, 1):
    p.add(tube([(s * 1.08, 0, -0.05), (s * 1.02, 0.03, 1.4), (s * 1.1, -0.02, 2.6), (s * 1.0, 0.02, 3.5)], [0.13, 0.115, 0.1, 0.08], 8).mat("log", (1.15, 1.08, 0.98), 0.95))
    p.add(tube([(s * 1.05, 0, 2.3), (s * 1.22, 0.1, 2.7), (s * 1.2, 0.12, 2.95)], [0.055, 0.035, 0.015], 5).mat("log", (1.15, 1.08, 0.98), 0.95))
    for z in (3.08, 3.17, 1.08, 1.0):
        p.add(lathe([(0.115, 0), (0.145, 0.04), (0.115, 0.08)], 8, False).at(s * 1.05, 0, z).mat("rope", (0.98, 0.82, 0.55), 0.95))
p.add(tube([(-1.32, 0, 3.12), (-0.4, 0.03, 3.24), (0.5, -0.02, 3.2), (1.36, 0, 3.06)], [0.08, 0.11, 0.1, 0.06], 8).mat("log", (1.15, 1.08, 0.98), 0.95))
p.add(tube([(-1.2, 0, 1.03), (0, 0.02, 1.0), (1.2, 0, 1.05)], [0.075, 0.09, 0.07], 8).mat("log", (1.15, 1.08, 0.98), 0.95))
f = flag("flag_shell", 1.86, 1.98, 0.05, 10, 6, 0.6).at(-0.93, -0.02, 3.1)
# 四方を枠に留めた幕なので、真ん中だけが少しふくらむ (くぐる高さが変わって見えないように)
f.wind(lambda v: 0.10 * max(0, 1 - (v.x / 0.93) ** 2) * math.sin(PI * min(1, max(0, (3.1 - v.z) / 1.98))))
p.add(f)
for k in range(5):
    x = -0.8 + k * 0.4
    p.add(rope((x, -0.05, 0.98), (x, -0.05, 0.93), 0.008, 0, 1).mat("rope", (1, 0.9, 0.7), 0.9))
    for q in scallop(0.09, 5, 8, 2, 0.4, False)[:1]:
        p.add(q.at(x, -0.06, 0.93).mat("plain", ("#fff1ea", "#ff9fb0")[k % 2], 0.4))

# 立てかけて裏返した舟。へさきが上、船底がこちら
p = Prop("beach_wall", ao=1.0, fine=0.7)
b = Prop("_boat", ao=1)
REGISTRY.pop("_boat")
boat(b, 3.7, 1.95, 0.86, "#1f6fb2", "#fbf6ea", "#e8432e", 14)
b.add(tube([(0, 1.85, 0.0), (0, 0.4, -0.03), (0, -0.7, 0.03), (0, -1.45, 0.3), (0, -1.83, 0.72)], [0.045] * 5, 5).mat("plain", "#e8432e", 0.5))
from mathutils import Matrix
m = Matrix.Translation((0, -1.05, 1.84)) @ Matrix.Rotation(math.radians(-84), 4, "X")
b.cards = []
p.merge(b, m)
for s in (-1, 1):
    p.add(tube([(s * 0.75, 1.45, 0), (s * 0.45, -0.1, 2.5)], 0.06, 6).mat("log", (1.1, 1.02, 0.92), 0.95))
p.add(tube([(-0.7, 0.55, 1.45), (0.7, 0.55, 1.45)], 0.05, 6).mat("log", (1.1, 1.02, 0.92), 0.95))
p.add(blob(0.8, 8, 0.3, 1.5, 2, (1.1, 1.2, 0.5)).at(0, 0.6, 0.1).mat("sand", SAND, 0.95))
p.add(box(0.7, 0.5, 0.5, 0.02).at(-0.45, 0.9, 0).mat("hinoki", (0.9, 0.8, 0.66)), box(0.6, 0.55, 0.45, 0.02).at(0.4, 1.05, 0).mat("planks", (0.8, 0.7, 0.58)))
p.add(blob(0.42, 5, 0.25, 3, 2, (1.1, 0.8, 0.6)).at(-0.45, 0.85, 0.62).mat("rope", (0.28, 0.55, 0.52), 0.95))
p.add(tube([v * 1.1 for v in ring], 0.075, 7, False).at(0, -1.33, 1.2).mat("plain", "#ff5a36", 0.4).grade(lambda v: srgb("#fbf6ea") if abs(math.sin(2 * math.atan2(v.z - 1.2, v.x))) > 0.75 else srgb("#ff4a2a")))
for s in (-1, 1):
    p.add(tube([(s * 0.95, -0.62, 0), (s * 0.80, -0.5, 2.7)], 0.03, 5).mat("hinoki", (1.05, 0.92, 0.75)))
    p.add(box(0.17, 0.03, 0.55, 0.01).at(s * 0.80, -0.5, 2.6).mat("hinoki", (1.05, 0.92, 0.75)))

p = Prop("beach_mover", ao=0.4, ground=False)
R = 0.72
cols = ["#f0412e", "#fdfaf0", "#1f8fd6", "#fdfaf0", "#ffc21a", "#fdfaf0"]
for k in range(6):
    def seg(u, v, k=k):
        a, b = (k + u) * PI / 3, PI * (0.07 + 0.86 * v)
        return Vector((math.sin(b) * math.sin(a), -math.sin(b) * math.cos(a), -math.cos(b))) * R
    q = sheet(seg, 4, 10, w=0.75, h=2.2)
    q.sharp = 180
    p.add(fit_normals(q, seg(0.5, 0.5)).mat("plain", cols[k], 0.25))
for s in (-1, 1):
    p.add(lathe([(0, 1), (0.13, 0.985), (0.235, 0.955)][::-1] if s > 0 else [(0.235, -0.955), (0.13, -0.985), (0, -1)][::-1][::-1], 12, False).scale(R * 1.004).mat("plain", "#e8f4fb", 0.25))
for q in p.parts:
    q.ry(90).at(0, 0, 0)

# 砂丘の草 (葉の板だけ)
p = Prop("b_grass", ao=0.1)
p.cross("dune", 0, 0, -0.08, 1.15, 1.05, 3, 0.4, (1, 1, 1), 1.0, 0.75)

# 世界の境目に渡す敷石 (となりの世界の地面との継ぎ目をかくす)
p = Prop("beach_sill", ao=0.2, ground=False)
for k in range(12):
    p.add(box(0.93, 0.62, 0.30, 0.02).at((k - 5.5) * 0.95, 0, -0.27).mat(*("planks", (0.80, 0.70, 0.58), 0.9), turn=True))


# ===== 浜の名所と、海ぞいの暮らし ==============================================
CREAM, RED, SEA, SUN, MINT, CORAL, LILAC = "#fdf8ec", "#e8432e", "#2a8fc8", "#ffc83a", "#5cc9b0", "#ff8f78", "#b79be0"
WOOD = (1.08, 1.0, 0.90)


def roof2(x, y, z, w, d, rise, over, *mat, t=0.12, along="y"):
    """切妻の屋根の 2 枚の板。w = 流れの向きの幅、d = 棟の長さ、z = 軒の高さ。along = 棟の向き"""
    a = math.atan2(rise, w / 2)
    e = w / 2 + over
    out = []
    for s in (-1, 1):
        q = box(e / math.cos(a) + 0.04, d, t).ry(s * math.degrees(a)).at(s * e / 2, 0, rise - e / 2 * math.tan(a))
        out.append((q.rz(90) if along == "x" else q).at(x, y, z).mat(*mat))
    return out


def gable(x, y, z, w, d, rise, *mat):
    return upright([(-w / 2, 0), (w / 2, 0), (0, rise)], d).at(x, y, z).mat(*mat)


def post(x, y, z, h, r=0.06, n=7):
    return cyl(r, h, n, r * 0.9).at(x, y, z).mat("log", WOOD, 0.9)


def hoop(r, t, n=16, sides=5):
    """正面を向いた輪"""
    return tube([(math.sin(2 * PI * k / n) * r, 0, math.cos(2 * PI * k / n) * r) for k in range(n + 1)], t, sides, False)


def lifebuoy(x, y, z, r=0.32):
    q = hoop(r, r * 0.26, 16, 6).at(x, y, z)
    return q.mat("plain", CREAM, 0.4).grade(lambda v: srgb(CREAM) if abs(math.sin(2 * math.atan2(v.z - z, v.x - x))) > 0.72 else srgb("#ff4a2a"))


def board(h, c, c2, w=0.27):
    """立てたサーフボード。足もとが原点、正面が -Y"""
    out = [(w * math.sin(k / 14 * 2 * PI) * (1 - 0.22 * math.cos(k / 14 * 2 * PI)), h / 2 - h / 2 * math.cos(k / 14 * 2 * PI)) for k in range(14)]
    body = upright(out, 0.07).mat("plain", c, 0.22)
    stripe = upright([(-0.035, 0.12), (0.035, 0.12), (0.035, h - 0.12), (-0.035, h - 0.12)], 0.015).at(0, -0.04, 0).mat("plain", c2, 0.25)
    band = upright([(-w * 0.86, h * 0.60), (w * 0.86, h * 0.60), (w * 0.82, h * 0.72), (-w * 0.82, h * 0.72)], 0.015).at(0, -0.042, 0).mat("plain", c2, 0.25)
    return [body, stripe, band]


def gull(p, x, y, z, rot=0, k=1.0):
    """とまっているカモメ"""
    q = [ball(0.16, 9, 6).scale(0.8, 1.55, 0.85).rx(-14).at(0, 0, 0.27).mat("plain", "#ffffff", 0.6), ball(0.095, 8, 6).at(0, -0.21, 0.47).mat("plain", "#ffffff", 0.6),
         cyl(0.032, 0.12, 5, 0.006).rx(90).at(0, -0.29, 0.46).mat("plain", "#ffb02a", 0.5), box(0.2, 0.3, 0.05, 0.02).rx(-14).at(0, 0.12, 0.33).mat("plain", "#9fb0bd", 0.6)]
    q += [cyl(0.014, 0.16, 4).at(s * 0.05, 0, 0).mat("plain", "#ff9a2a", 0.6) for s in (-1, 1)]
    p.add(*[e.scale(k).rz(rot).at(x, y, z) for e in q])


def triflags(p, a, b, n, sag=0.5, size=0.34, cols=(RED, SUN, SEA, CREAM, MINT)):
    """三角の旗の列"""
    a, b = Vector(a), Vector(b)
    p.add(rope(a, b, 0.012, sag, 8, 3).mat("plain", CREAM, 0.7))
    along = (b - a).normalized()
    for k in range(n):
        t = (k + 0.5) / n
        c = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
        q = [c - along * size * 0.45, c + along * size * 0.45, c - Vector((0, 0, size * 1.15))]
        p.add(Part(q + q, [(0, 1, 2), (5, 4, 3)]).mat("fabric", cols[k % len(cols)], 0.85))


def rail_fence(p, pts, h=0.95, col=CREAM, each=1.6):
    """白い手すり。pts = 足もとの折れ線"""
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b)
        n = max(1, round((b - a).length / each))
        for k in range(n + 1):
            c = a.lerp(b, k / n)
            p.add(box(0.08, 0.08, h).at(*c).mat("stucco", col, 0.7))
        for z in (h * 0.52, h):
            p.add(tube([a + Vector((0, 0, z)), b + Vector((0, 0, z))], 0.035, 4).mat("plain", col, 0.6))


# --- 灯台の岬 -------------------------------------------------------------------
def crag(parts, voxel, faces, seed, amp=0.35, freq=0.55, top=(0.62, 0.70, 0.40), green=99.0, dark=0.25):
    """塊をとかし合わせた、大きな岩。下は波にぬれて暗く、上は草"""
    m = meld(parts, voxel, 2, faces)
    off = Vector((seed * 5.3, seed * 2.1, seed * 3.7))
    m.warp(lambda v: v + v.normalized() * (noise.fractal(v * freq + off, 0.9, 2.1, 4) * amp))
    m.sharp = 80

    def tone(v):
        k = 0.98 + 0.2 * noise.noise(v * 0.5 + off)
        if v.z < dark:
            return (0.46, 0.48, 0.44)
        if v.z > green + 0.8 * noise.noise(v * 0.6 + off):
            return tuple(c * k for c in top)
        return tuple(c * k for c in (1.0, 0.95, 0.86))
    return m.mat("rock", (0.9, 0.88, 0.82), 0.92).grade(tone)


p = Prop("b_cape", ao=2.4, ground=False)
p.add(crag([blob(6.4, 21, 0.22, 1.1, 3, (1.15, 1.0, 0.62)).at(0, 0, 0.0), blob(4.4, 22, 0.3, 1.2, 3, (1.0, 1.1, 0.62)).at(6.5, 1.5, -0.6), blob(3.0, 23, 0.3, 1.3, 2, (1.1, 0.9, 0.6)).at(-6.0, -1.6, -0.7), box(9.6, 8.6, 5.0).at(0.4, 0, -1.6)], 0.42, 2100, 2, 0.42, 0.6, green=3.0, dark=0.15))
for x, y, r in ((-8.2, -4.4, 1.0), (-4.4, -7.2, 1.3), (3.2, -7.6, 1.5), (9.8, -4.6, 1.2), (-8.0, 3.6, 1.1)):
    p.add(blob(r, int(x * 3 + 40), 0.4, 1.3, 2, (1.2, 1, 0.75)).at(x, y, -0.3).mat("rock", (0.66, 0.66, 0.62), 0.9))

p = Prop("b_lighthouse", ao=2.0, fine=0)
prof = [(2.15, 0), (2.15, 0.5), (1.95, 0.6)]
p.add(lathe(prof, 20).mat("granite", (0.95, 0.94, 0.9), 0.85))
rad = lambda z: 1.75 - 0.62 * (z / 12.4) ** 0.85
for k in range(6):  # 白と赤の段
    z0, z1 = 0.6 + k * 2.0, 0.6 + (k + 1) * 2.0
    p.add(lathe([(rad(z0), z0), (rad((z0 + z1) / 2), (z0 + z1) / 2), (rad(z1), z1)], 16, False).mat("stucco", CREAM if k % 2 == 0 else RED, 0.7))
for z, a in ((4.0, 0), (7.6, -55), (10.6, 30)):
    r_ = rad(z)
    p.add(box(0.5, 0.16, 0.85, 0.05).at(0, -r_ + 0.0, z).rz(a).mat("plain", "#ffffff", 0.5), box(0.34, 0.18, 0.66).at(0, -r_ - 0.01, z + 0.09).rz(a).mat("plain", "#ffdf94", 0.3, 0, 0.6))
p.add(box(1.05, 0.4, 2.1, 0.05).at(0, -1.62, 0.55).mat("plain", "#ffffff", 0.5), box(0.8, 0.42, 1.85, 0.03).at(0, -1.64, 0.55).mat("stucco", SEA, 0.6))
p.add(lathe([(rad(12.6), 12.5), (1.85, 13.0), (1.85, 13.2)], 16).mat("stucco", CREAM, 0.7))
p.add(tube([(math.sin(k * PI / 10) * 1.76, math.cos(k * PI / 10) * 1.76, 14.1) for k in range(21)], 0.05, 5, False).mat("plain", CREAM, 0.5), tube([(math.sin(k * PI / 10) * 1.76, math.cos(k * PI / 10) * 1.76, 13.65) for k in range(21)], 0.035, 4, False).mat("plain", CREAM, 0.5))
for k in range(12):
    a = k * PI / 6
    p.add(box(0.06, 0.06, 0.95).at(math.sin(a) * 1.76, math.cos(a) * 1.76, 13.15).mat("plain", CREAM, 0.5))
p.add(cyl(1.0, 0.5, 16).at(0, 0, 13.2).mat("stucco", RED, 0.6), cyl(0.92, 1.7, 12).at(0, 0, 13.7).mat("plain", "#fff1c0", 0.12, 0, 0.75))
for k in range(8):
    a = k * PI / 4
    p.add(box(0.07, 0.07, 1.7).at(math.sin(a) * 0.95, math.cos(a) * 0.95, 13.7).mat("plain", RED, 0.4))
dome = lathe([(1.28, 15.35), (1.22, 15.5), (0.95, 16.0), (0.5, 16.4), (0.14, 16.6), (0.12, 16.9)], 16).mat("plain", RED, 0.35, 0.1)
p.add(dome, ball(0.2, 8, 6).at(0, 0, 17.0).mat("plain", SUN, 0.3, 0.4), cyl(0.025, 1.2, 5).at(0, 0, 17.1).mat("plain", "#6d757a", 0.4))
p.glow((0, -1.0, 14.5), "#ffe9a8", 3.0)
# 灯台守の家
p.add(box(4.4, 3.6, 2.5).at(4.0, 0.4, 0).mat("stucco", CREAM, 0.8), box(4.7, 3.9, 0.35).at(4.0, 0.4, 0).mat("granite", (0.9, 0.89, 0.85), 0.85))
p.add(*roof2(4.0, 0.4, 2.5, 3.6, 5.1, 1.35, 0.4, "tiles", (1.0, 0.42, 0.30), 0.7, along="x"))
for s in (-1, 1):
    p.add(gable(0, 0, 0, 3.6, 0.1, 1.35, "stucco", CREAM, 0.8).rz(90).at(4.0 + s * 2.14, 0.4, 2.5))
p.add(box(0.6, 0.6, 1.5).at(5.2, 1.2, 3.1).mat("brick", (1, 0.8, 0.7), 0.85))
for x in (2.9, 5.1):
    p.add(box(1.0, 0.12, 1.1, 0.03).at(x, -1.42, 0.95).mat("plain", "#ffffff", 0.5), box(0.8, 0.14, 0.9).at(x, -1.43, 1.05).mat("plain", "#7fb6cf", 0.12, 0.1))
    for s in (-1, 1):
        p.add(box(0.3, 0.08, 1.12).at(x + s * 0.68, -1.44, 0.94).mat("stucco", SEA, 0.6))
p.add(box(0.8, 0.14, 1.75, 0.03).at(4.0, -1.42, 0.35).mat("stucco", RED, 0.6))
rail_fence(p, [(-3.4, 2.4, 0), (-3.4, -3.3, 0), (6.8, -3.3, 0), (6.8, 2.4, 0)], 0.95, CREAM, 1.7)

p = Prop("b_steps", ao=1.0, ground=False, fine=2.0)  # 浜から岬へ上がる、木の階段と橋
for k in range(16):
    p.add(box(1.5, 0.36, 0.1).at(0, -2.9 + k * 0.4, 0.5 + k * 0.2).mat("hinoki", (1.0, 0.98, 0.93), 0.9))
for s in (-1, 1):
    p.add(tube([(s * 0.8, -3.1, 0.36), (s * 0.8, 3.2, 3.5)], 0.09, 5).mat("log", WOOD, 0.9), tube([(s * 0.8, -3.0, 1.4), (s * 0.8, 3.2, 4.5)], 0.045, 5).mat("plain", CREAM, 0.6))
    for k in range(5):
        y = -2.9 + k * 1.5
        p.add(cyl(0.07, 2.6 + 0.0 * k, 6).at(s * 0.8, y, -1.1 + k * 0.75).mat("log", WOOD, 0.9))

# --- 漁港 -----------------------------------------------------------------------
p = Prop("b_quay", ao=1.0, ground=False, fine=0)  # コンクリートの岸壁。長手が X、30 m
p.add(box(30, 5.0, 3.0).at(0, 0, -2.0).mat("concrete", (0.93, 0.92, 0.88), 0.9), box(30.1, 0.5, 0.24, 0.04).at(0, -2.4, 1.0).mat("concrete", (1.0, 0.99, 0.95), 0.85))
for k in range(12):  # 黄色と黒の、ふちどり
    p.add(box(1.25, 0.52, 0.25).at(-13.75 + k * 2.5, -2.4, 1.0).mat("plain", SUN, 0.6))
for k in range(8):
    x = -13 + k * 3.7
    p.add(hoop(0.42, 0.17, 9, 4).at(x, -2.62, 0.25).mat("plain", "#26282c", 0.9))
    if k % 2:
        p.add(lathe([(0.2, 0), (0.15, 0.1), (0.15, 0.34), (0.26, 0.42), (0.2, 0.52)], 10).at(x + 1.4, -1.6, 1.0).mat("plain", "#4b5560", 0.5, 0.4))
for k in range(9):  # 波をやわらげる石
    p.add(blob(0.95, k + 60, 0.35, 1.3, 1, (1.2, 1, 0.9)).at(-12 + k * 3.1, 3.1 + 0.5 * (k % 2), -0.1).mat("rock", (0.8, 0.8, 0.77), 0.9))
p.add(lathe([(0.75, 1.0), (0.75, 1.5), (0.5, 1.7), (0.42, 4.6), (0.7, 4.8), (0.7, 4.95)], 14).at(13.4, 0.6, 0).mat("stucco", RED, 0.6), lathe([(0.47, 2.7), (0.45, 3.7)], 14, False).at(13.4, 0.6, 0).mat("stucco", CREAM, 0.6), cyl(0.34, 0.8, 10).at(13.4, 0.6, 4.95).mat("plain", "#c8ffd0", 0.15, 0, 0.7), lathe([(0.5, 5.75), (0, 6.3)], 12).at(13.4, 0.6, 0).mat("plain", RED, 0.4))


def ship(name, side, trim, house, word, flagc):
    """漁船。へさきが -Y、水面が z = 0"""
    p = Prop(name, ao=1.4, ground=False, fine=0)
    L, W, D = 9.0, 2.9, 1.75
    p.add(fit_normals(hull(L, W, D, 0, -1, 1, 14, 8), (0, 0, -1)).at(0, 0, -0.5).mat("plain", side, 0.35).grade(lambda v: srgb("#a8392c") if v.z < 0.08 else srgb(side) if v.z < 0.72 else srgb(trim)))
    e = hull(L, W, D, 0, -1, 1, 14, 1)
    rim = [v + Vector((0, 0, -0.5)) for v in e.v[:15]] + [v + Vector((0, 0, -0.5)) for v in e.v[15:30]][::-1][1:]
    p.add(tube(rim, 0.07, 5).mat("plain", trim, 0.5))
    deck = [(v.x * 0.94, v.y * 0.97) for v in rim]
    p.add(fit_normals(Part([(x, y, 0.72 + max(0, -y - 1.0) * 0.10) for x, y in deck], [tuple(range(len(deck)))]), (0, 0, 1)).mat("hinoki", (1.0, 0.98, 0.93), 0.8))
    p.add(fit_normals(Part([(-1.18, 4.48, -0.35), (1.18, 4.48, -0.35), (1.18, 4.48, 1.2), (-1.18, 4.48, 1.2)], [(0, 1, 2, 3)]), (0, 1, 0)).mat("plain", side, 0.4))
    # 操舵室
    p.add(box(1.8, 2.3, 1.9, 0.08).at(0, 1.4, 0.7).mat("plain", house, 0.45), box(2.1, 2.8, 0.14, 0.04).at(0, 1.3, 2.6).mat("plain", trim, 0.45))
    p.add(box(1.55, 0.06, 0.75, 0.02).at(0, 0.24, 1.65).mat("plain", "#23465a", 0.08))
    for s in (-1, 1):
        p.add(box(0.06, 1.7, 0.7, 0.02).at(s * 0.89, 1.3, 1.65).mat("plain", "#23465a", 0.08), lifebuoy(0, 0, 0, 0.27).rz(90 * s).at(s * 0.98, 1.7, 1.22))
    # マストと、魚をよぶ電球のならび
    p.add(cyl(0.07, 3.6, 7).at(0, 1.9, 2.7).mat("plain", "#f4f4ee", 0.4), cyl(0.06, 3.4, 7).at(0, -3.0, 0.9).mat("plain", "#f4f4ee", 0.4))
    p.add(tube([(0, 1.9, 5.2), (0, -3.0, 4.2)], 0.025, 4).mat("plain", "#5a646a", 0.6))
    for k in range(6):
        y = 1.3 - k * 0.72
        z = 5.08 - k * 0.147
        p.add(cyl(0.03, 0.2, 5).at(0, y, z - 0.2).mat("plain", "#5a646a", 0.6), ball(0.17, 7, 5).at(0, y, z - 0.35).mat("plain", "#fff7d6", 0.1, 0, 0.6))
    p.add(tube([(0, 1.9, 4.3), (0, 4.2, 5.4)], 0.05, 5).mat("plain", "#f4f4ee", 0.4))
    f = flag("none", 1.9, 1.25, 0.09, 8, 3).at(0.06, 1.9, 6.2).mat("fabric", flagc, 0.85)
    p.add(f, text(word, 0.72, 0.03, "#ffffff", 0.1).at(1.0, 1.86, 5.15))
    # 網と浮き玉
    p.add(blob(0.62, 7, 0.22, 2.4, 2, (1.2, 1.1, 0.55)).at(0.05, -1.3, 0.85).mat("rope", (0.25, 0.62, 0.55), 0.95))
    for k in range(5):
        p.add(ball(0.13, 6, 4).at(-0.45 + k * 0.23, -1.95 + 0.1 * (k % 2), 0.98).mat("plain", ("#ff7a2a", SUN)[k % 2], 0.4))
    for k in range(3):
        for s in (-1, 1):
            p.add(hoop(0.25, 0.1, 8, 4).rz(90).at(s * 1.42, 2.9 - k * 1.7, 0.45).mat("plain", "#2a2c30", 0.9))


ship("b_ship1", "#2f7fc0", CREAM, "#ffffff", "大漁", RED)

p = Prop("b_market", ao=2.0, fine=0)  # 魚市場。柱と大屋根、台の上の魚の箱
W, D = 10.0, 6.0
p.add(box(W + 0.6, D + 0.4, 0.22).mat("concrete", (0.96, 0.95, 0.92), 0.85), box(W, 0.14, 3.6).at(0, D / 2 - 0.2, 0.2).mat("corrugated", (0.72, 0.88, 0.94), 0.6))
for x in (-W / 2 + 0.15, -W / 6, W / 6, W / 2 - 0.15):
    p.add(box(0.24, 0.24, 3.6).at(x, -D / 2 + 0.2, 0.2).mat("plain", CREAM, 0.6), box(0.28, 0.28, 0.7).at(x, -D / 2 + 0.2, 0.2).mat("plain", SEA, 0.6))
for s in (-1, 1):
    p.add(box(0.14, D - 2.0, 3.6).at(s * (W / 2 - 0.1), 0.9, 0.2).mat("corrugated", (0.72, 0.88, 0.94), 0.6))
p.add(*roof2(0, 0, 3.75, D, W + 1.2, 1.5, 0.6, "corrugated", (0.36, 0.66, 0.80), 0.5, along="x"))
for s in (-1, 1):
    p.add(gable(0, 0, 0, D, 0.12, 1.5, "corrugated", (0.72, 0.88, 0.94), 0.6).rz(90).at(s * (W / 2 - 0.1), 0, 3.75))
p.add(box(6.2, 0.16, 1.0, 0.04).at(0, -D / 2 - 0.82, 2.9).mat("stucco", CREAM, 0.7), text("うみの あさいち", 0.62, 0.05, "#1f5f9a", 0.1).at(0, -D / 2 - 0.93, 3.09))
rf = random.Random(17)
for row_, (y, z) in enumerate(((-1.9, 0.75), (-0.5, 1.0))):
    p.add(box(W - 1.6, 1.1, 0.1).at(0, y, z - 0.1).mat("hinoki", (1.0, 0.98, 0.93), 0.8))
    for x in (-3.9, 0, 3.9):
        p.add(box(0.12, 0.9, z - 0.3).at(x, y, 0.2).mat("hinoki", (0.9, 0.8, 0.68), 0.8))
    for k in range(6):
        x = -3.6 + k * 1.44
        p.add(box(1.2, 0.8, 0.2).at(x, y, z).mat("plain", ("#4aa3d8", "#f3f4ee")[(k + row_) % 2], 0.6), box(1.08, 0.7, 0.03).at(x, y, z + 0.19).mat("plain", "#eaf7ff", 0.3))
        kind = (k * 2 + row_) % 4
        for m in range(3):
            c = ("#ff7a66", "#8fb2c8", "#ffb04a", "#c9d6de")[kind]
            if kind == 2:
                p.add(ball(0.16, 6, 4).scale(1, 1, 0.6).at(x - 0.24 + m * 0.24, y + rf.uniform(-0.12, 0.12), z + 0.27).mat("plain", "#ffb04a", 0.5))
            else:
                p.add(ball(0.11, 6, 4).scale(0.9, 2.5, 0.7).at(x - 0.26 + m * 0.26, y - 0.02, z + 0.27).mat("plain", c, 0.25, 0.1), Part([(x - 0.35 + m * 0.26, y + 0.36, z + 0.29), (x - 0.17 + m * 0.26, y + 0.36, z + 0.29), (x - 0.26 + m * 0.26, y + 0.2, z + 0.29)], [(0, 1, 2)]).mat("plain", c, 0.3))
for x in (-3.4, 0, 3.4):
    p.add(cyl(0.012, 0.7, 4).at(x, -1.2, 3.35).mat("plain", "#3a3f44", 0.6), lathe([(0.3, 3.1), (0.08, 3.35)], 10, False).at(x, -1.2, 0).mat("plain", RED, 0.5), ball(0.11, 8, 6).at(x, -1.2, 3.12).mat("plain", "#fff2c4", 0.2, 0, 1.0))
    p.light((x, -1.4, 2.9), "#ffe0a8", 2.6)
p.add(box(1.5, 0.9, 1.0, 0.04).at(3.6, 1.6, 0.2).mat("plain", "#dfe8ea", 0.5), blob(0.5, 3, 0.2, 2, 2, (1.2, 0.8, 0.5)).at(3.6, 1.6, 1.2).mat("snow", (0.92, 0.98, 1.0), 0.4))

p = Prop("b_dryrack", ao=0.9, fine=0)  # いかと魚の一夜干し
for s in (-1, 1):
    for y in (-0.45, 0.45):
        p.add(tube([(s * 1.7, y, 0), (s * 1.7, 0, 2.1)], 0.05, 5).mat("log", WOOD, 0.9))
for z, y in ((2.05, 0), (1.35, -0.18)):
    p.add(tube([(-1.95, y, z), (1.95, y, z)], 0.035, 5).mat("log", WOOD, 0.9))
    for k in range(7):
        x = -1.5 + k * 0.5
        q = [(-0.13, -0.18), (0, 0), (0.13, -0.18), (0.10, -0.42), (0.05, -0.62), (-0.05, -0.62), (-0.10, -0.42)] if z > 1.5 else [(-0.07, -0.5), (0, -0.38), (-0.09, -0.2), (0, -0.02), (0.09, -0.2), (0.0, -0.38), (0.07, -0.5)]
        q = [(-0.13, -0.18), (-0.10, -0.42), (-0.05, -0.62), (0.05, -0.62), (0.10, -0.42), (0.13, -0.18), (0, 0)] if z > 1.5 else [(-0.09, -0.2), (-0.03, -0.38), (-0.08, -0.52), (0.08, -0.52), (0.03, -0.38), (0.09, -0.2), (0, -0.02)]
        p.add(upright(q, 0.03).at(x, y, z - 0.02).mat("plain", "#fbe3d4" if z > 1.5 else "#9ab6c6", 0.5).wind(lambda v, z=z: max(0, z - v.z) * 0.16))

p = Prop("b_nets", ao=0.8, fine=0)  # 網の山と浮き玉、つんだ箱
p.add(blob(0.9, 9, 0.22, 2.2, 2, (1.25, 0.9, 0.55)).at(-0.5, 0, 0.2).mat("rope", (0.22, 0.58, 0.55), 0.95), blob(0.6, 19, 0.25, 2.2, 2, (1.1, 1.0, 0.6)).at(0.6, 0.35, 0.18).mat("rope", (0.95, 0.52, 0.26), 0.95))
for k in range(9):
    a = k * 0.75
    p.add(ball(0.17 + 0.03 * (k % 3), 7, 5).at(-0.5 + math.cos(a) * 1.0, -0.1 + math.sin(a) * 0.7, 0.25 + 0.3 * (k % 2)).mat("plain", ("#ff7a2a", SUN, "#58c4d8")[k % 3], 0.35))
for x, z, c in ((1.65, 0, SEA), (1.65, 0.42, CREAM), (1.6, 0.84, SEA), (2.5, 0, CORAL), (2.45, 0.42, SUN)):
    p.add(box(0.8, 0.6, 0.38, 0.03).at(x, 0, z).mat("plain", c, 0.55), box(0.68, 0.48, 0.02).at(x, 0, z + 0.375).mat("plain", "#dff2fa", 0.4))

p = Prop("b_crane", ao=1.4, ground=False, fine=2.5)  # 船から荷をあげる、小さなクレーン
p.add(box(1.8, 1.8, 0.6, 0.05).mat("concrete", (0.95, 0.94, 0.9)), cyl(0.32, 4.2, 12).at(0, 0, 0.6).mat("plain", SUN, 0.45), box(1.2, 1.5, 1.2, 0.08).at(0, 0.3, 4.5).mat("plain", SUN, 0.45), box(1.22, 0.7, 0.6).at(0, -0.12, 4.9).mat("plain", "#24465a", 0.1))
p.add(tube([(0, -0.4, 5.3), (0, -5.8, 8.4)], [0.24, 0.12], 5).mat("plain", SUN, 0.45), tube([(0, 0.6, 5.7), (0, 0.4, 7.2), (0, -5.6, 8.5)], 0.035, 4).mat("plain", "#4b5560", 0.5), tube([(0, -5.8, 8.4), (0, -5.8, 4.4)], 0.03, 4).mat("plain", "#4b5560", 0.5))
p.add(box(1.3, 1.3, 0.14).at(0, -5.8, 3.0).mat("hinoki", (0.95, 0.85, 0.7)), box(0.9, 0.9, 0.6, 0.03).at(0, -5.8, 3.14).mat("plain", SEA, 0.5))
for s in (-1, 1):
    p.add(tube([(s * 0.6, -5.8, 3.1), (0, -5.8, 4.4)], 0.02, 4).mat("plain", "#4b5560", 0.5))

# --- 色とりどりの小屋の並びと、サーフ店 -----------------------------------------------
CABIN = ((CORAL, CREAM), (SEA, CREAM), (SUN, CREAM), (MINT, CREAM), (LILAC, CREAM))
p = Prop("b_cabins", ao=1.4, fine=0)  # しま模様の更衣小屋。5 つで 12 m
for i, (c, c2) in enumerate(CABIN):
    x = -4.8 + i * 2.4
    hh = 2.35 + 0.18 * (i % 2)
    for dx in (-0.8, 0.8):
        for y in (-0.7, 1.1):
            p.add(box(0.12, 0.12, 0.42).at(x + dx, y, -0.02).mat("log", WOOD, 0.9))
    p.add(box(2.02, 2.9, 0.1).at(x, -0.05, 0.38).mat("hinoki", (1.0, 0.98, 0.93), 0.85), box(1.84, 1.9, hh).at(x, 0.35, 0.48).mat("stucco", c, 0.65))
    n = 8
    for k in range(0, n, 2):
        p.add(Part([(-0.115, 0, 0), (0.115, 0, 0), (0.115, 0, hh), (-0.115, 0, hh)], [(0, 1, 2, 3)]).at(x - 0.92 + (k + 0.5) * 1.84 / n, -0.625, 0.48).mat("plain", c2, 0.6))
    p.add(gable(x, 0.35, 0.48 + hh, 1.84, 1.9, 0.75, "stucco", c2, 0.65))
    p.add(*roof2(x, 0.25, 0.48 + hh, 1.84, 2.5, 0.75, 0.2, "stucco", c, 0.6, t=0.09))
    p.add(box(0.86, 0.06, 1.85, 0.03).at(x, -0.65, 0.5).mat("stucco", c2, 0.6), box(0.7, 0.05, 1.6, 0.02).at(x, -0.69, 0.6).mat("plain", c, 0.5), ball(0.05, 7, 5).at(x + 0.26, -0.74, 1.35).mat("plain", SUN, 0.3, 0.6))
    p.add(hoop(0.17, 0.045, 12, 5).at(x, -0.63, 0.48 + hh + 0.27).mat("plain", c, 0.5))
    for k in range(2):
        p.add(box(1.0, 0.26, 0.08).at(x, -1.65 - k * 0.26, 0.24 - k * 0.15).mat("hinoki", (1.0, 0.98, 0.93), 0.85))
    for s in (-1, 1):
        p.add(box(0.06, 0.06, 0.8).at(x + s * 0.95, -1.42, 0.46).mat("plain", CREAM, 0.6))
    p.add(tube([(x + 0.95, -1.42, 1.22), (x + 0.95, -0.6, 1.22)], 0.03, 4).mat("plain", CREAM, 0.6), tube([(x - 0.95, -1.42, 1.22), (x - 0.95, -0.6, 1.22)], 0.03, 4).mat("plain", CREAM, 0.6))
triflags(p, (-5.9, -1.0, 3.7), (5.9, -1.0, 3.7), 22, 0.35)

p = Prop("b_surfshop", ao=1.8, fine=5.0)  # サーフボードの店。大きな板の看板
W, D, H = 7.4, 5.0, 3.0
p.add(box(W + 0.8, D + 2.6, 0.32).at(0, -0.9, 0).mat("hinoki", (0.92, 0.82, 0.68), 0.85), box(W, 0.14, H).at(0, D / 2, 0.32).mat("stucco", (0.42, 0.78, 0.80), 0.7))
for s in (-1, 1):
    p.add(box(0.14, D, H).at(s * W / 2, 0, 0.32).mat("stucco", (0.42, 0.78, 0.80), 0.7))
p.add(box(W * 0.36, 0.14, H).at(-W * 0.32, -D / 2, 0.32).mat("stucco", (0.42, 0.78, 0.80), 0.7), box(1.5, 0.06, 1.3, 0.02).at(-W * 0.32, -D / 2 - 0.08, 1.35).mat("plain", "#ffffff", 0.5), box(1.3, 0.08, 1.1).at(-W * 0.32, -D / 2 - 0.09, 1.45).mat("plain", "#bfeaf2", 0.1, 0, 0.12))
p.add(box(W, 0.2, 0.5).at(0, -D / 2, H - 0.18).mat("stucco", (0.42, 0.78, 0.80), 0.7), box(W * 0.62, 0.05, H).at(W * 0.18, D / 2 - 0.1, 0.32).mat("plain", "#ffe6ba", 0.8, 0, 0.18))
p.add(*roof2(0, -0.5, 0.32 + H, D, W + 1.2, 1.35, 0.9, "thatch", (1.0, 0.88, 0.66), 1.0, along="x", t=0.2))
for s in (-1, 1):
    p.add(gable(0, 0, 0, D, 0.12, 1.35, "stucco", (0.42, 0.78, 0.80), 0.7).rz(90).at(s * W / 2, 0, 0.32 + H))
    p.add(post(s * (W / 2 + 0.1), -D / 2 - 1.5, 0.3, 2.5, 0.09))
p.add(tube([(-W / 2 - 0.4, -D / 2 - 1.5, 2.8), (W / 2 + 0.4, -D / 2 - 1.5, 2.8)], 0.08, 6).mat("log", WOOD, 0.9))
sg = [(math.sin(k / 18 * 2 * PI) * 0.62, 2.7 * math.cos(k / 18 * 2 * PI)) for k in range(18)][::-1]
p.add(upright([(z, x) for x, z in sg][::-1], 0.14, 0.03).at(0, -D / 2 - 1.62, 3.45).mat("plain", CORAL, 0.35), text("SURF SHOP", 0.56, 0.04, "#ffffff", 0.15).at(0, -D / 2 - 1.72, 3.2))
for k, (c, c2) in enumerate(((SUN, RED), (CREAM, SEA), (CORAL, CREAM), (MINT, CREAM), (SEA, SUN))):  # 店の中と、のきさきの板
    p.add(*[q.rx(-8).at(-0.1 + k * 0.72, D / 2 - 0.6, 0.35) for q in board(2.3, c, c2, 0.26)])
for k, (c, c2) in enumerate(((RED, CREAM), (MINT, "#ffffff"), (CREAM, CORAL))):
    p.add(*[q.rx(-9).at(-3.3 + k * 0.7, -D / 2 - 0.42, 0.32) for q in board(2.2 - 0.1 * k, c, c2, 0.25)])
p.add(box(2.6, 0.7, 1.0, 0.03).at(1.4, -0.8, 0.32).mat("bamboo", (1, 1, 1), 0.7), box(2.8, 0.85, 0.08).at(1.4, -0.8, 1.32).mat("hinoki", (1.0, 0.98, 0.93), 0.6))
for k in range(4):  # うきわ
    p.add(hoop(0.34, 0.12, 14, 6).at(0.6 + k * 0.78, -D / 2 - 0.35, 2.35).mat("plain", (SUN, CORAL, SEA, MINT)[k], 0.3))
p.light((1.2, -0.8, 2.6), "#ffe2b0", 3.6)

p = Prop("b_van", ao=1.2, fine=0)  # 板をのせた、まるい旅の車。前が -Y
p.add(box(1.9, 4.3, 0.85, 0.16, 2).at(0, 0, 0.38).mat("plain", MINT, 0.3), box(1.82, 4.1, 0.95, 0.22, 2).at(0, 0.06, 1.1).mat("plain", CREAM, 0.3), box(1.94, 4.32, 0.07).at(0, 0, 1.14).mat("plain", "#ffffff", 0.3))
p.add(box(1.5, 0.05, 0.58, 0.02).at(0, -2.0, 1.3).mat("plain", "#294b5c", 0.06), box(1.5, 0.05, 0.5, 0.02).at(0, 2.12, 1.32).mat("plain", "#294b5c", 0.06))
for s in (-1, 1):
    for k in range(4):
        p.add(box(0.05, 0.78, 0.55, 0.02).at(s * 0.905, -1.35 + k * 0.92, 1.32).mat("plain", "#294b5c", 0.06))
    for y in (-1.35, 1.35):
        p.add(*[q.at(s * 0.84, y, 0) for q in wheel(0.36, 0.24, "#ffffff")])
    p.add(cyl(0.16, 0.06, 14).rx(90).at(s * 0.62, -2.13, 0.9).mat("plain", "#fff6d8", 0.15, 0, 0.4), box(0.3, 0.07, 0.13, 0.02).at(s * 0.66, -2.16, 0.58).mat("plain", "#ff9a2a", 0.3))
p.add(cyl(0.24, 0.05, 18).rx(90).at(0, -2.14, 0.86).mat("plain", CREAM, 0.3), box(1.96, 0.16, 0.18, 0.04).at(0, -2.18, 0.36).mat("plain", "#eef2f2", 0.2, 0.5))
for y in (-1.1, 1.1):
    p.add(box(1.7, 0.07, 0.07).at(0, y, 2.12).mat("plain", "#6a7378", 0.4, 0.4))
for k, (c, c2) in enumerate(((SUN, RED), (CORAL, CREAM))):
    p.add(*[q.at(0, 0, -1.3).rx(90).at(-0.4 + k * 0.8, 0, 2.24 + 0.02 * k) for q in board(2.6, c, c2, 0.29)])

p = Prop("b_boards", ao=0.8, fine=0)  # 砂にさした板の列
for k, (c, c2, h, a) in enumerate(((CORAL, CREAM, 2.2, -5), (SUN, SEA, 2.45, 3), (CREAM, RED, 2.1, -2), (SEA, CREAM, 2.35, 6))):
    p.add(*[q.ry(a).at(-1.35 + k * 0.9, 0, -0.16) for q in board(h, c, c2, 0.28)])

p = Prop("b_icestand", ao=1.0, fine=0)  # アイスの屋台。大きなソフトクリーム
p.add(box(2.6, 1.6, 1.05, 0.04).at(0, 0, 0.3).mat("stucco", "#ffd3dc", 0.6), box(2.8, 1.8, 0.08).at(0, 0, 1.35).mat("plain", CREAM, 0.4))
for k in range(5):
    p.add(box(0.26, 0.04, 1.05).at(-1.04 + k * 0.52, -0.81, 0.3).mat("plain", CREAM, 0.5))
for s in (-1, 1):
    for y in (-0.8, 0.8):
        p.add(cyl(0.035, 1.35, 6).at(s * 1.28, y, 1.4).mat("plain", CREAM, 0.4))
    p.add(*[q.at(s * 0.95, 0.2, 0) for q in wheel(0.38, 0.12, "#ffffff")])
for k in range(8):
    p.add(box(0.375, 2.2, 0.07).rx(0).at(-1.31 + k * 0.375, 0, 2.75).mat("fabric", (RED, CREAM)[k % 2], 0.8), box(0.375, 0.05, 0.28).at(-1.31 + k * 0.375, -1.1, 2.5).mat("fabric", (RED, CREAM)[k % 2], 0.8))
p.add(lathe([(0.04, 2.8), (0.36, 3.65)], 12).mat("plain", "#e8a85c", 0.6), *[lathe([(0.0, 0), (r_, 0.02), (r_ * 1.05, 0.16), (r_ * 0.7, 0.3)], 12).at(0, 0, z).mat("plain", "#fff6e8", 0.4) for z, r_ in ((3.6, 0.42), (3.84, 0.33), (4.06, 0.23))], cyl(0.14, 0.3, 9, 0.01).at(0, 0, 4.26).mat("plain", "#fff6e8", 0.4))
for k, c in enumerate(("#ff9fb5", "#a8e6c8", "#fff0c0", "#b89ae0", "#8a5a3a")):
    p.add(cyl(0.17, 0.12, 10).at(-0.85 + k * 0.42, -0.2, 1.42).mat("plain", "#dfe6e8", 0.3, 0.4), ball(0.16, 9, 6).at(-0.85 + k * 0.42, -0.2, 1.54).mat("plain", c, 0.5))
p.add(box(1.7, 0.06, 0.44, 0.02).at(0, -1.16, 2.86).mat("plain", "#ffffff", 0.5), text("アイス", 0.34, 0.03, RED, 0.1).at(0, -1.2, 2.9))

p = Prop("b_walk", ao=0.5, fine=0)  # 板の遊歩道 (6 m)
for k in range(20):
    p.add(box(1.7, 0.27, 0.07).at(0, -2.85 + k * 0.3, 0.06).mat("hinoki", (1.0, 0.98, 0.93), 0.9))

# --- 岩のトンネル ----------------------------------------------------------------
# 道の上は 6 m あける。海の側は柱だけなので、くぐりながら海が見える
p = Prop("b_arch", ao=2.6, ground=False)
lump = lambda r, s, sq, x, y, z: blob(r, s, 0.22, 1.1, 3, sq).at(x, y, z)
m = crag([lump(4.6, 31, (0.9, 1.7, 1.25), -10.0, 0.5, 2.2), lump(3.2, 32, (0.75, 1.5, 1.6), -7.8, -1.0, 4.4), lump(3.0, 37, (0.9, 1.4, 1.3), -7.4, 2.4, 6.0),
          lump(2.1, 33, (0.95, 0.95, 2.4), 8.0, -4.6, 3.4), lump(2.2, 34, (0.95, 1.0, 2.3), 8.6, 4.2, 3.2), lump(1.6, 38, (0.9, 0.9, 2.6), 13.6, 0.2, 2.6),
          lump(2.7, 35, (1.25, 2.1, 0.8), -5.4, 0, 9.0), lump(2.4, 36, (1.3, 2.2, 0.72), -2.2, 0.4, 10.5), lump(2.3, 39, (1.4, 2.1, 0.7), 1.6, 0, 10.6), lump(2.3, 40, (1.3, 2.0, 0.75), 5.0, 0.2, 9.5), lump(2.0, 44, (1.4, 1.9, 0.75), 8.6, 0, 7.9), lump(1.5, 45, (1.5, 1.5, 0.8), 12.0, 0, 6.2)], 0.44, 2700, 5, 0.38, 0.7, green=10.1, dark=0.1)

def clear(v):
    """道の上に、でっぱりを残さない"""
    if abs(v.x) < 5.6 and v.z < 9:
        z = 7.9 - 0.085 * v.x ** 2 + 0.3 * math.sin(v.y * 0.9 + v.x)
        if abs(v.x) > 4.9 and v.z < 5:
            return Vector((math.copysign(5.6, v.x), v.y, v.z))
        if v.z < z:
            return Vector((v.x, v.y, z + 0.12 * math.sin(v.y * 2.3) + (v.z - z) * 0.12))
    return v


m.warp(clear)
p.add(m)
for x, y, r in ((6.6, -8.0, 1.0), (11.2, -5.4, 1.3), (-6.9, -7.6, 1.1), (-9.2, -9.0, 1.1), (12.0, 6.4, 1.2), (-6.8, 8.6, 1.0)):
    p.add(blob(r, int(x * 5 + 90), 0.4, 1.3, 2, (1.1, 1.1, 0.75)).at(x, y, 0.0).mat("rock", (0.80, 0.77, 0.70), 0.9))
rf = random.Random(6)
for k in range(26):  # 上にしげる草
    a, y = rf.uniform(-9, 9), rf.uniform(-4, 4)
    p.cross(("tuft", "leafB", "dune")[k % 3], a * 0.7, y, 11.9 - 0.075 * (a * 0.7) ** 2, 1.7, 1.3, 2, k, (1.0, 1.05, 0.8), 0.5)
for k, x in enumerate((-4.6, -3.1, -1.4, 0.4, 2.2, 3.8)):  # 入口につるした、貝とガラスの玉の風鈴
    z = 7.9 - 0.085 * x * x - 0.1
    n = (3, 2, 2, 1, 2, 3)[k]
    p.add(rope((x, -3.6, z + 1.6), (x, -3.6, z - 0.42 * n), 0.014, 0, 1).mat("rope", (1, 0.86, 0.6), 0.9))
    for j in range(n):
        c = ("#7fe0e8", "#ffc6a8", "#a8f0c0", "#fff0c8")[(k + j) % 4]
        p.add(ball(0.17, 9, 7).at(x, -3.6, z - 0.42 * j - 0.3).mat("plain", c, 0.12, 0.1, 0.25))
p.light((-3.6, -1, 3.4), "#ffdca8", 4.0)
p.light((3.6, 1, 3.6), "#bfeaff", 4.0)

# --- ビーチバレーと、水の遊び -------------------------------------------------------
p = Prop("b_court", ao=0.8, fine=0)  # 8 × 14 m。ネットは X の向き
for a, b in (((-4, -7), (4, -7)), ((4, -7), (4, 7)), ((4, 7), (-4, 7)), ((-4, 7), (-4, -7))):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    q = box(L, 0.09, 0.05).rz(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))).at((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.02)
    p.add(q.mat("fabric", SEA, 0.8))
for s in (-1, 1):
    p.add(cyl(0.075, 2.75, 9).at(s * 4.5, 0, 0).mat("plain", CREAM, 0.5), cyl(0.17, 1.5, 9, 0.17, 0.03).at(s * 4.5, 0, 0.1).mat("fabric", RED, 0.8))
    p.add(rope((s * 4.5, 0, 2.6), (s * 5.7, 0, 0), 0.015, 0, 1).mat("rope", (1, 0.9, 0.7), 0.9))
for z, h, c in ((2.48, 0.10, SUN), (1.52, 0.08, SUN)):
    p.add(box(9.0, 0.03, h).at(0, 0, z).mat("fabric", c, 0.8))
for k in range(16):
    p.add(box(0.02, 0.02, 0.9).at(-4.2 + k * 0.56, 0, 1.58).mat("plain", "#f4f0e4", 0.8))
for k in range(4):
    p.add(box(8.9, 0.018, 0.018).at(0, 0, 1.72 + k * 0.19).mat("plain", "#f4f0e4", 0.8))
tone = [srgb(c) for c in (SUN, CREAM, SEA)]
vb = ball(0.24, 14, 10).mat("plain", CREAM, 0.4)
vb.grade(lambda v: tone[int((math.atan2(v.x - 1.2, v.y + 2.2) + PI) / 2.1) % 3])
p.add(vb.at(1.2, -2.2, 0.24))
# 審判の台と、得点の板
for s in (-1, 1):
    for y in (-0.4, 0.5):
        p.add(tube([(-5.6 + s * 0.45, y * 1.3, 0), (-5.6 + s * 0.32, y, 1.9)], 0.05, 5).mat("stucco", CREAM, 0.7))
p.add(box(0.8, 0.8, 0.08).at(-5.6, 0.05, 1.88).mat("stucco", RED, 0.7), box(0.8, 0.08, 0.9).at(-5.6, 0.45, 1.95).mat("stucco", RED, 0.7))
for k in range(4):
    p.add(box(0.7, 0.05, 0.05).at(-5.6, -0.58 + 0.04 * k, 0.35 + k * 0.4).mat("stucco", CREAM, 0.7))
p.add(box(1.9, 0.12, 1.1, 0.04).at(0, 8.2, 0.9).mat("plain", "#24506e", 0.5), text("12-10", 0.62, 0.04, SUN, 0.35).at(0, 8.12, 1.1))
for s in (-1, 1):
    p.add(box(0.1, 0.1, 1.0).at(s * 0.8, 8.25, 0).mat("log", WOOD, 0.9))


def bench(p, x, y, rot, c):
    q = [box(1.8, 0.42, 0.07, 0.02).at(0, 0, 0.44).mat("stucco", c, 0.7), box(1.8, 0.07, 0.4, 0.02).at(0, 0.24, 0.6).mat("stucco", c, 0.7)] + [box(0.08, 0.42, 0.44).at(s * 0.7, 0, 0).mat("log", WOOD, 0.9) for s in (-1, 1)]
    p.add(*[e.rz(rot).at(x, y, 0) for e in q])


bench(p, -5.7, -3.6, 90, SEA)
bench(p, -5.7, 3.6, 90, CORAL)

p = Prop("b_floats", ao=0.6, ground=False, fine=0)  # 水にうかぶ、白鳥とドーナツと、バナナの舟
p.add(tube([(math.sin(k * PI / 9) * 0.85, math.cos(k * PI / 9) * 1.0, 0.2) for k in range(19)], 0.34, 9, False).mat("plain", "#ffffff", 0.25))
p.add(tube([(0, -0.95, 0.35), (0, -1.25, 0.9), (0, -1.12, 1.45), (0, -1.0, 1.75), (0, -1.2, 1.95), (0, -1.5, 1.86)], [0.26, 0.19, 0.16, 0.16, 0.2, 0.12], 9).mat("plain", "#ffffff", 0.25), cyl(0.12, 0.34, 8, 0.02).rx(100).at(0, -1.58, 1.84).mat("plain", "#ff9a2a", 0.35))
for s in (-1, 1):
    p.add(ball(0.045, 6, 5).at(s * 0.15, -1.36, 2.0).mat("plain", "#20242c", 0.2), ball(0.5, 9, 7).scale(0.3, 1.1, 0.7).rx(-22).at(s * 0.95, 0.25, 0.6).mat("plain", "#ffffff", 0.3))
p.add(tube([(3.4 + math.sin(k * PI / 9) * 0.75, 1.6 + math.cos(k * PI / 9) * 0.75, 0.16) for k in range(19)], 0.33, 9, False).mat("plain", "#ff9cc0", 0.25).grade(lambda v: srgb("#ff9cc0") if v.z > 0.22 else srgb("#f2c184")))
for k in range(14):
    a = k * 0.45
    p.add(box(0.05, 0.16, 0.04).rz(k * 57).at(3.4 + math.sin(a) * 0.75, 1.6 + math.cos(a) * 0.75, 0.48).mat("plain", (SUN, CREAM, SEA, RED)[k % 4], 0.4))

p = Prop("b_banana", ao=0.6, ground=False, fine=0)
for s in (-1, 1):
    p.add(tube([(s * 0.42, 2.6, 0.45), (s * 0.45, 1.6, 0.14), (s * 0.45, 0, 0.08), (s * 0.45, -1.6, 0.16), (s * 0.4, -2.7, 0.6)], [0.12, 0.33, 0.36, 0.33, 0.12], 9).mat("plain", SUN, 0.25))
p.add(tube([(0, 2.7, 0.75), (0, 1.6, 0.45), (0, 0, 0.4), (0, -1.6, 0.48), (0, -2.9, 1.1)], [0.1, 0.36, 0.4, 0.36, 0.09], 9).mat("plain", "#ffdc50", 0.25))
for k in range(4):
    p.add(tube([(math.cos(a) * 0.43, -1.4 + k * 0.95, 0.42 + math.sin(a) * 0.43) for a in (0.2, 0.8, 1.57, 2.3, 2.9)], 0.035, 4).mat("plain", RED, 0.5))

p = Prop("b_raft", ao=1.0, ground=False, fine=2.5)  # 泳いでいく いかだ。すべり台つき
p.add(box(4.6, 4.6, 0.22, 0.04).at(0, 0, 0.42).mat("hinoki", (0.98, 0.90, 0.78), 0.85))
for s in (-1, 1):
    p.add(cyl(0.38, 4.8, 12).rx(90).at(s * 1.7, 2.4, 0.18).mat("plain", SEA, 0.4))
    p.add(cyl(0.05, 1.0, 6).at(s * 2.15, -2.15, 0.6).mat("plain", CREAM, 0.4), cyl(0.05, 2.0, 6).at(0.9 + s * 0.42, 1.7, 0.6).mat("plain", CREAM, 0.4))
p.add(fit_normals(sheet(lambda u, v: Vector((0.9 + (u - 0.5) * 0.85, 1.6 - 3.8 * v, 0.55 + 2.0 * (1 - v) ** 1.6 + 0.12 * (abs(u - 0.5) * 2) ** 3)), 4, 8), (0, -0.3, 1)).mat("plain", CORAL, 0.25), fit_normals(sheet(lambda u, v: Vector((0.9 + (u - 0.5) * 0.85, 1.6 - 3.8 * v, 0.5 + 2.0 * (1 - v) ** 1.6 + 0.12 * (abs(u - 0.5) * 2) ** 3)), 4, 8), (0, 0.3, -1)).mat("plain", "#e0705c", 0.4))
for k in range(5):
    p.add(box(0.8, 0.06, 0.06).at(0.9, 1.78, 0.9 + k * 0.36).mat("plain", CREAM, 0.4))
p.add(cyl(0.045, 3.2, 6).at(-1.7, 1.7, 0.6).mat("plain", CREAM, 0.4), flag("none", 1.0, 0.62, 0.06, 6, 2).at(-1.66, 1.7, 3.75).mat("fabric", SUN, 0.8), lifebuoy(-1.7, 1.58, 1.4, 0.3))
gull(p, -1.0, -1.4, 0.64, 30)

p = Prop("b_dinghy", ao=1.4, ground=False)  # 岸の近くの、小さな帆の舟
p.add(fit_normals(hull(3.6, 1.35, 0.62, 0, -1, 1, 10, 6), (0, 0, -1)).at(0, 0, -0.12).mat("plain", CREAM, 0.3).grade(lambda v: srgb(CREAM) if v.z > 0.2 else srgb(SEA)))
p.add(fit_normals(sheet(lambda u, v: Vector((hull(3.6, 1.35, 0.62, 0, -1, 1, 10, 1).v[round(u * 10) + 11 * round(v)].x * 0.96, 1.8 - 3.55 * u, 0.3 + 0.02 * u)), 10, 1), (0, 0, 1)).mat("hinoki", (0.95, 0.82, 0.62), 0.7))
p.add(cyl(0.035, 4.6, 6).at(0, -0.3, 0.3).mat("plain", "#e6d2ac", 0.4), tube([(0, -0.3, 0.95), (0.3, 1.6, 0.95)], 0.03, 5).mat("plain", "#e6d2ac", 0.4))
STR = [srgb(c) for c in (CORAL, CREAM, SUN, CREAM, MINT, CREAM)]
A, B, C = Vector((0, -0.25, 1.05)), Vector((0.3, 1.6, 1.05)), Vector((0, -0.28, 4.8))
for k in range(6):
    p.add(sheet(lambda u, v, k=k: A.lerp(B, u).lerp(C, (k + v) / 6) + Vector((0.3 * math.sin(PI * u) * math.sin(PI * min(1, (k + v) / 6 + 0.15)), 0, 0)), 4, 1, two=True).mat("fabric", STR[k], 0.8))

p = Prop("b_seastack", ao=1.8, ground=False)  # 沖の岩と、松と、カモメ
p.add(crag([blob(2.6, 41, 0.3, 1.2, 3, (1.1, 0.9, 1.1)).at(0, 0, 0.8), blob(1.7, 42, 0.3, 1.2, 2, (1.2, 1, 1.5)).at(0.4, 0.2, 2.6), blob(1.8, 43, 0.35, 1.2, 2, (1.3, 1, 0.6)).at(-2.8, 0.3, -0.1)], 0.3, 950, 4, 0.3, 0.8, green=4.3, dark=0.2))
for k in range(5):
    p.cross("leafB", 0.4 + 0.5 * math.cos(k * 1.3), 0.2 + 0.5 * math.sin(k * 1.3), 4.3, 1.9, 1.5, 2, k, (0.85, 1.0, 0.7), 0.4)
gull(p, -2.9, -0.3, 0.85, 40, 1.2)
gull(p, -2.0, -0.2, 1.15, -30, 1.2)

# --- 砂の城コンテスト ---------------------------------------------------------------
sand_ = lambda q, k=1.0: q.mat("sand", tuple(c * k for c in wet), 0.95)
p = Prop("b_castle", ao=1.6, fine=0)
p.add(sand_(lathe([(4.1, 0), (3.7, 0.35), (3.2, 0.5), (3.0, 1.0)], 22)), sand_(lathe([(2.7, 0.9), (2.55, 2.1), (2.75, 2.2), (2.75, 2.45)], 20)), sand_(lathe([(1.5, 2.4), (1.4, 3.6), (1.6, 3.7), (1.6, 3.95)], 14)))
for k in range(16):
    a = k * PI / 8
    p.add(sand_(box(0.44, 0.24, 0.32).at(0, -2.62, 2.45).rz(math.degrees(a))))
for k in range(10):
    p.add(sand_(box(0.4, 0.22, 0.28).at(0, -1.48, 3.95).rz(k * 36)))
for k in range(5):
    a = k * 2 * PI / 5 + 0.62
    x, y = math.sin(a) * 2.95, -math.cos(a) * 2.95
    tower(p, x, y, 0.62, 2.7, 12, 7, k % 2 == 0)
    if k % 2 == 0:
        p.add(cyl(0.025, 0.7, 5).at(x, y, 4.0).mat("plain", "#8a5a33", 0.8), flag("none", 0.55, 0.34, 0.03, 4, 1).at(x + 0.02, y, 4.68).mat("fabric", (RED, SEA, SUN)[k // 2], 0.8))
tower(p, 0, 0, 0.85, 5.2, 14, 8, True)
p.add(cyl(0.03, 1.2, 5).at(0, 0, 7.0).mat("plain", "#8a5a33", 0.8), flag("none", 1.0, 0.6, 0.05, 5, 2).at(0.03, 0, 8.15).mat("fabric", CORAL, 0.8))
door = lambda w, h: [(-w, 0), (w, 0), (w, h * 0.65), (w * 0.7, h * 0.9), (0, h), (-w * 0.7, h * 0.9), (-w, h * 0.65)]
p.add(upright(door(0.55, 1.4), 0.5).at(0, -2.62, 0.75).mat("sand", (0.40, 0.31, 0.22), 0.95))
for k in range(5):
    p.add(sand_(box(1.5 - 0.1 * k, 0.4, 0.16).at(0, -4.3 + k * 0.32, 0.03 + k * 0.15), 1.05))
for k in range(8):
    a = math.radians(-70 + k * 20)
    if abs(k - 3.5) > 0.6:
        p.add(upright(door(0.13, 0.42), 0.12).at(0, -2.64, 1.35).rz(math.degrees(a)).mat("sand", (0.40, 0.31, 0.22), 0.95))
for k in range(9):  # 貝のかざり
    a = k * 2 * PI / 9
    for q in scallop(0.16, 5, 8, 2, 0.4, False)[:1]:
        p.add(q.at(0, -3.12, 0.78).rz(math.degrees(a)).mat("plain", ("#fff1ea", "#ff9fb0", "#ffd98a")[k % 3], 0.4))

p = Prop("b_turtle", ao=1.0, fine=0)  # 砂のウミガメ
p.add(sand_(lathe([(2.2, 0), (1.9, 0.12), (0, 0.2)], 18)), sand_(blob(1.25, 3, 0.03, 1, 2, (1.0, 1.2, 0.62)).at(0, 0.1, 0.3), 1.04), sand_(blob(0.46, 4, 0.03, 1, 2, (0.9, 1.15, 0.8)).at(0, -1.65, 0.5), 1.06))
for s in (-1, 1):
    p.add(sand_(blob(0.7, 5, 0.03, 1, 2, (1.35, 0.55, 0.22)).rz(s * 28).at(s * 1.5, -0.75, 0.24)), sand_(blob(0.45, 6, 0.03, 1, 2, (1.1, 0.7, 0.26)).rz(-s * 35).at(s * 1.05, 1.35, 0.22)))
    p.add(ball(0.075, 8, 6).at(s * 0.26, -1.98, 0.66).mat("plain", "#23262c", 0.15))
for x, y in ((0, 0.1), (0, -0.7), (0, 0.9), (0.62, -0.3), (-0.62, -0.3), (0.62, 0.5), (-0.62, 0.5)):
    z = 0.3 + 0.775 * math.sqrt(max(0, 1 - (x / 1.25) ** 2 - ((y - 0.1) / 1.5) ** 2))
    for q in scallop(0.2, 5, 9, 2, 0.35, False)[:1]:
        p.add(q.rx(-90).ry(x * 45).rx((y - 0.1) * -28).at(x, y, z + 0.02).mat("plain", ("#fff1ea", "#ffb8a0", "#8fd6d8")[int(abs(x * 10) + abs(y * 10)) % 3], 0.4))

p = Prop("b_contest", ao=1.6, fine=0)  # 審査員のテント
p.add(box(5.2, 3.2, 0.14).mat("hinoki", (1.0, 0.98, 0.93), 0.85))
for s in (-1, 1):
    for y in (-1.45, 1.45):
        p.add(cyl(0.05, 2.7, 7).at(s * 2.45, y, 0.1).mat("plain", CREAM, 0.4))
n = 8
for s in (-1, 1):
    for k in range(n):
        x0, x1 = -2.7 + k * 0.675, -2.7 + (k + 1) * 0.675
        q = Part([(x0, s * 1.75, 2.72), (x1, s * 1.75, 2.72), (x1, 0, 3.6), (x0, 0, 3.6)], [(0, 1, 2, 3)])
        p.add(fit_normals(q, (0, 0, 1)).mat("fabric", (SEA, CREAM)[k % 2], 0.8), fit_normals(q.copy(), (0, 0, -1)).at(0, 0, -0.02).mat("fabric", (SEA, CREAM)[k % 2], 0.8))
        p.add(box(0.675, 0.04, 0.28).at((x0 + x1) / 2, s * 1.76, 2.46).mat("fabric", (SEA, CREAM)[k % 2], 0.8))
p.add(box(5.0, 0.1, 0.8, 0.03).at(0, -1.86, 2.85).mat("stucco", CREAM, 0.6), text("おしろ コンテスト", 0.44, 0.03, RED, 0.1).at(0, -1.92, 3.02))
p.add(box(4.0, 0.8, 0.8, 0.02).at(0, 0.1, 0.14).mat("fabric", "#fffdf4", 0.85), box(4.1, 0.9, 0.05).at(0, 0.1, 0.94).mat("hinoki", (1, 0.92, 0.8), 0.6))
for k, c in enumerate((SUN, "#dfe6ea", "#e0965a")):  # 1 位・2 位・3 位のカップ
    p.add(lathe([(0.13, 0), (0.13, 0.05), (0.04, 0.1), (0.04, 0.2), (0.17, 0.3), (0.2, 0.52), (0.17, 0.52), (0.0, 0.34)], 12, False).scale(1.3 - 0.15 * k).at(-0.9 + k * 0.9, 0.0, 0.99).mat("plain", c, 0.18, 0.7))

p = Prop("b_pails", ao=0.5, fine=0)  # バケツとシャベルと、作りかけの山
p.add(sand_(lathe([(0.75, 0), (0.55, 0.3), (0.0, 0.62)], 12)))
for x, y, c, c2 in ((-0.95, -0.2, RED, SUN), (0.9, 0.1, SEA, CORAL)):
    p.add(lathe([(0.17, 0), (0.25, 0.42), (0.27, 0.42), (0.27, 0.46), (0.22, 0.46), (0.15, 0.05)], 12, False).at(x, y, 0).mat("plain", c, 0.35), cyl(0.2, 0.02, 10).at(x, y, 0.38).mat("sand", wet, 0.95), tube([(x - 0.25, y, 0.43), (x - 0.18, y - 0.1, 0.66), (x + 0.18, y - 0.1, 0.66), (x + 0.25, y, 0.43)], 0.018, 4).mat("plain", c2, 0.4))
p.add(cyl(0.03, 0.7, 6).rx(14).at(0.12, -0.35, 0.42).mat("plain", SUN, 0.4), box(0.26, 0.05, 0.36, 0.02).rx(14).at(0.12, -0.31, 0.16).mat("plain", RED, 0.4), box(0.22, 0.06, 0.06, 0.02).at(0.12, -0.53, 1.1).mat("plain", SUN, 0.4))

p = Prop("b_flagline", ao=0.5, ground=False, fine=0)  # 道ばたの旗の列 (10 m)。長手が Y
for y in (-5, 0):
    p.add(cyl(0.045, 3.3, 6).at(0, y, -0.1).mat("plain", CREAM, 0.4), ball(0.08, 7, 5).at(0, y, 3.24).mat("plain", SUN, 0.3))
triflags(p, (0, -5, 3.1), (0, 0, 3.1), 11, 0.32)
triflags(p, (0, 0, 3.1), (0, 5, 3.1), 11, 0.32)

# --- 観覧車のある浜と、島へ行くロープウェー -------------------------------------------------
p = Prop("b_ferris", ao=0, fine=0)
R, Z, N = 10.0, 13.2, 14
for y in (-0.9, 0.9):
    p.add(hoop(R, 0.15, 36, 4).at(0, y, Z).mat("plain", CREAM, 0.4), hoop(R * 0.62, 0.09, 22, 4).at(0, y, Z).mat("plain", CORAL, 0.4))
    for k in range(N):
        a = 2 * PI * k / N
        p.add(tube([(math.sin(a) * 0.6, y, Z + math.cos(a) * 0.6), (math.sin(a) * R, y, Z + math.cos(a) * R)], 0.065, 4, False).mat("plain", CREAM, 0.4))
star_ = [(math.sin(k * PI / 5) * (3.0 if k % 2 == 0 else 1.25), math.cos(k * PI / 5) * (3.0 if k % 2 == 0 else 1.25)) for k in range(10)][::-1]
p.add(upright(star_, 0.3, 0.05).at(0, -1.25, Z).mat("plain", SUN, 0.35, 0, 0.2), cyl(0.85, 3.4, 16).rx(90).at(0, 1.7, Z).mat("plain", RED, 0.4))
for y in (-2.2, 2.2):
    for s in (-1, 1):
        p.add(tube([(s * 5.6, y * 1.15, 0), (0, y * 0.8, Z)], [0.34, 0.24], 6).mat("plain", SEA, 0.4))
    p.add(tube([(-3.7, y * 1.05, 4.5), (3.7, y * 1.05, 4.5)], 0.14, 5).mat("plain", SEA, 0.4))
for k in range(N):  # ゴンドラ
    a = 2 * PI * (k + 0.5) / N
    x, z, c = math.sin(a) * R, Z + math.cos(a) * R, (RED, SUN, MINT, SEA, CORAL, LILAC, "#8fd05a")[k % 7]
    p.add(cyl(0.05, 1.9, 5).rx(90).at(x, 0.95, z).mat("plain", "#6d757a", 0.4))
    p.add(lathe([(0.55, 0), (0.86, 0.22), (0.9, 0.75)], 8).at(x, 0, z - 2.15).mat("plain", c, 0.35), lathe([(0.84, 0), (0.84, 0.62)], 8, False).at(x, 0, z - 1.4).mat("plain", "#cfeef6", 0.1, 0, 0.12), lathe([(1.0, 0), (0.7, 0.32), (0.1, 0.55)], 8).at(x, 0, z - 0.8).mat("plain", c, 0.35))
for k in range(14):
    a = 2 * PI * k / 14
    p.add(ball(0.17, 6, 4).at(math.sin(a) * R, -1.1, Z + math.cos(a) * R).mat("plain", ("#fff3c0", "#ffd0dc")[k % 2], 0.2, 0, 0.8))
p.add(box(15, 7.5, 0.7, 0.05).at(0, 0, -0.5).mat("concrete", (0.98, 0.95, 0.9), 0.85), box(4.4, 2.6, 1.0, 0.05).at(0, -1.2, 0.2).mat("stucco", CREAM, 0.7))

p = Prop("b_ticket", ao=1.2, fine=0)  # きっぷ売り場
p.add(lathe([(1.35, 0), (1.35, 1.0)], 8).rz(22.5).mat("stucco", CORAL, 0.6), lathe([(1.3, 1.0), (1.3, 2.3)], 8, False).rz(22.5).mat("plain", "#ffe7b4", 0.4, 0, 0.3), lathe([(1.5, 1.0), (1.5, 1.1)], 8).rz(22.5).mat("plain", CREAM, 0.5))
for k in range(8):
    a = math.radians(22.5 + k * 45)
    p.add(box(0.12, 0.12, 2.3).at(math.sin(a) * 1.32, math.cos(a) * 1.32, 0).mat("plain", CREAM, 0.5))
    u, v = (Vector((math.sin(a + j * PI / 4) * 1.9, -math.cos(a + j * PI / 4) * 1.9, 2.3)) for j in (0, 1))
    p.add(fit_normals(Part([u, v, (0, 0, 3.6)], [(0, 1, 2)]), (0, 0, 1)).mat("fabric", (RED, CREAM)[k % 2], 0.8), fit_normals(Part([u, v, v - Vector((0, 0, 0.3)), u - Vector((0, 0, 0.3))], [(0, 1, 2, 3)]), u + v - Vector((0, 0, 4.6))).mat("fabric", (CREAM, RED)[k % 2], 0.8))
p.add(cyl(0.03, 0.9, 5).at(0, 0, 3.5).mat("plain", CREAM, 0.4), flag("none", 0.7, 0.42, 0.04, 4, 1).at(0.02, 0, 4.38).mat("fabric", SUN, 0.8), box(1.7, 0.08, 0.42, 0.02).at(0, -1.62, 2.42).mat("plain", "#ffffff", 0.5), text("きっぷ", 0.32, 0.03, RED, 0.1).at(0, -1.67, 2.47))
p.light((0, -1.6, 1.7), "#ffe0a0", 2.2)

p = Prop("b_carousel", ao=1.4, fine=0)  # 回転木馬のかわりの、くるくる回る貝がらの乗り物
p.add(lathe([(3.6, 0), (3.6, 0.45), (3.45, 0.5)], 24).mat("stucco", CREAM, 0.7), lathe([(3.62, 0.16), (3.62, 0.34)], 24, False).mat("plain", CORAL, 0.4), cyl(0.9, 3.4, 12).at(0, 0, 0.5).mat("plain", SUN, 0.4))
for k in range(12):
    a, b_ = 2 * PI * k / 12, 2 * PI * (k + 1) / 12
    u, v = Vector((math.sin(a) * 4.0, -math.cos(a) * 4.0, 3.9)), Vector((math.sin(b_) * 4.0, -math.cos(b_) * 4.0, 3.9))
    p.add(fit_normals(Part([u, v, (0, 0, 5.7)], [(0, 1, 2)]), (0, 0, 1)).mat("fabric", (SEA, CREAM)[k % 2], 0.7), fit_normals(Part([u, v, v - Vector((0, 0, 0.5)), u - Vector((0, 0, 0.5))], [(0, 1, 2, 3)]), u + v - Vector((0, 0, 7.8))).mat("plain", (CREAM, SEA)[k % 2], 0.5))
    p.add(ball(0.12, 6, 4).at(u.x, u.y, 3.45).mat("plain", "#fff0b8", 0.2, 0, 1.0))
p.add(fit_normals(Part([(math.sin(2 * PI * k / 12) * 3.98, -math.cos(2 * PI * k / 12) * 3.98, 3.88) for k in range(12)], [tuple(range(12))]), (0, 0, -1)).mat("stucco", "#ffe9c4", 0.8), ball(0.32, 10, 7).at(0, 0, 5.85).mat("plain", SUN, 0.3, 0.3))
for k in range(8):
    a = 2 * PI * k / 8
    x, y, c = math.sin(a) * 2.6, -math.cos(a) * 2.6, (CORAL, MINT, LILAC, SUN)[k % 4]
    z = 1.0 + 0.3 * (k % 2)
    p.add(cyl(0.035, 3.4, 6).at(x, y, 0.5).mat("plain", SUN, 0.2, 0.6))
    p.add(*[q.rz(math.degrees(a) + 90).at(x, y, z + 0.5) for q in [box(0.6, 0.8, 0.14, 0.05).at(0, 0, -0.45).mat("plain", c, 0.35)] + [e.at(0, 0.38, 0.1).mat("plain", c, 0.35) for e in scallop(0.55, 5, 9, 2, 0.25)[:2]]])
p.light((0, -3.0, 3.0), "#ffe0a0", 4.0)

CABLE = 12.0  # ロープの高さ。ゴンドラの底は道から 8.6 m
p = Prop("b_ropes2", ao=0, ground=False, fine=0)
for y in (-1.7, 1.7):
    p.add(tube([(-70, y, CABLE), (96, y, CABLE)], 0.055, 4, False).mat("plain", "#4c565c", 0.6))
p = Prop("b_pylon", ao=0, ground=False, fine=0)
for s in (-1, 1):
    p.add(tube([(0, s * 1.5, -3), (0, s * 0.4, CABLE + 0.7)], [0.32, 0.2], 7).mat("plain", CREAM, 0.45))
for z in (2.4, 5.4, 8.4):
    w = 1.5 - 1.1 * (z + 3) / 15.7
    p.add(box(0.16, 2 * w, 0.16).at(0, 0, z).mat("plain", RED, 0.45))
p.add(box(0.5, 4.6, 0.36, 0.05).at(0, 0, CABLE + 0.3).mat("plain", RED, 0.45))
for y in (-1.7, 1.7):
    for x in (-0.45, 0.45):
        p.add(cyl(0.22, 0.14, 12).rx(90).at(x, y + 0.07, CABLE + 0.2).mat("plain", "#4c565c", 0.4, 0.4))
p.add(cyl(1.5, 2.2, 12).at(0, 0, -2.6).mat("concrete", (0.95, 0.94, 0.9), 0.85))

p = Prop("b_gondola", ao=0.8, ground=False, fine=2.0)  # つり元が原点。x の向きに走る (world.js)
p.add(box(0.9, 0.12, 0.2, 0.03).at(0, 0, -0.08).mat("plain", "#4c565c", 0.4, 0.4), tube([(0, 0, 0), (0, 0.14, -0.6), (0, 0, -1.2)], 0.06, 6).mat("plain", "#4c565c", 0.4, 0.4))
p.add(box(2.5, 1.9, 0.75, 0.2, 3).at(0, 0, -3.4).mat("plain", RED, 0.3), box(2.4, 1.8, 0.95, 0.06).at(0, 0, -2.75).mat("plain", "#bfe8f4", 0.08, 0, 0.12), box(2.56, 1.96, 0.62, 0.24, 3).at(0, 0, -1.85).mat("plain", CREAM, 0.3))
for x in (-1.2, -0.4, 0.4, 1.2):
    for y in (-0.9, 0.9):
        p.add(box(0.09, 0.07, 1.0).at(x, y, -2.8).mat("plain", CREAM, 0.35))
p.add(box(2.54, 1.94, 0.09).at(0, 0, -2.84).mat("plain", SUN, 0.35))

p = Prop("b_ropeway", ao=2.0, fine=0)  # 丘の上の乗り場。ロープは +X へ出る
p.add(box(12, 8, 4.4).at(-2, 0, 0).mat("stucco", CREAM, 0.8), box(12.3, 8.3, 0.4).at(-2, 0, 4.4).mat("stucco", CORAL, 0.6), box(7.5, 7.4, 4.6).at(-4.2, 0, 4.8).mat("stucco", CREAM, 0.8))
p.add(*roof2(-2.4, 0, 9.4, 8.6, 12.4, 2.0, 0.6, "tiles", (0.98, 0.45, 0.33), 0.7, along="x", t=0.2))
for y in (-3.6, 3.6):
    p.add(box(0.3, 0.3, 4.6).at(3.4, y, 4.8).mat("plain", CREAM, 0.6))
p.add(gable(0, 0, 0, 8.6, 0.16, 2.0, "stucco", CORAL, 0.7).rz(90).at(3.4, 0, 9.4))
for k in range(4):
    p.add(box(1.7, 0.1, 1.6, 0.03).at(-6.4 + k * 2.7, -4.02, 1.4).mat("plain", "#8fcbe0", 0.1, 0.1))
    p.add(box(0.1, 1.4, 1.6, 0.03).at(4.02, -2.8 + k * 1.86, 1.4).mat("plain", "#8fcbe0", 0.1, 0.1))
p.add(text("うみの ロープウェー", 0.95, 0.06, "#1f6fa8", 0.12).rz(90).at(4.12, 0, 3.35), box(0.14, 8.0, 1.1).at(4.02, 0, 3.25).mat("plain", "#ffffff", 0.5))

p = Prop("b_island", ao=0, ground=False)  # 沖の小さな島
p.add(crag([blob(9, 51, 0.2, 1.1, 3, (1.5, 1.0, 0.42)).at(0, 0, -0.6), blob(6, 52, 0.25, 1.1, 3, (1.1, 1.0, 0.72)).at(2, 1, 1.6)], 0.7, 900, 8, 0.6, 0.4, top=(0.42, 0.62, 0.30), green=1.6, dark=0.3))
p.add(box(5, 5, 7.5).at(-3.5, 0, 3.2).mat("stucco", CREAM, 0.8), *roof2(-3.5, 0, 13.2, 6, 6.4, 1.8, 0.5, "tiles", (0.98, 0.45, 0.33), 0.7, along="x", t=0.2), box(0.4, 0.4, 3).at(-5.8, 2.4, 10.4).mat("plain", CREAM), box(0.4, 0.4, 3).at(-5.8, -2.4, 10.4).mat("plain", CREAM), box(0.5, 5, 3).at(-1.2, 0, 10.4).mat("stucco", CREAM, 0.8))
for k in range(14):
    a = k * 1.9
    p.cross("leafB", 2 + math.cos(a) * 5.4 * (0.4 + k / 22), 0.5 + math.sin(a) * 3.8 * (0.4 + k / 22), 3.6 - 0.02 * k * k, 4.4, 3.8, 2, k, (0.85, 1.0, 0.65), 0.3)

# --- 花の砂丘と、ハンモックの木かげ -----------------------------------------------------
p = Prop("b_flowers", ao=0.1)
for x, y, k in ((0, 0, 1.0), (0.75, 0.3, 0.8), (-0.7, 0.35, 0.85), (0.2, 0.8, 0.8)):
    p.cross("flowers", x, y, -0.1, 1.3 * k, 0.92 * k, 2, x * 3 + 0.3, (1.05, 1.0, 0.95), 0.5, 0.7)
p = Prop("b_bush", ao=0.1)  # 赤と桃色の花が咲く、まるい茂み
for k in range(3):
    p.cross("leafB", 0, 0, -0.35, 2.3, 1.9, 1, k * 1.05, (0.85, 1.12, 0.7), 0.35, 0.7)
rf = random.Random(3)
for k in range(13):
    a, z = rf.uniform(0, 6.28), rf.uniform(0.25, 1.15)
    r_ = 0.86 * math.sqrt(max(0.05, 1 - ((z - 0.55) / 0.85) ** 2))
    c = ("#ff4f6d", "#ff8fb0", "#ffd24a")[k % 3]
    q = [(math.cos(j * 2 * PI / 5) * 0.13, math.sin(j * 2 * PI / 5) * 0.13) for j in range(5)]
    p.add(slab(q, 0.03).rx(70).rz(math.degrees(a) + 90).at(math.cos(a) * r_, math.sin(a) * r_, z).mat("plain", c, 0.6), ball(0.04, 5, 4).at(math.cos(a) * (r_ + 0.05), math.sin(a) * (r_ + 0.05), z + 0.02).mat("plain", "#fff0a0", 0.5))

p = Prop("b_hammock", ao=1.0, fine=0)
for s in (-1, 1):
    p.add(tube([(s * 2.1, 0, -0.2), (s * 2.35, 0, 2.5)], [0.12, 0.09], 7).mat("log", WOOD, 0.9))
    for k in range(5):
        p.add(tube([(s * 2.28, 0, 1.85), (s * 1.45, -0.5 + k * 0.25, 1.18)], 0.012, 3, False).mat("rope", (1, 0.9, 0.7), 0.9))
HC = [srgb(c) for c in (CORAL, CREAM, SUN, CREAM, SEA)]
for k in range(5):
    fn = lambda u, v, k=k: Vector((-1.45 + 2.9 * u, -0.55 + (k + v) * 0.22, 1.18 - 0.52 * 4 * u * (1 - u) + 0.45 * (((k + v) / 5 - 0.5) * 2) ** 2 * math.sin(PI * u)))
    p.add(sheet(fn, 10, 1, two=True).mat("fabric", HC[k], 0.85))
p.add(box(0.5, 0.4, 0.2, 0.08, 2).ry(28).at(-1.0, 0, 0.92).mat("fabric", "#fffaf0", 0.9))

p = Prop("b_gazebo", ao=1.8, fine=0)  # 海を見る、白いあずまや
p.add(lathe([(3.0, 0), (3.0, 0.3)], 8).rz(22.5).mat("hinoki", (0.98, 0.93, 0.84), 0.8))
for k in range(8):
    a = math.radians(k * 45)
    x, y = math.sin(a) * 2.6, -math.cos(a) * 2.6
    p.add(cyl(0.11, 2.75, 9).at(x, y, 0.3).mat("plain", "#ffffff", 0.5), lathe([(0.17, 0), (0.17, 0.12), (0.11, 0.2)], 9).at(x, y, 0.3).mat("plain", "#ffffff", 0.5))
    b_ = math.radians(k * 45 + 45)
    x2, y2 = math.sin(b_) * 2.6, -math.cos(b_) * 2.6
    p.add(tube([(x, y, 2.98), (x2, y2, 2.98)], 0.09, 5).mat("plain", "#ffffff", 0.5))
    if k not in (0, 7):
        p.add(tube([(x, y, 1.1), (x2, y2, 1.1)], 0.05, 5).mat("plain", "#ffffff", 0.5))
        for j in range(1, 5):
            c = Vector((x, y, 0.3)).lerp(Vector((x2, y2, 0.3)), j / 5)
            p.add(box(0.05, 0.05, 0.8).at(*c).mat("plain", "#ffffff", 0.5))
    if k % 2:
        p.add(sheet(lambda u, v, x=x, y=y, x2=x2, y2=y2: Vector((x + (x2 - x) * 0.32 * u * (1 - 0.35 * (1 - v)), y + (y2 - y) * 0.32 * u * (1 - 0.35 * (1 - v)), 0.5 + 2.4 * v)) + Vector((math.sin(u * 12) * 0.05, math.cos(u * 12) * 0.05, 0)), 4, 1, two=True).mat("fabric", "#fffdf6", 0.9))
p.add(lathe([(3.25, 3.0), (3.2, 3.1), (1.5, 4.3), (0.35, 5.0), (0.3, 5.2)], 8).rz(22.5).mat("stucco", (0.40, 0.76, 0.80), 0.6), ball(0.26, 9, 7).at(0, 0, 5.35).mat("plain", SUN, 0.3, 0.3))
for a in (150, 210):
    q = [box(1.7, 0.45, 0.08, 0.02).at(0, 2.0, 0.75).mat("hinoki", (0.95, 0.84, 0.68), 0.7), box(1.6, 0.1, 0.45).at(0, 2.0, 0.3).mat("plain", "#ffffff", 0.5)]
    p.add(*[e.rz(a - 180) for e in q])


def villa(name, wall, roof, seed, w=7.0):
    """砂丘の上の別荘。高床に、海を見るベランダ"""
    p = Prop(name, ao=2.0, fine=6.0)
    d = 5.6
    for x in (-w / 2 + 0.3, 0, w / 2 - 0.3):
        for y in (-3.4, -0.4, 2.6):
            p.add(cyl(0.15, 3.2, 7).at(x, y, -1.8).mat("log", WOOD, 0.9))
    p.add(box(w + 0.6, d + 2.4, 0.26).at(0, -0.9, 1.3).mat("hinoki", (1.0, 0.98, 0.93), 0.85), box(w, d, 3.0).at(0, 0.2, 1.56).mat("stucco", wall, 0.7))
    p.add(*roof2(0, 0.0, 4.56, w, d + 1.4, 2.0, 0.55, "stucco", roof, 0.6, t=0.16), gable(0, 0.2, 4.56, w, d, 2.0, "stucco", wall, 0.7))
    y = 0.2 - d / 2
    for x in (-w / 3.1, w / 3.1):
        p.add(box(1.5, 0.1, 1.5, 0.03).at(x, y - 0.03, 2.3).mat("plain", "#ffffff", 0.5), box(1.28, 0.12, 1.28).at(x, y - 0.04, 2.41).mat("plain", "#7fc0d8", 0.08, 0.1), box(0.07, 0.13, 1.3).at(x, y - 0.05, 2.4).mat("plain", "#ffffff", 0.5))
        for s in (-1, 1):
            p.add(box(0.34, 0.07, 1.52).at(x + s * 0.94, y - 0.03, 2.29).mat("stucco", roof, 0.6))
    p.add(box(1.2, 0.1, 2.3, 0.03).at(0, y - 0.03, 1.56).mat("plain", "#ffffff", 0.5), box(0.95, 0.12, 2.1).at(0, y - 0.04, 1.56).mat("plain", "#7fc0d8", 0.08, 0.1), hoop(0.5, 0.1, 16, 5).at(0, y - 0.05, 5.4).mat("plain", "#ffffff", 0.5), cyl(0.46, 0.08, 16).rx(90).at(0, y, 5.4).mat("plain", "#7fc0d8", 0.08, 0.1))
    for s in (-1, 1):
        p.add(box(0.1, 1.3, 1.3).at(s * (w / 2 + 0.02), 0.6, 2.4).mat("plain", "#7fc0d8", 0.08, 0.1))
    q = -0.9 - (d + 2.4) / 2 + 0.1
    rail_fence(p, [(-w / 2 - 0.2, y + 0.3, 1.5), (-w / 2 - 0.2, q, 1.5), (-0.8, q, 1.5)], 0.95, CREAM, 0.9)
    rail_fence(p, [(0.8, q, 1.5), (w / 2 + 0.2, q, 1.5), (w / 2 + 0.2, y + 0.3, 1.5)], 0.95, CREAM, 0.9)
    for k in range(6):
        p.add(box(1.5, 0.34, 0.1).at(0, q - 0.2 - k * 0.32, 1.2 - k * 0.24).mat("hinoki", (1.0, 0.98, 0.93), 0.85))
    return p


villa("b_villa", (0.98, 0.97, 0.94), "#f08f76", 1)

p = Prop("b_hotel", ao=0, fine=0)  # 遠くの、白いリゾートホテル
W, F = 24, 10
p.add(box(W, 10, F * 3.1 + 2).at(0, 6, 0).mat("stucco", (1.0, 0.97, 0.92), 0.8), box(9, 8, F * 3.1 + 7).at(-W / 2 - 2, 7, 0).mat("stucco", (1.0, 0.93, 0.84), 0.8))
for f in range(F):
    z = 3.2 + f * 3.1
    p.add(box(W - 0.6, 0.12, 2.0).at(0, 0.98, z + 0.4).mat("plain", ("#6fb4cc", "#83c2d4")[f % 2], 0.1, 0.1), box(W, 1.7, 0.24).at(0, 0.3, z).mat("stucco", (1, 0.98, 0.94), 0.8), box(W, 0.1, 0.8).at(0, -0.5, z + 0.24).mat("plain", "#bfe6ee", 0.15, 0.1))
    p.add(box(6.6, 0.12, 1.5).at(-W / 2 - 2, 2.97, z + 0.6).mat("plain", "#6fb4cc", 0.1, 0.1))
for k in range(7):
    p.add(box(0.24, 1.7, F * 3.1).at(-W / 2 + k * W / 6, 0.3, 3.2).mat("stucco", (1, 0.98, 0.94), 0.8))
p.add(box(W + 0.8, 11, 0.7).at(0, 6, F * 3.1 + 2.6).mat("stucco", CORAL, 0.7), box(9.4, 8.4, 0.7).at(-W / 2 - 2, 7, F * 3.1 + 7).mat("stucco", CORAL, 0.7), text("HOTEL UMI", 2.6, 0.3, RED, 0.2).at(2, 2, F * 3.1 + 3.3))

p = Prop("b_lookout", ao=1.6, fine=3.0)  # 丘の上の展望台
for x in (-1.5, 1.5):
    for y in (-1.5, 1.5):
        p.add(tube([(x * 1.5, y * 1.5, -1.5), (x, y, 8.2)], [0.2, 0.15], 7).mat("log", WOOD, 0.9))
for z in (2.4, 5.2):
    k = 1.5 * (1.5 - 0.5 * (z + 1.5) / 9.7)
    for s in (-1, 1):
        p.add(tube([(-k, s * k, z), (k, s * k, z + 0.01)], 0.09, 5).mat("log", WOOD, 0.9), tube([(s * k, -k, z), (s * k, k, z + 0.01)], 0.09, 5).mat("log", WOOD, 0.9), tube([(-k, s * k, z), (k * 0.9, s * k * 0.9, z + 2.7)], 0.07, 5).mat("log", WOOD, 0.9))
p.add(box(4.6, 4.6, 0.24).at(0, 0, 8.1).mat("hinoki", (1.0, 0.98, 0.93), 0.85), lathe([(3.6, 0), (0.2, 2.0)], 4).rz(45).at(0, 0, 11.0).mat("thatch", (1.0, 0.88, 0.66), 1.0))
for s in (-1, 1):
    p.add(box(4.5, 0.08, 0.9).at(0, s * 2.2, 8.3).mat("stucco", SEA, 0.7), box(0.08, 4.5, 0.9).at(s * 2.2, 0, 8.3).mat("stucco", SEA, 0.7))
    for y in (-2.1, 2.1):
        p.add(box(0.14, 0.14, 2.8).at(s * 2.1, y, 8.3).mat("log", WOOD, 0.9))
for k in range(20):
    p.add(box(1.0, 0.36, 0.08).at(0, -8.6 + k * 0.33, -1.0 + k * 0.47).mat("hinoki", (1.0, 0.98, 0.93), 0.85))
for s in (-1, 1):
    p.add(tube([(s * 0.55, -8.8, -1.1), (s * 0.55, -2.2, 8.1)], 0.07, 5).mat("log", WOOD, 0.9))

p = Prop("b_kiosk", ao=1.3, fine=0)  # ヤシの葉の屋根の、ジュースの店
p.add(lathe([(2.0, 0), (2.0, 0.16)], 14).mat("hinoki", (1.0, 0.98, 0.93), 0.85), lathe([(1.35, 0.16), (1.35, 1.15)], 14, False).mat("bamboo", (1, 1, 1), 0.7), lathe([(1.0, 1.15), (1.65, 1.15), (1.65, 1.25), (1.0, 1.25)], 14, False).mat("hinoki", (1, 0.9, 0.75), 0.6), cyl(0.14, 3.3, 8).at(0, 0, 0.1).mat("log", WOOD, 0.9))
p.add(lathe([(2.5, 2.35), (2.45, 2.5), (1.3, 3.25), (0.2, 3.9)], 16).mat("thatch", (1.0, 0.88, 0.62), 1.0), fit_normals(Part([(math.sin(k * PI / 8) * 2.46, -math.cos(k * PI / 8) * 2.46, 2.36) for k in range(16)], [tuple(range(16))]), (0, 0, -1)).mat("thatch", (0.6, 0.5, 0.36), 1.0))
for k in range(5):
    a = math.radians(-70 + k * 35)
    x, y = math.sin(a), -math.cos(a)
    p.add(cyl(0.2, 0.1, 10).at(x * 2.05, y * 2.05, 0.68).mat("plain", (RED, SEA, SUN, MINT, CORAL)[k], 0.5), cyl(0.04, 0.6, 6).at(x * 2.05, y * 2.05, 0.1).mat("log", WOOD, 0.9))
    p.add(cyl(0.07, 0.24, 8, 0.09).at(x * 1.45, y * 1.45, 1.25).mat("plain", (SUN, CORAL, MINT, "#ff6fa0", SEA)[k], 0.15, 0, 0.1), cyl(0.012, 0.22, 4).ry(14).at(x * 1.45, y * 1.45, 1.42).mat("plain", "#ffffff", 0.5))
for k, c in enumerate(("#8a5a2c", "#8a5a2c", "#ffb03a")):
    p.add(ball(0.17, 9, 7).at(-0.3 + k * 0.32, 0.9, 1.42).mat("plain", c, 0.7))
p.add(box(1.7, 0.08, 0.5, 0.02).at(0, -2.46, 2.5).mat("stucco", CREAM, 0.7), text("ジュース", 0.34, 0.03, "#e2572f", 0.1).at(0, -2.51, 2.57))
p.light((0, -1.2, 2.2), "#ffe0a8", 2.4)

p = Prop("b_pool", ao=0.5, ground=False)  # 潮だまり。ヒトデとイソギンチャク
p.add(lathe([(1.7, 0.0), (1.55, 0.05), (0, 0.055)], 18, False).mat("plain", "#58c4cc", 0.05, 0.1, 0.06))
for k in range(9):
    a = k * 0.7
    p.add(blob(0.55 + 0.16 * (k % 3), k + 70, 0.35, 1.4, 1, (1.15, 1, 0.65)).at(math.cos(a) * 1.75, math.sin(a) * 1.55, 0.02).mat("rock", (0.82, 0.80, 0.74), 0.9))
for x, y, c in ((0.3, -0.4, (1.0, 0.42, 0.20)), (-0.55, 0.2, (1.0, 0.62, 0.72)), (0.7, 0.5, (0.72, 0.5, 0.95))):
    p.add(slab([(a * 1.5, b * 1.5) for a, b in star], 0.06, 0.02).rz(x * 60).at(x, y, 0.06).mat("sand", c, 0.9))
for k in range(8):
    a = k * PI / 4
    p.add(tube([(-0.2 + math.cos(a) * 0.08, -0.7 + math.sin(a) * 0.08, 0.05), (-0.2 + math.cos(a) * 0.2, -0.7 + math.sin(a) * 0.2, 0.28)], [0.045, 0.03], 5).mat("plain", ("#ff8fb8", "#ffc0d8")[k % 2], 0.4))


def shave(p, back):
    """見えない面 (小さな物の底と、建物の後ろ) をはぶいて、軽くする"""
    for q in p.parts:
        q._bake_uv()
        keep = []
        for k, f_ in enumerate(q.f):
            n = newell([q.v[i] for i in f_])
            u = n.normalized() if n.length > 1e-9 else n
            if not (u.z < -0.97 and n.length < 9 and max(q.v[i].z for i in f_) < 1.9) and not (back and u.y > 0.97):
                keep.append(k)
        if q.sway is None or len(keep) == len(q.f):
            q.f, q.uv = [q.f[k] for k in keep], [q.uv[k] for k in keep]
    p.parts = [q for q in p.parts if q.f]


for name, back in dict(b_lighthouse=0, b_steps=0, b_quay=0, b_ship1=0, b_market=1, b_nets=0, b_cabins=1, b_surfshop=1, b_van=0, b_icestand=0, b_walk=0, b_court=0, b_raft=0, b_castle=0,
                       b_contest=0, b_pails=0, b_ferris=0, b_ticket=0, b_carousel=0, b_ropeway=1, b_gazebo=0, b_villa=1, b_hotel=1, b_lookout=0, b_kiosk=0, b_crane=0, b_hammock=0, b_flagline=0, b_pylon=0).items():
    shave(REGISTRY[name], bool(back))

for name, p in REGISTRY.items():
    if name.startswith("b_"):
        for q in p.parts:
            if q.layer == "plain" and not q.sign:
                q.uv = [[(0.5, 0.5)] * len(f_) for f_ in q.f]
