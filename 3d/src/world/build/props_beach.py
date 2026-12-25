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

p = Prop("beach_critter", ao=0.35)
sh = spiral_shell(0.33, 2.7, 10, 26).rx(-40).rz(10).at(0.02, 0.14, 0.36)
p.add(sh.mat("plain", "#f6dfb8", 0.35).grade(lambda v: (0.86, 0.42, 0.18) if math.sin(v.z * 34 + v.x * 9) > 0.35 else (0.93, 0.76, 0.52)))
p.add(ball(0.23, 12, 8).scale(1.15, 0.95, 0.72).at(0, -0.2, 0.22).mat("plain", "#ee6a3c", 0.45))
for s in (-1, 1):
    p.add(tube([(s * 0.07, -0.32, 0.3), (s * 0.12, -0.40, 0.50)], 0.022, 5).mat("plain", "#ee6a3c", 0.5))
    p.add(ball(0.075, 10, 7).at(s * 0.125, -0.41, 0.55).mat("plain", "#ffffff", 0.2), ball(0.04, 8, 6).at(s * 0.128, -0.462, 0.555).mat("plain", "#101014", 0.15))
    for k, (y, l) in enumerate(((-0.12, 0.34), (0.02, 0.36), (0.16, 0.32))):
        p.add(tube([(s * 0.16, y, 0.18), (s * (0.18 + l * 0.6), y - 0.02, 0.27), (s * (0.2 + l), y - 0.05, 0.0)], [0.045, 0.036, 0.012], 5).mat("plain", ("#f58a4f", "#ee6a3c")[k % 2], 0.5))
    # はさみ (右だけ大きい)
    k = 1.35 if s > 0 else 0.9
    p.add(tube([(s * 0.18, -0.26, 0.2), (s * 0.34, -0.40, 0.26)], 0.05, 6).mat("plain", "#ee6a3c", 0.5))
    p.add(ball(0.115 * k, 10, 7).scale(0.85, 1.1, 0.8).at(s * 0.40, -0.47, 0.27).mat("plain", "#ff7d45", 0.4))
    for j in (-1, 1):
        p.add(tube([(s * 0.40 + j * 0.04, -0.54, 0.27), (s * 0.40 + j * 0.075 * k, -0.63, 0.28), (s * 0.40 + j * 0.015, -0.70, 0.28)], [0.045 * k, 0.034 * k, 0.008], 5).mat("plain", "#ffb27a", 0.4))

# 砂丘の草 (葉の板だけ)
p = Prop("b_grass", ao=0.1)
p.cross("dune", 0, 0, -0.08, 1.15, 1.05, 3, 0.4, (1, 1, 1), 1.0, 0.75)

# 世界の境目に渡す敷石 (となりの世界の地面との継ぎ目をかくす)
p = Prop("beach_sill", ao=0.2, ground=False)
for k in range(12):
    p.add(box(0.93, 0.62, 0.30, 0.02).at((k - 5.5) * 0.95, 0, -0.27).mat(*("planks", (0.80, 0.70, 0.58), 0.9), turn=True))
