"""青い夜のニューヨークの小物と障害物。劇場街、赤れんがの町と食堂、大きなつり橋、高架の駅、地下鉄の入口、中華街、消防署、図書館、市場、公園、倉庫街、港の遊園地。正面は -Y。

建物は間口 10 m。看板は、文字と絵の形を立体にして光らせる。走る向きから読めるよう、つき出した看板は横 (±X) を向く。
"""
from mathutils.bvhtree import BVHTree

from shapes import *
from shops import fish_room

IRON, GOLD, CREAM = "#40586a", "#ffc65a", "#fff0cf"
PINK, BLUE, YELLOW, AQUA = "#ff3f92", "#2f8dff", "#ffc21f", "#28dcd2"
WARM = ("#ffd48a", "#ffe4ae", "#ffbe68", "#ffcb90")
DARK = "#1c2c58"  # 明かりの消えた窓


# --- 形と絵の道具 -------------------------------------------------------------

def shed(q, hidden):
    """見えない面を捨てて軽くする。hidden(面の向き, 面の真ん中) → 捨てるか"""
    q._bake_uv()
    keep = [k for k, f in enumerate(q.f) if not hidden(newell([q.v[i] for i in f]).normalized(), sum((q.v[i] for i in f), Vector()) / len(f))]
    q.f, q.uv = [q.f[k] for k in keep], [q.uv[k] for k in keep]
    return q


def rod(pts, r):
    """細い棒。面も頂点も、いちばん少なくする"""
    q = tube(pts, r, 3, False)
    q.sharp, q.uv = 180, [[(0, 0)] * len(f) for f in q.f]
    return q


def post(x, y, z, h, r=0.03):
    return rod([(x, y, z), (x, y, z + h)], r)


def fan(pts, c, color, emit=0.6):
    """中心 c から見わたせる形の、正面向きの平たい絵。pts = [(x, z), …]"""
    n = len(pts)
    q = Part([(c[0], 0, c[1])] + [(x, 0, z) for x, z in pts], [(0, i + 1, (i + 1) % n + 1) for i in range(n)])
    return fit_normals(q, (0, -1, 0)).mat("plain", color, 0.5, 0, emit)


def star(r, color, emit=0.8, x=0, z=0, turn=0.0):
    return fan([(x + (r if k % 2 == 0 else r * 0.46) * math.sin(k * PI / 5 + turn), z + (r if k % 2 == 0 else r * 0.46) * math.cos(k * PI / 5 + turn)) for k in range(10)], (x, z), color, emit)


def disc(rx, rz, color, emit=0.7, x=0, z=0, n=16):
    return fan([(x + rx * math.sin(2 * PI * k / n), z + rz * math.cos(2 * PI * k / n)) for k in range(n)], (x, z), color, emit)


def heart(r, color, emit=0.8, x=0, z=0, n=22):
    out = []
    for k in range(n):
        t = 2 * PI * k / n
        out.append((x + r * math.sin(t) ** 3, z + r * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16))
    return fan(out, (x, z), color, emit)


def rect(w, h, color, emit=0.6, x=0, z=0):
    return Part([(x - w / 2, 0, z), (x + w / 2, 0, z), (x + w / 2, 0, z + h), (x - w / 2, 0, z + h)], [(0, 1, 2, 3)]).mat("plain", color, 0.5, 0, emit)


def shell_icon(r, a, b, emit=0.8, x=0, z=0):
    """ほたて貝の絵。[(部品, 前後の段)]"""
    out = []
    for k in range(7):
        t0, t1 = ((k + i) / 7 * 2 - 1 for i in (0, 1))
        t0, t1 = t0 * 1.15, t1 * 1.15
        rim = [(x + r * (1 + 0.10 * math.sin(PI * j / 3)) * math.sin(t0 + (t1 - t0) * j / 3), z - r * 0.75 + r * 1.6 * (1 + 0.10 * math.sin(PI * j / 3)) * math.cos(t0 + (t1 - t0) * j / 3)) for j in range(4)]
        out.append((fan([(x, z - r * 0.75)] + rim, ((rim[1][0] + x) / 2, (rim[1][1] + z - r * 0.75) / 2), a if k % 2 == 0 else b, emit), 2))
    return out + [(rect(r * 0.66, r * 0.3, a, emit, x, z - r * 0.88), 3)]


def crab_icon(r, color, emit=0.8, x=0, z=0):
    out = [(disc(r, r * 0.68, color, emit, x, z), 2)]
    for s in (-1, 1):
        cx, cz = x + s * r * 1.12, z + r * 0.76
        claw = [(cx + r * 0.38 * math.sin(a), cz + r * 0.46 * math.cos(a)) for a in (0.45 + (2 * PI - 0.9) * k / 12 for k in range(13))]
        out.append((fan(claw + [(cx, cz + r * 0.04)], (cx, cz - r * 0.1), color, emit), 2))
        out.append((rect(r * 0.16, r * 0.6, color, emit, x + s * r * 0.8, z + r * 0.1), 1))
        out += [(rect(r * 0.34, r * 0.12, color, emit, x + s * r * 1.05, z - r * (0.1 + 0.26 * k)), 1) for k in range(3)]
        out += [(disc(r * 0.23, r * 0.23, "#ffffff", 0.9, x + s * r * 0.34, z + r * 0.72, 12), 3), (disc(r * 0.11, r * 0.13, "#15121a", 0, x + s * r * 0.30, z + r * 0.72, 8), 4)]
    smile_ = [(x + r * 0.34 * math.cos(PI + PI * k / 6), z - r * 0.02 + r * 0.24 * math.sin(PI + PI * k / 6)) for k in range(7)]
    return out + [(fan(smile_, (x, z - r * 0.08), "#7a1030", 0.2), 3)]


def screen(p, kind, w, h, at, rz=0.0, frame="#232a4a", edge=None):
    """大きな光る画面。at = 下の中央。絵は色の模様と、星・ハート・貝がら・カニ"""
    m, L = h * 0.5, []
    k = min(w, h) * 0.5

    def ground(lo, hi, nu=1, nv=4):
        a, b = srgb(lo), srgb(hi)
        q = sheet(lambda u, v: Vector(((u - 0.5) * w, 0, v * h)), nu, nv)
        q = fit_normals(q, (0, -1, 0)).mat("plain", (1, 1, 1), 0.4, 0, 0.55)
        q.grade(lambda v: tuple(x + (y - x) * min(1, max(0, (v.z - at[2]) / h)) for x, y in zip(a, b)))
        L.append((q, 0))

    if kind == "star":
        ground("#ff4fa8", "#5a2be0")
        L.append((star(k * 0.80, "#ffd21f", 0.9, 0, m), 2))
        for x, z, r in ((-0.38, 0.16, 0.13), (0.38, 0.80, 0.15), (0.40, 0.20, 0.09), (-0.40, 0.82, 0.10)):
            L.append((star(k * r * 1.6, "#ffffff", 0.9, x * w, z * h, 0.3), 1))
    elif kind == "heart":
        ground("#17b6ff", "#2a3fe0")
        for i in range(4):
            L.append((rect(w, h / 9, "#5fe0ff", 0.6, 0, h * (2 * i + 0.7) / 8), 1))
        L += [(heart(k * 0.82, "#ff2f7d", 0.9, 0, m + k * 0.06), 2), (heart(k * 0.46, "#ff9cc4", 0.9, 0, m + k * 0.08), 3)]
    elif kind == "shell":
        ground("#ffb22e", "#ff6a3c")
        n = 9
        for i in range(n):  # うしろの光のすじ
            a0, a1 = (-1.45 + (i + j * 0.5) * 2.9 / n for j in (0, 1))
            tip = [(max(-w / 2, min(w / 2, 9 * math.sin(a))), min(h, 9 * math.cos(a))) for a in (a0, a1)]
            L.append((fan([(0, 0)] + tip, ((tip[0][0] + tip[1][0]) / 3, (tip[0][1] + tip[1][1]) / 3), "#ffe15a", 0.65), 1))
        L += shell_icon(k * 0.62, "#ffffff", "#ff9cc0", 0.9, 0, m)
    elif kind == "crab":
        ground("#12c9b4", "#1758d8")
        for x, z, r in ((-0.38, 0.84, 0.10), (0.36, 0.12, 0.13), (0.42, 0.88, 0.07), (-0.42, 0.14, 0.07)):
            L.append((disc(k * r, k * r, "#a8fff2", 0.7, x * w, z * h, 10), 1))
        L += crab_icon(k * 0.52, "#ff4a4a", 0.85, 0, m - k * 0.06)
    elif kind == "bars":  # 音に合わせて はねるような色の棒
        ground("#2a1670", "#141a5c")
        n = max(5, round(w / 0.62))
        for i in range(n):
            t = 0.25 + 0.62 * abs(math.sin(i * 1.9 + 0.6))
            for j in range(3):
                L.append((rect(w / n * 0.7, h * t / 3 * 0.88, (AQUA, YELLOW, PINK)[j], 0.8, (i + 0.5) * w / n - w / 2, h * (0.06 + t * j / 3)), 1))
    else:  # 色のタイル
        ground("#2438b0", "#2438b0")
        nx, nz = max(3, round(w / 0.9)), max(3, round(h / 0.9))
        for i in range(nx):
            for j in range(nz):
                c = (PINK, AQUA, YELLOW, "#7a4dff", "#ff7a2e")[(i * 2 + j * 3) % 5]
                L.append((disc(w / nx * 0.40, h / nz * 0.40, c, 0.8, (i + 0.5) * w / nx - w / 2, (j + 0.5) * h / nz, 8), 1))
    parts = [box(w + 0.36, 0.3, h + 0.36, 0.04).at(0, 0.17, -0.18).mat("plain", frame, 0.4, 0.3)]
    if edge:
        for x, z, a, b in ((0, -0.13, w + 0.3, 0.07), (0, h + 0.06, w + 0.3, 0.07), (-w / 2 - 0.1, -0.1, 0.07, h + 0.2), (w / 2 + 0.1, -0.1, 0.07, h + 0.2)):
            parts.append(box(a, 0.08, b).at(x, 0, z).mat("plain", edge, 0.4, 0, 1.0))
    for q, k_ in L:
        q.at(0, -0.02 - 0.035 * k_, 0)
        q.keep = True
        parts.append(q)
    p.add(*[q.rz(rz).at(*at) for q in parts])


def bulb(x, y, z, r=0.075, c="#ffe2a0"):
    q = ball(r, 4, 2).at(x, y, z)
    q.uv = [[(0, 0)] * len(f) for f in q.f]
    return q.mat("plain", c, 0.3, 0, 1.0)


def lettering(p, word, h, color, at, rz=0.0, d=0.035, emit=1.0):
    p.add(shed(text(word, h, d, color, emit), lambda n, c: n.y > -0.9)  # 正面だけ
          .at(0, -d / 2, 0).rz(rz).at(*at))


def blade(p, word, x, z, h, bg, fg, out=1.3, y=0.0, bulbs=True):
    """壁からつき出した、縦の光る看板。両側から読める"""
    H = len(word) * h * 1.08 + 0.5
    cy = y - out / 2 - 0.28
    p.add(box(0.30, out, H, 0.05).at(x, cy, z).mat("plain", bg, 0.4, 0, 0.18), box(0.36, 0.12, H + 0.16).at(x, cy - out / 2, z - 0.08).mat("plain", fg, 0.4, 0, 0.9))
    p.add(box(0.40, out + 0.2, 0.16, 0.04).at(x, cy, z + H).mat("plain", GOLD, 0.4, 0.2, 0.4), box(0.40, out + 0.2, 0.16, 0.04).at(x, cy, z - 0.16).mat("plain", GOLD, 0.4, 0.2, 0.4))
    for k in (0.12, 0.88):
        p.add(box(0.1, 0.36, 0.1).at(x, y - 0.12, z + H * k).mat("plain", IRON, 0.5, 0.4))
    for i, ch in enumerate(word):
        for s in (-1, 1):
            lettering(p, ch, h, fg, (x + s * 0.15, cy + 0.05, z + H - 0.28 - (i + 1) * h * 1.08 + h * 0.10), 90 * s, 0.04)
    if bulbs:
        for k in range(int(H / 0.45)):
            p.add(bulb(x, cy - out / 2 - 0.10, z + 0.2 + k * 0.45))
    return H


def awning(p, w, z, out, c1, c2, n=8, x0=0.0, drop=0.62, y=0.0):
    """しま模様の日よけ"""
    for k in range(n):
        x = x0 - w / 2 + (k + 0.5) * w / n
        c = c1 if k % 2 == 0 else c2
        p.add(fit_normals(Part([(x - w / n / 2, y - out, z - drop), (x + w / n / 2, y - out, z - drop), (x + w / n / 2, y, z), (x - w / n / 2, y, z)], [(0, 1, 2, 3)]), (0, 0, 1)).mat("fabric", c, 0.85, 0, 0.12))
        p.add(box(w / n, 0.04, 0.24).at(x, y - out, z - drop - 0.22).mat("fabric", c, 0.85, 0, 0.15))
    p.add(fit_normals(Part([(x0 - w / 2, y - out, z - drop - 0.02), (x0 + w / 2, y - out, z - drop - 0.02), (x0 + w / 2, y, z - 0.03), (x0 - w / 2, y, z - 0.03)], [(0, 1, 2, 3)]), (0, 0, -1)).mat("fabric", c2, 0.9, 0, 0.2))


def pane(p, r, x, y, z, w, h, lit=0.6, rz=0.0, sill="#d9cdb8", cross=True):
    """窓 1 つ。明かり・十字の桟・下の石"""
    on = r.random() < lit
    c = r.choice(WARM) if r.random() < 0.86 else r.choice(("#a9dcff", "#ffb0d2"))
    q = [rect(w, h, c if on else DARK, r.uniform(0.42, 0.66) if on else 0.06)]
    q[0].rough = 0.12
    if on and r.random() < 0.45:  # ロールカーテン
        q.append(rect(w * 0.94, h * r.uniform(0.25, 0.5), "#e88a5a" if r.random() < 0.5 else "#f2c890", 0.32).at(0, -0.02, 0))
        q[-1].at(0, 0, h - max(v.z for v in q[-1].v))
    if cross:
        q += [rect(0.07, h, "#2a3252", 0, 0, 0).at(0, -0.035, 0), rect(w, 0.07, "#2a3252", 0, 0, h * 0.5).at(0, -0.035, 0)]
    if sill:
        q += [box(w + 0.24, 0.2, 0.14).at(0, -0.04, -0.14).mat("plain", sill, 0.8), box(w + 0.2, 0.14, 0.2).at(0, -0.02, h).mat("plain", sill, 0.8)]
    p.add(*[a.rz(rz).at(x, y, z) for a in q])


def shopfront(p, w, inside, frame, word=None, color=PINK, board="#1d1c48", glow=(1.0, 0.72, 0.42)):
    """1 階の店。ガラスごしに中の明かりが見える"""
    p.add(box(w - 0.5, 0.2, 3.3).at(0, 1.1, 0).mat("plain", "#f6dfb4", 0.8, 0, 0.35))
    n = max(1, round(w / 5.0))
    for k in range(n):
        x = (k + 0.5) * w / n - w / 2
        if callable(inside):  # shops.py の部屋
            inside(p, x, 0.98, 0.5, w / n - 0.6, 2.4, 0.84)
        else:
            p.add(quad(inside, w / n - 0.6, 2.4, 0.62, rough=0.8).at(x, 0.98, 0.5))
        p.light((x, -1.1, 2.0), glow, 3.0)
    for s in (-1, 1):  # 店の中の横の壁
        p.add(rect(1.05, 3.1, "#f6dfb4", 0.3).rz(-90 * s).at(s * (w / 2 - 0.36), 0.55, 0))
    p.add(box(w - 0.4, 0.16, 0.5).at(0, 0.1, 0).mat("plain", frame, 0.5))
    for k in range(n * 2 + 1):
        p.add(box(0.14, 0.16, 2.9).at(-w / 2 + 0.3 + k * (w - 0.6) / (n * 2), 0.08, 0).mat("plain", frame, 0.45))
    p.add(box(w - 0.4, 0.14, 0.12).at(0, 0.1, 2.5).mat("plain", frame, 0.45), box(w - 0.1, 0.34, 1.12, 0.03).at(0, -0.02, 3.12).mat("plain", board, 0.5, 0, 0.12))
    for z in (3.12, 4.18):
        p.add(box(w - 0.1, 0.42, 0.08).at(0, -0.04, z).mat("plain", GOLD, 0.4, 0.3, 0.25))
    if word:
        lettering(p, word, 0.78, color, (0, -0.19, 3.26))


# --- 赤れんがのアパート ----------------------------------------------------------

def escape(p, x, zs, w=3.7, out=1.05):
    """外の鉄の非常階段。zs = おどり場の高さの列"""
    iron = ("plain", "#31506a", 0.5, 0.25)
    for i, z in enumerate(zs):
        p.add(box(w, out, 0.09).at(x, -out / 2 - 0.08, z).mat(*iron))
        p.add(*[rod([(x - w / 2, -0.05, z + y0), (x - w / 2, -out - 0.05, z + y0), (x + w / 2, -out - 0.05, z + y0), (x + w / 2, -0.05, z + y0)], 0.038).mat(*iron) for y0 in (0.98, 0.5)])
        p.add(*[post(x - w / 2 + k * w / 8, -out - 0.05, z, 0.98, 0.026).mat(*iron) for k in range(9)])
        p.add(*[rod([(x + s * w * 0.45, -0.05, z - 0.75), (x + s * w * 0.45, -out, z)], 0.045).mat(*iron) for s in (-1, 1)])
        if i + 1 < len(zs):  # ななめの階段。段ごとに向きが入れかわる
            s, h = (1 if i % 2 else -1), zs[i + 1] - z
            a, b = x - s * w * 0.34, x + s * w * 0.28
            for y in (-0.30, -0.82):
                p.add(rod([(a, y, z + 0.05), (b, y, z + h)], 0.055).mat(*iron))
            for k in range(1, 8):
                p.add(rod([(a + (b - a) * k / 8, -0.30, z + h * k / 8), (a + (b - a) * k / 8, -0.82, z + h * k / 8)], 0.05).mat(*iron))
        else:
            p.add(*[post(x + 0.9 + d, -0.2, z, 3.6).mat(*iron) for d in (-0.22, 0.22)])
    z = zs[0]  # いちばん下の、つり上げたはしご
    for d in (-0.22, 0.22):
        p.add(post(x - w * 0.3 + d, -out - 0.12, z - 1.2, 1.9).mat(*iron))
    for k in range(5):
        p.add(rod([(x - w * 0.3 - 0.22, -out - 0.12, z - 1.05 + k * 0.36), (x - w * 0.3 + 0.22, -out - 0.12, z - 1.05 + k * 0.36)], 0.026).mat(*iron))


def tank(p, x, y, z, k=1.0):
    """屋上の、木の水のタンク"""
    for a in (45, 135, 225, 315):
        u, v = math.cos(math.radians(a)) * 0.95 * k, math.sin(math.radians(a)) * 0.95 * k
        p.add(box(0.14 * k, 0.14 * k, 2.0 * k).at(x + u, y + v, z).mat("plain", IRON, 0.5, 0.3))
    for a in range(0, 360, 90):
        u, v = (math.radians(a + d) for d in (45, 135))
        p.add(rod([(x + math.cos(u) * 0.95 * k, y + math.sin(u) * 0.95 * k, z + 0.2 * k), (x + math.cos(v) * 0.95 * k, y + math.sin(v) * 0.95 * k, z + 1.8 * k)], 0.05 * k).mat("plain", IRON, 0.5, 0.3))
    p.add(cyl(1.5 * k, 0.16 * k, 12).at(x, y, z + 2.0 * k).mat("plain", IRON, 0.5, 0.3), cyl(1.32 * k, 2.6 * k, 12).at(x, y, z + 2.15 * k).mat("planks", (1.0, 0.70, 0.50), 0.85))
    for h in (0.5, 2.0):
        p.add(lathe([(1.36 * k, 0), (1.36 * k, 0.09 * k)], 12, False).at(x, y, z + (2.15 + h) * k).mat("plain", "#33405c", 0.5, 0.4))
    p.add(lathe([(1.52 * k, 0), (0.0, 1.15 * k)], 12, False).at(x, y, z + 4.7 * k).mat("plain", "#4d6a86", 0.6, 0.1))


def brick(name, w, floors, tint, seed, shop, stairs=None, top="tank", d=11, sidewin=True):
    p = Prop(name, ao=2.2, fine=6.0)
    r = random.Random(seed)
    g0, tall = 4.35, 3.15
    h = g0 + floors * tall
    stone = "#e2cfb2"
    wall = ("brick", tint, 0.85)
    p.add(box(w, d, h - g0).at(0, d / 2, g0).mat(*wall), box(w - 0.1, d - 1.25, g0).at(0, d / 2 + 0.6, 0).mat(*wall))
    for s in (-1, 1):
        p.add(box(0.34, 1.4, g0).at(s * (w / 2 - 0.17), 0.7, 0).mat("plain", stone, 0.8))
    shopfront(p, w, **shop)
    p.add(box(w + 0.16, 0.3, 0.26).at(0, 0, g0 - 0.02).mat("plain", stone, 0.8))
    n = max(2, round(w / 2.45))
    for f in range(floors):
        z = g0 + f * tall + 0.75
        for k in range(n):
            pane(p, r, -w / 2 + (k + 0.5) * w / n, -0.025, z, 1.15, 1.75, 0.62, sill=stone)
        if sidewin:
            for s in (-1, 1):
                for y in (2.4, 6.0):
                    pane(p, r, s * (w / 2 + 0.025), y, z, 1.15, 1.75, 0.55, 90 * s, None)
    for s in (-1, 1):  # かどの石
        for k in range(int((h - g0) / 1.45)):
            p.add(box(0.42, 0.12, 0.46).at(s * (w / 2 - 0.19), -0.04, g0 + 0.3 + k * 1.45).mat("plain", stone, 0.8))
    # 軒の飾り
    p.add(box(w + 0.5, 0.75, 0.3).at(0, 0.0, h + 0.15).mat("plain", stone, 0.75), box(w + 0.2, 0.42, 0.55).at(0, 0, h - 0.4).mat("plain", stone, 0.75), box(w, d, 0.45).at(0, d / 2, h).mat(*wall))
    for k in range(round(w / 1.0 - 0.2)):
        p.add(box(0.2, 0.36, 0.42).at(-w / 2 + 0.5 + k * 1.0, -0.16, h - 0.26).mat("plain", stone, 0.75))
    if stairs is not None:
        escape(p, stairs, [g0 + 0.35 + f * tall for f in range(floors)])
    if top == "tank":
        tank(p, -w * 0.12, 3.6, h + 0.4)
    elif top == "hut":
        p.add(box(2.6, 2.6, 2.4).at(1.5, 4, h + 0.4).mat(*wall), box(2.9, 2.9, 0.2).at(1.5, 4, h + 2.8).mat("plain", stone, 0.8))
        pane(p, r, 1.2, 2.68, h + 1.0, 0.9, 1.3, 1.0, sill=None)
    return p


p = brick("ny_brick1", 10, 4, (1.12, 0.62, 0.52), 1, dict(inside="g_bakery", frame="#1d6a55", word="PIZZA", color="#ffe9a8", board="#b3202e"), 0.0)
awning(p, 9.4, 3.1, 1.15, "#ff4a3a", "#fff6e2", 12)
brick("ny_brick2", 10, 5, (1.05, 0.74, 0.60), 2, dict(inside="g_books", frame="#274a92", word="BOOKS", color="#ffd65a", board="#1d2f78"), 0.0, "hut")
p = brick("ny_brick3", 5, 4, (0.98, 0.56, 0.58), 3, dict(inside="g_greengrocer", frame="#7a3a86", word="FRUIT", color="#7dffb0", board="#24356e"), None, None)
awning(p, 4.6, 3.1, 1.0, "#33b478", "#fff6e2", 6)
brick("ny_brick4", 5, 5, (1.10, 0.80, 0.62), 4, dict(inside="g_bakery", frame="#a8323a", word="BAKERY", color="#ff8fbe", board="#3a1c50"), 0.0, "tank")

# 食堂 (ダイナー)。ぴかぴかの銀色で、角がまるい
p = Prop("ny_diner", ao=1.6, fine=6.0)
CHROME = ("plain", "#c9d6ea", 0.22, 0.55)
p.add(box(9.7, 6.6, 3.5, 0.5, 4).at(0, 3.4, 0.35).mat(*CHROME), box(9.9, 6.8, 0.4, 0.05).at(0, 3.4, 0).mat("plain", "#cf2f46", 0.5))
for z, c, e in ((0.62, "#ff3b5c", 0.7), (0.92, "#f4f8ff", 0.3), (1.22, "#ff3b5c", 0.7), (3.25, PINK, 1.0), (3.52, AQUA, 1.0)):
    p.add(box(9.86, 6.76, 0.12, 0.05).at(0, 3.4, z).mat("plain", c, 0.35, 0, e))
for k in range(6):
    x = -3.75 + k * 1.5
    if k == 3:  # とびら
        p.add(box(1.36, 0.16, 2.75, 0.05).at(x, 0.02, 0.35).mat("plain", "#e8f0fa", 0.25, 0.5), rect(1.0, 1.7, "#ffe2a4", 0.7).at(x, -0.08, 1.2), rect(0.8, 0.5, "#cf2f46", 0.3).at(x, -0.08, 0.5), box(0.06, 0.1, 0.6).at(x + 0.4, -0.12, 1.5).mat("plain", "#ffffff", 0.2, 0.7))
        continue
    p.add(rect(1.34, 1.52, "#ffdf9e", 0.72).at(x, 0.075, 1.52))
    p.add(rect(0.62, 0.34, "#e8405a", 0.55).at(x - 0.22, 0.05, 1.52), disc(0.15, 0.17, "#8a4a34", 0.4, x + 0.28, 1.98, 10).at(0, 0.05, 0), rect(0.36, 0.3, "#3d7fe0", 0.5).at(x + 0.28, 0.05, 1.52))  # 席と お客さん
    p.add(box(0.12, 0.14, 1.62).at(x - 0.75, 0.04, 1.46).mat(*CHROME))
for s in (-1, 1):
    for y in (1.5, 3.2, 4.9):
        p.add(rect(1.4, 1.5, "#ffdf9e", 0.7).rz(90 * s).at(s * 4.88, y, 1.52))
    p.light((s * 2.8, -1.4, 1.9), (1.0, 0.72, 0.42), 3.4)
p.add(box(6.9, 0.34, 1.75, 0.12, 2).at(-0.6, 0.6, 4.15).mat("plain", "#3a1470", 0.5, 0, 0.1))
lettering(p, "DINER", 1.5, "#ffe27a", (-0.6, 0.41, 4.18), 0, 0.05)
for k in range(17):
    for z in (4.06, 5.98):
        p.add(bulb(-4.05 + k * 0.43, 0.5, z))
for x in (-3.4, 2.2):
    p.add(box(0.16, 0.16, 0.6).at(x, 0.8, 3.75).mat("plain", IRON, 0.5, 0.4))
# つき出した矢印の看板。走ってくる側からも読める
for s in (-1, 1):
    x = 3.95
    p.add(slab([(-0.9, 1.25), (0.9, 1.25), (0.9, 0.35), (0.42, 0.35), (0, -0.3), (-0.42, 0.35), (-0.9, 0.35)], 0.09).rx(90).rz(90 * s).at(x + s * 0.02, -0.55, 5.0).mat("plain", "#1fb8b0", 0.4, 0, 0.55))
    lettering(p, "DINER", 0.50, "#fff3c4", (x + s * 0.12, -0.55, 5.50), 90 * s, 0.03)
p.add(cyl(0.09, 3.4, 8).at(3.95, 0.45, 3.2).mat("plain", "#dfe8f4", 0.3, 0.6))
p.glow((3.95, -0.6, 5.5), "#1a8f8a", 1.4)
p.light((-1, -3.0, 3.4), PINK, 3.6).light((3.8, -1.6, 4.6), AQUA, 3.2)

# ホテル。石づくりで、赤い ひさしが歩道まで出る
p = Prop("ny_hotel", ao=2.2, fine=6.0)
r = random.Random(12)
W, H0, FL, TL = 10, 5.0, 6, 3.2
TOP = H0 + FL * TL
ST = ("granite", (0.98, 0.86, 0.80), 0.8)
p.add(box(W, 10.4, TOP).at(0, 5.8, 0).mat(*ST), box(W, 0.7, 0.5).at(0, 0.3, H0 - 0.5).mat("plain", CREAM, 0.7), box(W + 0.4, 1.2, 0.6).at(0, 0.4, TOP).mat("plain", CREAM, 0.7), box(W, 11, 0.7).at(0, 5.6, TOP + 0.3).mat(*ST))
for k in range(5):
    p.add(box(0.7, 0.6, H0 - 0.4).at(-W / 2 + 0.35 + k * (W - 0.7) / 4, 0.4, 0).mat("plain", CREAM, 0.7))
for k in range(4):
    x = -3.48 + k * 2.32
    c = [(x - 0.72, 0.5), (x + 0.72, 0.5)] + [(x + 0.72 * math.cos(a * PI / 8), 2.9 + 0.72 * math.sin(a * PI / 8)) for a in range(9)]
    p.add(fan(c, (x, 1.9), "#ffd890", 0.75).at(0, 0.56, 0), rect(0.07, 3.0, "#7a4a2c", 0.1, x, 0.5).at(0, 0.52, 0), rect(1.44, 0.07, "#7a4a2c", 0.1, x, 2.85).at(0, 0.52, 0))
for f in range(FL):
    z = H0 + f * TL + 0.8
    for k in range(4):
        pane(p, r, -3.75 + k * 2.5, 0.575, z, 1.2, 1.85, 0.7, sill="#f6e2c4")
        if f in (0, 3):
            p.add(box(1.7, 0.5, 0.08).at(-3.75 + k * 2.5, 0.35, z - 0.2).mat("plain", CREAM, 0.7), box(1.7, 0.05, 0.05).at(-3.75 + k * 2.5, 0.12, z + 0.45).mat("plain", IRON, 0.5, 0.3), *[post(-3.75 + k * 2.5 + j * 0.2, 0.12, z - 0.14, 0.6).mat("plain", IRON, 0.5, 0.3) for j in range(-4, 5, 2)])
    for s in (-1, 1):
        for y in (3, 7):
            pane(p, r, s * (W / 2 + 0.025), y, z, 1.2, 1.85, 0.6, 90 * s, None)
for k in range(5):
    p.add(box(0.36, 0.2, FL * TL).at(-W / 2 + 0.18 + k * (W - 0.36) / 4, 0.55, H0).mat("plain", "#f0d8bc", 0.75))
for s in (-1, 1):
    p.add(box(0.2, 10.4, 0.5).at(s * W / 2, 5.6, H0 - 0.5).mat("plain", CREAM, 0.7))
    for y in (2.4, 5.0, 7.6):
        p.add(rect(1.4, 2.5, "#ffd890", 0.65).rz(90 * s).at(s * (W / 2 + 0.03), y, 1.0), rect(0.07, 2.5, "#7a4a2c", 0.1).rz(90 * s).at(s * (W / 2 + 0.05), y, 1.0), rect(1.4, 0.07, "#7a4a2c", 0.1).rz(90 * s).at(s * (W / 2 + 0.05), y, 2.6), box(1.7, 0.2, 0.16).rz(90 * s).at(s * W / 2, y, 0.84).mat("plain", CREAM, 0.7))
p.add(box(2.7, 3.0, 0.16, 0.04).at(0, -1.1, 3.35).mat("fabric", "#d8283c", 0.8, 0, 0.15), box(2.78, 0.06, 0.42).at(0, -2.62, 3.1).mat("plain", GOLD, 0.4, 0.2, 0.55))
for s in (-1, 1):
    p.add(box(0.06, 3.0, 0.42).at(s * 1.37, -1.1, 3.1).mat("fabric", "#d8283c", 0.8, 0, 0.2), cyl(0.05, 3.3, 8).at(s * 1.25, -2.5, 0).mat("plain", GOLD, 0.3, 0.6))
    p.add(ball(0.32, 10, 7).at(s * 2.35, -0.25, 2.6).mat("plain", "#ffe9bf", 0.3, 0, 0.95), box(0.1, 0.5, 0.1).at(s * 2.35, 0.05, 2.3).mat("plain", GOLD, 0.4, 0.5))
    for k in range(6):
        p.add(bulb(s * 1.42, -2.45 + k * 0.5, 3.08))
p.add(box(2.4, 2.8, 0.02).at(0, -1.2, 0).mat("fabric", "#c8283c", 0.9))
p.light((0, -1.6, 2.7), (1.0, 0.75, 0.45), 4.0).light((0, -1.2, 9), "#ff5a4a", 5)
blade(p, "HOTEL", 3.05, 6.2, 1.35, "#7a1638", "#ffe08a", 1.5, 0.3)
p.glow((3.05, -0.8, 9.6), "#ff7a5a", 3.0)

# --- 劇場街 -------------------------------------------------------------------

# 劇場。電球のならぶ ひさしと、縦の大きな看板
p = Prop("ny_theater", ao=2.0, fine=6.0)
STU = ("stucco", (1.0, 0.66, 0.62), 0.8)
p.add(box(10, 9.6, 14).at(0, 6.2, 0).mat(*STU), box(10.3, 1.0, 0.6).at(0, 1.5, 13.6).mat("plain", CREAM, 0.7), box(6.4, 0.8, 1.4).at(0, 1.6, 14.2).mat("plain", CREAM, 0.7))
p.add(star(0.62, GOLD, 0.9, 0, 14.9).at(0, 1.16, 0))
for s in (-1, 1):
    p.add(box(1.0, 1.0, 13.7).at(s * 4.5, 1.1, 0).mat("plain", "#ffd9b8", 0.75), box(1.2, 1.2, 0.5).at(s * 4.5, 1.1, 12.0).mat("plain", GOLD, 0.45, 0.3, 0.15))
for k in range(3):  # 高い 3 つのアーチの窓
    x = (k - 1) * 2.55
    arch = [(x - 0.95, 6.9), (x + 0.95, 6.9)] + [(x + 0.95 * math.cos(a * PI / 8), 10.2 + 0.95 * math.sin(a * PI / 8)) for a in range(9)]
    p.add(fan(arch, (x, 9), "#ffc766", 0.8).at(0, 1.34, 0))
    p.add(*[rect(0.08, 4.1, "#9a4a4a", 0.1, x + j * 0.62, 6.9).at(0, 1.30, 0) for j in (-0.5, 0.5)], *[rect(1.9, 0.08, "#9a4a4a", 0.1, x, z).at(0, 1.30, 0) for z in (8.0, 9.1, 10.2)])
    p.add(tube([(x - 1.08, 1.36, 6.7)] + [(x + 1.08 * math.cos(PI - a * PI / 8), 1.36, 10.2 + 1.08 * math.sin(a * PI / 8)) for a in range(9)] + [(x + 1.08, 1.36, 6.7)], 0.11, 5).mat("plain", GOLD, 0.4, 0.3, 0.3))
    p.add(box(2.4, 0.5, 0.2).at(x, 1.2, 6.55).mat("plain", CREAM, 0.7))
for s in (-1, 1):  # 横の壁。帯と、大きな星の絵
    for z in (4.6, 12.2):
        p.add(box(0.2, 9.0, 0.34).at(s * 5.02, 6.3, z).mat("plain", "#ffd9b8", 0.75))
    for y in (4.2, 10.4):
        p.add(box(0.2, 0.6, 7.3).at(s * 5.02, y, 4.9).mat("plain", "#ffd9b8", 0.75))
    p.add(rect(4.7, 6.0, "#3f4fd0", 0.22).rz(90 * s).at(s * 5.03, 7.3, 5.5))
    p.add(*[rect(4.7, 0.5, c, 0.3).rz(90 * s).at(s * 5.05, 7.3, z) for z, c in ((5.9, "#ff5a9c"), (6.7, "#ffd84a"))])
    p.add(star(1.75, "#ffe9b0", 0.45).rz(90 * s).at(s * 5.07, 7.3, 9.3), star(0.95, "#ff5a9c", 0.5).rz(90 * s).at(s * 5.10, 7.3, 9.3))
# 入口のとびらと、星とハートのポスター
p.add(box(9.0, 0.1, 3.3).at(0, 1.36, 0.1).mat("plain", "#7a1c3a", 0.6, 0, 0.12))
for k in range(4):
    x = -1.86 + k * 1.24
    p.add(rect(1.04, 2.6, "#ffd98a", 0.8).at(x, 1.28, 0.25), box(0.12, 0.12, 2.9).at(x - 0.62, 1.28, 0.1).mat("plain", GOLD, 0.35, 0.5, 0.2), box(0.06, 0.1, 0.6).at(x + 0.3, 1.2, 1.1).mat("plain", "#ffffff", 0.3, 0.6))
for s in (-1, 1):
    p.add(box(1.3, 0.14, 1.95, 0.03).at(s * 3.35, 1.26, 0.75).mat("plain", GOLD, 0.4, 0.4, 0.3), rect(1.08, 1.7, "#3a49d8" if s < 0 else "#ff5a9c", 0.6).at(s * 3.35, 1.17, 0.88))
    p.add((star(0.42, YELLOW, 0.9) if s < 0 else heart(0.40, "#ffffff", 0.9)).at(s * 3.35, 1.13, 1.75))
# ひさし。両わきの面はななめで、走りながら文字が読める
A, B = (4.55, 1.3), (2.3, -2.15)
MZ = 3.75
p.add(slab([(-A[0], A[1]), (-B[0], B[1]), B, A], 1.5).at(0, 0, MZ).mat("plain", "#fff3d6", 0.5, 0, 0.45))
for z, c in ((MZ - 0.14, "#e0284e"), (MZ + 1.5, "#e0284e")):
    p.add(slab([(-A[0] - 0.12, A[1]), (-B[0] - 0.08, B[1] - 0.12), (B[0] + 0.08, B[1] - 0.12), (A[0] + 0.12, A[1])], 0.16).at(0, 0, z).mat("plain", c, 0.4, 0, 0.55))
turn = math.degrees(math.atan2(A[0] - B[0], A[1] - B[1]))
L = math.hypot(A[0] - B[0], A[1] - B[1])
for s in (-1, 1):
    c = Vector((s * (A[0] + B[0]) / 2, (A[1] + B[1]) / 2, 0))
    rz = s * (90 - turn)
    n_ = Vector((math.sin(math.radians(rz)), -math.cos(math.radians(rz)), 0))
    t_ = Vector((math.cos(math.radians(rz)), math.sin(math.radians(rz)), 0))
    lettering(p, "THEATER", 0.74, "#e0184e", (*(c + n_ * 0.02).to_2d(), MZ + 0.62), rz, 0.04, 0.7)
    p.add(rect(L * 0.8, 0.10, "#2a3fd0", 0.6).rz(rz).at(*(c + n_ * 0.04).to_2d(), MZ + 0.26))
    for k in range(10):
        q = c + t_ * ((k + 0.5) / 10 - 0.5) * L + n_ * 0.16
        p.add(bulb(q.x, q.y, MZ - 0.06, 0.085), bulb(q.x, q.y, MZ + 1.58, 0.085))
for k in range(10):
    for z in (MZ - 0.06, MZ + 1.58):
        p.add(bulb(-B[0] + (k + 0.5) * B[0] / 5, B[1] - 0.18, z, 0.085))
p.add(star(0.52, "#e0184e", 0.8, 0, MZ + 0.75).at(0, B[1] - 0.03, 0), *[star(0.30, "#2a3fd0", 0.7, x, MZ + 0.75).at(0, B[1] - 0.03, 0) for x in (-1.3, 1.3)])
for i in range(5):  # ひさしの裏の電球
    for j in range(4):
        p.add(bulb(-2.6 + i * 1.3, -1.7 + j * 0.8, MZ - 0.18, 0.09))
p.light((0, -1.0, 3.0), (1.0, 0.80, 0.50), 4.6).light((0, -3.4, 3.6), (1.0, 0.72, 0.45), 4.0)
for s in (-1, 1):
    p.glow((s * 3.6, -0.7, MZ + 0.7), "#7a5a34", 1.6)
blade(p, "BROADWAY", 0, 5.55, 0.92, "#3a1f9c", "#ffd84a", 1.35, 0.9)
p.glow((0, -0.4, 10), "#ffb24a", 3.0)

# 光る画面のビル。画面は「く」の字につき出し、どちらから来てもよく見える


def screens(name, kinds, seed, h, body, edge, shop):
    p = Prop(name, ao=2.0, fine=6.0)
    r = random.Random(seed)
    p.add(box(10, 9.6, h).at(0, 6.0, 0).mat("plain", "#2b4f9a", 0.12, 0.3), box(10.1, 10.2, 0.8).at(0, 5.9, h).mat("plain", body, 0.5))
    for k in range(int((h - 5) / 1.7)):
        p.add(box(10.06, 9.7, 0.26).at(0, 6.0, 5 + k * 1.7).mat("plain", body, 0.45, 0.2))
        for s in (-1, 1):
            for y in (2.2, 4.2, 6.2):
                if r.random() < 0.6:
                    p.add(rect(1.7, 1.3, r.choice(WARM), 0.45).rz(90 * s).at(s * 5.012, y, 5.3 + k * 1.7))
    for s in (-1, 1):
        p.add(box(0.3, 1.2, 4.6).at(s * 4.85, 0.7, 0).mat("plain", body, 0.5))
    p.add(box(10, 1.2, 0.5).at(0, 0.7, 4.5).mat("plain", body, 0.5))
    shopfront(p, 10, **shop)
    z = 5.35
    for i, (a, b, hh) in enumerate(kinds):
        for s, kind in ((-1, a), (1, b)):
            screen(p, kind, 4.9, hh, (s * 2.42, -0.82, z), s * 24, edge=edge[i % len(edge)])
        p.add(slab([(-4.8, 1.3), (-4.8, 0.2), (0, -1.85), (4.8, 0.2), (4.8, 1.3)], 0.2).at(0, 0, z - 0.42).mat("plain", "#232a4a", 0.45, 0.3))
        z += hh + 0.62
    p.add(slab([(-4.8, 1.3), (-4.8, 0.2), (0, -1.85), (4.8, 0.2), (4.8, 1.3)], 0.2).at(0, 0, z - 0.42).mat("plain", "#232a4a", 0.45, 0.3))
    p.light((-1.5, -3.0, 6.0), edge[0], 4.2).light((1.5, -3.0, 10.5), edge[1], 5.0)
    return p, z


p, z = screens("ny_screen1", (("star", "crab", 6.2), ("bars", "heart", 4.4), ("tiles", "tiles", 2.4)), 21, 21, "#8a93c8", (PINK, AQUA, YELLOW), dict(inside="g_sundries", frame="#e8ecfa", word="TOYS", color="#ffe04a", board="#c42a7c"))
p.add(star(1.5, "#ffd84a", 1.0).at(0, 0.9, 23.2), star(1.5, "#ffd84a", 1.0).rz(180).at(0, 1.1, 23.2), box(0.2, 0.2, 1.4).at(0, 1.2, 21).mat("plain", IRON, 0.5))
p, z = screens("ny_screen2", (("shell", "star", 4.6), ("heart", "bars", 6.0), ("crab", "shell", 4.4)), 22, 23, "#b487c4", (AQUA, YELLOW, PINK), dict(inside="g_books", frame="#2c2350", word="MUSIC", color="#5ff0ff", board="#3a1a86"))

# 赤い大階段。段のふちが光り、うしろに画面の塔が立つ
p = Prop("ny_steps", ao=1.6, fine=6.0)
N = 11
for k in range(N):
    y0, z = 0.2 + k * 0.52, (k + 1) * 0.36
    p.add(box(9.0 - k * 0.12, 6.4 - k * 0.52, 0.36).at(0, y0 + (6.4 - k * 0.52) / 2, z - 0.36).mat("plain", "#ff2f3e", 0.22, 0, 0.42 + 0.02 * k), box(9.0 - k * 0.12, 0.05, 0.05).at(0, y0 - 0.02, z - 0.05).mat("plain", "#ffd0b8", 0.3, 0, 0.9))
for s in (-1, 1):
    p.add(box(0.36, 6.6, 0.34).at(s * 4.8, 3.4, 0).mat("granite", (0.95, 0.9, 0.95), 0.7))
    p.add(tube([(s * 4.68, 0.1, 1.0), (s * 4.2, 5.6, 4.9)], 0.05, 6).mat("plain", "#e8f0ff", 0.25, 0.6))
    for k in range(5):
        p.add(cyl(0.035, 1.0, 6).at(s * (4.68 - k * 0.12), 0.1 + k * 1.37, k * 0.97).mat("plain", "#e8f0ff", 0.25, 0.6))
p.add(box(10, 4.4, 24).at(0, 8.8, 0).mat("plain", "#28438c", 0.15, 0.3))
for k in range(10):
    p.add(box(10.06, 4.46, 0.24).at(0, 8.8, 4 + k * 2.1).mat("plain", "#7f8cc8", 0.45, 0.2))
r = random.Random(77)
for s in (-1, 1):
    for k in range(9):
        for y in (7.4, 9.0, 10.4):
            if r.random() < 0.7:
                p.add(rect(1.05, 1.5, r.choice(WARM), r.uniform(0.4, 0.6)).rz(90 * s).at(s * 5.02, y, 4.35 + k * 2.1))
screen(p, "shell", 7.4, 5.4, (0, 6.3, 5.2), 0, edge=YELLOW)
screen(p, "heart", 7.4, 5.0, (0, 6.3, 11.3), 0, edge=AQUA)
screen(p, "bars", 7.4, 4.6, (0, 6.3, 17.0), 0, edge=PINK)
p.light((0, -0.8, 1.6), "#ff3a48", 4.6).light((0, 2.5, 5.0), "#ffb060", 6.0)

# 道の上にわたした、電球のひも (下の端 6.6 m)
p = Prop("ny_string", ao=0, ground=False)
for y, k in ((0, 0), (5, 1)):
    pts = [Vector((-7.3 + 14.6 * i / 20, y * (i / 20 if k == 0 else 1 - i / 20) if y else 0, 8.6 - 7.2 * (i / 20) * (1 - i / 20))) for i in range(21)]
    p.add(tube(pts, 0.022, 4, False).mat("plain", "#1e2548", 0.6))
    for i, q in enumerate(pts[1:-1]):
        b = ball(0.13, 5, 3).at(q.x, q.y, q.z - 0.15).mat("plain", (PINK, YELLOW, AQUA, "#ffffff")[i % 4], 0.3, 0, 1.0)
        b.keep = i % 2 == 0
        p.add(b)

# --- 段々の摩天楼 ----------------------------------------------------------------


def deco(name, w, d, tiers, tint, seed, crown, lobby=False, tops="#7fe6ff"):
    """tiers = [(幅の割合, 高さ), …] 下から"""
    p = Prop(name, ao=3.0, fine=9.0)
    r = random.Random(seed)
    wall = ("granite", tint, 0.75)
    z = 0.0
    yc = d / 2
    for i, (k, h) in enumerate(tiers):
        W, D = w * k, d * k
        z0 = z if i or not lobby else 4.8
        p.add(box(W - 0.3, D - 0.3, h - (z0 - z)).at(0, yc, z0).mat("plain", "#24408a", 0.12, 0.3))
        n = max(3, round(W / 1.9))
        for s, L, at in ((0, W, lambda u: (u, yc - D / 2)), (-1, D, lambda u: (-W / 2, yc - u)), (1, D, lambda u: (W / 2, yc + u))):
            m = n if s == 0 else max(2, round(L / 3.2))
            for j in range(m + 1):  # 縦の柱
                x, y = at(-L / 2 + j * L / m)
                p.add(box(0.5, 0.5, h - (z0 - z) + 0.5).at(x, y + (0.1 if s == 0 else 0), z0).mat(*wall))
            fl = int((h - (z0 - z)) / 2.5)
            for f in range(fl):
                zz = z0 + 0.7 + f * 2.5
                if s == 0:
                    p.add(box(W - 0.2, 0.2, 0.55).at(0, yc - D / 2 + 0.12, zz - 0.62).mat(*wall))
                for j in range(m):
                    if r.random() < 0.52:
                        x, y = at(-L / 2 + (j + 0.5) * L / m)
                        q = rect(L / m - 0.7, 1.55, r.choice(WARM) if r.random() < 0.85 else "#b8e0ff", r.uniform(0.35, 0.62)).rz(90 * s)
                        q.keep = True
                        p.add(q.at(x + (0.02 - 0.15) * s, y + (0.13 if s == 0 else 0), zz))
        z += h
        p.add(box(W + 0.35, D + 0.35, 0.55).at(0, yc, z).mat("plain", CREAM if i % 2 else "#ffd9a8", 0.7, 0, 0.10))
    if crown == "spire":
        W = w * tiers[-1][0]
        for i in range(4):
            a = W * (0.82 - i * 0.19)
            p.add(box(a, a, 1.5).at(0, yc, z + 0.5 + i * 1.5).mat("plain", tops, 0.3, 0.1, 0.5))
            p.add(box(a + 0.2, a + 0.2, 0.18).at(0, yc, z + 1.9 + i * 1.5).mat("plain", "#f2f6ff", 0.4, 0.2, 0.3))
        p.add(lathe([(0.3, 0), (0.0, 6.5)], 6, False).at(0, yc, z + 6.4).mat("plain", "#e6eeff", 0.3, 0.5, 0.4))
        p.glow((0, yc, z + 12.6), "#ff5a5a", 1.4)
    elif crown == "scale":  # 重なった まるい飾り
        W = w * tiers[-1][0]
        for i in range(4):
            a, t = W * (0.98 - i * 0.2), z + 0.5 + i * 1.7
            p.add(upright([(-a / 2, 0)] + [(a / 2 * math.cos(PI - j * PI / 10), a * 0.72 * math.sin(j * PI / 10)) for j in range(1, 10)] + [(a / 2, 0)], a).at(0, yc, t).mat("plain", "#dbe6ff", 0.3, 0.3, 0.12))
            for j in range(3):
                x = (j - 1) * a * 0.27
                p.add(fan([(x - a * 0.08, t + a * 0.30), (x + a * 0.08, t + a * 0.30), (x, t + a * (0.52 if j == 1 else 0.46))], (x, t + a * 0.36), "#ffe9a8", 0.95).at(0, yc - a / 2 - 0.03, 0))
        p.add(lathe([(0.34, 0), (0.0, 8)], 6, False).at(0, yc, z + 7.0).mat("plain", "#eef4ff", 0.3, 0.5, 0.4))
    else:
        W = w * tiers[-1][0]
        p.add(box(W * 0.6, W * 0.6, 2.2).at(0, yc, z + 0.5).mat(*wall))
        tank(p, 0, yc, z + 2.6)
    if lobby:
        W, y = w * tiers[0][0], yc - d * tiers[0][0] / 2
        p.add(box(W, d - 1, 4.8).at(0, yc + 0.6, 0).mat("plain", "#7b74a8", 0.6), box(W + 0.2, 0.8, 0.5).at(0, y + 0.3, 4.5).mat("plain", GOLD, 0.4, 0.4, 0.2))
        for k in range(5):
            p.add(box(0.7, 0.8, 4.5).at(-W / 2 + 0.35 + k * (W - 0.7) / 4, y + 0.5, 0).mat("plain", "#c9b8dc", 0.45, 0, 0.06))
        for k in range(4):
            x = -W / 2 + 0.35 + (k + 0.5) * (W - 0.7) / 4
            p.add(rect(1.55, 3.3, "#ffd07a", 0.72).at(x, y + 1.02, 0.4))
            for a in (-52, -26, 0, 26, 52):  # 日の出の飾り
                t = math.radians(a)
                p.add(tube([(x, y + 0.96, 2.3), (x + 0.95 * math.sin(t), y + 0.96, 2.3 + 1.3 * math.cos(t))], 0.045, 4).mat("plain", "#b8652a", 0.4, 0.4))
            p.add(rect(1.55, 0.12, "#b8652a", 0.1).at(x, y + 0.97, 2.22), rect(0.09, 1.9, "#b8652a", 0.1).at(x, y + 0.97, 0.4))
        p.light((-2.4, y - 1.2, 2.4), (1.0, 0.74, 0.42), 3.6).light((2.4, y - 1.2, 2.4), (1.0, 0.74, 0.42), 3.6)
    return p


deco("ny_deco1", 10, 11, ((1.0, 17), (0.78, 7), (0.54, 5)), (0.98, 0.84, 0.80), 31, "tank", True)
deco("ny_deco2", 10, 11, ((1.0, 13), (0.8, 9), (0.56, 6)), (0.80, 0.84, 1.0), 32, "spire", True, "#ff9ad0")
deco("ny_tall1", 15, 15, ((1.0, 24), (0.76, 12), (0.52, 8)), (0.90, 0.84, 0.94), 33, "spire")
deco("ny_tall2", 14, 14, ((1.0, 20), (0.78, 12), (0.58, 9), (0.42, 5)), (0.98, 0.86, 0.80), 34, "scale")

# --- つり橋 --------------------------------------------------------------------

RED = "#c4564a"
# 川の水 (道の両わき)。x が川の流れの向き、長さ 24 m
p = Prop("ny_river", ao=0.4, ground=False, fine=8.0)
r = random.Random(8)
for s in (-1, 1):
    p.add(box(56, 24.4, 0.1).at(s * 34.4, 0, -2.75).mat("plain", "#1c4a9c", 0.08, 0.1, 0.10))
    for y in (-11.9, 11.9):
        p.add(box(56, 0.9, 3.1).at(s * 34.4, y, -2.95).mat("stonewall", (0.80, 0.80, 0.95), 0.9), box(56, 1.1, 0.2).at(s * 34.4, y, 0.0).mat("granite", (0.92, 0.92, 1.0), 0.8))
    for k in range(70):  # 水にうつる町明かり。向こう岸に近いほど多い
        x, y = s * (7.4 + 36 * r.random() ** 1.3), 11 - 21 * r.random() ** 1.7
        w, l = r.uniform(0.06, 0.16), r.uniform(1.0, 3.2)
        q = Part([(x - w, y, 0), (x, y - l / 2, 0), (x + w, y, 0), (x, y + l / 2, 0)], [(0, 1, 2, 3)])
        p.add(fit_normals(q, (0, 0, 1)).at(0, 0, -2.635).mat("plain", r.choice((*WARM, "#ff7ab8", "#6fd0ff")), 0.4, 0, r.uniform(0.25, 0.5)))

# 橋の道のわき。板ばりの歩道と、赤い鉄のらんかん
p = Prop("ny_deck", ao=0.9, fine=6.0)
for s in (-1, 1):
    p.add(box(1.75, 24, 0.05).at(s * 5.4, 0, 0).mat("planks", (0.95, 0.72, 0.56), 0.85, turn=True), box(0.5, 24.4, 0.9).at(s * 6.35, 0, -0.85).mat("plain", RED, 0.5, 0.15))
    for z in (0.12, 0.62, 1.18):
        p.add(box(0.12, 24, 0.10).at(s * 6.3, 0, z).mat("plain", RED, 0.5, 0.15, 0.04))
    for k in range(17):
        p.add(box(0.14, 0.14, 1.3).at(s * 6.3, -12 + k * 1.5, 0).mat("plain", RED, 0.5, 0.15, 0.04))
        if k < 16:
            for a, b in ((0.15, 1.15), (1.15, 0.15)):
                p.add(rod([(s * 6.3, -12 + k * 1.5, a), (s * 6.3, -10.5 + k * 1.5, b)], 0.04).mat("plain", RED, 0.5, 0.15, 0.04))
    for y in (-8.6, 8.6):  # らんかんの丸い灯
        p.add(cyl(0.07, 2.6, 8).at(s * 6.3, y, 0.2).mat("plain", IRON, 0.5, 0.4), ball(0.28, 12, 8).at(s * 6.3, y, 2.95).mat("plain", CREAM, 0.3, 0, 1.0))
        p.light((s * 5.9, y, 2.9), (0.8, 0.6, 0.4), 4.2).glow((s * 6.3, y - 0.1, 2.95), "#ffd890", 0.9)

# れんがの塔。道は、とがったアーチの下を通る (アーチの肩 8 m)
p = Prop("ny_tower", ao=2.0, fine=0)
STONE = ("stonewall", (1.18, 0.88, 0.72), 0.9)
TRIM = ("granite", (1.05, 0.88, 0.74), 0.8)
XI, XO, ZS, ZT, DP = 5.0, 8.6, 8.0, 20.0, 2.6
for s in (-1, 1):
    for i in range(7):  # 柱。下ほど太い
        g = 0.10 * max(0, 3 - i)
        p.add(box(XO - XI + g, DP + g * 2, ZT / 7).at(s * ((XI + XO) / 2 + g / 2), 0, i * ZT / 7).mat(*STONE))
    p.add(box(XO - XI + 0.6, DP + 0.7, 2.9).at(s * ((XI + XO) / 2 + 0.3), 0, -2.9).mat(*STONE), box(XO - XI + 0.44, DP + 0.6, 0.6).at(s * ((XI + XO) / 2 + 0.2), 0, 0).mat(*TRIM), box(XO - XI + 0.3, DP + 0.4, 0.3).at(s * (XI + XO) / 2, 0, 7.4).mat(*TRIM))
    for y in (-1, 1):
        for x in (XI + 0.5, XO - 0.5):  # 角の石
            for k in range(9 if y < 0 else 0):
                p.add(box(0.8 if k % 2 else 0.56, 0.12, 0.62).at(s * x, y * (DP / 2 + 0.03), 8.2 + k * 1.2).mat(*TRIM))
        for k in range(2):  # 塔の細い窓
            z = 10.6 + k * 4.2
            c = [(-0.34, 0), (0.34, 0), (0.34, 1.6), (0, 2.2), (-0.34, 1.6)]
            q = fan(c, (0, 0.9), "#ffcf7a", 0.8)
            p.add((q if y < 0 else q.rz(180)).at(s * 6.8, y * (DP / 2 + 0.04), z), box(1.1, 0.24, 0.18).at(s * 6.8, y * (DP / 2 + 0.06), z - 0.18).mat(*TRIM))
arch = lambda t: (XI * t, ZS + 5.6 * (1 - abs(t) ** 1.9) ** 0.72)  # とがったアーチ
for i in range(16):
    a, b = arch(-1 + i / 8), arch(-1 + (i + 1) / 8)
    p.add(upright([a, b, (b[0], ZT), (a[0], ZT)], DP).mat(*STONE))
    for y in (-1, 1):
        n0, n1 = (Vector((q[0], q[1] - ZS + 1.5)).normalized() * 0.62 for q in (a, b))
        p.add(upright([a, b, (b[0] + n1.x, b[1] + n1.y), (a[0] + n0.x, a[1] + n0.y)], 0.2).at(0, y * (DP / 2 + 0.04), 0).mat("granite", (1.12, 0.96, 0.80) if i % 2 else (0.98, 0.80, 0.66), 0.8))
for y in (-1, 1):
    p.add(star(0.95, "#ffd86a", 0.95).rz(0 if y < 0 else 180).at(0, y * (DP / 2 + 0.12), 16.6), disc(1.4, 1.4, "#33479c", 0.35, n=20).rz(0 if y < 0 else 180).at(0, y * (DP / 2 + 0.05), 16.6))
p.add(box(XO * 2 + 0.5, DP + 0.5, 0.5).at(0, 0, 18.4).mat(*TRIM), box(XO * 2 + 1.0, DP + 1.0, 0.7).at(0, 0, ZT).mat(*TRIM), box(XO * 2 + 0.2, DP + 0.2, 0.8).at(0, 0, ZT + 0.7).mat(*STONE))
for k in range(12):
    for y in (-1, 1):
        p.add(box(0.5, 0.4, 0.55).at(-XO + 0.4 + k * (XO * 2 - 0.8) / 11, y * (DP / 2 + 0.3), 19.5).mat(*TRIM))
for s in (-1, 1):
    p.add(ball(0.3, 10, 7).at(s * 7, 0, ZT + 1.9).mat("plain", "#ff5a4a", 0.3, 0, 1.0)).glow((s * 7, -0.2, ZT + 1.9), "#ff5a4a", 1.6)
    p.light((s * 5.6, -3.2, 4.0), (1.0, 0.62, 0.34), 7.0).light((s * 3.0, -2.6, 12), (1.0, 0.66, 0.40), 7.0).light((s * 3.6, 0, 8.6), (1.0, 0.70, 0.44), 5.0)

# つり綱。塔のてっぺんから、両はしの石の台へ
p = Prop("ny_cable", ao=0, ground=False)
cz = lambda y: 1.9 + 17.4 * (1 - abs(y) / 14.2) ** 1.75
for s in (-1, 1):
    X = s * 6.3
    for d in (-1, 1):
        ys = [d * (1.0 + 13.2 * i / 12) for i in range(13)]
        q = tube([(X, y, cz(y)) for y in ys], 0.13, 6, False).mat("plain", "#b4c0e0", 0.45, 0.2, 0.10)
        p.add(q)
        for k in range(1, 9):  # まっすぐ下がる綱
            y = d * (1.0 + k * 1.45)
            q = post(X, y, 1.2, cz(y) - 1.2, 0.045).mat("plain", "#c8d2ea", 0.5, 0.2, 0.10)
            p.add(q)
        for k in range(1, 7):  # 塔から ななめに広がる綱
            p.add(rod([(X, d * 1.2, 18.0 - k * 0.25), (X, d * (1.6 + k * 1.7), 1.2)], 0.035).mat("plain", "#b8c6e6", 0.5, 0.2, 0.08))
        for i in range(20):  # 綱にそった明かり
            y = d * (1.2 + 12.8 * i / 19)
            q = ball(0.14, 5, 3).at(X, y, cz(y) + 0.2).mat("plain", "#fff0b8", 0.3, 0, 1.0)
            q.keep = i % 2 == 0
            p.add(q)
        for i in range(4):
            y = d * (2.4 + 3.2 * i)
            p.glow((X, y, cz(y) + 0.2), "#ffd98a", 0.7)
        p.add(box(1.5, 1.9, 2.2, 0.08).at(s * 6.45, d * 14.0, 0).mat(*STONE), box(1.8, 2.2, 0.3, 0.05).at(s * 6.45, d * 14.0, 2.2).mat(*TRIM))

# 対岸の家なみ。川にむかって立つ。こちらから正面が見える
p = Prop("ny_quay", ao=1.6, fine=6.0)
r = random.Random(41)
x = -16.0
i = 0
while x < 15.5:
    w = r.choice((3.6, 4.2, 5.0))
    fl = r.choice((3, 4, 4, 5))
    h = 1.0 + fl * 2.5
    t = ((1.05, 0.60, 0.52), (0.86, 0.80, 0.98), (1.08, 0.84, 0.62), (0.78, 0.92, 1.0), (1.05, 0.68, 0.74))[i % 5]
    p.add(box(w - 0.05, 2.2, h).at(x + w / 2, 1.1, 0).mat("brick", t, 0.85), box(w + 0.1, 0.5, 0.35).at(x + w / 2, 0, h - 0.1).mat("plain", CREAM, 0.7))
    n = 2 if w < 4.5 else 3
    for f in range(fl):
        for k in range(n):
            q = rect(0.95, 1.45, r.choice(WARM), r.uniform(0.45, 0.7)) if r.random() < 0.72 else rect(0.95, 1.45, DARK, 0.05)
            q.keep = True
            p.add(q.at(x + (k + 0.5) * w / n, -0.03, 0.8 + f * 2.5), rect(0.06, 1.45, "#2a3252", 0).at(x + (k + 0.5) * w / n, -0.05, 0.8 + f * 2.5), rect(1.15, 0.14, CREAM, 0.05).at(x + (k + 0.5) * w / n, -0.04, 0.66 + f * 2.5))
    if i % 3 == 1:
        tank(p, x + w / 2, 1.2, h, 0.6)
    x += w
    i += 1
for k in range(9):
    p.add(cyl(0.05, 1.7, 6).at(-15 + k * 3.75, -1.6, 0).mat("plain", IRON, 0.5, 0.3), ball(0.2, 8, 6).at(-15 + k * 3.75, -1.6, 1.85).mat("plain", CREAM, 0.3, 0, 1.0))
p.light((-8, -1.8, 2.4), (1.0, 0.72, 0.42), 5).light((4, -1.8, 2.4), (1.0, 0.72, 0.42), 5)

# 小さな引き船
p = Prop("ny_boat", ao=0.8, ground=False, fine=3.0)
p.add(*[q.mat("plain", "#e0483c", 0.45, 0, 0.12) for q in (hull(6.4, 2.6, 1.3, thick=0.08),)], box(2.1, 5.0, 0.1).at(0, 0.5, 1.05).mat("planks", (0.9, 0.66, 0.5), 0.8))
p.add(box(1.5, 2.4, 1.3, 0.1).at(0, 0.2, 1.1).mat("plain", "#fff4e0", 0.5, 0, 0.12), box(1.2, 1.2, 1.0, 0.08).at(0, -0.2, 2.4).mat("plain", "#fff4e0", 0.5, 0, 0.12), box(1.45, 1.5, 0.12).at(0, -0.2, 3.4).mat("plain", "#2f6fd0", 0.5))
p.add(cyl(0.3, 1.5, 10).at(0, 1.3, 2.3).mat("plain", "#e0483c", 0.5, 0, 0.1), cyl(0.31, 0.3, 10).at(0, 1.3, 3.3).mat("plain", "#ffffff", 0.5, 0, 0.1))
for s in (-1, 1):
    for y in (-0.4, 0.8):
        p.add(rect(0.6, 0.5, "#ffd98a", 0.9).rz(90 * s).at(s * 0.76, y, 1.6))
    p.add(rect(0.7, 0.5, "#ffd98a", 0.9).rz(90 * s).at(s * 0.61, -0.2, 2.65))
p.add(rect(0.9, 0.5, "#ffd98a", 0.9).at(0, -0.82, 2.65)).glow((0, -0.9, 3.8), "#ffd890", 0.8)

# --- 高架の駅 ---------------------------------------------------------------------

EL = "#3f8f80"


def lattice(p, x, y, z0, z1, w=0.7, c=EL):
    """山形の鉄を組んだ、あみ目の柱"""
    for a in (-1, 1):
        for b in (-1, 1):
            p.add(box(0.14, 0.14, z1 - z0).at(x + a * w / 2, y + b * w / 2, z0).mat("plain", c, 0.5, 0.1))
    n = max(1, round((z1 - z0) / 1.1))
    for k in range(n):
        a, b = z0 + k * (z1 - z0) / n, z0 + (k + 1) * (z1 - z0) / n
        for s in (-1, 1):
            u, v = ((a, b) if (k + s) % 2 else (b, a))
            p.add(rod([(x - w / 2, y + s * w / 2, u), (x + w / 2, y + s * w / 2, v)], 0.055).mat("plain", c, 0.5, 0.1), rod([(x + s * w / 2, y - w / 2, u), (x + s * w / 2, y + w / 2, v)], 0.055).mat("plain", c, 0.5, 0.1))


def bullet(p, ch, r, c, at, rz=0.0, ink="#ffffff"):
    """路線の丸い記号。at = 丸の真ん中"""
    p.add(disc(r, r, c, 0.75, n=20).at(0, -0.02, 0).rz(rz).at(*at))
    lettering(p, ch, r * 1.35, ink, (at[0], at[1], at[2] - r * 0.60), rz, 0.09, 0.9)


p = Prop("ny_el", ao=2.0, fine=12.0)
HALF, Z = 30, 6.75
p.add(box(HALF * 2, 6.2, 0.24).at(0, 0, Z).mat("planks", (0.62, 0.52, 0.52), 0.9))
for y in (-3.1, 3.1):
    for z, h in ((Z - 1.35, 0.24), (Z + 0.16, 0.24)):
        p.add(box(HALF * 2, 0.36, h).at(0, y, z).mat("plain", EL, 0.5, 0.1))
    n = 30 if y < 0 else 0
    for k in range(n + 1 if n else 0):  # 三角に組んだけた
        x = -HALF + k * 2.0
        p.add(box(0.16, 0.3, 1.4).at(x, y, Z - 1.2).mat("plain", EL, 0.5, 0.1))
        if k < n:
            u, v = (Z - 1.15, Z + 0.15) if k % 2 else (Z + 0.15, Z - 1.15)
            p.add(rod([(x, y, u), (x + 2, y, v)], 0.09).mat("plain", EL, 0.5, 0.1))
    p.add(rod([(-HALF, y, Z + 1.45), (HALF, y, Z + 1.45)], 0.05).mat("plain", "#9fd8cc", 0.5, 0.2))
    for k in range(20):
        p.add(post(-HALF + 1.5 + k * 3, y, Z + 0.4, 1.1).mat("plain", "#9fd8cc", 0.5, 0.2))
for s in (-1, 1):
    for x in (5.7, 14.5, 24):
        for y in (-2.5, 2.5):
            if x < 14:
                lattice(p, s * x, y, 0.5, Z - 1.3)
            else:
                p.add(box(0.6, 0.6, Z - 1.8).at(s * x, y, 0.5).mat("plain", EL, 0.5, 0.1))
            p.add(box(1.2, 1.2, 0.55).at(s * x, y, 0).mat("granite", (0.95, 0.9, 0.95), 0.8), box(1.1, 1.0, 0.16).at(s * x, y, Z - 1.42).mat("plain", EL, 0.5, 0.1))
        p.add(box(0.3, 5.4, 0.4).at(s * x, 0, Z - 1.3).mat("plain", EL, 0.5, 0.1))
    for y in (-3.1, 3.1):  # 道の上の、弓なりのすじかい
        pts = [(s * (5.35 - 2.6 * math.sin(a * PI / 12)), y, Z - 1.35 - 0.0 - 1.9 * (1 - math.sin(a * PI / 12)) ** 1.6) for a in range(7)]
        p.add(tube(pts, 0.09, 5).mat("plain", EL, 0.5, 0.1))
    p.add(box(0.5, 0.3, 0.12).at(s * 2.4, 0, Z - 0.35).mat("plain", CREAM, 0.4, 0, 1.0)).light((s * 2.4, 0, 5.2), (1.0, 0.84, 0.6), 4.0).light((s * 6.0, -4.4, 4.0), AQUA, 4.0)
for s, rz in ((-1, 0), (1, 180)):  # 道の上の看板
    p.add(box(5.4, 0.14, 1.3, 0.04).at(0, s * 3.42, Z - 1.18).mat("plain", "#1d2c7c", 0.4, 0, 0.35), box(5.2, 0.04, 0.09).at(0, s * 3.51, Z - 1.10).mat("plain", YELLOW, 0.4, 0, 0.9), box(5.2, 0.04, 0.09).at(0, s * 3.51, Z - 0.02).mat("plain", YELLOW, 0.4, 0, 0.9))
    lettering(p, "RIVER ST", 0.74, "#ffffff", (0.42 * -s, s * 3.50, Z - 0.90), rz, 0.06, 0.8)  # 駅の名前
    bullet(p, "K", 0.42, "#ff7a2e", (2.16 * s, s * 3.50, Z - 0.54), rz)
for y in (-1.4, 1.4):  # 線路
    for d in (-0.62, 0.62):
        p.add(box(HALF * 2, 0.1, 0.14).at(0, y + d, Z + 0.24).mat("plain", "#aab6d2", 0.3, 0.6))
# 駅舎とホーム (左右の、道から外れた所)
for s in (-1, 1):
    x = s * 13.5
    p.add(box(12, 2.1, 0.2).at(x, -4.1, Z + 0.35).mat("planks", (0.95, 0.72, 0.56), 0.85), box(12, 0.3, 0.5).at(x, -5.1, Z - 0.1).mat("plain", EL, 0.5, 0.1))
    p.add(box(11.4, 0.2, 1.1).at(x, -5.0, Z + 0.55).mat("plain", "#e2574a", 0.6, 0, 0.12))
    for k in range(6):
        u = x - 4.9 + k * 1.96
        p.add(box(0.16, 0.16, 2.9).at(u - 0.98, -5.0, Z + 0.5).mat("plain", CREAM, 0.6), rect(1.5, 1.15, "#ffd98a", 0.6).at(u, -5.04, Z + 1.75))
    p.add(slab([(-6.4, -1.5), (6.4, -1.5), (6.4, 0), (-6.4, 0)], 0.14).rx(16).at(x, -4.1, Z + 3.35).mat("corrugated", (0.42, 0.78, 0.74), 0.6), slab([(-6.4, 0), (6.4, 0), (6.4, 1.5), (-6.4, 1.5)], 0.14).rx(-16).at(x, -4.1, Z + 3.35).mat("corrugated", (0.42, 0.78, 0.74), 0.6))
    p.add(box(6, 0.1, 0.9, 0.03).at(x, -5.2, Z + 0.66).mat("plain", "#1d2c7c", 0.4, 0, 0.3), star(0.28, YELLOW, 0.8, -2.5, Z + 1.1).at(x, -5.27, 0), star(0.28, YELLOW, 0.8, 2.5, Z + 1.1).at(x, -5.27, 0))
    lettering(p, "RIVER ST", 0.5, "#ffffff", (x, -5.27, Z + 0.86), 0, 0.03, 0.7)
    p.add(box(0.3, 0.3, Z + 0.3).at(x + s * 5.4, -5, 0).mat("plain", EL, 0.5, 0.1), box(0.3, 0.3, Z + 0.3).at(x, -5, 0).mat("plain", EL, 0.5, 0.1))

# ホームから下りる階段と、丸い灯の入口 (x が -X へ下りる向き)
p = Prop("ny_stairs", ao=1.2, fine=4.0)
RUN, RISE = 8.6, 7.0
for k in range(18):
    p.add(box(RUN / 18 + 0.06, 1.5, 0.12).at((k + 0.5) * RUN / 18, 0, (k + 1) * RISE / 18 - 0.12).mat("planks", (0.95, 0.74, 0.6), 0.8))
for y in (-0.8, 0.8):
    p.add(tube([(0, y, 0.1), (RUN, y, RISE)], 0.13, 4).mat("plain", EL, 0.5, 0.1), tube([(0, y, 1.1), (RUN, y, RISE + 1.0)], 0.05, 5).mat("plain", "#9fd8cc", 0.5, 0.2))
    for k in range(12):
        p.add(post((k + 0.3) * RUN / 12, y, (k + 0.3) * RISE / 12 + 0.1, 1.0).mat("plain", "#9fd8cc", 0.5, 0.2))
    p.add(cyl(0.09, 2.3, 8).at(-0.15, y, 0).mat("plain", EL, 0.5, 0.2), ball(0.27, 12, 8).at(-0.15, y, 2.5).mat("plain", "#fff0c8", 0.3, 0, 0.95)).glow((-0.15, y, 2.5), "#c8965a", 0.9)
    p.add(box(0.2, 0.2, 3.4).at(RUN * 0.5, y, 0).mat("plain", EL, 0.5, 0.1))
p.add(box(0.12, 1.9, 0.62, 0.03).at(-0.15, 0, 2.95).mat("plain", "#1d2c7c", 0.4, 0, 0.3), *[shed(text("TRAINS", 0.34, 0.04, "#ffffff", 0.8), lambda n, c: n.y > -0.9).rz(-90).at(-0.23, 0, 3.10) for _ in (0,)])
p.light((-0.9, 0, 2.3), (1.0, 0.78, 0.46), 3.2)

# 公園の入口。石の柱と鉄の門
p = Prop("ny_parkgate", ao=1.4, fine=6.0)
for s in (-1, 1):
    p.add(box(1.0, 1.0, 3.5, 0.05).at(s * 1.95, 0, 0).mat("stonewall", (1.0, 0.92, 0.98), 0.85), box(1.3, 1.3, 0.3, 0.05).at(s * 1.95, 0, 3.5).mat("granite", (1.05, 0.98, 1.0), 0.8), ball(0.38, 14, 9).at(s * 1.95, 0, 4.2).mat("plain", CREAM, 0.3, 0, 1.0))
    p.light((s * 1.95, -1.2, 3.6), (1.0, 0.80, 0.52), 4.4).glow((s * 1.95, -0.2, 4.2), "#ffd890", 1.1)
    p.add(box(2.6, 0.6, 1.0).at(s * 3.7, 0, 0).mat("stonewall", (1.0, 0.92, 0.98), 0.85), box(2.6, 0.75, 0.16).at(s * 3.7, 0, 1.0).mat("granite", (1.05, 0.98, 1.0), 0.8))
    for k in range(8):
        p.add(post(s * (2.6 + k * 0.33), 0, 1.15, 1.0, 0.04).mat("plain", IRON, 0.5, 0.3), lathe([(0.07, 0), (0, 0.18)], 3, False).at(s * (2.6 + k * 0.33), 0, 2.15).mat("plain", GOLD, 0.4, 0.4, 0.2))
    p.add(box(2.6, 0.07, 0.07).at(s * 3.7, 0, 2.0).mat("plain", IRON, 0.5, 0.3))
for r_ in (0, 0.42):
    p.add(tube([(1.95 * math.cos(a * PI / 12), 0, 3.75 + (1.35 + r_) * math.sin(a * PI / 12)) for a in range(13)], 0.07, 5).mat("plain", IRON, 0.5, 0.3))
p.add(box(2.7, 0.1, 0.94, 0.03).at(0, 0, 3.86).mat("plain", "#1f5a48", 0.5, 0, 0.12))
for ry in (0, 180):
    p.add(shed(text("PARK", 0.72, 0.05, "#ffe08a", 0.9), lambda n, c: n.y > -0.9).at(0, -0.075, 3.98).rz(ry))
p.add(box(10, 11, 0.05).at(0, 5.9, 0).mat("plain", "#3f8f58", 0.95), box(2.6, 11, 0.07).at(0, 5.9, 0).mat("granite", (0.98, 0.84, 0.74), 0.9))
for k in range(3):  # 小道の灯
    for s in (-1, 1):
        p.add(cyl(0.05, 2.0, 6).at(s * 1.6, 2.5 + k * 3.4, 0).mat("plain", IRON, 0.5, 0.3), ball(0.19, 8, 6).at(s * 1.6, 2.5 + k * 3.4, 2.1).mat("plain", CREAM, 0.3, 0, 1.0))
p.light((0, 4, 2.6), (1.0, 0.80, 0.5), 5.0)


def tree(name, h, wide, n, seed, tone=(0.85, 1.25, 0.95)):
    """街路樹。小さな明かりを、枝にからめる"""
    p = Prop(name, ao=1.4, fine=0, ao_power=0.6)
    r = random.Random(seed)
    bark = ("cedarbark", (0.70, 0.52, 0.48), 0.95)
    top = Vector((0.05, 0, h * 0.45))
    p.add(tube([(0, 0, 0), (0.06, 0, h * 0.22), tuple(top)], [0.2, 0.14, 0.11], 7).mat(*bark))
    tips = [Vector((0, 0, h * 0.9))]
    for i in range(n):
        a, k = i * 2.4 + r.uniform(-0.2, 0.2), wide * r.uniform(0.45, 0.95)
        e = Vector((math.cos(a) * k, math.sin(a) * k, h * r.uniform(0.58, 0.85)))
        p.add(tube([tuple(top), tuple(top.lerp(e, 0.5) + Vector((0, 0, 0.25))), tuple(e)], [0.08, 0.05, 0.02], 5).mat(*bark))
        tips.append(e)
    for e in tips:
        for k in range(9):
            d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 0.6))).normalized()
            c0 = e + d * wide * (0.02 + 0.04 * k)
            w = wide * r.uniform(0.75, 1.05)
            side = Vector((-d.y, d.x, 0.2 * r.uniform(-1, 1))).normalized()
            up = side.cross(d).normalized() * (1 if side.cross(d).z >= 0 else -1)
            up = (up + Vector((0, 0, 0.35))).normalized()
            t = min(1, max(0, (c0.z - h * 0.4) / (h * 0.7))) * 0.5 + 0.6
            p.card(("leafA", "broadleaf")[k % 2], [c0 - side * w / 2 - up * w * 0.4, c0 + side * w / 2 - up * w * 0.4, c0 + side * w / 2 + up * w * 0.4, c0 - side * w / 2 + up * w * 0.4],
                   lambda v, e=e: (v - e).normalized() * 0.6 + Vector((0, 0, 0.6)), tuple(c * t for c in tone), (0.2, 0.2, 0.4, 0.4))
    for k in range(34):
        a, z = r.uniform(0, 2 * PI), r.uniform(0.42, 1.0)
        rr = wide * 1.12 * math.sqrt(max(0.05, 1 - ((z - 0.68) / 0.40) ** 2)) * r.uniform(0.85, 1.05)
        p.add(ball(0.055, 4, 2).at(math.cos(a) * rr, math.sin(a) * rr, z * h).mat("plain", "#ffe6a0", 0.3, 0, 1.0))
    for k in range(5):
        a = k * 2.4
        p.glow((math.cos(a) * wide * 0.9, math.sin(a) * wide * 0.9, h * (0.55 + 0.09 * k)), "#ffcf78", 0.42)
    p.light((0, 0, h * 0.55), (1.0, 0.78, 0.46), 2.6)
    return p


tree("ny_tree1", 4.6, 1.35, 6, 3)
tree("ny_tree2", 6.6, 2.2, 8, 9, (0.75, 1.2, 1.0))

# --- 通りの小物 ------------------------------------------------------------------

# 街灯。首のまがった古い形で、しずく形の灯が下がる
p = Prop("ny_lamp", ao=0.8)
POST = ("plain", "#2f7a80", 0.45, 0.2)
p.add(lathe([(0.24, 0), (0.24, 0.25), (0.15, 0.4), (0.13, 1.0), (0.08, 1.15), (0.06, 5.2)], 10).mat(*POST), tube([(0, 0, 5.1), (0, 0, 5.7), (0, -0.16, 6.05), (0, -0.48, 6.18), (0, -0.78, 6.0), (0, -0.85, 5.72)], 0.05, 6).mat(*POST))
p.add(tube([(0, -0.02, 5.0), (0, -0.3, 5.3), (0, -0.2, 5.62), (0, -0.05, 5.5)], 0.03, 5).mat(*POST), lathe([(0.0, 0.30), (0.10, 0.28), (0.34, 0.0)][::-1], 12, False).at(0, -0.85, 5.45).mat(*POST))
p.add(lathe([(0, 0), (0.15, 0.05), (0.24, 0.22), (0.25, 0.40)], 12, False, sharp=180).at(0, -0.85, 5.06).mat("plain", "#fff0c8", 0.3, 0, 1.0))
p.glow((0, -0.85, 5.2), "#c8965a", 0.9).light((0, -1.3, 4.3), (0.80, 0.60, 0.40), 5.0)
p.add(box(0.03, 0.6, 0.03).at(0.02, 0.34, 4.3).mat(*POST), box(0.035, 0.52, 1.35).at(0.02, 0.36, 2.92).mat("fabric", "#3a49d8", 0.85, 0, 0.18))
for s in (-1, 1):
    p.add(star(0.19, "#ffd84a", 0.8).rz(90 * s).at(0.02 + s * 0.025, 0.36, 3.6))

# 車の信号。黄色い箱が、腕の先からさがる (下の端 5 m)
p = Prop("ny_signal", ao=0.6)
p.add(lathe([(0.2, 0), (0.2, 0.3), (0.1, 0.45), (0.08, 6.6)], 10).mat("plain", "#7d8cb0", 0.45, 0.4), tube([(0, 0, 6.2), (0, -1.6, 6.5), (0, -3.2, 6.55)], 0.06, 7).mat("plain", "#7d8cb0", 0.45, 0.4))
for y in (-2.0, -3.1):
    p.add(box(0.36, 0.40, 1.16, 0.06, 2).at(0, y, 5.25).mat("plain", "#ffb91c", 0.4, 0, 0.18), box(0.06, 0.06, 0.2).at(0, y, 6.38).mat("plain", "#7d8cb0", 0.45, 0.4))
    for k, c in enumerate(("#1fe58a", "#6a5414", "#6a1a16")):
        for s in (-1, 1):
            p.add(disc(0.125, 0.125, c, 1.0 if k == 0 else 0.1, n=12).rz(90 * s).at(s * 0.20, y, 5.46 + k * 0.36), lathe([(0.15, 0), (0.15, 0.16)], 10, False, 200).rx(90).rz(90 * s).at(s * 0.18, y, 5.46 + k * 0.36).mat("plain", "#33406a", 0.5))
    p.glow((0.28, y, 5.46), "#38ff9c", 0.45).glow((-0.28, y, 5.46), "#38ff9c", 0.45)
p.add(box(0.34, 0.34, 0.5, 0.04).at(0, -0.2, 2.5).mat("plain", "#ffb91c", 0.4, 0, 0.15))

p = Prop("ny_hydrant", ao=0.5)
HY = ("plain", "#ff4a36", 0.4, 0, 0.12)
p.add(lathe([(0.22, 0), (0.22, 0.08), (0.15, 0.12), (0.15, 0.58), (0.19, 0.60), (0.19, 0.66), (0.14, 0.72), (0.08, 0.84), (0.05, 0.92)], 14).mat(*HY), box(0.5, 0.14, 0.14, 0.04).at(0, 0, 0.40).mat(*HY), cyl(0.09, 0.12, 10).rx(90).at(0, -0.14, 0.44).mat("plain", GOLD, 0.35, 0.5, 0.1))
for s in (-1, 1):
    p.add(cyl(0.08, 0.06, 10).ry(90 * s).at(s * 0.24, 0, 0.47).mat("plain", GOLD, 0.35, 0.5, 0.1))

# 湯気の出る、しま模様のえんとつ
p = Prop("ny_steam", ao=0.6)
for k in range(5):
    p.add(cyl(0.30, 0.5, 14).at(0, 0, 0.12 + k * 0.5).mat("plain", ("#ff7a2a", "#ffffff")[k % 2], 0.5, 0, 0.15))
p.add(cyl(0.5, 0.12, 14).mat("plain", "#33406a", 0.6), cyl(0.34, 0.08, 14).at(0, 0, 2.6).mat("plain", "#33406a", 0.5))
for k in range(6):
    p.glow((0.14 * math.sin(k * 1.9) + 0.05 * k, 0.1 * math.cos(k * 1.4), 2.75 + k * 0.42), ("#34343c", "#3c3a42")[k % 2], 0.55 + k * 0.17)
p.add(box(0.7, 0.05, 0.5, 0.02).at(0, -0.55, 0.45).mat("plain", "#ff7a2a", 0.5, 0, 0.2), *[box(0.05, 0.05, 0.6).at(s * 0.28, -0.5, 0).mat("plain", "#33406a", 0.5) for s in (-1, 1)], box(0.6, 0.06, 0.12).at(0, -0.55, 0.62).mat("plain", "#ffffff", 0.5, 0, 0.3))

# 新聞入れの箱 (色ちがいの 3 つ)
p = Prop("ny_boxes", ao=0.5)
for k, c in enumerate(("#ff4a6a", "#2f8dff", "#ffc21f")):
    x = (k - 1) * 0.62
    p.add(box(0.5, 0.46, 0.72, 0.04).at(x, 0, 0.34).mat("plain", c, 0.4, 0, 0.12), box(0.1, 0.1, 0.34).at(x, 0, 0).mat("plain", "#33406a", 0.5), box(0.4, 0.36, 0.05).at(x, 0, 0).mat("plain", "#33406a", 0.5))
    p.add(rect(0.38, 0.32, "#fff2d0", 0.35).at(x, -0.235, 0.66), rect(0.38, 0.05, "#33406a", 0).at(x, -0.24, 0.58), (star, heart, disc)[k](*((0.10, 0.10) if k == 2 else (0.10,)), c, 0.4).at(x, -0.24, 0.82))

# 歩道のごみ箱 (あみ目)
p = Prop("ny_bin", ao=0.4)
p.add(cyl(0.24, 0.7, 12, 0.30).at(0, 0, 0.04).mat("plain", "#274a72", 0.6, 0.1), lathe([(0.32, 0), (0.33, 0.05), (0.30, 0.07)], 12, False).at(0, 0, 0.72).mat("plain", "#7fb0d8", 0.5, 0.2))
for k in range(12):
    a = k * PI / 6
    p.add(rod([(0.25 * math.cos(a), 0.25 * math.sin(a), 0.05), (0.31 * math.cos(a), 0.31 * math.sin(a), 0.74)], 0.014).mat("plain", "#7fb0d8", 0.5, 0.2))

# ホットドッグの屋台と、しまのかさ
p = Prop("ny_cart", ao=0.8)
p.add(box(1.9, 0.95, 0.8, 0.05).at(0, 0, 0.42).mat("plain", "#dfe8f6", 0.25, 0.5), box(1.94, 0.99, 0.2).at(0, 0, 0.86).mat("plain", "#ff4a36", 0.4, 0, 0.2), box(2.0, 1.05, 0.06).at(0, 0, 1.22).mat("plain", "#eef4ff", 0.25, 0.5))
for s in (-1, 1):
    for q in wheel(0.32, 0.12, "#ffd65a"):
        p.add(q.rz(90).at(s * 0.6, -0.42, 0))
p.add(cyl(0.14, 1.2, 10).ry(90).at(-0.6, -0.46, 0.68).scale(1, 1, 1).mat("plain", "#ffcf86", 0.6, 0, 0.35), cyl(0.085, 1.42, 10).ry(90).at(-0.71, -0.54, 0.74).mat("plain", "#e0482e", 0.45, 0, 0.3))
p.add(tube([(-0.6 + 0.1 * k, -0.62 - 0.0, 0.76 + 0.04 * (-1) ** k) for k in range(13)], 0.022, 4).mat("plain", "#ffd21f", 0.4, 0, 0.7))
for k in range(4):
    p.add(cyl(0.06, 0.24, 8, 0.035).at(0.2 + k * 0.17, 0.2, 1.28).mat("plain", ("#ff3a2a", "#ffd21f", "#ff3a2a", "#6ad05a")[k], 0.4, 0, 0.2))
parasol(p, -0.35, 0.1, 1.2, 1.25, 1.7, "#ff4a36", "#ffd84a", n=8)
p.light((0, -0.6, 2.0), (1.0, 0.75, 0.45), 2.6)

p = Prop("ny_bench", ao=0.5)
for k in range(3):
    p.add(box(1.8, 0.13, 0.05).at(0, -0.2 + k * 0.17, 0.44).mat("planks", (1.0, 0.74, 0.56), 0.8), box(1.8, 0.05, 0.12).at(0, 0.24 + k * 0.03, 0.56 + k * 0.16).mat("planks", (1.0, 0.74, 0.56), 0.8))
for s in (-1, 1):
    p.add(box(0.08, 0.5, 0.44).at(s * 0.75, 0, 0).mat("plain", IRON, 0.5, 0.3), box(0.08, 0.06, 0.55).at(s * 0.75, 0.3, 0.42).mat("plain", IRON, 0.5, 0.3))

# 植えこみ
p = Prop("ny_planter", ao=0.5)
p.add(box(2.6, 0.7, 0.42, 0.04).mat("granite", (0.92, 0.88, 1.0), 0.8), box(2.62, 0.72, 0.06).at(0, 0, 0.30).mat("plain", GOLD, 0.4, 0.3, 0.3))
for k in range(4):
    p.cross("flowers", -0.95 + k * 0.63, 0, 0.36, 0.95, 0.75, 2, k, (1.1, 1.0, 1.15), 0.4)

# 境目の門。電球のアーチに「NEW YORK」
p = Prop("gate_newyork", ao=1.2, fine=8.0)
for s in (-1, 1):
    p.add(box(1.2, 1.2, 0.8, 0.06).at(s * 4.95, 0, 0).mat("granite", (0.92, 0.88, 1.0), 0.8), box(0.9, 0.9, 0.12, 0.03).at(s * 4.95, 0, 0.8).mat("plain", GOLD, 0.4, 0.4, 0.3))
    lattice(p, s * 4.95, 0, 0.9, 6.0, 0.62, "#5a6ad0")
    p.add(box(1.0, 1.0, 0.25, 0.04).at(s * 4.95, 0, 6.0).mat("plain", GOLD, 0.4, 0.4, 0.35))
    for ry in (0, 180):
        p.add(star(0.95, "#ffd84a", 1.0).at(0, -0.22, 0).rz(ry).at(s * 4.95, 0, 7.1), star(0.60, "#ff5aa0", 1.0).at(0, -0.27, 0).rz(ry).at(s * 4.95, 0, 7.1))
    p.add(cyl(0.95, 0.3, 20).rx(90).at(s * 4.95, 0.15, 7.1).mat("plain", "#2a2a80", 0.4, 0, 0.25))
    p.glow((s * 4.95, -0.4, 7.1), "#8a5c2c", 1.5).light((s * 4.6, -1.4, 5.4), (1.0, 0.6, 0.55), 5.0).light((s * 4.6, 1.4, 5.4), (0.6, 0.5, 1.0), 5.0)
up_ = lambda x: 5.35 + 1.05 * (1 - (x / 4.6) ** 2)  # 弓なりの下のふち
for k in range(18):
    x0, x1 = -4.5 + k * 0.5, -4.0 + k * 0.5
    p.add(shed(upright([(x0, up_(x0)), (x1, up_(x1)), (x1, up_(x1) + 1.9), (x0, up_(x0) + 1.9)], 0.3), lambda n, c: abs(n.x) > 0.95).mat("plain", "#27247e", 0.4, 0, 0.28))
for o, c in ((-0.06, PINK), (1.96, AQUA)):
    p.add(tube([(-4.5 + k * 0.5, 0, up_(-4.5 + k * 0.5) + o) for k in range(19)], 0.10, 6).mat("plain", c, 0.35, 0, 1.0))
adv = [0.86, 0.72, 1.06, 0.42, 0.78, 0.90, 0.80, 0.78]  # 字ごとの幅
tot = sum(adv)
for ry in (0, 180):
    x = -tot / 2
    for ch, a in zip("NEW YORK", adv):
        u = (x + a / 2) * 1.22
        if ch != " ":
            q = text(ch, 1.42, 0.12, "#fff0b0", 1.0).ry(math.degrees(2 * 1.05 * u / 4.6 ** 2) * 0.9)
            p.add(q.at(u, -0.23, up_(u) + 0.30).rz(ry))
        x += a
    for k in range(29):
        u = -4.4 + k * 8.8 / 28
        if ry == 0:
            p.add(*[bulb(u, -0.2, up_(u) + o, 0.07) for o in (0.13, 1.76)])
p.glow((0, 0.6, 7.3), "#5a3a5c", 3.4)

# 建物の、道から見えない面 (うしろ・高い所の上・地面の下) を捨てる
for n in ("brick1", "brick2", "brick3", "brick4", "diner", "hotel", "theater", "screen1", "screen2", "steps", "deco1", "deco2", "tall1", "tall2", "quay"):
    for q in REGISTRY[f"ny_{n}"].parts:
        shed(q, lambda n, c: n.y > 0.95 or (n.z > 0.95 and c.z > 11) or (n.z < -0.95 and c.z < 0.3))
for q in REGISTRY["ny_el"].parts:  # 駅舎の後ろがわ
    shed(q, lambda n, c: n.y > 0.95 and c.z > 7.3)

p = Prop("newyork_sill", ao=0.2, ground=False)
for k in range(12):
    p.add(box(0.93, 0.62, 0.30).at((k - 5.5) * 0.95, 0, -0.27).mat("granite", (0.90, 0.88, 1.0), 0.85, turn=True), box(0.5, 0.1, 0.012).at((k - 5.5) * 0.95, 0, 0.03).mat("plain", (PINK, YELLOW, AQUA)[k % 3], 0.4, 0, 0.8))

# --- 障害物 ----------------------------------------------------------------------

# 工事の柵。とびこえる。オレンジと白のしまに、黄色い灯
p = Prop("newyork_low", ao=0.5)
for z, h in ((0.60, 0.24), (0.24, 0.20)):
    p.add(box(1.9, 0.07, h, 0.015).at(0, -0.12, z).mat("plain", "#ffffff", 0.4, 0, 0.30))
    for k in range(6):  # ななめのしま
        x = -0.80 + k * 0.32
        sk = h * 0.55
        p.add(Part([(x - 0.08 - sk / 2, -0.162, z), (x + 0.08 - sk / 2, -0.162, z), (x + 0.08 + sk / 2, -0.162, z + h), (x - 0.08 + sk / 2, -0.162, z + h)], [(0, 1, 2, 3)]).mat("plain", "#ff5a14", 0.4, 0, 0.5))
for s in (-1, 1):
    for y0 in (-0.36, 0.30):
        p.add(tube([(s * 0.72, y0, 0.03), (s * 0.72, -0.05, 0.82)], 0.035, 6).mat("plain", "#33406a", 0.5, 0.2))
    p.add(box(0.12, 0.8, 0.06, 0.02).at(s * 0.72, -0.02, 0).mat("plain", "#33406a", 0.5, 0.2))
    p.add(cyl(0.05, 0.05, 10).at(s * 0.72, -0.1, 0.82).mat("plain", "#33406a", 0.5), ball(0.085, 12, 8).scale(1, 0.7, 1).at(s * 0.72, -0.1, 0.93).mat("plain", "#ffc21f", 0.2, 0, 1.0))
    p.glow((s * 0.72, -0.18, 0.93), "#ffb020", 0.42)
for s in (-1, 0, 1):  # うしろに、カラーコーンと土のう
    if s:
        p.add(lathe([(0.15, 0.03), (0.035, 0.52)], 12).at(s * 0.36, 0.22, 0).mat("plain", "#ff5a14", 0.45, 0, 0.25), lathe([(0.105, 0.24), (0.075, 0.36)], 12, False).scale(1.04, 1.04, 1).at(s * 0.36, 0.22, 0).mat("plain", "#ffffff", 0.4, 0, 0.4), box(0.36, 0.34, 0.04, 0.01).at(s * 0.36, 0.22, 0).mat("plain", "#ff5a14", 0.5, 0, 0.15))

# 光る矢印の看板。下をくぐる
p = Prop("newyork_bar", ao=0.6)
for s in (-1, 1):
    p.add(cyl(0.075, 3.4, 10).at(s * 1.06, 0.06, 0).mat("plain", "#c8d4ee", 0.35, 0.5), box(0.32, 0.32, 0.12, 0.02).at(s * 1.06, 0.06, 0).mat("plain", "#33406a", 0.5), ball(0.10, 10, 7).at(s * 1.06, 0.06, 3.36).mat("plain", "#ffd84a", 0.3, 0, 0.9))
p.add(box(2.2, 0.14, 1.98, 0.08, 2).at(0, 0, 1.30).mat("plain", "#3a1f9c", 0.4, 0, 0.35))
frame_ = [(-1.0, 1.42), (1.0, 1.42), (1.0, 3.17), (-1.0, 3.17), (-1.0, 1.42)]
for a, b in zip(frame_, frame_[1:]):
    p.add(tube([(a[0], -0.10, a[1]), (b[0], -0.10, b[1])], 0.035, 6).mat("plain", "#ff4a9c", 0.3, 0, 1.0))
p.add(slab([(-0.24, 1.58), (0.24, 1.58), (0.24, 0.80), (0.62, 0.80), (0, 0.10), (-0.62, 0.80), (-0.24, 0.80)], 0.06).rx(90).at(0, -0.075, 1.42).mat("plain", "#ffd21f", 0.35, 0, 0.9))
for x, z in [(0, 1.42 + 0.34 + k * 0.24) for k in range(5)] + [(s * 0.17 * j, 1.80 + 0.13 * j) for s in (-1, 1) for j in (1, 2)]:
    p.add(ball(0.06, 8, 5).at(x, -0.15, z).mat("plain", "#ffffff", 0.3, 0, 1.0))
for s in (-1, 1):
    p.add(star(0.17, "#5ff0ff", 1.0).at(s * 0.74, -0.085, 2.78), star(0.12, "#ffffff", 1.0).at(s * 0.76, -0.085, 1.72))
for k in range(8):  # くぐる高さが分かる、黄色と黒のふち
    p.add(box(0.275, 0.17, 0.26).at(-0.9625 + k * 0.275, 0, 0.94).mat("plain", ("#ffc414", "#17150f")[k % 2], 0.4, 0, 0.45 if k % 2 == 0 else 0))
for s in (-1, 1):
    p.add(box(0.06, 0.06, 0.2).at(s * 0.8, 0, 1.14).mat("plain", "#c8d4ee", 0.35, 0.5))
p.glow((0, -0.25, 2.2), "#ffb84a", 1.1).glow((0, -0.2, 1.05), "#ffc414", 0.6)

# とまっているスクールバス (後ろから見える)
p = Prop("newyork_wall", ao=1.0, fine=2.6)
BUS, INK = "#ffa81a", "#1b1c2c"
p.add(box(2.0, 3.1, 2.95, 0.30, 3).at(0, 0.02, 0.5).mat("plain", BUS, 0.3, 0, 0.14), box(1.9, 2.9, 0.4).at(0, 0, 0.26).mat("plain", INK, 0.8))
for z in (0.92, 1.30, 1.62):  # 横の黒いすじ
    p.add(box(2.03, 2.5, 0.07).at(0, 0, z).mat("plain", INK, 0.5))
    p.add(box(1.34, 0.05, 0.07).at(0, -1.53, z).mat("plain", INK, 0.5))
p.add(box(0.94, 0.07, 2.07).at(0, -1.535, 0.68).mat("plain", "#ffbd3a", 0.3, 0, 0.16))  # 非常口
for z, h in ((1.86, 0.80), (0.98, 0.60)):
    p.add(box(0.74, 0.04, h + 0.1).at(0, -1.575, z - 0.05).mat("plain", INK, 0.4), rect(0.62, h - 0.02, "#ffe6a8" if z > 1.5 else "#5a78c0", 0.55 if z > 1.5 else 0.15).at(0, -1.60, z + 0.01))
p.add(box(0.05, 0.08, 0.3).at(0.36, -1.61, 1.62).mat("plain", "#e8eef8", 0.3, 0.6))
for s in (-1, 1):
    p.add(box(0.36, 0.05, 0.86).at(s * 0.70, -1.53, 1.82).mat("plain", INK, 0.4), rect(0.27, 0.74, "#ffe6a8", 0.5).at(s * 0.70, -1.56, 1.88))
    for x, c, e in ((0.80, "#ff2a20", 1.0), (0.52, "#ffb01c", 0.9)):  # 上の、丸い灯
        p.add(cyl(0.125, 0.06, 14).rx(90).at(s * x, -1.42, 3.10).mat("plain", INK, 0.4), ball(0.095, 12, 6).scale(1, 0.5, 1).at(s * x, -1.49, 3.10).mat("plain", c, 0.2, 0, e))
    p.glow((s * 0.80, -1.62, 3.10), "#ff3a2a", 0.42)
    p.add(cyl(0.13, 0.05, 16).rx(90).at(s * 0.78, -1.52, 1.12).mat("plain", "#ff2a20", 0.2, 0, 0.9), cyl(0.085, 0.05, 14).rx(90).at(s * 0.78, -1.52, 0.78).mat("plain", "#ffb01c", 0.2, 0, 0.8))
    for k in range(4):
        p.add(box(0.03, 0.56, 0.66).at(s * 0.995, -1.02 + k * 0.68, 1.92).mat("plain", INK, 0.4), rect(0.46, 0.54, "#ffe6a8", 0.5).rz(90 * s).at(s * 1.015, -1.02 + k * 0.68, 1.98))
    for y in (-0.92, 1.0):
        for q in wheel(0.42, 0.28, "#ffd98a"):
            p.add(q.at(s * 0.80, y, 0))
p.add(shed(text("SCHOOL BUS", 0.185, 0.03, INK), lambda n, c: n.y > -0.9).at(0, -1.54, 2.80))
p.add(box(2.0, 0.16, 0.26, 0.05).at(0, -1.52, 0.36).mat("plain", INK, 0.5), *[box(0.2, 0.02, 0.1).at(-0.7 + k * 0.28, -1.61, 0.44).mat("plain", ("#ff4a36", "#ffffff")[k % 2], 0.4, 0, 0.6) for k in range(6)])
p.add(box(1.0, 1.0, 0.12, 0.05).at(0, 0.3, 3.44).mat("plain", "#ffd98a", 0.5))

# 走ってくるタクシー (正面が -Y)。丸くふくらんだ昔の形で、よこにチェッカー柄
p = Prop("newyork_mover", ao=0.6)
E_ = lambda a, b, c, x, y, z: ball(1, 18, 12).scale(a, b, c).at(x, y, z)
CAB = "#ffc414"
shape = [box(1.36, 1.84, 0.42, 0.18, 4).at(0, 0, 0.26), E_(0.52, 0.62, 0.30, 0, -0.42, 0.62), E_(0.56, 0.50, 0.26, 0, 0.62, 0.60), box(1.24, 1.12, 0.62, 0.25, 5).at(0, 0.18, 0.60)]
shape += [E_(0.235, 0.40, 0.27, s * 0.60, y, 0.47) for s in (-1, 1) for y in (-0.52, 0.55)]
cab = meld(shape, 0.022, 4, 1300)
p.add(cab.mat("plain", CAB, 0.18, 0, 0.12))
tree_ = BVHTree.FromPolygons(cab.v, cab.f)


def stick(frm, to, nu, nv, color, emit=0.0, lift=0.020, rough=0.08, metal=0.0):
    """車体の表面にはりつく面。frm(u, v) から to の向きに当てる"""
    def fn(u, v):
        o = Vector(frm(u, v))
        hit, n, _, _ = tree_.ray_cast(o, Vector(to))
        if hit is None:
            return o + Vector(to) * 0.9
        return hit + (n if n.dot(Vector(to)) < 0 else -n) * lift
    q = fit_normals(sheet(fn, nu, nv), -Vector(to))
    q.sharp = 180
    p.add(q.mat("plain", color, rough, metal, emit))


stick(lambda u, v: ((u - 0.5) * (0.98 - 0.12 * v), -2, 0.86 + 0.25 * v), (0, 1, 0), 8, 3, "#24407c", 0.12)
stick(lambda u, v: (-0.36 + 0.10 * u + 0.12 * v, -2, 0.87 + 0.22 * v), (0, 1, 0), 2, 3, "#8ab8f0", 0.3, 0.030)
stick(lambda u, v: ((0.5 - u) * (0.86 - 0.12 * v), 2, 0.88 + 0.22 * v), (0, -1, 0), 6, 2, "#24407c", 0.12)
for s in (-1, 1):
    for a, b in ((-0.24, 0.16), (0.21, 0.56)):
        stick(lambda u, v, a=a, b=b, s=s: (s * 2, a + (b - a) * u + (0.06 * v if a < 0 and u < 0.5 else 0), 0.87 + 0.22 * v), (-s, 0, 0), 3, 2, "#24407c", 0.12)
    for k in range(2, 12):  # チェッカー
        for j in range(2):
            if (k + j) % 2 == 0:
                stick(lambda u, v, k=k, j=j, s=s: (s * 2, -0.72 + (k + u) * 0.12, 0.64 + (j + v) * 0.075), (-s, 0, 0), 1, 1, "#15131c", 0, 0.020)
            else:
                stick(lambda u, v, k=k, j=j, s=s: (s * 2, -0.72 + (k + u) * 0.12, 0.64 + (j + v) * 0.075), (-s, 0, 0), 1, 1, "#ffffff", 0.2, 0.020)
    for y in (-0.55, 0.58):
        for q in wheel(0.25, 0.18, "#fff6e0"):
            p.add(q.at(s * 0.68, y, 0))
        p.add(lathe([(0.10, 0), (0.06, 0.03), (0, 0.04)], 12, False).ry(90 * s).at(s * 0.77, y, 0.25).mat("plain", "#e8eef8", 0.2, 0.7))
    # 丸いヘッドライト
    hit = tree_.ray_cast(Vector((s * 0.57, -3, 0.60)), Vector((0, 1, 0)))[0]
    o = (hit.x, hit.y + 0.03, 0.60)
    p.add(lathe([(0.15, -0.04), (0.165, 0.03), (0.14, 0.06)], 20, False, sharp=180).rx(90).at(*o).mat("plain", "#eef4ff", 0.2, 0.7), lathe([(0.14, 0.03), (0.09, 0.08), (0, 0.10)], 18, False, sharp=180).rx(90).at(*o).mat("plain", "#ffedb0", 0.1, 0, 0.75))
    p.glow((o[0], o[1] - 0.16, 0.60), "#b08a50", 0.5)
    p.add(rod([(s * 0.52, -0.22, 0.84), (s * 0.70, -0.30, 0.90)], 0.018).mat("plain", "#dfe8f8", 0.2, 0.6), ball(0.06, 9, 6).scale(1.2, 0.7, 1).at(s * 0.70, -0.30, 0.91).mat("plain", "#eef4ff", 0.2, 0.6), box(0.12, 0.04, 0.10, 0.02).at(s * 0.58, 0.92, 0.60).mat("plain", "#ff2a1c", 0.3, 0, 0.8))
# 笑った口のような、めっきの格子
stick(lambda u, v: ((u - 0.5) * 0.72, -2, 0.36 + 0.20 * v + 0.05 * (2 * u - 1) ** 2), (0, 1, 0), 10, 3, "#2a2f48", 0, 0.008, 0.4)
yf = min(v.y for v in cab.v)
for k in range(4):
    p.add(tube([((u / 4 - 1) * 0.34, yf - 0.02 + 0.03 * (u / 4 - 1) ** 2, 0.38 + k * 0.055 + 0.045 * (u / 4 - 1) ** 2) for u in range(9)], 0.013, 5).mat("plain", "#eef4ff", 0.2, 0.7))
for y in (yf - 0.03, 0.93):
    p.add(tube([(-0.76, y + 0.05, 0.27), (-0.6, y, 0.27), (0, y - 0.01, 0.27), (0.6, y, 0.27), (0.76, y + 0.05, 0.27)], 0.055, 8).mat("plain", "#dfe8f8", 0.2, 0.65))
p.add(box(0.62, 0.24, 0.17, 0.06, 3).at(0, 0.10, 1.18).mat("plain", "#fff3c8", 0.3, 0, 0.85), text("TAXI", 0.135, 0.02, "#1b1c2c").at(0, -0.03, 1.195), text("TAXI", 0.135, 0.02, "#1b1c2c").rz(180).at(0, 0.23, 1.195))
p.glow((0, -0.08, 1.28), "#ffd890", 0.5)


# === あとで足した場所 =================================================================
SHED = []  # 道から見えない面を、最後に捨てる建物


def rope_(p, a, b, sag, c="#1e2548", r=0.022, n=16):
    """たるんだひも。点の並びを返す"""
    a, b = Vector(a), Vector(b)
    pts = [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    p.add(tube(pts, r, 3, False).mat("plain", c, 0.6))
    return pts


def pebble(p, r, at, c, sx=1, sy=1, sz=1, n=8, m=5, emit=0.0, rough=0.5, rz=0, rx=0):
    q = ball(r, n, m).scale(sx, sy, sz).rx(rx).rz(rz).at(*at).mat("plain", c, rough, 0, emit)
    p.add(q)
    return q


def arched(w, h, color, emit, x=0, z=0, n=8):
    """上が半円の窓や戸口。h = 半円の下までの高さ"""
    return fan([(x - w / 2, z), (x + w / 2, z)] + [(x + w / 2 * math.cos(k * PI / n), z + h + w / 2 * math.sin(k * PI / n)) for k in range(n + 1)], (x, z + h * 0.6), color, emit)


def archring(w, h, r, x=0, z=0, n=8):
    return tube([(x - w / 2, 0, z)] + [(x - w / 2 * math.cos(k * PI / n), 0, z + h + w / 2 * math.sin(k * PI / n)) for k in range(n + 1)] + [(x + w / 2, 0, z)], r, 4)


# --- 高架を走る電車 (x の向きに走る。world.js が動かす) -------------------------------------
p = Prop("ny_train", ao=0.5, ground=False, fine=0)
for c in range(3):
    x = (c - 1) * 13.2
    p.add(box(12.8, 2.5, 2.75, 0.22, 2).at(x, 0, 0.5).mat("plain", "#c6d2ea", 0.3, 0.45, 0.05), box(11.8, 2.0, 0.55).at(x, 0, 0).mat("plain", "#26304e", 0.8), box(11.6, 1.4, 0.28, 0.05).at(x, 0, 3.2).mat("plain", "#8a98ba", 0.5, 0.3))
    if c < 2:
        p.add(box(0.5, 1.8, 2.3).at(x + 6.6, 0, 0.6).mat("plain", "#1b2440", 0.8))
    for s in (-1, 1):
        rz = 0 if s < 0 else 180
        for z in (0.72, 0.92):
            p.add(box(12.6, 0.03, 0.05).at(x, s * 1.26, z).mat("plain", "#8fa0c6", 0.3, 0.5))
        p.add(box(12.6, 0.03, 0.2).at(x, s * 1.265, 2.78).mat("plain", "#ff7a2e", 0.4, 0, 0.7))
        for k in range(4):
            u = x - 6.4 + (k + 0.5) * 3.2
            p.add(rect(1.3, 0.95, "#ffe6a8", 0.75).rz(rz).at(u - 0.7, s * 1.275, 1.6))
            for e in (0.48, 1.04):
                p.add(box(0.5, 0.03, 2.0).at(u + e, s * 1.265, 0.7).mat("plain", "#eaf0fc", 0.3, 0.4), rect(0.32, 0.8, "#ffe6a8", 0.65).rz(rz).at(u + e, s * 1.29, 1.65))
        bullet(p, "K", 0.36, "#ff7a2e", (x - 0.02, s * 1.29, 1.18), rz)
for s in (-1, 1):  # 先頭と後ろの顔
    X = s * 19.61
    p.add(rect(0.8, 0.95, "#ffe6a8", 0.6).rz(90 * s).at(X, 0.78 * s, 1.65), rect(0.8, 0.95, "#ffe6a8", 0.6).rz(90 * s).at(X, -0.78 * s, 1.65), rect(0.62, 1.95, "#eaf0fc", 0.1).rz(90 * s).at(X, 0, 0.7))
    p.add(*[disc(0.14, 0.14, "#fff8dc", 1.0, n=10).rz(90 * s).at(X + s * 0.01, y, 1.0) for y in (-0.9, 0.9)])

# --- 大きな塔の足もとと、地下鉄の入口 --------------------------------------------------------

# 段々の塔。通りに面した、高いアーチの玄関
p = deco("ny_spire", 15, 14, ((1.0, 20), (0.78, 12), (0.56, 9)), (1.0, 0.88, 0.76), 51, "spire", False, "#ffd27a")
SHED.append("ny_spire")
MB = ("plain", "#4a3f6e", 0.3, 0.1)
p.add(box(15.2, 1.0, 1.0).at(0, 0.1, 0).mat(*MB), box(7.4, 2.0, 9.6).at(0, 0.2, 0).mat("granite", (1.06, 0.92, 0.80), 0.75), box(7.9, 2.3, 0.4).at(0, 0.1, 9.6).mat("plain", GOLD, 0.35, 0.5, 0.25))
for k, h in enumerate((1.0, 0.8, 0.6)):  # 玄関の上の段々
    p.add(box(5.6 - k * 1.7, 1.6, h).at(0, 0.2, 10.0 + sum((1.0, 0.8, 0.6)[:k])).mat("granite", (1.06, 0.92, 0.80), 0.75))
p.add(arched(4.9, 4.6, "#3a2a5c", 0.2, 0, 0.1, 14).at(0, -0.83, 0), arched(4.5, 4.5, "#ffc864", 0.75, 0, 0.1, 14).at(0, -0.86, 0))
for k in range(9):  # 日の出の かざり
    a = PI * (k + 0.5) / 9
    p.add(fan([(0.28 * math.cos(a - 0.10), 4.6 + 0.28 * math.sin(a - 0.10)), (2.24 * math.cos(a - 0.09), 4.6 + 2.24 * math.sin(a - 0.09)), (2.24 * math.cos(a + 0.09), 4.6 + 2.24 * math.sin(a + 0.09)), (0.28 * math.cos(a + 0.10), 4.6 + 0.28 * math.sin(a + 0.10))],
              (1.2 * math.cos(a), 4.6 + 1.2 * math.sin(a)), "#a85a24", 0.25).at(0, -0.89, 0))
p.add(archring(5.0, 4.6, 0.16, 0, 0, 14).at(0, -0.88, 0).mat("plain", GOLD, 0.35, 0.5, 0.35), box(4.6, 0.2, 0.7).at(0, -0.92, 3.6).mat("plain", "#2a1f4c", 0.4), box(4.7, 0.24, 0.1).at(0, -0.94, 4.3).mat("plain", GOLD, 0.35, 0.5, 0.35))
lettering(p, "STAR TOWER", 0.46, "#ffe08a", (0, -1.04, 3.74), 0, 0.05, 0.9)
for k in range(4):  # とびら
    x = -1.65 + k * 1.1
    p.add(box(0.1, 0.16, 3.5).at(x - 0.55, -0.92, 0.1).mat("plain", GOLD, 0.35, 0.5, 0.2), rect(0.9, 0.7, "#7a3f1c", 0.25).at(x, -0.90, 0.15), disc(0.26, 0.26, "#a85a24", 0.35, x, 2.0, 12).at(0, -0.90, 0))
p.add(box(0.1, 0.16, 3.5).at(2.2, -0.92, 0.1).mat("plain", GOLD, 0.35, 0.5, 0.2), box(5.4, 1.4, 0.12).at(0, -1.2, 0).mat("granite", (0.9, 0.85, 1.0), 0.7))
p.add(cyl(1.0, 0.3, 24).rx(90).at(0, -0.75, 8.3).mat("plain", GOLD, 0.35, 0.5, 0.3), disc(0.84, 0.84, "#fff4d4", 0.95, 0, 8.3, 24).at(0, -1.07, 0), rect(0.09, 0.6, "#2a1f4c", 0, 0, 8.3).at(0, -1.10, 0), rect(0.46, 0.09, "#2a1f4c", 0, 0.2, 8.26).at(0, -1.10, 0))
p.add(*[rect(0.07, 0.16, "#2a1f4c", 0).at(0.68 * math.sin(k * PI / 6), -1.09, 8.22 + 0.68 * math.cos(k * PI / 6)) for k in range(12)])
for s in (-1, 1):
    for x in (4.55, 6.35):  # 1 階の店の窓
        p.add(rect(1.35, 3.2, "#ffdc9a", 0.7).at(s * x, -0.05, 1.1), rect(0.07, 3.2, "#4a2f1c", 0).at(s * x, -0.08, 1.1), rect(1.35, 0.07, "#4a2f1c", 0).at(s * x, -0.08, 3.2), box(1.6, 0.3, 0.3).at(s * x, -0.1, 4.35).mat("plain", GOLD, 0.35, 0.5, 0.25))
    p.add(box(0.12, 1.5, 0.12).ry(0).rx(28).at(s * 3.1, -1.1, 6.4).mat("plain", GOLD, 0.35, 0.5), box(0.07, 1.25, 2.6).at(s * 3.1, -1.75, 3.9).mat("fabric", "#3a49d8" if s < 0 else "#d8283c", 0.85, 0, 0.2))
    p.add(star(0.36, "#ffd84a", 0.8).rz(90).at(s * 3.1 + 0.05, -1.75, 5.2), star(0.36, "#ffd84a", 0.8).rz(-90).at(s * 3.1 - 0.05, -1.75, 5.2))
    p.add(lathe([(0.45, 0), (0.45, 0.2), (0.16, 0.35), (0.12, 1.8), (0.4, 2.0), (0.5, 2.25)], 10).at(s * 2.95, -1.5, 0).mat("plain", GOLD, 0.35, 0.5, 0.15), ball(0.42, 9, 6).at(s * 2.95, -1.5, 2.55).mat("plain", "#fff0c8", 0.3, 0, 1.0))
    p.light((s * 2.9, -2.2, 2.6), (1.0, 0.76, 0.44), 4.2).glow((s * 2.95, -1.6, 2.6), "#c8965a", 1.2)
p.light((0, -1.8, 7.5), (1.0, 0.72, 0.38), 5.0)

# 地下へ下りる入口。みどりの手すりと、みどりの丸い灯。下り口が手前
p = Prop("ny_subway", ao=1.3, fine=4.0, ground=False)
GR = ("plain", "#1f7a56", 0.45, 0.2, 0.05)
WD, LN, DD, N = 1.7, 5.0, 2.7, 13
for k in range(N):
    p.add(box(WD, LN / N + 0.03, 0.3).at(0, (k + 0.5) * LN / N, -(k + 1) * DD / N - 0.24).mat("granite", (0.92, 0.9, 1.0), 0.8), box(WD, 0.07, 0.03).at(0, k * LN / N + 0.05, -(k + 1) * DD / N + 0.055).mat("plain", YELLOW, 0.6, 0, 0.35))
for s in (-1, 1):
    p.add(box(0.12, LN + 0.2, DD + 0.35).at(s * (WD / 2 + 0.06), LN / 2 + 0.1, -DD - 0.3).mat("tiles", (1.05, 1.02, 0.96), 0.35, 0, 0.06), box(0.02, LN, 0.16).at(s * (WD / 2 - 0.01), LN / 2, -0.55).mat("plain", "#1f7a56", 0.4, 0, 0.25))
    p.add(tube([(s * 0.74, 0, 0.75), (s * 0.74, LN, 0.75 - DD)], 0.03, 5).mat("plain", "#dfe8f4", 0.3, 0.6))
    p.add(box(0.26, LN + 0.5, 0.26, 0.03).at(s * (WD / 2 + 0.12), LN / 2 + 0.15, 0).mat("granite", (0.92, 0.88, 1.0), 0.8))
    for z in (0.36, 0.72, 1.16):
        p.add(box(0.06, LN + 0.3, 0.06).at(s * (WD / 2 + 0.12), LN / 2 + 0.15, z).mat(*GR))
    for k in range(18):
        p.add(post(s * (WD / 2 + 0.12), 0.1 + k * (LN + 0.1) / 17, 0.26, 0.9, 0.026).mat(*GR))
    p.add(lathe([(0.16, 0), (0.16, 0.3), (0.09, 0.42), (0.07, 2.5), (0.15, 2.62)], 9).at(s * (WD / 2 + 0.12), 0, 0).mat(*GR), ball(0.30, 9, 6).at(s * (WD / 2 + 0.12), 0, 2.86).mat("plain", "#49f59a", 0.3, 0, 0.95), cyl(0.14, 0.08, 8, 0.03).at(s * (WD / 2 + 0.12), 0, 3.13).mat(*GR))
    p.glow((s * (WD / 2 + 0.12), -0.05, 2.86), "#2fc87c", 1.0).light((s * 0.9, -0.5, 2.6), "#3fd88a", 2.6)
    p.add(box(0.16, 0.16, 1.4).at(s * (WD / 2 + 0.12), LN + 0.35, 0).mat(*GR), ball(0.12, 8, 5).at(s * (WD / 2 + 0.12), LN + 0.35, 1.48).mat("plain", GOLD, 0.35, 0.5, 0.2))
p.add(rect(WD, 2.3, "#ffe9b8", 0.75).at(0, LN + 0.02, -DD + 0.05), rect(WD, 0.35, "#1d2c7c", 0.35).at(0, LN - 0.01, -DD + 2.0))  # 下の、明るい通路
p.add(box(WD + 0.5, 1.5, 0.3, 0.04).at(0, LN + 0.85, -0.02).mat("granite", (0.92, 0.88, 1.0), 0.8), box(WD + 0.24, 0.12, 0.85).at(0, LN + 0.35, 0.28).mat("plain", "#1f7a56", 0.45, 0.1, 0.1), box(WD + 0.3, 0.16, 0.08).at(0, LN + 0.35, 1.13).mat(*GR))
for k in range(3):
    p.cross("flowers", -0.6 + k * 0.6, LN + 1.0, 0.24, 0.8, 0.6, 2, k, (1.1, 1.0, 1.15), 0.4)
p.add(box(2.4, 0.14, 0.62, 0.04).at(0, 0, 2.02).mat("plain", "#161c3c", 0.4, 0, 0.15), box(2.4, 0.16, 0.05).at(0, 0, 2.54).mat("plain", "#ffffff", 0.4, 0, 0.6))
for rz in (0, 180):
    lettering(p, "SUBWAY", 0.40, "#ffffff", (0, -0.075 if rz == 0 else 0.075, 2.10), rz, 0.03, 0.9)
p.light((0, 2.6, -0.6), "#ffe0a0", 3.2)

# 百貨店。大きな かざり窓に、くまと、星のツリーと、おくりものと、ドレス
p = Prop("ny_dept", ao=2.0, fine=9.0)
SHED.append("ny_dept")
r = random.Random(61)
W = 14
ST = ("granite", (1.0, 0.90, 0.86), 0.8)
p.add(box(W, 9.5, 14.6).at(0, 5.95, 4.6).mat(*ST), box(W - 0.2, 8.2, 4.6).at(0, 6.6, 0).mat("plain", "#6e5a86", 0.7), box(W + 0.3, 1.3, 0.6).at(0, 1.1, 4.4).mat("plain", CREAM, 0.7), box(W + 0.5, 1.4, 0.7).at(0, 1.2, 18.9).mat("plain", CREAM, 0.7))
for k in range(5):  # 1 階の柱
    p.add(box(0.8, 1.2, 4.4).at(-W / 2 + 0.4 + k * (W - 0.8) / 4, 0.7, 0).mat("plain", "#c23a52", 0.45, 0, 0.08), box(0.9, 1.3, 0.3).at(-W / 2 + 0.4 + k * (W - 0.8) / 4, 0.7, 3.7).mat("plain", GOLD, 0.35, 0.5, 0.25))
for k in range(4):
    x = -4.95 + k * 3.3
    p.add(rect(2.6, 3.4, ("#ff9fc4", "#6fb0ff", "#ffd27a", "#8fe0c8")[k], 0.42).at(x, 2.2, 0.5), box(2.6, 1.9, 0.5).at(x, 1.2, 0).mat("plain", "#7a2238", 0.5), box(2.6, 0.12, 0.12).at(x, 0.25, 0.5).mat("plain", GOLD, 0.35, 0.5, 0.3), box(2.6, 1.9, 0.2).at(x, 1.2, 3.7).mat("plain", "#7a2238", 0.5))
    p.light((x, -0.7, 2.6), (1.0, 0.80, 0.55), 2.8)
    for j in range(6):
        p.add(bulb(x - 1.1 + j * 0.44, 0.24, 3.66, 0.07))
    awn = "#d8283c"
    for j in range(5):  # まるい日よけ
        a0, a1 = (-1.45 + (j + i) * 0.58 for i in (0, 1))
        q = sheet(lambda u, v, a0=a0, a1=a1: Vector((x + a0 + (a1 - a0) * u, 0.1 - 1.15 * math.sin(v * PI / 2), 3.75 + 0.95 * math.cos(v * PI / 2))), 1, 4)
        p.add(fit_normals(q, (0, -0.5, 1)).mat("fabric", awn if j % 2 == 0 else "#fff4e4", 0.8, 0, 0.18))
# 窓 1: くま
x = -4.95
for rr, at, s_ in ((0.62, (x, 1.3, 1.1), (1, 0.8, 1)), (0.46, (x, 1.2, 2.05), (1, 0.9, 0.95))):
    pebble(p, rr, at, "#c98a4e", *s_, 12, 8, 0.12)
for s in (-1, 1):
    pebble(p, 0.17, (x + s * 0.36, 1.2, 2.46), "#c98a4e", 1, 0.6, 1, 8, 5, 0.12)
    pebble(p, 0.24, (x + s * 0.42, 0.75, 0.72), "#c98a4e", 1, 1.3, 1, 8, 5, 0.12)
    pebble(p, 0.05, (x + s * 0.16, 0.79, 2.14), "#1a1420", 1, 1, 1, 6, 4)
pebble(p, 0.20, (x, 0.83, 1.95), "#ffe2b0", 1, 0.7, 0.8, 8, 5, 0.15)
pebble(p, 0.06, (x, 0.68, 2.02), "#1a1420", 1.3, 1, 1, 6, 4)
p.add(*[disc(0.2, 0.15, "#e0284e", 0.3, s * 0.2, 0, 8).at(x, 0.72, 1.62) for s in (-1, 1)])
# 窓 2: 星のツリー
x = -1.65
for j in range(4):
    p.add(cyl(0.85 - j * 0.19, 0.75, 12, 0.25 - j * 0.06).at(x, 1.3, 0.62 + j * 0.52).mat("plain", ("#1f8a5c", "#28a06a")[j % 2], 0.6, 0, 0.12))
    for i in range(6):
        a = i * 1.05 + j
        p.add(bulb(x + math.sin(a) * (0.80 - j * 0.19), 1.3 - math.cos(a) * (0.80 - j * 0.19), 0.72 + j * 0.52, 0.07, (PINK, YELLOW, AQUA)[i % 3]))
p.add(star(0.34, "#ffe04a", 1.0).at(x, 1.2, 3.1))
# 窓 3: おくりものの山
x = 1.65
for bx, by, bz, w_, h_, c, c2 in ((-0.6, 1.2, 0.5, 0.9, 0.8, "#e0284e", "#ffe08a"), (0.5, 1.3, 0.5, 1.0, 1.0, "#2f8dff", "#ffffff"), (-0.45, 1.3, 1.3, 0.7, 0.6, "#ffc21f", "#e0284e"), (0.45, 1.3, 1.5, 0.74, 0.7, "#28b48a", "#fff4e4"), (0.0, 1.3, 2.2, 0.56, 0.5, "#ff6fb0", "#ffffff")):
    p.add(box(w_, w_, h_).at(x + bx, by, bz).mat("plain", c, 0.45, 0, 0.2), box(0.14, w_ + 0.03, h_ + 0.02).at(x + bx, by, bz).mat("plain", c2, 0.45, 0, 0.3), *[disc(0.15, 0.10, c2, 0.4, s * 0.14, 0, 8).ry(s * 20).at(x + bx, by - w_ / 2 - 0.03, bz + h_ + 0.06) for s in (-1, 1)])
# 窓 4: ドレス
x = 4.95
for s, c, c2 in ((-1, "#e83f8c", "#ffd0e4"), (1, "#3a6ae8", "#cfe0ff")):
    p.add(lathe([(0.55, 0), (0.42, 0.45), (0.17, 1.0), (0.26, 1.35), (0.24, 1.5), (0.07, 1.58)], 12).at(x + s * 0.62, 1.25, 0.95).mat("fabric", c, 0.7, 0, 0.2), lathe([(0.57, 0), (0.50, 0.14)], 12, False).at(x + s * 0.62, 1.25, 0.94).mat("fabric", c2, 0.7, 0, 0.3), cyl(0.04, 0.5, 6).at(x + s * 0.62, 1.25, 0.5).mat("plain", GOLD, 0.35, 0.5))
    pebble(p, 0.17, (x + s * 0.62, 1.25, 2.72), "#ffe2c8", 1, 1, 1.2, 8, 6, 0.2)
    p.add(lathe([(0.36, 0), (0.18, 0.04), (0.17, 0.2), (0, 0.24)], 12, False).at(x + s * 0.62, 1.25, 2.83).mat("fabric", c, 0.7, 0, 0.2))
p.add(box(W, 0.5, 1.5).at(0, 0.75, 4.95).mat("plain", "#7a1638", 0.45, 0, 0.12))
for z in (4.95, 6.4):
    p.add(box(W + 0.1, 0.62, 0.1).at(0, 0.72, z).mat("plain", GOLD, 0.35, 0.5, 0.3))
lettering(p, "GRAND STORE", 1.05, "#ffe9a8", (0, 0.47, 5.12), 0, 0.05)
for f in range(4):
    z = 7.1 + f * 2.95
    for k in range(6):
        x = -5.75 + k * 2.3
        pane(p, r, x, 1.17, z, 1.5, 2.0, 0.72, sill="#f6e2c4")
    p.add(box(W, 0.3, 0.2).at(0, 1.1, z - 0.55).mat("plain", CREAM, 0.7))
    for s in (-1, 1):
        for y in (3.4, 6.2):
            pane(p, r, s * (W / 2 + 0.025), y, z, 1.4, 1.9, 0.6, 90 * s, None)
for k in range(7):
    p.add(box(0.44, 0.4, 11.9).at(-W / 2 + 0.22 + k * (W - 0.44) / 6, 1.1, 6.9).mat("plain", "#ffe2cc", 0.75))
q = star(2.0, "#ffd84a", 1.0, 0, 13.4).at(0, 0.62, 0)  # かべいっぱいの、電球の星
p.add(q, star(1.3, "#fff2c0", 1.0, 0, 13.4).at(0, 0.56, 0), box(0.16, 0.6, 0.16).at(0, 0.9, 13.4).mat("plain", IRON, 0.5))
p.glow((0, 0.3, 13.4), "#c88a3a", 4.0)
for s in (-1, 1):
    p.add(box(0.07, 1.3, 3.4).at(s * 5.7, -0.2, 7.4).mat("fabric", "#d8283c", 0.85, 0, 0.2), rod([(s * 5.7, 0.8, 10.9), (s * 5.7, -0.95, 10.9)], 0.05).mat("plain", GOLD, 0.35, 0.5))
    p.add(*[star(0.4, "#ffe9a8", 0.8).rz(90 * t).at(s * 5.7 + t * 0.045, -0.2, 9.6) for t in (-1, 1)])

# --- 中華街 -----------------------------------------------------------------------
JADE, VERM = "#1f9a7a", "#d8322a"


def globe(p, x, y, z, r=0.24, c="#ff4a30", hang_=0.18):
    """赤い ちょうちん。上の端からぶら下がる。z = つり元"""
    p.add(rod([(x, y, z), (x, y, z - hang_)], 0.012).mat("plain", "#2a1a20", 0.6), ball(r, 7, 4).scale(1, 1, 0.82).at(x, y, z - hang_ - r * 0.8).mat("plain", c, 0.5, 0, 0.85))
    p.add(cyl(r * 0.45, 0.05, 5).at(x, y, z - hang_ - 0.03).mat("plain", GOLD, 0.4, 0.4, 0.3), cyl(r * 0.45, 0.05, 5).at(x, y, z - hang_ - r * 1.66).mat("plain", GOLD, 0.4, 0.4, 0.3), cyl(0.035, 0.24, 3, 0.05).at(x, y, z - hang_ - r * 1.66 - 0.22).mat("fabric", "#ffc21f", 0.8, 0, 0.3))


def eave(p, w, z, out, tone=JADE, y=0.0, x=0.0):
    """そりかえった、かわらの小屋根"""
    def f(u, v, up=0.0):
        t = abs(2 * u - 1)
        return Vector((x + (u - 0.5) * (w + 0.5 * v), y + 0.05 - (out + 0.25 * t ** 3) * v, z + 1.0 * (1 - v) ** 1.5 + 0.5 * t ** 4 * v ** 1.5 + up))
    p.add(fit_normals(sheet(f, 10, 3, w=w, h=out * 1.4), (0, -0.4, 1)).mat("kawara", tuple(c * 2.0 for c in srgb(tone)), 0.45, 0, 0.05), fit_normals(sheet(lambda u, v: f(u, v, -0.10), 10, 2, w=w, h=out), (0, 0.2, -1)).mat("plain", "#8a1f24", 0.7, 0, 0.12))
    n = round(w / 0.5)
    for k in range(n + 1):
        p.add(rod([f(k / n, v, 0.03) for v in (0, 0.5, 1)], 0.065).mat("plain", tone, 0.4, 0.1, 0.06))
        if k % 2 == 0:
            q = f(k / n, 1)
            p.add(disc(0.09, 0.09, "#ffd15a", 0.5, n=8).at(q.x, q.y - 0.05, q.z))
    p.add(tube([f(k / 10, 0, 0.06) for k in range(11)], 0.12, 4).mat("plain", tone, 0.4, 0.1, 0.06))
    p.add(tube([f(k / 10, 1, -0.05) for k in range(11)], 0.06, 3).mat("plain", GOLD, 0.35, 0.5, 0.3))


def grille(p, x, y, z, w, h, c=VERM, lit="#ffd88e"):
    """赤い組子の窓"""
    p.add(rect(w, h, lit, 0.62).at(x, y, z), *[rect(w, 0.07, c, 0.12).at(x, y - 0.03, z + h * t) for t in (0, 0.28, 0.68, 0.96)], *[rect(0.07, h, c, 0.12).at(x + w * t, y - 0.03, z) for t in (-0.48, -0.2, 0.2, 0.48)])
    p.add(rect(w * 0.4, h * 0.24, c, 0.12).at(x, y - 0.035, z + h * 0.36), rect(w * 0.4 - 0.12, h * 0.24 - 0.12, lit, 0.62).at(x, y - 0.045, z + h * 0.36 + 0.06), box(w + 0.2, 0.16, 0.12).at(x, y - 0.04, z - 0.12).mat("plain", GOLD, 0.4, 0.4, 0.2))


def cooked(p, w):
    """厨房の窓。つるした あぶり鳥と、湯気の せいろ"""
    p.add(box(w, 0.5, 0.95).at(0, 0.05, 0).mat("tiles", (0.72, 1.0, 0.92), 0.4), box(w + 0.06, 0.6, 0.08).at(0, 0.02, 0.95).mat("plain", "#dfe8f4", 0.25, 0.5), rect(w, 1.9, "#ffdc96", 0.62).at(0, 0.32, 1.0))
    p.add(rod([(-w / 2, 0.1, 2.72), (w / 2, 0.1, 2.72)], 0.03).mat("plain", "#dfe8f4", 0.25, 0.5))
    n = round(w / 0.36)
    for k in range(n):
        x = -w / 2 + (k + 0.5) * w / n
        if k % 5 == 4:
            continue
        p.add(ball(0.14, 7, 5).scale(0.8, 0.7, 1.55).at(x, 0.1, 2.24).mat("plain", ("#b8481c", "#d06a26")[k % 2], 0.3, 0, 0.22), tube([(x, 0.1, 2.44), (x + 0.04, 0.1, 2.58), (x, 0.1, 2.70)], 0.03, 4).mat("plain", "#c85a22", 0.35, 0, 0.2))


def china(name, w, floors, wall, tone, word, banners, seed, board="#a81e26", ink="#ffe08a", kitchen=False, roof=True, bal=1):
    p = Prop(name, ao=2.0, fine=6.0)
    SHED.append(name)
    r = random.Random(seed)
    g0, tall = 4.5, 3.1
    h = g0 + floors * tall
    p.add(box(w, 10, h - g0).at(0, 5, g0).mat(wall, tone, 0.85), box(w - 0.1, 8.8, g0).at(0, 5.7, 0).mat(wall, tone, 0.85))
    for s in (-1, 1):
        p.add(cyl(0.24, g0 - 0.2, 10).at(s * (w / 2 - 0.3), 0.15, 0).mat("plain", VERM, 0.35, 0, 0.12), cyl(0.32, 0.3, 10).at(s * (w / 2 - 0.3), 0.15, 0).mat("granite", (0.95, 0.9, 0.95), 0.8), cyl(0.30, 0.3, 10).at(s * (w / 2 - 0.3), 0.15, 3.0).mat("plain", GOLD, 0.4, 0.4, 0.3))
    if kitchen:
        side = w * 0.5 - 0.4
        q = Prop("_", 0)
        cooked(q, side)
        del REGISTRY["_"]
        p.parts += [k.at(-w / 4 + 0.15, 0.25, 0) for k in q.parts]
        p.add(rect(w * 0.42, 3.1, "#ffdf9e", 0.5).at(w / 4 - 0.1, 0.75, 0))
        p.add(box(0.12, 0.16, 3.1).at(0.18, 0.5, 0).mat("plain", VERM, 0.4), box(0.12, 0.16, 3.1).at(w / 2 - 0.55, 0.5, 0).mat("plain", VERM, 0.4))
        for d in (-1, 1):
            x = w / 4 - 0.12 + d * w * 0.098
            p.add(box(w * 0.18, 0.1, 2.5).at(x, 0.62, 0.05).mat("plain", VERM, 0.35, 0, 0.1), disc(0.3, 0.3, GOLD, 0.45, x, 1.5, 12).at(0, 0.55, 0), rect(w * 0.13, 0.6, "#ffd88e", 0.6).at(x, 0.55, 1.95))
    else:
        p.add(box(w - 0.7, 0.2, 3.2).at(0, 1.0, 0).mat("plain", "#ffe0a0", 0.8, 0, 0.45), box(w - 0.7, 0.7, 0.7).at(0, 0.5, 0).mat("plain", VERM, 0.4, 0, 0.1))
        n = max(2, round(w / 2.4))
        for k in range(n):
            x = -w / 2 + 0.4 + (k + 0.5) * (w - 0.8) / n
            grille(p, x, 0.3, 0.85, (w - 0.8) / n - 0.35, 2.0)
    p.light((-w / 4, -1.0, 2.2), (1.0, 0.66, 0.36), 3.2).light((w / 4, -1.0, 2.2), (1.0, 0.60, 0.34), 3.2)
    # 店の名前の板と、小屋根
    p.add(box(w - 0.2, 0.3, 1.22, 0.03).at(0, 0.02, 3.12).mat("plain", board, 0.45, 0, 0.15), *[box(w - 0.2, 0.38, 0.09).at(0, 0, z).mat("plain", GOLD, 0.4, 0.4, 0.35) for z in (3.1, 4.28)])
    lettering(p, word, 0.92, ink, (0, -0.15, 3.24), 0, 0.05)
    eave(p, w, 4.45, 1.15)
    for k in range(max(2, round(w / 1.7))):
        n = max(2, round(w / 1.7))
        globe(p, -w / 2 + (k + 0.5) * w / n, -0.95, 4.42, 0.22)
    n = max(2, round(w / 2.4))
    for f in range(floors):
        z = g0 + f * tall + 1.15
        for k in range(n):
            x = -w / 2 + (k + 0.5) * w / n
            if f == 0 or r.random() < 0.5:
                grille(p, x, -0.04, z, 1.3, 1.6, VERM, r.choice(WARM))
            else:
                pane(p, r, x, -0.025, z, 1.2, 1.6, 0.7, sill="#e2cfb2")
        for s in (-1, 1):
            for y in (2.6, 6.2):
                pane(p, r, s * (w / 2 + 0.025), y, z, 1.15, 1.6, 0.5, 90 * s, None)
        if f == bal:  # 張り出した、赤いらんかんの縁側
            p.add(box(w - 0.3, 1.0, 0.14).at(0, -0.5, z - 0.5).mat("plain", "#8a1f24", 0.6), box(w - 0.3, 0.09, 0.1).at(0, -0.95, z + 0.42).mat("plain", VERM, 0.4, 0, 0.15), box(w - 0.3, 0.05, 0.06).at(0, -0.95, z - 0.06).mat("plain", VERM, 0.4, 0, 0.15))
            m = round(w / 0.8)
            for k in range(m + 1):
                x = -w / 2 + 0.2 + k * (w - 0.4) / m
                p.add(post(x, -0.95, z - 0.4, 0.9, 0.045).mat("plain", VERM, 0.4, 0, 0.15))
                if k < m:
                    p.add(rod([(x, -0.95, z - 0.02), (x + (w - 0.4) / m, -0.95, z + 0.42)], 0.03).mat("plain", GOLD, 0.4, 0.4, 0.25))
    if roof:
        eave(p, w + 0.2, h - 0.1, 1.0, JADE, 0.0)
        p.add(box(w - 1, 8, 1.4).at(0, 5, h).mat(wall, tone, 0.85))
    else:
        p.add(box(w + 0.3, 0.7, 0.5).at(0, 0, h).mat("plain", "#e2cfb2", 0.75))
        tank(p, 0.4, 4, h + 0.2, 0.9)
    z = 5.7
    for i, (bw, bg, fg, x) in enumerate(banners):
        z1 = z if i % 2 == 0 else z + 0.9
        H = blade(p, bw, x, z1, 0.92, bg, fg, 1.05, -0.95, i == 0)
        p.add(*[box(0.1, 1.2, 0.1).at(x, -0.55, z1 + H * k).mat("plain", IRON, 0.5, 0.4) for k in (0.12, 0.88)])
    return p


# 竜のいる、大きな飯店
p = china("ny_china1", 10, 3, "plain", srgb("#c8483c"), "金龍飯店", (("北京料理", "#ffc21f", "#b01c22", 4.55),), 71, "#1d2430", kitchen=True, bal=9)
pts, rs = [], []
for k in range(31):
    t = k / 30
    pts.append(Vector((-3.4 + 6.9 * t, -0.62 - 0.22 * math.cos(t * 17), 8.55 + 0.72 * math.sin(t * 13.2) + 0.9 * t)))
    rs.append(0.36 * (1 - t) ** 0.5 + 0.06)
q = tube(pts, rs, 9)
q.sharp = 180
p.add(q.mat("plain", (1, 1, 1), 0.35, 0.1, 0.5).grade(lambda v: tuple(a + (b - a) * min(1, max(0, (v.x + 3.4) / 6.9)) for a, b in zip(srgb("#ffc62e"), srgb("#1fc48c")))))
for k in range(1, 30, 1):  # 背びれ
    d = (pts[k + 1] - pts[k - 1]).normalized()
    up = Vector((-d.z, 0, d.x)) if d.x > 0 else Vector((d.z, 0, -d.x))
    c = pts[k] + up * rs[k] * 0.85
    p.add(fan([(c.x - d.x * 0.15, c.z - d.z * 0.15), (c.x + d.x * 0.15, c.z + d.z * 0.15), (c.x + up.x * 0.32 + d.x * 0.12, c.z + up.z * 0.32 + d.z * 0.12)], (c.x + up.x * 0.08, c.z + up.z * 0.08), "#ff4a30", 0.7).at(0, c.y, 0))
for k in (6, 12, 19, 25):  # 足と つめ
    c = pts[k]
    p.add(tube([tuple(c + Vector((0, -0.1, -0.2))), tuple(c + Vector((-0.25, -0.3, -0.62))), tuple(c + Vector((0.02, -0.38, -0.86)))], [0.13, 0.09, 0.06], 5).mat("plain", "#ffc62e", 0.4, 0, 0.45), *[rod([tuple(c + Vector((0.02, -0.38, -0.84))), tuple(c + Vector((0.02 + j * 0.13, -0.46, -1.02)))], 0.035).mat("plain", "#fff4d0", 0.4, 0, 0.5) for j in (-1, 0, 1)])
hd = Vector((-3.95, -0.85, 8.75))
p.add(*[q.at(*hd) for q in (
    ball(0.46, 12, 8).scale(1.15, 0.9, 0.85).mat("plain", "#ffc62e", 0.35, 0, 0.5), ball(0.30, 10, 7).scale(1.4, 0.9, 0.55).at(-0.46, -0.08, -0.02).mat("plain", "#ffc62e", 0.35, 0, 0.5),
    ball(0.26, 10, 6).scale(1.4, 0.8, 0.35).ry(-20).at(-0.36, -0.06, -0.36).mat("plain", "#e8902a", 0.4, 0, 0.45), box(0.5, 0.3, 0.12).at(-0.4, -0.1, -0.27).mat("plain", "#c81e2a", 0.5, 0, 0.5),
    ball(0.15, 10, 7).at(-0.14, -0.40, 0.24).mat("plain", "#ffffff", 0.3, 0, 0.8), ball(0.08, 8, 5).at(-0.18, -0.52, 0.25).mat("plain", "#181018", 0.3), ball(0.09, 6, 4).at(-0.80, -0.26, 0.12).mat("plain", "#ff4a30", 0.4, 0, 0.5),
    tube([(0.1, -0.2, 0.32), (0.34, -0.24, 0.66), (0.72, -0.24, 0.86)], [0.09, 0.06, 0.02], 5).mat("plain", "#fff4d0", 0.4, 0, 0.5), tube([(0.0, -0.36, 0.30), (0.16, -0.44, 0.68), (0.5, -0.46, 0.98)], [0.08, 0.05, 0.02], 5).mat("plain", "#fff4d0", 0.4, 0, 0.5),
    tube([(-0.78, -0.3, 0.0), (-1.05, -0.4, 0.28), (-0.95, -0.42, 0.66)], [0.04, 0.03, 0.01], 4).mat("plain", "#ff4a30", 0.4, 0, 0.7), tube([(-0.72, -0.32, -0.04), (-0.95, -0.45, -0.32), (-0.72, -0.48, -0.66)], [0.04, 0.03, 0.01], 4).mat("plain", "#ff4a30", 0.4, 0, 0.7))])
for k in range(7):  # たてがみ
    a = -1.1 + k * 0.5
    p.add(tube([tuple(hd + Vector((0.32, -0.1, 0.0))), tuple(hd + Vector((0.32 + 0.42 * math.cos(a), -0.2, 0.42 * math.sin(a)))), tuple(hd + Vector((0.42 + 0.78 * math.cos(a * 0.8), -0.12, 0.7 * math.sin(a * 0.8) + 0.12)))], [0.13, 0.10, 0.01], 5).mat("plain", ("#ff4a30", "#ff8a2a")[k % 2], 0.5, 0, 0.5))
pebble(p, 0.28, (-4.62, -1.35, 9.55), "#fff4c0", 1, 1, 1, 10, 7, 1.0)
p.glow((-4.62, -1.4, 9.55), "#ffc860", 1.4).light((-1.5, -2.4, 8.4), "#ffb040", 5.0)

china("ny_china2", 5, 4, "brick", (1.05, 0.66, 0.54), "茶荘", (("茶", "#1f7a56", "#fff0b8", 1.9), ("書画", "#7a1638", "#ffe08a", -1.9)), 72, "#1f6a4e", "#fff0b8", roof=False, bal=1)
china("ny_china3", 8, 3, "stucco", (1.0, 0.84, 0.58), "包子大王", (("点心", "#d8322a", "#fff0b8", 3.4), ("麺", "#1d4fb0", "#ffffff", -3.3)), 73, "#a81e26", kitchen=True, bal=1)
china("ny_china4", 6, 4, "brick", (0.90, 0.78, 0.90), "薬局", (("人参", "#ffc21f", "#7a1638", 2.4),), 74, "#1d3f8f", "#ffffff", roof=True, bal=2)

# 道の上の、ちょうちんの列 (下の端 5.4 m)
p = Prop("ny_lanterns", ao=0, ground=False)
for y, z in ((-2.2, 8.3), (2.2, 8.7)):
    pts = rope_(p, (-7.3, y, z), (7.3, y, z), 1.3)
    for i in range(1, 16):
        globe(p, *pts[i], 0.26 if i % 2 else 0.20, ("#ff4a30", "#ffb52a")[i % 2], 0.12)
        for k in range(1, 6):
            p.parts[-k].keep = k == 4

# 湯気の せいろを積んだ、まんじゅうの屋台
p = Prop("ny_bao", ao=0.8)
p.add(box(2.1, 0.9, 0.85, 0.04).at(0, 0, 0.3).mat("plain", VERM, 0.45, 0, 0.1), box(2.2, 1.0, 0.07).at(0, 0, 1.15).mat("plain", "#dfe8f4", 0.25, 0.5), box(1.3, 0.03, 0.5).at(0, -0.465, 0.5).mat("plain", "#ffe9b8", 0.5, 0, 0.35))
lettering(p, "包子", 0.40, "#b01c22", (0, -0.485, 0.56), 0, 0.02, 0.4)
for x, n in ((-0.65, 5), (0.02, 3), (0.62, 4)):
    for k in range(n):
        p.add(cyl(0.29, 0.17, 14).at(x, 0, 1.22 + k * 0.19).mat("bamboo", (1.2, 0.95, 0.62), 0.7), cyl(0.305, 0.04, 14).at(x, 0, 1.34 + k * 0.19).mat("plain", "#a8743c", 0.7))
    z = 1.22 + n * 0.19
    if n == 3:
        for j in range(5):
            pebble(p, 0.105, (x + 0.14 * math.cos(j * 1.257), 0.14 * math.sin(j * 1.257), z + 0.03), "#fff6e6", 1, 1, 0.8, 7, 4, 0.2)
    else:
        p.add(cyl(0.30, 0.08, 14, 0.12).at(x, 0, z).mat("bamboo", (1.2, 0.95, 0.62), 0.7))
    for j in range(3):
        p.glow((x + 0.05 * j, 0, z + 0.3 + j * 0.34), "#3c3a42", 0.34 + 0.13 * j)
for s in (-1, 1):
    p.add(post(s * 1.0, 0.4, 0, 2.7, 0.04).mat("plain", "#8a1f24", 0.5), post(s * 1.0, -0.4, 0, 2.7, 0.04).mat("plain", "#8a1f24", 0.5), *[q.rz(90).at(s * 0.7, -0.42, 0) for q in wheel(0.26, 0.10, GOLD)])
    globe(p, s * 0.75, -0.62, 2.62, 0.17)
for k in range(6):
    p.add(box(0.40, 1.5, 0.05).rx(9).at(-1.0 + k * 0.4, -0.05, 2.66).mat("fabric", (VERM, "#ffe9b8")[k % 2], 0.85, 0, 0.15), box(0.40, 0.03, 0.22).at(-1.0 + k * 0.4, -0.79, 2.34).mat("fabric", (VERM, "#ffe9b8")[k % 2], 0.85, 0, 0.15))
p.light((0, -0.7, 2.1), (1.0, 0.70, 0.40), 2.6)

# --- 消防署と、はしご車、バスケットコート -------------------------------------------------

p = Prop("ny_fire", ao=2.0, fine=6.0)
SHED.append("ny_fire")
r = random.Random(81)
W, H = 13, 11.4
BR, LS = ("brick", (1.16, 0.52, 0.44), 0.85), ("granite", (1.05, 0.95, 0.86), 0.8)
p.add(box(W, 9, H - 5.4).at(0, 5.0, 5.4).mat(*BR), box(W - 0.2, 0.4, 5.4).at(0, 8.2, 0).mat("plain", "#ffe2b0", 0.7, 0, 0.35))
for x, w in ((-6.15, 0.7), (-1.3, 1.0), (3.75, 1.1), (6.2, 0.6)):  # 1 階の柱
    p.add(box(w, 8.4, 5.4).at(x, 4.7, 0).mat(*BR), box(w + 0.12, 0.3, 0.7).at(x, 0.46, 0).mat(*LS), box(w + 0.12, 0.3, 0.34).at(x, 0.46, 3.9).mat(*LS))
p.add(box(1.9, 7.6, 5.4).at(5.0, 5.1, 0).mat(*BR), box(W + 0.2, 1.1, 0.46).at(0, 0.7, 5.3).mat(*LS), box(W, 0.6, 1.1).at(0, 0.62, 4.3).mat(*BR))
for x, open_ in ((-3.8, True), (1.2, False)):
    p.add(archring(4.0, 2.6, 0.17, x, 0.02, 12).at(0, 0.42, 0).mat(*LS))
    if open_:  # 開いた車庫。中の明かりと、ぼうしと ホース
        p.add(rect(3.8, 4.2, "#ffd89a", 0.55).at(x, 7.9, 0), box(3.9, 7.4, 0.04).at(x, 4.2, 0.0).mat("concrete", (0.7, 0.62, 0.6), 0.8), box(3.9, 7.4, 0.1).at(x, 4.2, 4.5).mat("plain", "#ffe9c4", 0.6, 0, 0.4))
        for k in range(3):
            y = 1.6 + k * 1.3
            p.add(box(0.1, 0.9, 0.08).at(x - 1.9, y, 1.9).mat("plain", GOLD, 0.4, 0.4), ball(0.20, 8, 5).scale(1, 1.2, 0.7).at(x - 1.72, y, 2.05).mat("plain", "#e8322a", 0.35, 0, 0.25), box(0.14, 0.6, 1.0).at(x - 1.8, y, 0.85).mat("fabric", "#2c3350", 0.8), box(0.15, 0.61, 0.09).at(x - 1.79, y, 1.1).mat("plain", "#ffe04a", 0.5, 0, 0.6))
        p.light((x, -0.6, 3.0), (1.0, 0.78, 0.48), 4.4)
    else:  # 赤い折れ戸
        p.add(rect(4.0, 4.4, "#b01c22", 0.12).at(x, 0.62, 0.02))
        for k in range(4):
            u = x - 1.5 + k * 1.0
            p.add(box(0.92, 0.08, 3.9).at(u, 0.58, 0.05).mat("plain", "#e8322a", 0.35, 0, 0.12), rect(0.66, 1.0, "#ffe2a0", 0.65).at(u, 0.52, 2.1), rect(0.06, 1.0, "#b01c22", 0).at(u, 0.50, 2.1), rect(0.66, 0.06, "#b01c22", 0).at(u, 0.50, 2.58), *[rect(0.64, 0.7, "#c02228", 0.08).at(u, 0.53, z) for z in (0.25, 1.15)])
p.add(box(1.1, 0.12, 2.5).at(5.0, 1.24, 0).mat("plain", "#1f4f8a", 0.4), rect(0.7, 0.9, "#ffe2a0", 0.65).at(5.0, 1.16, 1.4), box(1.5, 0.5, 0.2).at(5.0, 1.1, 2.7).mat(*LS))
p.add(box(9.2, 0.16, 1.0, 0.03).at(-1.3, 0.24, 4.42).mat("plain", "#7a1420", 0.45, 0, 0.12), *[box(9.3, 0.2, 0.07).at(-1.3, 0.22, z).mat("plain", GOLD, 0.35, 0.5, 0.35) for z in (4.40, 5.38)])
lettering(p, "FIRE HOUSE 8", 0.74, "#ffe9a8", (-1.3, 0.16, 4.54), 0, 0.05)
for k in range(5):  # 2 階のアーチ窓
    x = -5.0 + k * 2.5
    p.add(arched(1.4, 1.7, "#ffd488" if k != 3 else DARK, 0.6 if k != 3 else 0.06, x, 6.7).at(0, 0.47, 0), archring(1.55, 1.7, 0.13, x, 6.7).at(0, 0.45, 0).mat(*LS), rect(0.07, 2.35, "#3a1f24", 0).at(x, 0.43, 6.7), rect(1.4, 0.07, "#3a1f24", 0).at(x, 0.43, 8.35), box(1.8, 0.34, 0.2).at(x, 0.4, 6.5).mat(*LS))
p.add(box(W + 0.5, 1.0, 0.45).at(0, 0.6, H).mat(*LS), box(W, 0.6, 0.4).at(0, 0.6, H - 0.9).mat(*LS), *[box(0.26, 0.5, 0.55).at(-W / 2 + 0.4 + k * (W - 0.8) / 12, 0.4, H - 0.5).mat(*LS) for k in range(13)])
p.add(upright([(-2.4, 0), (2.4, 0), (1.6, 0.9), (0.9, 1.5), (-0.9, 1.5), (-1.6, 0.9)], 0.6).at(-1.3, 0.7, H + 0.45).mat(*LS), disc(0.62, 0.62, "#e8322a", 0.5, -1.3, H + 1.15, 8).at(0, 0.36, 0))
lettering(p, "8", 0.8, "#ffe9a8", (-1.3, 0.33, H + 0.86), 0, 0.04)
# ホースをほす、かねのある塔
p.add(box(2.6, 2.6, 6.0).at(5.0, 2.2, H).mat(*BR), box(3.0, 3.0, 0.3).at(5.0, 2.2, H + 6.0).mat(*LS), lathe([(2.1, 0), (0, 2.6)], 4, False).rz(45).at(5.0, 2.2, H + 8.6).mat("plain", "#2f7a80", 0.5, 0.2), box(2.9, 2.9, 0.26).at(5.0, 2.2, H + 8.4).mat(*LS), lathe([(0.55, 0), (0.42, 0.3), (0.34, 0.8), (0.1, 1.0)], 12, False).at(5.0, 2.2, H + 6.9).mat("plain", GOLD, 0.3, 0.6, 0.2))
for a in (-1, 1):
    for b in (-1, 1):
        p.add(box(0.36, 0.36, 2.2).at(5.0 + a * 1.1, 2.2 + b * 1.1, H + 6.3).mat(*LS))
p.add(arched(0.9, 1.6, "#ffd488", 0.6, 5.0, H + 2.4).at(0, 0.88, 0))
for x in (-6.1, -1.3, 3.75):  # 赤い灯
    p.add(box(0.1, 0.5, 0.1).at(x, 0.1, 3.4).mat("plain", IRON, 0.5, 0.4), ball(0.24, 10, 7).at(x, -0.16, 3.6).mat("plain", "#ff4a3a", 0.3, 0, 1.0))
    p.glow((x, -0.2, 3.6), "#ff4a3a", 0.9)
p.light((1.2, -1.4, 3.4), "#ff7a50", 3.4)
p.add(rod([(3.0, 0.3, 9.4), (3.0, -1.7, 10.6)], 0.05).mat("plain", GOLD, 0.35, 0.5), flag("", 1.7, 1.1, 0.06, 6, 2).rz(-90).at(3.0, -0.2, 10.3).mat("fabric", "#3a49d8", 0.85, 0, 0.2))

# はしご車。前が -Y。長さ 8.6 m
p = Prop("ny_firetruck", ao=0.8, fine=2.5)
FR = ("plain", "#f0281e", 0.28, 0.05, 0.14)
CR = ("plain", "#e4ecf8", 0.2, 0.6)
p.add(box(2.3, 2.5, 1.75, 0.16, 2).at(0, -2.9, 0.75).mat(*FR), box(2.34, 5.4, 1.5, 0.06).at(0, 1.5, 0.75).mat(*FR), box(2.1, 7.8, 0.4).at(0, 0, 0.42).mat("plain", "#1c2238", 0.7), box(2.4, 0.42, 0.36, 0.06).at(0, -4.3, 0.42).mat(*CR))
p.add(box(2.0, 0.06, 0.86, 0.05).at(0, -4.15, 1.5).mat("plain", "#2a4a6a", 0.08, 0.2, 0.12), box(0.06, 0.08, 0.86).at(0, -4.17, 1.5).mat(*FR), box(1.1, 0.07, 0.5, 0.03).at(0, -4.16, 0.86).mat(*CR), *[box(1.04, 0.03, 0.04).at(0, -4.21, 0.92 + k * 0.1).mat("plain", "#3a4458", 0.5) for k in range(4)])
p.add(box(2.36, 7.9, 0.17).at(0, 0.0, 1.16).mat("plain", "#ffffff", 0.4, 0, 0.35), box(2.37, 7.9, 0.05).at(0, 0.0, 1.38).mat("plain", GOLD, 0.35, 0.5, 0.4))
for s in (-1, 1):
    p.add(disc(0.15, 0.15, "#fff6d8", 1.0, s * 0.84, 1.08, 12).at(0, -4.20, 0), disc(0.09, 0.09, "#ffb52a", 0.9, s * 0.84, 0.84, 8).at(0, -4.20, 0))
    p.glow((s * 0.84, -4.35, 1.08), "#ffe2a8", 0.55)
    for y in (-3.3, 0.9, 2.6):
        p.add(*[q.at(s * 1.02, y, 0) for q in wheel(0.46, 0.3, "#e4ecf8")], tube([(s * 1.17, y + 0.6 * math.cos(k * PI / 6), 0.5 + 0.6 * math.sin(k * PI / 6)) for k in range(7)], 0.05, 4).mat("plain", "#1c2238", 0.5))
    p.add(box(0.05, 0.86, 0.72).at(s * 1.15, -3.3, 1.55).mat("plain", "#2a4a6a", 0.08, 0.2, 0.12), box(0.05, 0.7, 0.72).at(s * 1.15, -2.25, 1.55).mat("plain", "#2a4a6a", 0.08, 0.2, 0.12), box(0.08, 0.05, 0.5).at(s * 1.30, -4.05, 1.5).mat("plain", "#1c2238", 0.4), box(0.2, 0.05, 0.05).at(s * 1.2, -4.05, 1.9).mat(*CR))
    for k in range(4):  # 道具入れの シャッター
        y = -0.75 + k * 1.22
        p.add(box(0.05, 1.08, 0.7).at(s * 1.17, y, 1.46).mat("plain", "#cdd8ec", 0.3, 0.5), *[box(0.02, 1.02, 0.02).at(s * 1.2, y, 1.54 + j * 0.13).mat("plain", "#8a98ba", 0.4, 0.4) for j in range(5)])
    lettering(p, "8", 0.42, "#ffe9a8", (s * 1.18, -2.78, 0.80), 90 * s, 0.03, 0.6)
p.add(box(1.9, 0.5, 0.12, 0.03).at(0, -3.3, 2.5).mat("plain", "#dfe8f4", 0.3, 0.5))
for k, c in enumerate(("#ff3a2a", "#ffffff", "#3f7dff", "#ffffff", "#ff3a2a")):
    p.add(box(0.34, 0.34, 0.24).at(-0.76 + k * 0.38, -3.3, 2.6).mat("plain", c, 0.3, 0, 1.0))
p.glow((-0.7, -3.5, 2.75), "#ff3a2a", 1.0).glow((0.0, -3.5, 2.75), "#3f7dff", 0.9).light((0, -4.9, 1.4), (1.0, 0.8, 0.6), 2.6)
p.add(cyl(0.62, 0.3, 16).at(0, 2.7, 2.25).mat("plain", "#dfe8f4", 0.35, 0.5), box(0.8, 0.9, 0.7, 0.06).at(0, 2.8, 2.45).mat(*FR))
LAD = lambda y, z: (y, z + (2.7 - y) * 0.16 + 2.9)  # 少し持ち上げた はしご
for s in (-1, 1):
    for dz in (0, 0.42):
        p.add(tube([(s * 0.42, *LAD(3.2, dz)), (s * 0.42, *LAD(-4.6, dz))], 0.045, 4).mat(*CR))
    for k in range(13):
        p.add(rod([(s * 0.42, *LAD(3.0 - k * 0.6, 0.42 * (k % 2))), (s * 0.42, *LAD(2.4 - k * 0.6, 0.42 * ((k + 1) % 2)))], 0.028).mat(*CR))
for k in range(20):
    p.add(rod([(-0.42, *LAD(3.0 - k * 0.4, 0)), (0.42, *LAD(3.0 - k * 0.4, 0))], 0.035).mat(*CR))
p.add(box(1.1, 0.7, 0.6, 0.04).at(0, -4.7, 4.02).mat("plain", "#ffc21f", 0.4, 0, 0.2))
p.add(cyl(0.34, 1.2, 14).ry(90).at(-0.6, -0.9, 2.5).mat("fabric", "#ffd98a", 0.9), *[cyl(0.44, 0.06, 14).ry(90).at(x, -0.9, 2.5).mat("plain", "#c81e2a", 0.4) for x in (-0.66, 0.6)])

# 消防署の番犬。白に黒のぶち
p = Prop("ny_dog", ao=0.5)
WH = "#fff8f0"
p.add(ball(0.19, 10, 7).scale(0.95, 1.0, 1.55).rx(-14).at(0, 0.04, 0.36).mat("plain", WH, 0.7), ball(0.155, 10, 7).scale(0.95, 1.1, 0.95).at(0, -0.10, 0.76).mat("plain", WH, 0.7), ball(0.085, 8, 6).scale(1, 1.4, 0.85).at(0, -0.25, 0.71).mat("plain", WH, 0.7), ball(0.035, 6, 4).at(0, -0.36, 0.74).mat("plain", "#161218", 0.3))
for s in (-1, 1):
    p.add(tube([(s * 0.09, -0.12, 0.45), (s * 0.10, -0.17, 0.2), (s * 0.10, -0.20, 0.03)], [0.06, 0.05, 0.06], 6).mat("plain", WH, 0.7), ball(0.12, 8, 5).scale(0.8, 1.3, 0.9).at(s * 0.14, 0.12, 0.12).mat("plain", WH, 0.7), ball(0.08, 7, 5).scale(0.5, 0.9, 1.5).ry(s * 18).at(s * 0.155, -0.06, 0.76).mat("plain", "#1c1820", 0.6), ball(0.022, 6, 4).at(s * 0.065, -0.235, 0.80).mat("plain", "#161218", 0.2))
for x, y, z in ((0.13, -0.09, 0.5), (-0.14, -0.05, 0.38), (0.15, 0.1, 0.3), (0.02, -0.17, 0.42), (-0.12, 0.1, 0.52), (0.06, -0.02, 0.9)):
    pebble(p, 0.05, (x, y, z), "#1c1820", 1, 1, 1, 6, 4)
p.add(tube([(0, 0.2, 0.12), (0.12, 0.34, 0.14), (0.16, 0.36, 0.3)], [0.04, 0.03, 0.015], 5).mat("plain", WH, 0.7), lathe([(0.13, 0), (0.13, 0.05)], 10, False).at(0, -0.07, 0.60).mat("plain", "#e8322a", 0.4, 0, 0.3))

# 金あみのバスケットコート。奥のかべに、大きなカニの絵
p = Prop("ny_court", ao=1.4, fine=12.0)
W, D = 15, 10
p.add(box(W, D, 0.05).at(0, D / 2, 0).mat("concrete", (0.36, 0.66, 0.74), 0.8), *[box(w, d, 0.02).at(x, y, 0.045).mat("plain", c, 0.7, 0, 0.08) for x, y, w, d, c in ((-5.6, 5, 3.4, 4.0, "#e2683a"), (5.6, 5, 3.4, 4.0, "#e2683a"), (0, 5, 0.12, 9.4, "#ffffff"), (0, 0.4, 14.4, 0.1, "#ffffff"), (0, 9.6, 14.4, 0.1, "#ffffff"))])
p.add(lathe([(1.5, 0), (1.62, 0)], 24, False).at(0, 5, 0.072).mat("plain", "#ffffff", 0.7, 0, 0.1))
for s in (-1, 1):
    x = s * 6.7
    p.add(cyl(0.11, 3.4, 8).at(x + s * 0.5, 5, 0).mat("plain", IRON, 0.5, 0.4), tube([(x + s * 0.5, 5, 3.2), (x - s * 0.2, 5, 3.6)], 0.07, 5).mat("plain", IRON, 0.5, 0.4), box(0.08, 1.8, 1.15).at(x - s * 0.25, 5, 3.05).mat("plain", "#f4f8ff", 0.4, 0, 0.35), box(0.10, 0.62, 0.46).at(x - s * 0.25, 5, 3.2).mat("plain", "#ff4a30", 0.4, 0, 0.3), box(0.11, 0.48, 0.32).at(x - s * 0.25, 5, 3.27).mat("plain", "#f4f8ff", 0.4, 0, 0.35))
    p.add(tube([(x - s * 0.58 + 0.24 * math.cos(k * PI / 6), 5 + 0.24 * math.sin(k * PI / 6), 3.1) for k in range(13)], 0.03, 4, False).mat("plain", "#ff6a2a", 0.4, 0, 0.6), lathe([(0.14, 0), (0.23, 0.42)], 8, False).at(x - s * 0.58, 5, 2.67).mat("rope", (1.3, 1.3, 1.3), 0.9))
pebble(p, 0.16, (-2.2, 3.2, 0.21), "#ff8a2a", 1, 1, 1, 10, 7, 0.15)
for y in (0.0, D):  # 金あみ
    n = 6
    for k in range(n + 1):
        p.add(cyl(0.06, 3.9, 6).at(-W / 2 + k * W / n, y, 0).mat("plain", "#8fa4c8", 0.4, 0.5))
    for z in (0.15, 2.0, 3.85):
        p.add(rod([(-W / 2, y, z), (W / 2, y, z)], 0.045).mat("plain", "#8fa4c8", 0.4, 0.5))
    if y == 0.0:
        m = 42
        for k in range(-10, m):
            for d in (0, 1):
                a, b = (k * W / m, 0.15), ((k + 10) * W / m, 3.85)
                if d:
                    a, b = (a[0], 3.85), (b[0], 0.15)
                x0, x1 = a[0], b[0]
                lo, hi = max(0, x0), min(W, x1)
                if hi - lo < 0.1:
                    continue
                f = lambda x: a[1] + (b[1] - a[1]) * (x - x0) / (x1 - x0)
                p.add(rod([(lo - W / 2, y, f(lo)), (hi - W / 2, y, f(hi))], 0.012).mat("plain", "#a8bade", 0.4, 0.4))
p.add(box(W, 0.4, 7.6).at(0, D + 0.4, 0).mat("brick", (0.96, 0.62, 0.52), 0.85), rect(W - 0.8, 6.8, "#2f62d8", 0.32).at(0, D + 0.18, 0.4))
for k in range(9):  # かべの絵: 日の出と波と、カニ
    a0, a1 = (PI * (k + i * 0.55) / 9 for i in (0, 1))
    tip = [(max(-7.0, min(7.0, 8 * math.cos(a))), min(6.7, 8 * math.sin(a)) + 0.4) for a in (a0, a1)]
    p.add(fan([(0, 0.5)] + tip, ((tip[0][0] + tip[1][0]) / 3, 0.5 + (tip[0][1] + tip[1][1]) / 3.4), ("#ff8a3a", "#ffc83a")[k % 2], 0.32).at(0, D + 0.15, 0))
for q, k_ in crab_icon(1.75, "#ff4a4a", 0.42, 0, 3.0):
    p.add(q.at(0, D + 0.10 - 0.03 * k_, 0))
for k in range(8):
    p.add(disc(1.0, 0.75, ("#28c8d8", "#7ae8f0")[k % 2], 0.35, -6.1 + k * 1.75, 0.95, 14).at(0, D + 0.02 - 0.02 * (k % 2), 0))
for s in (-1, 1):
    p.add(star(0.5, "#ffffff", 0.5, s * 5.6, 6.0).at(0, D + 0.1, 0), star(0.34, "#ffe04a", 0.6, s * 4.2, 6.5).at(0, D + 0.1, 0))
    p.add(cyl(0.09, 6.4, 7).at(s * 7.3, 0.5, 0).mat("plain", IRON, 0.5, 0.4), box(0.9, 0.5, 0.36).rx(-18).at(s * 7.0, 0.7, 6.3).mat("plain", "#fff6dc", 0.3, 0, 1.0))
    p.glow((s * 7.0, 0.5, 6.5), "#e8d8b0", 1.7).light((s * 4.4, 3.4, 4.4), (0.9, 0.86, 0.8), 6.0)
p.add(box(W, 5, 0.3).at(0, D + 2.9, 7.6).mat("plain", CREAM, 0.7))


# --- 大きな図書館と、石のライオン ---------------------------------------------------------
MRB = ("granite", (1.12, 1.02, 0.96), 0.7)
MRT = ("plain", "#fff0dc", 0.6, 0, 0.05)


def pillar(p, x, y, z, h, r=0.5, n=12):
    p.add(box(r * 2.7, r * 2.7, 0.3).at(x, y, z).mat(*MRT), lathe([(r * 1.25, 0.3), (r * 1.25, 0.42), (r * 1.02, 0.55), (r, 0.7), (r * 0.86, h - 0.9), (r * 0.95, h - 0.8), (r * 0.95, h - 0.7)], n, False).at(x, y, z).mat(*MRT))
    p.add(lathe([(r * 0.9, h - 0.7), (r * 1.4, h - 0.22)], n, False).at(x, y, z).mat("plain", GOLD, 0.4, 0.35, 0.18), box(r * 2.8, r * 2.8, 0.22).at(x, y, z + h - 0.22).mat(*MRT))


def statue(p, x, y, z, h=2.2, arm=1):
    q = [lathe([(0.26, 0), (0.21, 0.12), (0.15, 0.5), (0.18, 0.66), (0.15, 0.80), (0.05, 0.86)], 8, False, sharp=120), ball(0.085, 8, 5).at(0, 0, 0.94), tube([(arm * 0.14, 0, 0.78), (arm * 0.28, -0.08, 0.66), (arm * 0.18, -0.2, 0.60)], 0.045, 5), tube([(-arm * 0.14, 0, 0.78), (-arm * 0.25, -0.04, 0.9), (-arm * 0.24, -0.06, 1.12)], 0.042, 5)]
    p.add(*[k.scale(h).at(x, y, z).mat(*MRT) for k in q], box(0.9, 0.8, 0.3).at(x, y, z - 0.3).mat(*MRT))


p = Prop("ny_library", ao=2.4, fine=9.0)
SHED.append("ny_library")
Y0, ZB = 4.0, 1.44  # 正面のかべの奥行きと、階段の上の高さ
for k in range(8):  # 階段
    p.add(box(13.0, 3.0 - k * 0.34, 0.18).at(0, 0.34 * k + (3.0 - k * 0.34) / 2, 0.18 * k).mat("granite", (1.0, 0.95, 0.96), 0.8))
p.add(box(24, 9, ZB).at(0, 7.4, 0).mat("stonewall", (1.05, 0.98, 1.0), 0.85), box(13.0, 3.0, ZB).at(0, 4.4, 0).mat("granite", (1.0, 0.95, 0.96), 0.8))
for s in (-1, 1):  # 階段の両わきの台と、植えこみ
    p.add(box(1.7, 3.6, ZB + 0.1).at(s * 7.35, 1.9, 0).mat(*MRB), box(1.9, 3.8, 0.2).at(s * 7.35, 1.9, ZB + 0.1).mat(*MRT))
    p.add(box(3.7, 2.5, 0.5).at(s * 10.1, 1.6, 0).mat(*MRB), box(3.9, 2.7, 0.14).at(s * 10.1, 1.6, 0.5).mat(*MRT), box(3.4, 2.2, 0.06).at(s * 10.1, 1.6, 0.6).mat("plain", "#2f7a4c", 0.9))
    for k in range(5):
        p.cross("flowers", s * (8.8 + k * 0.65), 0.9, 0.56, 0.9, 0.7, 2, k, (1.15, 1.0, 1.1), 0.4)
        p.cross("broadleaf", s * (8.8 + k * 0.65), 2.0, 0.56, 1.1, 1.1, 2, k * 1.3, (0.9, 1.25, 1.0), 0.4)
HC = 7.4
p.add(box(24, 7.4, 11.0).at(0, Y0 + 4.9, ZB).mat(*MRB), box(13.2, 1.2, 11.6).at(0, Y0 + 1.7, ZB).mat(*MRB))
for k in range(3):  # 奥まった 3 つのアーチ。中の あたたかい明かり
    x = (k - 1) * 4.0
    p.add(arched(2.7, 4.5, "#ffcf80", 0.8, x, ZB, 10).at(0, Y0 + 1.07, 0), archring(2.9, 4.5, 0.2, x, ZB, 10).at(0, Y0 + 1.0, 0).mat(*MRT), box(0.5, 0.4, 0.8).at(x, Y0 + 0.95, ZB + 5.6).mat(*MRT))
    p.add(box(1.5, 0.12, 3.1).at(x, Y0 + 1.0, ZB).mat("plain", "#8a5a2c", 0.4, 0.2), rect(0.06, 3.0, "#ffe2a8", 0.4).at(x, Y0 + 0.92, ZB), *[rect(0.52, 1.0, "#ffd890", 0.6).at(x + d * 0.36, Y0 + 0.92, ZB + z) for d in (-1, 1) for z in (0.4, 1.7)], *[rect(0.07, 5.4, "#8a5a2c", 0.1).at(x + d * 0.92, Y0 + 1.03, ZB) for d in (-1, 1)], rect(2.6, 0.12, "#8a5a2c", 0.1).at(x, Y0 + 1.03, ZB + 3.3))
    lamp_ = (x, Y0 + 0.2, ZB + 5.0)
    p.add(rod([(x, Y0 + 0.2, ZB + 7.2), lamp_], 0.03).mat("plain", GOLD, 0.35, 0.5), lathe([(0.1, 0), (0.28, 0.2), (0.28, 0.7), (0.06, 0.95)], 8).at(x, Y0 + 0.2, ZB + 4.2).mat("plain", "#fff0c8", 0.3, 0, 1.0))
    p.light((x, Y0 - 1.6, ZB + 3.6), (1.2, 0.92, 0.60), 6.5).glow((x, Y0 + 0.1, ZB + 4.6), "#c8965a", 1.2)
for x in (-6.4, -5.2, -2.6, -1.4, 1.4, 2.6, 5.2, 6.4):  # 2 本ずつの柱
    pillar(p, x, Y0 + 0.2, ZB, HC, 0.42, 9)
p.add(box(14.4, 2.0, 0.6).at(0, Y0 + 0.4, ZB + HC).mat(*MRT), box(14.2, 1.8, 1.2).at(0, Y0 + 0.45, ZB + HC + 0.6).mat(*MRB), box(14.9, 2.4, 0.4).at(0, Y0 + 0.3, ZB + HC + 1.8).mat(*MRT))
lettering(p, "PUBLIC LIBRARY", 0.80, "#ffd27a", (0, Y0 - 0.46, ZB + HC + 0.78), 0, 0.06, 0.75)
p.add(box(13.6, 1.8, 1.9).at(0, Y0 + 0.9, ZB + HC + 2.2).mat(*MRB), box(14.2, 2.2, 0.36).at(0, Y0 + 0.8, ZB + HC + 4.1).mat(*MRT))
for k, x in enumerate((-5.8, -2.0, 2.0, 5.8)):  # 屋根の下の像
    statue(p, x, Y0 - 0.25, ZB + HC + 2.5, 2.0, 1 if k % 2 else -1)
for s in (-1, 1):  # 左右の つばさ。高いアーチの窓
    for k in range(2):
        x = s * (8.5 + k * 2.5)
        p.add(arched(1.5, 4.6, "#ffd488", 0.6, x, ZB + 1.7, 8).at(0, Y0 + 1.16, 0), archring(1.7, 4.6, 0.14, x, ZB + 1.7, 8).at(0, Y0 + 1.12, 0).mat(*MRT), *[rect(0.07, 5.2, "#6a5a7a", 0).at(x + d * 0.25, Y0 + 1.12, ZB + 1.7) for d in (-1, 1)], *[rect(1.5, 0.07, "#6a5a7a", 0).at(x, Y0 + 1.12, ZB + 1.7 + z) for z in (1.4, 2.8, 4.4)], box(2.0, 0.4, 0.24).at(x, Y0 + 1.0, ZB + 1.45).mat(*MRT))
        p.add(rect(1.5, 0.9, "#ffd488", 0.5).at(x, Y0 + 1.16, ZB + 8.7))
    for x in (7.25, 9.75, 11.7):
        p.add(box(0.6, 0.5, HC + 0.4).at(s * x, Y0 + 1.1, ZB).mat(*MRT))
    p.add(box(5.2, 0.7, 0.5).at(s * 9.6, Y0 + 1.0, ZB + HC + 0.4).mat(*MRT), box(5.4, 1.2, 0.5).at(s * 9.5, Y0 + 1.0, ZB + 10.8).mat(*MRT))
    p.add(box(0.08, 1.2, 4.6).at(s * 4.0, Y0 - 0.9, ZB + 2.1).mat("fabric", "#3a49d8" if s < 0 else "#d8283c", 0.85, 0, 0.22), rod([(s * 4.0, Y0 + 0.2, ZB + 6.8), (s * 4.0, Y0 - 1.8, ZB + 6.8)], 0.05).mat("plain", GOLD, 0.35, 0.5))
    p.add(*[star(0.5, "#ffe9a8", 0.8).rz(90 * t).at(s * 4.0 + t * 0.05, Y0 - 0.9, ZB + 5.2) for t in (-1, 1)])
    p.add(lathe([(0.34, 0), (0.34, 0.25), (0.14, 0.45), (0.12, 2.4), (0.3, 2.6)], 9).at(s * 7.35, 3.2, ZB + 0.3).mat("plain", "#2f7a80", 0.45, 0.2), ball(0.36, 9, 6).at(s * 7.35, 3.2, ZB + 3.2).mat("plain", "#fff0c8", 0.3, 0, 1.0)).glow((s * 7.35, 3.1, ZB + 3.2), "#c8965a", 1.2).light((s * 7.35, 2.2, ZB + 3.0), (1.0, 0.8, 0.52), 4.2)

# 寝そべったライオン。頭が -Y
p = Prop("ny_lion", ao=0.9, ao_power=1.2)
E = lambda r_, at, sx=1, sy=1, sz=1, rx=0: ball(r_, 14, 10).scale(sx, sy, sz).rx(rx).at(*at)
q = meld([E(0.50, (0, 0.55, 0.52), 0.9, 1.75, 0.92), E(0.52, (0, -0.35, 0.72), 0.95, 1.1, 1.15), E(0.46, (0, 1.15, 0.48), 1.15, 0.95, 1.0), E(0.40, (0, -0.72, 1.36), 0.95, 1.0, 1.0), E(0.24, (0, -1.06, 1.26), 0.95, 1.1, 0.8)]
         + [E(0.17, (s * 0.38, -0.95, 0.17), 1, 3.4, 0.95) for s in (-1, 1)] + [E(0.26, (s * 0.46, 1.1, 0.26), 0.9, 1.7, 1.0) for s in (-1, 1)] + [E(0.62, (0, -0.48, 1.24), 0.95, 0.78, 1.08)], 0.05, 3, 850)
STN = ("granite", (1.16, 1.02, 0.92), 0.75)
p.add(q.mat(*STN))
for ring_, n in ((0.66, 13), (0.46, 10)):  # たてがみの ふさ
    for k in range(n):
        a = 2 * PI * k / n
        c = Vector((0, -0.62 - (0.66 - ring_) * 1.0, 1.28))
        d = Vector((math.sin(a), 0, math.cos(a)))
        p.add(tube([tuple(c + d * ring_ * 0.62), tuple(c + d * ring_ * 1.0 + Vector((0, 0.10, 0))), tuple(c + d * ring_ * 1.30 + Vector((0.05 * math.cos(k), 0.26, -0.05)))], [0.13, 0.12, 0.02], 5).mat("granite", (1.0, 0.84, 0.72), 0.8))
for s in (-1, 1):
    p.add(ball(0.12, 8, 6).scale(1, 0.6, 1).at(s * 0.30, -0.82, 1.70).mat(*STN), ball(0.06, 8, 5).at(s * 0.155, -1.08, 1.44).mat("plain", "#4a3a52", 0.4), ball(0.12, 8, 5).at(s * 0.09, -1.25, 1.19).mat(*STN))
    p.add(*[ball(0.075, 6, 4).at(s * 0.38 + (j - 1) * 0.10, -1.52, 0.11).mat(*STN) for j in range(3)])
p.add(ball(0.075, 8, 5).scale(1.3, 0.8, 0.8).at(0, -1.32, 1.30).mat("plain", "#5a4660", 0.4), tube([(0.2, 1.5, 0.35), (0.62, 1.62, 0.16), (0.78, 1.0, 0.12), (0.76, 0.55, 0.12)], [0.09, 0.08, 0.07, 0.07], 6).mat(*STN), ball(0.13, 8, 6).scale(0.9, 1.5, 0.9).at(0.76, 0.42, 0.13).mat("granite", (1.0, 0.84, 0.72), 0.8))
p.light((0.0, -2.0, 0.8), (1.0, 0.78, 0.5), 2.6)

# 新聞の売店。みどりの屋根
p = Prop("ny_kiosk", ao=1.0, fine=2.5)
KG = ("plain", "#1f6a5c", 0.45, 0.1)
p.add(box(3.4, 1.7, 0.95).at(0, 0.2, 0).mat(*KG), box(3.3, 0.2, 1.6).at(0, 0.95, 0.95).mat("plain", "#ffe2b0", 0.7, 0, 0.5), box(3.6, 1.95, 0.1).at(0, 0.12, 0.95).mat("plain", GOLD, 0.35, 0.5, 0.2), box(3.9, 2.5, 0.5).at(0, 0, 2.6).mat(*KG), lathe([(2.35, 0), (0.6, 0.65), (0.3, 0.9)], 4, True).rz(45).scale(1.05, 0.72, 1).at(0, 0, 3.1).mat("plain", "#2a8a74", 0.45, 0.2))
for s in (-1, 1):
    p.add(box(0.14, 0.14, 1.7).at(s * 1.6, -0.6, 0.95).mat(*KG), box(0.14, 1.5, 1.7).at(s * 1.65, 0.3, 0.95).mat(*KG))
lettering(p, "NEWS", 0.40, "#ffe08a", (0, -1.27, 2.66), 0, 0.03)
for ry in (-90, 90):
    lettering(p, "NEWS", 0.40, "#ffe08a", (1.96 * (1 if ry > 0 else -1), 0, 2.66), ry, 0.03)
r = random.Random(5)
for k in range(10):
    for j in range(2):
        p.add(rect(0.27, 0.40, r.choice((PINK, BLUE, YELLOW, AQUA, "#ffffff", "#ff7a2e")), 0.4).at(-1.42 + k * 0.315, 0.83, 1.2 + j * 0.55), rect(0.17, 0.09, r.choice(("#1d2c7c", "#ffffff", "#c81e2a")), 0.3).at(-1.42 + k * 0.315, 0.81, 1.44 + j * 0.55))
for k in range(5):
    p.add(box(0.46, 0.36, 0.12 + 0.05 * (k % 3)).at(-1.25 + k * 0.62, -0.5, 1.05).mat("plain", ("#f4f0e4", "#ffd9e4", "#e4ecf8")[k % 3], 0.8, 0, 0.12))
p.light((0, -1.3, 2.1), (1.0, 0.8, 0.5), 3.0)

# --- 市場の通り。青果・花・魚・デリ -------------------------------------------------------


def painted(name, w, floors, tone, trim, seed, shop, bay=True, glow=(1.0, 0.72, 0.42)):
    """ペンキぬりの、出窓のある町の家"""
    p = Prop(name, ao=2.0, fine=6.0)
    SHED.append(name)
    r = random.Random(seed)
    g0, tall = 4.35, 3.0
    h = g0 + floors * tall
    wall, tr = ("brick", tone, 0.85), ("plain", trim, 0.65, 0, 0.04)
    p.add(box(w, 10, h - g0).at(0, 5, g0).mat(*wall), box(w - 0.1, 8.8, g0).at(0, 5.6, 0).mat(*wall))
    for s in (-1, 1):
        p.add(box(0.34, 1.3, g0).at(s * (w / 2 - 0.17), 0.75, 0).mat(*wall), box(0.36, 0.14, g0).at(s * (w / 2 - 0.17), 0.04, 0).mat(*tr))
    shopfront(p, w, glow=glow, **shop)
    bays = (-w / 4, w / 4) if w > 7 else (0,)
    for x in bays:
        if bay:  # 八角の出窓
            B = floors * tall - 0.5
            poly = [(-1.35, 0.1), (-1.35, -0.15), (-0.75, -0.8), (0.75, -0.8), (1.35, -0.15), (1.35, 0.1)]
            p.add(slab(poly, B).at(x, 0, g0 + 0.3).mat(*wall), slab([(a * 1.08, b * 1.12) for a, b in poly], 0.24).at(x, 0, g0 + 0.2).mat(*tr), slab([(a * 1.1, b * 1.15) for a, b in poly], 0.3).at(x, 0, g0 + 0.3 + B).mat(*tr))
            for f in range(floors):
                z = g0 + 0.85 + f * tall
                pane(p, r, x, -0.825, z, 1.0, 1.7, 0.75, sill=trim)
                for s in (-1, 1):
                    pane(p, r, x + s * 1.07, -0.49, z, 0.6, 1.7, 0.75, s * 47, None, False)
                p.add(slab([(a * 1.03, b * 1.05) for a, b in poly], 0.12).at(x, 0, z + 1.86).mat(*tr))
        else:
            for f in range(floors):
                for d in (-0.95, 0.95):
                    pane(p, r, x + d, -0.025, g0 + 0.85 + f * tall, 1.15, 1.75, 0.68, sill=trim)
    for f in range(floors):
        for s in (-1, 1):
            for y in (2.4, 6.0):
                pane(p, r, s * (w / 2 + 0.025), y, g0 + 0.85 + f * tall, 1.1, 1.7, 0.55, 90 * s, None)
    p.add(box(w + 0.6, 1.0, 0.3).at(0, -0.1, h + 0.35).mat(*tr), box(w + 0.2, 0.5, 0.8).at(0, 0, h - 0.4).mat(*tr), box(w, 9.6, 0.4).at(0, 5, h).mat(*wall))
    for k in range(round(w / 0.9) + 1):
        p.add(upright([(0, 0), (0, 0.7), (-0.5, 0.7), (-0.42, 0.45), (-0.16, 0.3)], 0.18).rz(-90).scale(1, 1, 1).at(-w / 2 + 0.2 + k * (w - 0.4) / round(w / 0.9), -0.24, h - 0.36).mat(*tr))
    return p


painted("ny_grocer", 9, 3, (0.62, 1.05, 0.92), "#fff0d0", 91, dict(inside="g_greengrocer", frame="#1f6a4a", word="GROCERY", color="#fff2b0", board="#1a5a3c"))
awning(REGISTRY["ny_grocer"], 8.6, 3.1, 1.5, "#28a05a", "#fff6e2", 12)
painted("ny_florist", 6, 4, (1.12, 0.78, 0.84), "#fff4ea", 92, dict(inside="g_greengrocer", frame="#a83a6a", word="FLOWERS", color="#ffffff", board="#c8407c"), True)
awning(REGISTRY["ny_florist"], 5.6, 3.1, 1.2, "#ff8fbe", "#fff6f2", 8)
p = painted("ny_deli", 9, 2, (1.12, 0.92, 0.62), "#ffe9c4", 93, dict(inside="g_bakery", frame="#a8323a", word="DELI", color="#fff0d0", board="#8a1f2c"), False)
h = 4.35 + 6.0 + 0.6  # 屋上の、大きな広告塔
for x in (-3.4, 0, 3.4):
    for y in (1.6, 4.4):
        p.add(box(0.2, 0.2, 3.0 if y < 2 else 2.0).at(x, y, h - 0.3).mat("plain", IRON, 0.5, 0.4))
    p.add(rod([(x, 1.6, h + 2.6), (x, 4.4, h)], 0.07).mat("plain", IRON, 0.5, 0.4))
p.add(box(8.8, 1.3, 0.1).at(0, 1.1, h + 1.2).mat("plain", IRON, 0.5, 0.4), box(9.0, 0.3, 4.6, 0.05).at(0, 1.7, h + 1.5).mat("plain", "#24408a", 0.45, 0.1), rect(8.6, 4.2, "#ffb52a", 0.5).at(0, 1.52, h + 1.7))
p.add(*[q.at(-2.5, 1.50 - 0.03 * k, 0) for q, k in crab_icon(1.05, "#ff3a3a", 0.75, 0, h + 3.6)], disc(1.75, 1.75, "#fff2c0", 0.6, -2.5, h + 3.8, 22).at(0, 1.50, 0))
lettering(p, "HOT", 1.35, "#c81e3a", (1.75, 1.49, h + 3.9), 0, 0.05, 0.6)
lettering(p, "SOUP", 1.35, "#24408a", (1.75, 1.49, h + 2.2), 0, 0.05, 0.6)
for k in range(5):
    p.add(rod([(-3.6 + k * 1.8, 1.4, h + 1.25), (-3.6 + k * 1.8, 0.6, h + 1.35)], 0.04).mat("plain", IRON, 0.5, 0.4), box(0.4, 0.24, 0.2).rx(40).at(-3.6 + k * 1.8, 0.6, h + 1.3).mat("plain", "#fff6dc", 0.3, 0, 1.0))
p.light((-2.4, -0.4, h + 2.6), "#ffc860", 5.0).light((2.4, -0.4, h + 2.6), "#ffc860", 5.0)
for s in (-1, 1):  # 角の丸い ネオン
    p.add(cyl(0.72, 0.16, 20).ry(90).at(4.3 - 0.08, -0.95, 5.6).mat("plain", "#7a1638", 0.4, 0, 0.2), disc(0.58, 0.58, "#ffe9b8", 0.7, n=20).rz(90 * s).at(4.3 + s * 0.09, -0.95, 5.6), disc(0.36, 0.26, "#d2703a", 0.6).rz(90 * s).at(4.3 + s * 0.11, -0.95, 5.55), rect(0.7, 0.10, "#58c45a", 0.7).rz(90 * s).at(4.3 + s * 0.12, -0.95, 5.55))
p.add(box(0.1, 0.5, 0.1).at(4.3, -0.15, 5.6).mat("plain", IRON, 0.5, 0.4))
p = painted("ny_fish", 6, 3, (0.70, 0.84, 1.18), "#f0f6ff", 94, dict(inside=fish_room, frame="#1d4f8a", word="FISH", color="#bff4ff", board="#123a72"), False, (0.7, 0.85, 1.0))
awning(p, 5.6, 3.1, 1.3, "#2f7ad8", "#f4faff", 8)
for s in (-1, 1):  # つき出した、魚の形の看板
    fish = [(-1.2, 0.0), (-0.7, 0.42), (0.0, 0.55), (0.6, 0.32), (0.95, 0.05), (1.45, 0.5), (1.38, 0.0), (1.45, -0.5), (0.95, -0.05), (0.6, -0.32), (0.0, -0.5), (-0.7, -0.36)]
    p.add(fan(fish, (0, 0), "#3fc8f0", 0.8).rz(90 * s).at(2.4 + s * 0.08, -1.5, 6.0), disc(0.14, 0.14, "#ffffff", 0.9, -0.72, 0.1, 10).rz(90 * s).at(2.4 + s * 0.11, -1.5, 6.0), disc(0.07, 0.07, "#10203c", 0, -0.74, 0.1, 8).rz(90 * s).at(2.4 + s * 0.13, -1.5, 6.0), *[disc(0.10, 0.2, "#a8f0ff", 0.8, -0.1 + k * 0.32, 0, 8).rz(90 * s).at(2.4 + s * 0.11, -1.5, 6.0) for k in range(3)])
p.add(upright([(a * 1.04, b * 1.08) for a, b in fish][::-1], 0.12).rz(90).at(2.4, -1.5, 6.0).mat("plain", "#12507a", 0.4, 0, 0.1), box(0.1, 0.8, 0.1).at(2.4, -0.4, 6.4).mat("plain", IRON, 0.5, 0.4), box(0.1, 1.4, 0.1).at(2.4, -0.7, 6.55).mat("plain", IRON, 0.5, 0.4))
p.glow((2.4, -1.6, 6.0), "#1f7a9a", 1.8)

FRUIT = ("#ff3f3a", "#ff9a1f", "#ffd52a", "#6ad04a", "#8a4fd0", "#ff6fa0")
# 店先に ならべた、ななめの くだもの箱 (3 m)
p = Prop("ny_crates", ao=0.6)
r = random.Random(14)
p.add(box(3.0, 1.2, 0.42).at(0, 0.1, 0).mat("planks", (0.95, 0.72, 0.5), 0.8))
for row_ in range(2):
    for k in range(4):
        x, y, z = -1.12 + k * 0.75, -0.3 + row_ * 0.55, 0.44 + row_ * 0.24
        p.add(box(0.72, 0.52, 0.2).rx(18).at(x, y, z).mat("planks", (1.0, 0.8, 0.56), 0.8))
        c = FRUIT[(k + row_ * 3) % 6]
        for i in range(4):
            for j in range(3):
                pebble(p, 0.098, (x - 0.25 + i * 0.167 + r.uniform(-0.01, 0.01), y - 0.16 + j * 0.16, z + 0.17 + j * 0.052 + r.uniform(0, 0.03)), c, 1, 1, 1, 5, 4, 0.12, 0.35)
        if row_ == 1:
            p.add(box(0.30, 0.02, 0.22).at(x, y + 0.26, z + 0.40).mat("plain", "#fff6dc", 0.7, 0, 0.35), rect(0.16, 0.05, "#e0284e", 0.3).at(x, y + 0.24, z + 0.49), post(x, y + 0.26, z + 0.1, 0.32, 0.012).mat("plain", IRON, 0.5))
p.light((0, -0.7, 1.7), (1.0, 0.82, 0.55), 2.2)

# 花のバケツ。3 段
p = Prop("ny_buckets", ao=0.6)
for k in range(3):
    p.add(box(2.8, 0.44, 0.10 + 0.32 * k).at(0, -0.4 + 0.44 * k, 0).mat("planks", (0.80, 0.86, 0.92), 0.8))
    for i in range(6):
        x, y, z = -1.18 + i * 0.47, -0.4 + 0.44 * k, 0.10 + 0.32 * k
        p.add(cyl(0.12, 0.28, 8, 0.17).at(x, y, z).mat("plain", ("#8fd0d8", "#ffd0dc", "#dfe8f4")[(i + k) % 3], 0.4, 0.3))
        p.cross("flowers", x, y, z + 0.2, 0.66, 0.56, 2, i * 0.7 + k, [(1.6, 0.8, 1.05), (1.6, 1.4, 0.8), (1.1, 0.95, 1.7), (1.6, 1.5, 1.45)][(i + k * 2) % 4], 0.4)
p.light((0, -0.9, 1.7), (1.0, 0.8, 0.7), 2.4)

# 氷の上に ならべた魚の台
p = Prop("ny_icefish", ao=0.6)
p.add(box(2.8, 1.0, 0.55).at(0, 0, 0.1).mat("plain", "#2f7ad8", 0.45, 0, 0.1), box(2.9, 1.1, 0.14).rx(12).at(0, 0, 0.66).mat("plain", "#dfe8f4", 0.3, 0.4), box(2.7, 0.94, 0.12).rx(12).at(0, 0, 0.76).mat("snow", (1.0, 1.05, 1.15), 0.5, 0, 0.12))
for k in range(7):
    x = -1.15 + k * 0.385
    c = ("#8fb8e8", "#ff8a7a", "#a8d8d0")[k % 3]
    T = lambda q: q.rx(12).at(x, 0, 0.94)
    p.add(T(ball(0.13, 8, 6).scale(0.85, 2.5, 0.6).mat("plain", c, 0.2, 0.3, 0.12)), T(fan([(-0.12, -0.02), (0.12, -0.02), (0.0, 0.14)], (0, 0.03), c, 0.12).rx(90).at(0, 0.40, 0.02)), T(ball(0.03, 5, 3).at(0.06, -0.22, 0.06).mat("plain", "#10141c", 0.2)))
p.light((0, -0.8, 1.6), (0.75, 0.9, 1.0), 2.2)

# --- 公園の池と、馬車 ------------------------------------------------------------------

# 池と、弓なりの石の橋と、ボート。中心が池の真ん中 (幅 20 m × 道のり 22 m)
p = Prop("ny_lake", ao=1.0, ground=False, fine=8.0)
r = random.Random(33)
out = [(9.6 * math.cos(2 * PI * k / 36) * (1 + 0.10 * math.sin(2 * PI * k / 36 * 3 + 1)), 10.4 * math.sin(2 * PI * k / 36) * (1 + 0.08 * math.cos(2 * PI * k / 36 * 2))) for k in range(36)]
p.add(Part([(0, 0, -0.42)] + [(x, y, -0.42) for x, y in out], [(0, k + 1, (k + 1) % 36 + 1) for k in range(36)]).mat("plain", "#1f4fae", 0.06, 0.1, 0.12))
for k in range(36):  # まわりの しばふ。x -9.6..22、y -17..13
    ring = []
    for t in (k, k + 1):
        a = 2 * PI * t / 36
        c, s = math.cos(a), math.sin(a)
        m = min((22 if c > 0 else 9.4) / max(1e-6, abs(c)), (13.0 if s > 0 else 17.0) / max(1e-6, abs(s)))
        i = Vector((*out[t % 36], 0))
        ring += [i, Vector((c * m, s * m, 0)) if m > i.length else i * 1.02]
    p.add(fit_normals(Part([v + Vector((0, 0, 0.03)) for v in ring], [(0, 1, 3, 2)]), (0, 0, 1)).mat("fabric", "#3f8f52", 0.95))
for k in range(36):  # 石のふち
    a, b = Vector((*out[k], 0)), Vector((*out[(k + 1) % 36], 0))
    c, d = (a + b) / 2, b - a
    p.add(box(d.length + 0.05, 0.5, 0.75).rz(math.degrees(math.atan2(d.y, d.x))).at(c.x, c.y, -0.62).mat("stonewall", (1.0, 0.94, 1.04) if k % 2 else (0.9, 0.86, 0.98), 0.85))
for k in range(44):  # 水にうつる明かり
    a, t = r.uniform(0, 2 * PI), math.sqrt(r.random()) * 0.86
    x, y = 9.4 * t * math.cos(a), 10.0 * t * math.sin(a)
    w, l = r.uniform(0.05, 0.12), r.uniform(0.7, 2.2)
    p.add(fit_normals(Part([(x - w, y, -0.40), (x, y - l / 2, -0.40), (x + w, y, -0.40), (x, y + l / 2, -0.40)], [(0, 1, 2, 3)]), (0, 0, 1)).mat("plain", r.choice((*WARM, "#ff9ac8", "#8fd8ff")), 0.4, 0, r.uniform(0.3, 0.55)))
BY = 3.6  # 橋。x の向きにわたる
bz = lambda x: 0.05 + 2.0 * math.cos(max(-1, min(1, x / 10.6)) * PI / 2)
for k in range(20):
    x0, x1 = -10.5 + k * 1.05, -9.45 + k * 1.05
    un = lambda x: -0.5 + 2.0 * math.sqrt(max(0, 1 - (x / 7.6) ** 2)) if abs(x) < 7.6 else -0.5
    p.add(upright([(x0, un(x0)), (x1, un(x1)), (x1, bz(x1)), (x0, bz(x0))], 2.6).at(0, BY, 0).mat("plain", "#fff0e2", 0.6, 0, 0.12))
    for y in (-1.25, 1.25):
        p.add(tube([(x0, BY + y, bz(x0) + 0.85), (x1, BY + y, bz(x1) + 0.85)], 0.07, 5, False).mat("plain", "#ffffff", 0.5, 0, 0.18), post(x0, BY + y, bz(x0), 0.85, 0.04).mat("plain", "#ffffff", 0.5, 0, 0.18))
        if y < 0 and k % 2 == 0:
            p.add(tube([(x0 + 0.52 + 0.30 * math.cos(j * PI / 4), BY + y, (bz(x0) + bz(x1)) / 2 + 0.42 + 0.30 * math.sin(j * PI / 4)) for j in range(9)], 0.03, 3, False).mat("plain", "#ffffff", 0.5, 0, 0.18))
for x in (-9.4, -3.6, 3.6, 9.4):
    p.add(cyl(0.05, 1.5, 6).at(x, BY - 1.25, bz(x) + 0.85).mat("plain", IRON, 0.5, 0.3), ball(0.22, 10, 7).at(x, BY - 1.25, bz(x) + 2.5).mat("plain", "#fff0c8", 0.3, 0, 1.0))
    p.glow((x, BY - 1.3, bz(x) + 2.5), "#c8965a", 0.9)
p.light((-5, BY - 2.4, 3.4), (1.0, 0.78, 0.48), 6.0).light((5, BY - 2.4, 3.4), (1.0, 0.78, 0.48), 6.0)
for x, y, rz, c in ((-4.4, -4.8, 50, "#ff5a4a"), (2.2, -2.0, -30, "#2f9ad8"), (4.6, -7.0, 80, "#ffc83a")):  # 手こぎボート
    q = [hull(2.7, 1.15, 0.5, thick=0.05).mat("plain", c, 0.45, 0, 0.15), box(0.9, 0.24, 0.05).at(0, 0.3, 0.34).mat("planks", (1, 0.8, 0.6), 0.8), box(0.8, 0.24, 0.05).at(0, -0.4, 0.34).mat("planks", (1, 0.8, 0.6), 0.8), rod([(-0.5, 0, 0.45), (-1.25, 0.3, -0.05)], 0.03).mat("planks", (1, 0.8, 0.6), 0.8), rod([(0.5, 0, 0.45), (1.25, 0.3, -0.05)], 0.03).mat("planks", (1, 0.8, 0.6), 0.8)]
    p.add(*[k.rz(rz).at(x, y, -0.45) for k in q])
for x, y, rz in ((-6.6, -1.2, 30), (-5.6, -0.4, 60), (0.4, -6.2, -40)):  # 白鳥
    q = [ball(0.3, 9, 6).scale(0.9, 1.6, 0.75).at(0, 0, 0.16), tube([(0, -0.34, 0.22), (0, -0.52, 0.46), (0, -0.44, 0.74), (0, -0.56, 0.86)], [0.10, 0.065, 0.055, 0.07], 6), ball(0.2, 7, 5).scale(0.4, 1.6, 0.8).rx(-14).at(0.2, 0.08, 0.32), ball(0.2, 7, 5).scale(0.4, 1.6, 0.8).rx(-14).at(-0.2, 0.08, 0.32)]
    p.add(*[k.mat("plain", "#ffffff", 0.6, 0, 0.25).rz(rz).at(x, y, -0.42) for k in q], cyl(0.045, 0.16, 6, 0.01).rx(100).at(0, -0.6, 0.86).rz(rz).at(x, y, -0.42).mat("plain", "#ff8a2a", 0.5, 0, 0.2))

# 左の しばふと、小道
p = Prop("ny_lawn", ao=0, ground=False, fine=5.0)
p.add(box(25, 29.6, 0.04).mat("fabric", "#3f8f52", 0.95), box(25, 2.4, 0.05).at(0, 0.5, 0.01).mat("granite", (0.98, 0.84, 0.74), 0.9), box(2.0, 29.6, 0.05).at(4.2, 0, 0.012).mat("granite", (0.98, 0.84, 0.74), 0.9))
for k in range(16):  # 草花
    p.cross("flowers", -9 + (k * 5.3) % 20, 3.2 + (k * 3.1) % 9, 0, 1.0, 0.6, 2, k, [(1.6, 0.8, 1.05), (1.6, 1.4, 0.8), (1.2, 1.0, 1.7)][k % 3], 0.4)

# あずまや。音楽の舞台
p = Prop("ny_gazebo", ao=1.4, fine=4.0)
p.add(lathe([(3.5, 0), (3.5, 0.5), (3.3, 0.5), (3.3, 0.75), (0, 0.75)], 8, False, sharp=20).mat("granite", (1.05, 0.98, 1.0), 0.8), lathe([(3.9, 4.0), (3.9, 4.3), (2.3, 5.4), (0.7, 6.0), (0.5, 6.3)], 8, True, sharp=20).mat("plain", "#2f8a80", 0.45, 0.15, 0.06), lathe([(0.5, 6.3), (0.55, 6.5), (0.42, 7.3), (0.0, 7.9)], 8, False, sharp=20).mat("plain", GOLD, 0.35, 0.5, 0.25), lathe([(3.75, 3.95), (0, 3.9)][::-1], 8, False).mat("plain", "#ffe9c4", 0.6, 0, 0.45))
for k in range(8):
    a, b = (2 * PI * (k + i) / 8 for i in (0, 1))
    P = lambda t, z, r_=3.15: (math.sin(t) * r_, -math.cos(t) * r_, z)
    p.add(cyl(0.11, 3.2, 8).at(*P(a, 0.75)).mat("plain", "#fff4ea", 0.5, 0, 0.12))
    p.add(tube([P(a, 3.2), P((a + b) / 2, 3.75, 2.95), P(b, 3.2)], 0.06, 4).mat("plain", "#fff4ea", 0.5, 0, 0.12))
    if k:
        p.add(tube([P(a, 1.55), P(b, 1.55)], 0.05, 4).mat("plain", "#fff4ea", 0.5, 0, 0.12), *[rod([P(a + (b - a) * j / 6, 0.75, 3.15 * math.cos(PI / 8) / math.cos((j / 6 - 0.5) * PI / 4)), P(a + (b - a) * j / 6, 1.55, 3.15 * math.cos(PI / 8) / math.cos((j / 6 - 0.5) * PI / 4))], 0.025).mat("plain", "#fff4ea", 0.5, 0, 0.12) for j in range(1, 6)])
    for j in range(4):
        q = Vector(P(a, 4.1, 3.95)).lerp(Vector(P(b, 4.1, 3.95)), j / 4)
        p.add(bulb(q.x, q.y, 3.95, 0.09, ("#ffe2a0", "#ff9ac8")[j % 2]))
for k in range(3):
    p.add(box(1.8, 0.3, 0.25 * (3 - k)).at(0, -3.3 - k * 0.3, 0).mat("granite", (1.05, 0.98, 1.0), 0.8))
p.add(lathe([(0.32, 0), (0.42, 0.2), (0.30, 0.55), (0.40, 0.85), (0.1, 1.05), (0.06, 1.7)], 12).scale(1, 0.5, 1).at(-0.6, 0.2, 0.75).mat("plain", "#c8702c", 0.3, 0, 0.12), cyl(0.5, 0.45, 14).at(0.9, 0.6, 0.9).mat("plain", "#e83f4c", 0.4, 0, 0.12), cyl(0.51, 0.06, 14).at(0.9, 0.6, 1.32).mat("plain", "#fff4e0", 0.5, 0, 0.2))
p.light((0, 0, 3.2), (1.0, 0.78, 0.46), 5.5).light((0, -4.2, 2.4), (1.0, 0.78, 0.46), 4.5).glow((0, -0.5, 3.6), "#c8904a", 2.6)

# 白い馬車。馬の頭が -Y
p = Prop("ny_carriage", ao=0.7, fine=2.0)
HS, MN = ("plain", "#fff4ea", 0.6, 0, 0.06), ("plain", "#d8b48a", 0.8)
E = lambda r_, at, sx=1, sy=1, sz=1, rx=0: ball(r_, 12, 9).scale(sx, sy, sz).rx(rx).at(*at)
q = [E(0.36, (0, -1.7, 1.28), 0.85, 1.9, 0.95), E(0.36, (0, -2.25, 1.33), 0.85, 0.9, 1.05), E(0.38, (0, -1.15, 1.32), 0.95, 0.95, 1.0), tube([(0, -2.4, 1.45), (0, -2.68, 1.85), (0, -2.78, 2.12)], [0.25, 0.18, 0.15], 9), E(0.17, (0, -2.92, 2.10), 0.8, 1.7, 0.85, 38)]
for s in (-1, 1):
    q += [tube([(s * 0.19, -2.3, 1.15), (s * 0.19, -2.34, 0.62), (s * 0.19, -2.3, 0.08)], [0.15, 0.085, 0.085], 7), tube([(s * 0.20, -1.1, 1.2), (s * 0.20, -0.98, 0.66), (s * 0.20, -1.06, 0.08)], [0.19, 0.09, 0.085], 7)]
p.add(meld(q, 0.035, 2, 900).mat(*HS))
for s in (-1, 1):
    p.add(cyl(0.05, 0.16, 5, 0.01).at(s * 0.09, -2.76, 2.28).mat(*HS), ball(0.032, 6, 4).at(s * 0.125, -2.95, 2.16).mat("plain", "#1a1420", 0.2), *[cyl(0.10, 0.10, 8, 0.085).at(s * x, y, 0).mat("plain", "#4a3a3a", 0.6) for x, y in ((0.19, -2.3), (0.20, -1.06))])
    p.add(tube([(s * 0.42, -2.3, 1.2), (s * 0.44, -0.2, 0.95), (s * 0.44, 0.3, 0.9)], 0.035, 5).mat("plain", "#7a1638", 0.5))
for k in range(8):
    p.add(ball(0.10, 6, 4).scale(0.6, 1, 1.5).at(0, -2.62 + 0.03 * k - 0.0, 2.24 - k * 0.10).mat(*MN))
p.add(tube([(0, -0.82, 1.42), (0, -0.62, 1.2), (0, -0.64, 0.7)], [0.08, 0.11, 0.03], 6).mat(*MN), lathe([(0.36, 0), (0.36, 0.12)], 12, False).scale(0.92, 1, 1).rx(90).at(0, -1.9, 1.3).mat("plain", "#c81e3a", 0.5, 0, 0.12), box(0.6, 0.62, 0.05).at(0, -1.7, 1.61).mat("fabric", "#c81e3a", 0.8, 0, 0.1), tube([(0, -2.75, 2.32), (0, -2.8, 2.58), (0, -2.66, 2.74)], [0.03, 0.09, 0.02], 6).mat("fabric", "#ff4a7a", 0.8, 0, 0.3))
CW = ("plain", "#ffffff", 0.35, 0, 0.12)
prof = [(-0.35, 0.95), (-0.25, 0.62), (0.3, 0.52), (1.5, 0.52), (2.1, 0.72), (2.45, 1.75), (2.3, 1.8), (1.95, 1.1), (0.1, 1.05)]
for s in (-1, 1):
    v = [(s * 0.66, y + 0.35, z) for y, z in prof]
    p.add(tube(v + [v[0]], 0.045, 4, False).mat("plain", GOLD, 0.35, 0.5, 0.25), fit_normals(Part([(s * 0.65, 1.2, 0.8)] + v, [(0, k + 1, (k + 1) % len(v) + 1) for k in range(len(v))]), (s, 0, 0)).mat(*CW), fit_normals(Part([(s * 0.60, 1.2, 0.8)] + [(s * 0.60, b, c) for a, b, c in v], [(0, k + 1, (k + 1) % len(v) + 1) for k in range(len(v))]), (-s, 0, 0)).mat(*CW))
    for y, R in ((0.15, 0.48), (2.05, 0.62)):  # 車輪
        X = s * 0.84
        p.add(tube([(X, y + R * math.cos(k * PI / 8), R + R * math.sin(k * PI / 8)) for k in range(17)], 0.045, 5, False).mat("plain", "#c81e3a", 0.45, 0, 0.12), cyl(0.09, 0.14, 8).ry(90).at(X - 0.07, y, R).mat("plain", GOLD, 0.35, 0.5, 0.2), *[rod([(X, y, R), (X, y + R * math.cos(k * PI / 5), R + R * math.sin(k * PI / 5))], 0.024).mat("plain", GOLD, 0.35, 0.5, 0.2) for k in range(10)])
    p.add(ball(0.12, 9, 6).at(s * 0.78, 0.05, 1.45).mat("plain", "#ffe9b0", 0.3, 0, 1.0), rod([(s * 0.78, 0.05, 1.0), (s * 0.78, 0.05, 1.36)], 0.03).mat("plain", GOLD, 0.35, 0.5)).glow((s * 0.78, 0, 1.45), "#e8b870", 0.55)
p.add(box(1.3, 2.3, 0.1).at(0, 1.4, 0.56).mat(*CW), box(1.26, 0.6, 0.42, 0.08).at(0, 1.95, 0.72).mat("fabric", "#c81e3a", 0.8, 0, 0.12), box(1.26, 0.14, 0.9, 0.06).rx(-16).at(0, 2.32, 1.05).mat("fabric", "#c81e3a", 0.8, 0, 0.12), box(1.26, 0.5, 0.14, 0.05).at(0, 0.1, 1.15).mat("fabric", "#c81e3a", 0.8, 0, 0.12), box(1.3, 0.1, 0.5).at(0, -0.02, 0.62).mat(*CW))
q = sheet(lambda u, v: Vector(((u - 0.5) * 1.42, 2.75 - 1.35 * math.sin(v * 1.7) * 0.95, 1.75 + 0.95 * math.sin(v * 1.55 + 0.05))), 3, 6, two=True)
p.add(q.mat("fabric", "#fff4ea", 0.85, 0, 0.12))
p.light((0, 0.9, 1.9), (1.0, 0.8, 0.5), 2.4)

# --- れんがの倉庫街 --------------------------------------------------------------------


def ware(name, w, floors, tone, seed, ads, door="#2f7a80", top="tank", big=None):
    """大きな窓のならぶ倉庫。荷おろし場と、つり上げの はり"""
    p = Prop(name, ao=2.2, fine=6.0)
    SHED.append(name)
    r = random.Random(seed)
    g0, tall = 5.0, 3.5
    h = g0 + floors * tall
    wall, st = ("brick", tone, 0.88), ("granite", (0.92, 0.84, 0.80), 0.85)
    p.add(box(w, 11, h - g0).at(0, 5.5, g0).mat(*wall), box(w - 0.1, 10.4, g0).at(0, 5.75, 0).mat(*wall))
    n = round(w / 3.4)
    for k in range(n + 1):  # 壁の柱
        x = -w / 2 + 0.35 + k * (w - 0.7) / n
        p.add(box(0.7, 1.0, g0).at(x, 0.3, 0).mat(*wall), box(0.7, 0.3, h - g0).at(x, -0.12, g0).mat(*wall), box(0.86, 0.5, 0.4).at(x, -0.1, h - 0.2).mat(*st))
    p.add(box(w - 0.4, 1.0, 1.05).at(0, 0.3, 0).mat("concrete", (0.82, 0.78, 0.82), 0.85), box(w - 0.4, 0.06, 0.16).at(0, -0.23, 0.85).mat("plain", YELLOW, 0.6, 0, 0.3))
    for k in range(n):
        x = -w / 2 + 0.35 + (k + 0.5) * (w - 0.7) / n
        bw = (w - 0.7) / n - 0.9
        if (k + seed) % 2 == 1:  # 開いた戸口。中に荷物
            p.add(rect(bw, 3.0, "#ffd08a", 0.62).at(x, 0.52, 1.05), box(bw + 0.1, 0.3, 0.5).at(x, 0.36, 3.75).mat("shutter", (0.62, 0.72, 0.84), 0.6))
            for bx, bh, c in ((-0.5, 1.0, "#c98a4e"), (0.45, 1.5, "#b8743c"), (-0.4, 0.7, "#e0a868")):
                p.add(box(0.85, 0.42, bh).at(x + bx, 0.25, 1.05 + (1.0 if c == "#e0a868" else 0)).mat("planks", tuple(v * 1.6 for v in srgb(c)), 0.8))
            p.light((x, -1.0, 2.6), (1.0, 0.72, 0.40), 4.4)
        else:
            p.add(box(bw, 0.12, 3.1).at(x, 0.46, 1.05).mat("shutter", tuple(c * 1.6 for c in srgb(door)), 0.6), box(bw + 0.3, 0.2, 0.2).at(x, 0.42, 4.15).mat("plain", IRON, 0.5, 0.4))
            p.add(star(0.62, "#ffe9b8", 0.4, x, 2.6).at(0, 0.38, 0))
            p.light((x, -1.3, 3.6), (0.9, 0.62, 0.38), 3.0)
        p.add(*[box(0.12, 0.5, 0.6).at(x + d * bw * 0.5, -0.3, 0.3).mat("plain", "#1c2238", 0.8) for d in (-1, 1)])
        p.add(rod([(x, 0.0, 4.55), (x, -0.7, 4.75), (x, -0.75, 4.5)], 0.035).mat("plain", IRON, 0.5, 0.4), lathe([(0.24, 0), (0.05, 0.22)], 9, False).at(x, -0.75, 4.28).mat("plain", "#2f7a80", 0.5, 0.2), ball(0.10, 7, 5).at(x, -0.75, 4.27).mat("plain", "#fff0c8", 0.3, 0, 1.0)).glow((x, -0.8, 4.2), "#b88850", 0.7)
    p.add(box(w - 0.6, 1.6, 0.12).rx(7).at(0, -0.6, 4.78).mat("corrugated", (0.44, 0.66, 0.72), 0.6), *[rod([(-w / 2 + 0.6 + k * (w - 1.2) / 4, 0, 5.9), (-w / 2 + 0.6 + k * (w - 1.2) / 4, -1.3, 4.75)], 0.035).mat("plain", IRON, 0.5, 0.4) for k in range(5)])
    for f in range(floors):  # こまかく仕切った、大きな窓
        z = g0 + f * tall + 0.95
        for k in range(n):
            x = -w / 2 + 0.35 + (k + 0.5) * (w - 0.7) / n
            bw = (w - 0.7) / n - 1.0
            if big and f == big[0]:
                continue
            on = r.random() < 0.6
            p.add(arched(bw, 1.9, r.choice(WARM) if on else DARK, r.uniform(0.42, 0.62) if on else 0.06, x, z, 6).scale(1, 1, 1).at(0, -0.03, 0)) if f == floors - 1 else p.add(rect(bw, 2.2, r.choice(WARM) if on else DARK, r.uniform(0.42, 0.62) if on else 0.06).at(x, -0.03, z))
            p.add(*[rect(0.06, 2.2, "#26304e", 0).at(x + d * bw, -0.06, z) for d in (-0.25, 0, 0.25)], *[rect(bw, 0.06, "#26304e", 0).at(x, -0.06, z + d) for d in (0.72, 1.45)], box(bw + 0.3, 0.2, 0.16).at(x, -0.05, z - 0.16).mat(*st))
        for s in (-1, 1):
            for y in (2.8, 6.6):
                p.add(rect(1.8, 2.1, r.choice(WARM) if r.random() < 0.5 else DARK, 0.4).rz(90 * s).at(s * (w / 2 + 0.025), y, z), *[rect(0.06, 2.1, "#26304e", 0).rz(90 * s).at(s * (w / 2 + 0.05), y + d, z) for d in (-0.45, 0, 0.45)], rect(1.8, 0.06, "#26304e", 0).rz(90 * s).at(s * (w / 2 + 0.05), y, z + 1.1))
    for word, z, hh, bg, fg in ads:  # かべに かいた、大きな文字
        p.add(rect(w - 1.0, hh * 1.55, bg, 0.16).at(0, -0.29, z - hh * 0.28))
        lettering(p, word, hh, fg, (0, -0.31, z), 0, 0.03, 0.42)
    p.add(box(w + 0.4, 0.9, 0.35).at(0, 0, h + 0.2).mat(*st), box(w, 10.6, 0.5).at(0, 5.5, h).mat(*wall), upright([(-w * 0.22, 0), (w * 0.22, 0), (w * 0.16, 0.9), (0, 1.5), (-w * 0.16, 0.9)], 0.5).at(0, 0.2, h + 0.5).mat(*wall))
    x = w / 2 - 2.0  # 荷をつり上げる はり
    p.add(box(0.24, 2.4, 0.3).at(x, -0.7, h - 0.7).mat("plain", IRON, 0.5, 0.4), rod([(x, -1.7, h - 0.6), (x, -1.7, h - 3.4)], 0.03).mat("plain", "#1c2238", 0.6), box(0.9, 0.9, 0.9).at(x, -1.7, h - 4.4).mat("planks", (1.1, 0.8, 0.5), 0.8), *[box(0.96, 0.96, 0.09).at(x, -1.7, h - 4.4 + z).mat("planks", (0.8, 0.56, 0.36), 0.8) for z in (0.02, 0.8)])
    if top == "tank":
        tank(p, -w * 0.2, 4.2, h + 0.5, 1.25)
    else:  # のこぎり屋根
        for k in range(3):
            x = -w / 2 + (k + 0.5) * w / 3
            p.add(upright([(-w / 6, 0), (w / 6, 0), (w / 6, 2.0)], 8).at(x, 5, h + 0.5).mat("corrugated", (0.5, 0.6, 0.72), 0.6), rect(6.8, 1.4, "#ffd488", 0.5).rz(90).at(x + w / 6 + 0.02, 5, h + 0.75))
    return p


ware("ny_ware1", 14, 3, (1.10, 0.58, 0.48), 1, (("CRAB COFFEE", 9.0, 1.35, "#1f4f6a", "#ffe9b8"),), "#2f7a80", "tank", (1,))
ware("ny_ware2", 11, 2, (0.92, 0.72, 0.66), 2, (("PIER 8", 9.1, 1.5, "#a83a2c", "#fff0d0"),), "#c8582a", "saw", (1,))
ware("ny_ware3", 9, 4, (1.12, 0.78, 0.58), 3, (("BOXES", 12.5, 1.3, "#2a3f7a", "#ffd84a"),), "#5a4a9a", "tank", (2,))

# 空に立つ、大きな給水塔。カニの顔つき
p = Prop("ny_bigtank", ao=2.0, fine=12.0)
for k in range(6):
    a = PI / 6 + k * PI / 3
    x, y = 3.0 * math.cos(a), 3.0 * math.sin(a)
    p.add(tube([(x * 1.25, y * 1.25, 0), (x, y, 14.0)], 0.22, 6).mat("plain", "#3f8f80", 0.5, 0.15), box(0.9, 0.9, 0.5).at(x * 1.25, y * 1.25, 0).mat("granite", (0.95, 0.9, 0.95), 0.8))
    b = a + PI / 3
    for z0, z1 in ((0.6, 5.0), (5.0, 9.4), (9.4, 13.6)):
        f = lambda t, z: (3.0 * math.cos(t) * (1.25 - 0.25 * z / 14), 3.0 * math.sin(t) * (1.25 - 0.25 * z / 14), z)
        p.add(rod([f(a, z0), f(b, z1)], 0.07).mat("plain", "#3f8f80", 0.5, 0.15), rod([f(b, z0), f(a, z1)], 0.07).mat("plain", "#3f8f80", 0.5, 0.15), rod([f(a, z1), f(b, z1)], 0.12).mat("plain", "#3f8f80", 0.5, 0.15))
p.add(cyl(0.5, 14, 10).mat("plain", "#3f8f80", 0.5, 0.15), lathe([(0.5, 12.4), (2.6, 13.4), (3.7, 14.4), (3.8, 15.0), (3.8, 18.6), (3.5, 19.4), (2.2, 20.6), (0.3, 21.4), (0.2, 22.2), (0, 22.3)], 20, False).mat("plain", "#ff6a52", 0.4, 0, 0.12), lathe([(3.86, 15.0), (3.86, 15.4)], 20, False).mat("plain", "#fff0d8", 0.4, 0, 0.3), lathe([(3.86, 18.2), (3.86, 18.6)], 20, False).mat("plain", "#fff0d8", 0.4, 0, 0.3))
p.add(tube([(4.4 * math.cos(k * PI / 10), 4.4 * math.sin(k * PI / 10), 14.9) for k in range(21)], 0.07, 4, False).mat("plain", "#fff0d8", 0.5), lathe([(3.7, 14.0), (4.5, 14.0)], 20, False).mat("plain", "#3f8f80", 0.5, 0.15))
for s in (-1, 1):
    q = [disc(0.66, 0.8, "#ffffff", 0.7, s * 1.05, 17.2, 16).at(0, -3.95, 0), disc(0.34, 0.42, "#1a1420", 0, s * 0.95, 17.15, 12).at(0, -4.0, 0), disc(0.32, 0.2, "#ff9a9a", 0.5, s * 1.9, 16.2, 10).at(0, -3.7, 0)]
    p.add(*q)
p.add(tube([(0.75 * math.sin(k * PI / 16), -3.96, 16.55 - 0.42 * math.cos(k * PI / 16)) for k in range(-8, 9)], 0.08, 4).mat("plain", "#7a1030", 0.4, 0, 0.1))
p.light((0, -6.5, 15.0), (1.0, 0.8, 0.6), 6.0).glow((0, 0, 22.6), "#ff5a4a", 1.6)

# 荷物を運ぶ、箱形の車。前が -Y
p = Prop("ny_van", ao=0.8, fine=2.5)
VN = ("plain", "#2fb0a0", 0.35, 0, 0.1)
p.add(box(2.1, 4.0, 2.35, 0.1).at(0, 1.0, 0.55).mat(*VN), box(2.0, 1.6, 1.65, 0.22, 2).at(0, -1.7, 0.55).mat(*VN), box(1.9, 5.4, 0.3).at(0, 0.2, 0.35).mat("plain", "#1c2238", 0.7), box(1.76, 0.06, 0.72, 0.05).at(0, -2.50, 1.35).mat("plain", "#24405c", 0.08, 0.2, 0.1), box(1.2, 0.08, 0.4, 0.04).at(0, -2.51, 0.75).mat("plain", "#dfe8f4", 0.25, 0.5), box(2.1, 0.2, 0.24, 0.05).at(0, -2.54, 0.42).mat("plain", "#dfe8f4", 0.25, 0.5), box(2.14, 4.02, 0.5).at(0, 1.0, 0.95).mat("plain", "#fff4e0", 0.4, 0, 0.15))
for s in (-1, 1):
    p.add(disc(0.15, 0.15, "#fff6d8", 1.0, s * 0.8, 0.98, 12).at(0, -2.53, 0), box(0.04, 0.8, 0.62, 0.03).at(s * 1.0, -1.75, 1.42).mat("plain", "#24405c", 0.08, 0.2, 0.1)).glow((s * 0.8, -2.65, 0.98), "#e8c890", 0.45)
    p.add(*[q.at(s * 0.95, y, 0) for y in (-1.65, 1.9) for q in wheel(0.40, 0.24, "#fff0c0")])
    p.add(*[q.rz(90 * s).at(s * (1.06 + 0.02 * k), 1.0, 0) for q, k in crab_icon(0.42, "#ff5a4a", 0.4, 0, 2.05)])
    lettering(p, "EXPRESS", 0.36, "#1d2c7c", (s * 1.08, 1.0, 1.05), 90 * s, 0.02, 0.2)
p.light((0, -3.4, 1.0), (1.0, 0.85, 0.6), 2.4)

# 木箱と たる
p = Prop("ny_freight", ao=0.7, fine=2.5)
for x, y, z, w, rz in ((-0.9, 0, 0, 1.05, 4), (0.25, 0.1, 0, 1.0, -8), (-0.4, 0.05, 1.05, 0.9, 14)):
    p.add(box(w, w, w).rz(rz).at(x, y, z).mat("planks", (1.12, 0.80, 0.52), 0.8), *[box(w + 0.05, w + 0.05, 0.1).rz(rz).at(x, y, z + t).mat("planks", (0.82, 0.56, 0.36), 0.8) for t in (0.02, w - 0.12)], *[box(0.1, w + 0.05, w).at(d * (w / 2 - 0.05), 0, 0).rz(rz).at(x, y, z).mat("planks", (0.82, 0.56, 0.36), 0.8) for d in (-1, 1)])
    p.add(star(w * 0.24, "#c83a2c", 0.15, 0, w * 0.5).at(0, -w / 2 - 0.03, 0).rz(rz).at(x, y, z))
p.add(lathe([(0.33, 0), (0.42, 0.3), (0.43, 0.5), (0.42, 0.7), (0.33, 1.0)], 14).at(1.35, 0, 0).mat("planks", (1.0, 0.66, 0.42), 0.8), *[lathe([(r_, 0), (r_, 0.07)], 14, False).at(1.35, 0, z).mat("plain", IRON, 0.5, 0.4) for r_, z in ((0.40, 0.16), (0.40, 0.78))])

# --- 港の遊園地 ------------------------------------------------------------------------

# 大きな観覧車。正面が -Y。直径 21 m
p = Prop("ny_wheel", ao=1.6, fine=0)
CZ, R = 12.6, 10.5
WW = ("plain", "#f4f0ff", 0.4, 0.1, 0.18)
for y in (-0.7, 0.7):
    for rr, w in ((R, 0.15), (R * 0.86, 0.09))[:2 if y < 0 else 1]:
        q = tube([(rr * math.cos(k * PI / 20), y, CZ + rr * math.sin(k * PI / 20)) for k in range(41)], w, 4, False)
        q.keep = True
        p.add(q.mat(*WW))
    for k in range(20):
        a, b = k * PI / 10, (k + 0.5) * PI / 10
        q = rod([(0.8 * math.cos(a), y, CZ + 0.8 * math.sin(a)), (R * math.cos(a), y, CZ + R * math.sin(a))], 0.07)
        p.add(q.mat(*WW))
        if y > 0:
            continue
        p.add(rod([(R * 0.86 * math.cos(a), y, CZ + R * 0.86 * math.sin(a)), (R * math.cos(b), y, CZ + R * math.sin(b))], 0.045).mat(*WW), rod([(R * 0.86 * math.cos(a + PI / 10), y, CZ + R * 0.86 * math.sin(a + PI / 10)), (R * math.cos(b), y, CZ + R * math.sin(b))], 0.045).mat(*WW))
    for s in (-1, 1):  # ささえの足
        p.add(tube([(0, y * 2.0, CZ), (s * 5.2, y * 3.4, 0)], 0.3, 6).mat("plain", "#3a6ad8", 0.4, 0.1, 0.12))
    p.add(rod([(-2.6, y * 2.7, CZ / 2), (2.6, y * 2.7, CZ / 2)], 0.14).mat("plain", "#3a6ad8", 0.4, 0.1, 0.12))
for k in range(20):  # 光る輪と、すじの電球
    a = k * PI / 10
    for rr in (R, R * 0.7, R * 0.45, R * 0.22):
        q = ball(0.17 if rr == R else 0.12, 5, 3).at(rr * math.cos(a), -0.86, CZ + rr * math.sin(a)).mat("plain", (PINK, YELLOW, AQUA, "#ffffff")[(k + int(rr)) % 4], 0.3, 0, 1.0)
        q.keep = True
        p.add(q)
    p.add(ball(0.12, 5, 3).at(R * math.cos(a + PI / 20), -0.86, CZ + R * math.sin(a + PI / 20)).mat("plain", "#fff0c0", 0.3, 0, 1.0))
for k in range(10):  # ゴンドラ
    a = (k + 0.5) * PI / 5
    x, z = R * math.cos(a), CZ + R * math.sin(a)
    c = ("#ff4a6a", "#ffc21f", "#2fc8b0", "#3f8dff", "#ff8a3a")[k % 5]
    q = lathe([(0.35, -2.2), (0.95, -1.95), (1.0, -1.2)], 10, True).at(x, 0, z)
    p.add(q.mat("plain", c, 0.4, 0, 0.3), lathe([(0.92, -1.25), (0.92, -0.62)], 10, False).at(x, 0, z).mat("plain", "#ffe2a0", 0.3, 0, 0.75), lathe([(1.15, -0.62), (0.7, -0.25), (0.1, -0.02)], 10, True).at(x, 0, z).mat("plain", c, 0.4, 0, 0.3), *[post(x + 0.92 * math.cos(j * PI / 2.5), 0.92 * math.sin(j * PI / 2.5), z - 1.3, 0.75, 0.045).mat("plain", "#ffffff", 0.4, 0, 0.2) for j in range(5)])
p.add(cyl(1.0, 2.2, 14).rx(90).at(0, 1.1, CZ).mat("plain", "#ff4a6a", 0.4, 0, 0.25), star(2.2, "#ffd84a", 1.0, 0, CZ).at(0, -1.2, 0), star(1.3, "#fff4d0", 1.0, 0, CZ).at(0, -1.26, 0))
p.add(box(13, 5.4, 0.6).at(0, 0, 0).mat("planks", (1.0, 0.78, 0.62), 0.8), box(13.2, 0.2, 0.3).at(0, -2.75, 0.5).mat("plain", "#ff4a6a", 0.4, 0, 0.3), *[bulb(-6.4 + k * 0.8, -2.9, 0.65, 0.09) for k in range(17)])
p.glow((0, -1.4, CZ), "#c88a4a", 4.0).light((0, -4, 7), "#ff9ac0", 9.0).light((0, -4.5, 2.4), (1.0, 0.76, 0.46), 6.0)

# 入口の、電球の門と切符売り場
p = Prop("ny_pierarch", ao=1.4, fine=4.0)
for s in (-1, 1):
    p.add(box(1.3, 1.3, 6.2).at(s * 4.4, 0, 0).mat("plain", "#3a6ad8", 0.4, 0, 0.14), box(1.6, 1.6, 0.4).at(s * 4.4, 0, 6.2).mat("plain", GOLD, 0.35, 0.5, 0.3), lathe([(1.05, 0), (0.95, 0.4), (0.5, 1.5), (0.12, 2.4), (0.06, 3.4)], 12).at(s * 4.4, 0, 6.6).mat("plain", "#ff4a6a", 0.4, 0, 0.25), ball(0.24, 8, 6).at(s * 4.4, 0, 10.1).mat("plain", "#ffe9b0", 0.3, 0, 1.0))
    for k in range(9):
        p.add(*[bulb(s * 4.4 + d * 0.56, -0.68, 0.6 + k * 0.62, 0.09, (YELLOW, "#ffffff")[k % 2]) for d in (-1, 1)])
    p.add(star(0.46, "#ffd84a", 0.95, s * 4.4, 3.4).at(0, -0.70, 0), star(0.34, PINK, 0.95, s * 4.4, 4.9).at(0, -0.70, 0), star(0.34, AQUA, 0.95, s * 4.4, 1.9).at(0, -0.70, 0))
    p.light((s * 3.6, -1.8, 3.0), (1.0, 0.72, 0.5), 4.6)
P2 = lambda t, r_: (r_ * 3.9 * math.cos(PI - t * PI), 4.7 + r_ * 2.1 * math.sin(t * PI))
for k in range(14):
    a, b = k / 14, (k + 1) / 14
    p.add(upright([P2(a, 0.98), P2(b, 0.98), P2(b, 1.52), P2(a, 1.52)], 0.4).mat("plain", "#241a6a", 0.4, 0, 0.25))
for r_, c in ((0.98, PINK), (1.52, AQUA)):
    p.add(tube([(P2(k / 20, r_)[0], -0.2, P2(k / 20, r_)[1]) for k in range(21)], 0.10, 5).mat("plain", c, 0.4, 0, 1.0))
for k, ch in enumerate("STAR PIER"):  # 弓なりの文字
    if ch != " ":
        t = 0.13 + 0.74 * k / 8
        x, z = P2(t, 1.25)
        tilt = math.degrees(math.atan2(2.1 * math.cos(PI * t), 3.9 * math.sin(PI * t)))
        p.add(shed(text(ch, 0.92, 0.06, "#fff0b0", 1.0).at(0, 0, -0.38), lambda n, c: n.y > -0.9).ry(-tilt).at(x, -0.26, z))
p.glow((0, -0.5, 7.0), "#8a5a7a", 3.0)

# しま模様のテントの、輪なげの店
p = Prop("ny_booth", ao=1.0, fine=3.0)
for k in range(10):
    c = ("#ff4a5c", "#fff6e6")[k % 2]
    x0, x1 = -2.2 + k * 0.44, -1.76 + k * 0.44
    p.add(box(0.44, 0.1, 1.05).at((x0 + x1) / 2, -1.2, 0).mat("fabric", c, 0.8, 0, 0.12))
    q = Part([(x0 * 1.12, -1.75, 2.75), (x1 * 1.12, -1.75, 2.75), (x1 * 0.25, 0.1, 4.4), (x0 * 0.25, 0.1, 4.4)], [(0, 1, 2, 3)])
    p.add(fit_normals(q, (0, -0.5, 1)).mat("fabric", c, 0.8, 0, 0.18), box(0.47, 0.04, 0.32).at((x0 + x1) / 2 * 1.12, -1.77, 2.45).mat("fabric", ("#ffc83a", "#ff4a5c")[k % 2], 0.8, 0, 0.25))
for s in (-1, 1):
    for k in range(4):
        y0, y1 = -1.75 + k * 0.9, -0.85 + k * 0.9
        q = Part([(s * 2.46, y0, 2.75), (s * 2.46, y1, 2.75), (s * 0.55, 0.1, 4.4)], [(0, 1, 2)])
        p.add(fit_normals(q, (s, 0, 0.6)).mat("fabric", ("#ff4a5c", "#fff6e6")[k % 2], 0.8, 0, 0.18), box(0.1, 0.9, 2.75).at(s * 2.15, y0 + 0.75, 0).mat("fabric", ("#fff6e6", "#ff4a5c")[k % 2], 0.8, 0, 0.12))
    p.add(cyl(0.06, 2.8, 7).at(s * 2.2, -1.6, 0).mat("plain", GOLD, 0.35, 0.5, 0.2))
p.add(box(4.3, 0.1, 2.75).at(0, 1.5, 0).mat("plain", "#ffe2a8", 0.7, 0, 0.5), box(4.6, 0.6, 0.12).at(0, -1.2, 1.05).mat("planks", (1.0, 0.8, 0.6), 0.7), cyl(0.05, 1.0, 6).at(0, 0.1, 4.3).mat("plain", GOLD, 0.35, 0.5, 0.2), box(0.7, 0.03, 0.4).at(0.36, 0.1, 4.9).mat("fabric", PINK, 0.8, 0, 0.35))
for row_ in range(3):  # けいひんの ぬいぐるみ
    p.add(box(4.1, 0.5, 0.08).at(0, 1.1, 0.95 + row_ * 0.62).mat("planks", (1.0, 0.8, 0.6), 0.7))
    for k in range(6):
        c = ("#ff9ac8", "#8fd0ff", "#ffd84a", "#a8e88a", "#ff7a5a", "#c8a0ff")[(k + row_ * 2) % 6]
        x, z = -1.65 + k * 0.66, 1.03 + row_ * 0.62
        pebble(p, 0.17, (x, 1.0, z + 0.14), c, 1, 0.9, 1, 6, 4, 0.25)
        pebble(p, 0.13, (x, 0.95, z + 0.36), c, 1, 1, 1, 6, 4, 0.25)
        for s in (-1, 1):
            pebble(p, 0.05, (x + s * 0.10, 0.95, z + 0.47), c, 1, 1, 1, 4, 3, 0.25)
for k in range(4):
    p.add(cyl(0.07, 0.4, 7).at(-1.2 + k * 0.8, -1.15, 1.17).mat("plain", (PINK, AQUA, YELLOW, BLUE)[k], 0.4, 0, 0.3), tube([(-1.2 + k * 0.8 + 0.18 * math.cos(j * PI / 5), -1.15 + 0.18 * math.sin(j * PI / 5), 1.22) for j in range(11)], 0.028, 4, False).mat("plain", "#ffffff", 0.4, 0, 0.3))
p.light((0, -1.0, 2.3), (1.0, 0.78, 0.5), 3.4).glow((0, -1.9, 2.7), "#a8744a", 1.4)

# 板ばりの遊歩道 (道のわき、30 m)
p = Prop("ny_boards", ao=0, ground=False, fine=0)
for k in range(24):
    p.add(box(27.4, 1.17, 0.06).at(0, -14.4 + k * 1.2, 0).mat("planks", ((1.0, 0.78, 0.64), (0.92, 0.70, 0.58), (1.06, 0.84, 0.70))[k * 7 % 3], 0.8))

# 船のつく入り江。幅 50 m × 道のり 27.5 m。岸の石がきつき (s = 左)
p = Prop("ny_dock", ao=0.6, ground=False, fine=15.0)
r = random.Random(18)
p.add(box(52, 26.6, 0.1).at(-26, 0, -2.45).mat("plain", "#1c4a9c", 0.08, 0.1, 0.10), box(0.8, 27.4, 3.0).at(-0.2, 0, -2.95).mat("stonewall", (0.80, 0.80, 0.95), 0.9), box(1.0, 27.6, 0.2).at(-0.2, 0, 0.0).mat("granite", (0.92, 0.92, 1.0), 0.8))
for y in (-13.4, 13.4):
    p.add(box(52, 0.9, 3.0).at(-26, y, -2.95).mat("stonewall", (0.80, 0.80, 0.95), 0.9), box(52, 1.1, 0.2).at(-26, y, 0.0).mat("granite", (0.92, 0.92, 1.0), 0.8))
for k in range(80):
    x, y = -1.6 - 44 * r.random() ** 1.3, 12.2 - 24 * r.random()
    w, l = r.uniform(0.06, 0.16), r.uniform(1.0, 3.0)
    p.add(fit_normals(Part([(x - w, y, -2.335), (x, y - l / 2, -2.335), (x + w, y, -2.335), (x, y + l / 2, -2.335)], [(0, 1, 2, 3)]), (0, 0, 1)).mat("plain", r.choice((*WARM, "#ff7ab8", "#6fd0ff")), 0.4, 0, r.uniform(0.25, 0.5)))
for k in range(15):  # らんかん
    y = -13.0 + k * 26 / 14
    p.add(box(0.12, 0.12, 1.1).at(-0.2, y, 0.2).mat("plain", "#ffffff", 0.45, 0, 0.12))
for z in (0.55, 0.88, 1.22):
    p.add(box(0.09, 26.2, 0.08).at(-0.2, 0, z).mat("plain", "#ffffff", 0.45, 0, 0.12))
for y in (-9, 0, 9):
    p.add(lathe([(0.2, 0), (0.16, 0.3), (0.2, 0.5), (0.0, 0.56)], 9).at(-0.65, y, 0.2).mat("plain", "#2a3252", 0.5, 0.3), cyl(0.06, 2.8, 7).at(-0.2, y + 4.4, 0.2).mat("plain", IRON, 0.5, 0.4), ball(0.27, 10, 7).at(-0.2, y + 4.4, 3.2).mat("plain", "#fff0c8", 0.3, 0, 1.0)).glow((-0.2, y + 4.3, 3.2), "#c8965a", 1.0)
    p.light((0.5, y + 4.4, 3.0), (0.9, 0.72, 0.48), 4.0)
for k in range(6):  # 桟橋のくい
    p.add(cyl(0.2, 3.4, 8).at(-3.0 - k * 2.2, 4.6, -2.6).mat("log", (0.8, 0.62, 0.5), 0.9), cyl(0.21, 0.3, 8).at(-3.0 - k * 2.2, 4.6, 0.55).mat("plain", "#ffffff", 0.6))
p.add(box(14, 1.6, 0.16).at(-7.6, 5.6, -0.6).mat("planks", (0.95, 0.74, 0.6), 0.8))

# 岸についた、橙色の大きな渡し船。長手が X
p = Prop("ny_ferry", ao=1.2, ground=False, fine=12.0)
OR = ("plain", "#ff7a2a", 0.4, 0, 0.14)
hl = [(-11, -2.6), (-8.5, -3.3), (8.5, -3.3), (11, -2.6), (12, 0), (11, 2.6), (8.5, 3.3), (-8.5, 3.3), (-11, 2.6), (-12, 0)]
p.add(slab([(x * 0.97, y * 0.92) for x, y in hl], 0.9).at(0, 0, 0).mat("plain", "#1c2a5a", 0.5), slab(hl, 1.1).at(0, 0, 0.9).mat(*OR), slab([(x * 1.01, y * 1.03) for x, y in hl], 0.16).at(0, 0, 1.95).mat("plain", "#ffffff", 0.4, 0, 0.15))
for k, (l, w, z, h) in enumerate(((19, 5.4, 2.1, 2.3), (15.5, 4.6, 4.6, 2.1))):
    p.add(box(l, w, h).at(0, 0, z).mat(*OR), box(l + 1.4, w + 0.9, 0.2).at(0, 0, z + h).mat("plain", "#ffffff", 0.4, 0, 0.15))
    n = round(l / 1.5)
    for s in (-1, 1):
        p.add(*[rect(1.05, 1.1, "#ffe2a0", 0.75).rz(0 if s < 0 else 180).at(-l / 2 + (j + 0.5) * l / n, s * (w / 2 + 0.03), z + 0.75) for j in range(n)])
        p.add(rod([(-l / 2, s * (w / 2 + 0.4), z + h + 0.75), (l / 2, s * (w / 2 + 0.4), z + h + 0.75)], 0.045).mat("plain", "#ffffff", 0.4, 0, 0.15), *[post(-l / 2 + j * l / 12, s * (w / 2 + 0.4), z + h + 0.1, 0.68, 0.03).mat("plain", "#ffffff", 0.4, 0, 0.15) for j in range(13)])
for s in (-1, 1):  # 両はしの、かじ取りの部屋
    p.add(box(2.4, 2.6, 1.7, 0.1).at(s * 5.8, 0, 6.9).mat("plain", "#ffffff", 0.4, 0, 0.12), box(2.46, 2.66, 0.75).at(s * 5.8, 0, 7.6).mat("plain", "#ffe2a0", 0.3, 0, 0.7), box(2.8, 3.0, 0.16).at(s * 5.8, 0, 8.6).mat(*OR))
p.add(cyl(0.8, 2.6, 12).at(0, 0, 6.9).mat("plain", "#1c2a5a", 0.45, 0, 0.08), cyl(0.82, 0.6, 12).at(0, 0, 8.4).mat("plain", "#ffc21f", 0.45, 0, 0.3), cyl(0.07, 2.6, 6).at(-2.4, 0, 6.9).mat("plain", "#ffffff", 0.4))
lettering(p, "SEA STAR", 0.82, "#ffffff", (0, -3.34, 1.06), 0, 0.03, 0.5)
p.glow((-5.8, -1.5, 8.0), "#c8965a", 1.4).glow((5.8, -1.5, 8.0), "#c8965a", 1.4).light((0, -4.4, 3.4), (1.0, 0.76, 0.46), 6.0)

# たいまつを かかげる、大きな像。島の上に立つ
p = Prop("ny_torch", ao=2.0, fine=6.0)
CU = ("plain", "#6fd0b4", 0.6, 0.05, 0.14)
p.add(slab([(7 * math.cos(k * PI / 4 + 0.39), 7 * math.sin(k * PI / 4 + 0.39)) for k in range(8)], 1.6).mat("stonewall", (0.85, 0.85, 0.98), 0.9), box(6.4, 6.4, 2.4).at(0, 0, 1.6).mat("granite", (1.0, 0.92, 0.90), 0.8), box(4.6, 4.6, 5.6).at(0, 0, 4.0).mat("granite", (1.05, 0.95, 0.90), 0.8), box(5.4, 5.4, 0.6).at(0, 0, 9.6).mat("granite", (1.0, 0.92, 0.90), 0.8))
fold = lambda v: Vector((v.x * (1 + 0.06 * math.sin(math.atan2(v.y, v.x) * 9)), v.y * (1 + 0.06 * math.sin(math.atan2(v.y, v.x) * 9)), v.z))
p.add(lathe([(1.9, 0), (1.7, 1.4), (1.35, 4.2), (1.15, 5.6), (1.35, 7.0), (1.2, 7.8), (0.42, 8.3)], 26, True, sharp=140).warp(fold).at(0, 0, 10.2).mat(*CU), cyl(0.38, 0.6, 9).at(0, 0, 18.4).mat(*CU), ball(0.75, 14, 10).scale(0.9, 0.95, 1.15).at(0, 0, 19.6).mat(*CU))
p.add(tube([(-1.0, 0, 17.6), (-1.7, -0.1, 19.4), (-1.9, -0.2, 21.8), (-1.95, -0.2, 22.6)], [0.52, 0.42, 0.32, 0.26], 8).mat(*CU), tube([(1.0, -0.1, 17.6), (1.6, -0.6, 16.0), (0.9, -1.4, 15.2)], [0.5, 0.42, 0.3], 8).mat(*CU), box(1.3, 0.3, 1.9, 0.05).rx(-12).at(1.0, -1.65, 14.6).mat(*CU))
p.add(lathe([(0.2, 0), (0.28, 0.9), (0.62, 1.2), (0.66, 1.4)], 10).at(-1.95, -0.2, 22.2).mat(*CU), lathe([(0.45, 0), (0.6, 0.4), (0.4, 1.0), (0.0, 1.7)], 9).at(-1.95, -0.2, 23.6).mat("plain", "#ffc83a", 0.3, 0, 1.0), lathe([(0.82, 0), (0.86, 0.28)], 14, False).at(0, 0, 20.0).mat(*CU))
for k in range(7):  # かんむり
    a = (k - 3) * 0.42
    p.add(tube([(0.8 * math.sin(a), 0.0, 20.2 + 0.2 * math.cos(a)), (1.75 * math.sin(a), 0.0, 20.2 + 1.55 * math.cos(a))], [0.13, 0.02], 5).mat(*CU))
for s in (-1, 1):
    p.add(ball(0.10, 7, 5).at(s * 0.26, -0.67, 19.75).mat("plain", "#1f5a54", 0.5))
p.add(tube([(0.24 * math.sin(k * 0.3), -0.70, 19.28 - 0.08 * math.cos(k * 0.3)) for k in range(-4, 5)], 0.045, 4).mat("plain", "#1f5a54", 0.5))
p.glow((-1.95, -0.6, 24.3), "#ffb84a", 3.4).light((0, -5, 6), (0.7, 1.0, 0.85), 9.0).light((-2, -3, 21), (1.0, 0.75, 0.4), 6.0)

# --- 動く物 ---------------------------------------------------------------------------

# 空をゆく飛行船 (x の向き)。長さ 15 m
p = Prop("ny_blimp", ao=0, ground=False, fine=0)
q = lathe([(2.5 * math.sin(PI * k / 14) ** 0.72 * (1 - 0.18 * (k / 14 - 0.5)), -7.5 + 15 * k / 14) for k in range(15)], 20, False, sharp=180).ry(90)
p.add(q.mat("plain", (1, 1, 1), 0.4, 0.05, 0.28).grade(lambda v: srgb("#f4f0ff") if abs(v.z) > 0.9 or abs(v.x) > 5.4 else srgb("#ff5a7a")))
for a in (0, 90, 180, 270):
    p.add(upright([(-7.6, 0.3), (-4.6, 1.6), (-5.4, 3.3), (-7.3, 3.3)], 0.16).rx(a).mat("plain", "#3a6ad8", 0.4, 0, 0.3))
p.add(box(3.4, 1.0, 0.9, 0.2, 2).at(0.4, 0, -3.3).mat("plain", "#3a6ad8", 0.4, 0, 0.25), box(3.0, 1.06, 0.4).at(0.4, 0, -3.0).mat("plain", "#ffe2a0", 0.3, 0, 0.9))
for s in (-1, 1):
    lettering(p, "HELLO!", 1.7, "#ffffff", (0, s * 2.62, -0.62), 0 if s < 0 else 180, 0.1, 1.0)
for k in range(9):
    p.add(bulb(-5 + k * 1.2, -0.6, -2.35 + 0.05 * abs(k - 4) ** 1.6, 0.14, (PINK, YELLOW, AQUA)[k % 3]))

# 橋の下をくぐる、背の低い水上タクシー (x の向き)。高さ 1.7 m
p = Prop("ny_watertaxi", ao=0.4, ground=False, fine=0)
hl = [(-6.5, -1.5), (3.6, -1.7), (5.8, -1.1), (7.0, 0), (5.8, 1.1), (3.6, 1.7), (-6.5, 1.5)]
p.add(slab([(x * 0.98, y * 0.9) for x, y in hl], 0.45).mat("plain", "#1c2238", 0.5), slab(hl, 0.4).at(0, 0, 0.4).mat("plain", "#ffc21f", 0.4, 0, 0.3), box(8.6, 2.3, 0.62).at(-1.0, 0, 0.8).mat("plain", "#ffe6a8", 0.3, 0, 0.8), box(9.2, 2.7, 0.14, 0.04).at(-1.0, 0, 1.42).mat("plain", "#ffc21f", 0.4, 0, 0.3), box(1.6, 1.4, 0.12).at(1.8, 0, 1.56).mat("plain", "#1c2238", 0.5))
for s in (-1, 1):
    p.add(*[box(0.12, 0.06, 0.62).at(-5.2 + k * 0.94, s * 1.17, 0.8).mat("plain", "#ffc21f", 0.4, 0, 0.2) for k in range(10)], *[rect(0.36, 0.17, ("#1c2238", "#ffffff")[k % 2], 0.3).rz(0 if s < 0 else 180).at(-5.6 + k * 0.36, s * 1.645, 0.56) for k in range(26)])

def weld(q):
    """同じ場所に重なった頂点 (玉のてっぺんなど) を 1 つにまとめる"""
    if q.tint or q.sway or q.shade:
        return
    at_, new, v = {}, [], []
    for c in q.v:
        k = (round(c.x, 5), round(c.y, 5), round(c.z, 5))
        if k not in at_:
            at_[k] = len(v)
            v.append(c)
        new.append(at_[k])
    f, uv = [], []
    for g, t in zip(q.f, q.uv):
        keep_ = [i for i in range(len(g)) if new[g[i]] != new[g[i - 1]]]
        if len(keep_) > 2:
            f.append(tuple(new[g[i]] for i in keep_))
            uv.append([t[i] for i in keep_])
    q.v, q.f, q.uv = v, f, uv


# 無地の部品は、絵の位置をまとめて頂点を減らす
for n, q_ in REGISTRY.items():
    if n.startswith("ny_"):
        for q in q_.parts:
            if q.layer == "plain" and not q.sign:
                q._bake_uv()
                q.uv = [[(0, 0)] * len(f) for f in q.f]
                if n != "ny_wheel" or len(q.v) < 60:
                    weld(q)

# 道から見えない面を捨てる
for n in SHED + [f"ny_{k}" for k in ("brick1", "brick2", "brick3", "brick4", "hotel", "theater", "screen1", "screen2", "deco1", "deco2", "tall1", "tall2", "steps", "quay")]:
    for q in REGISTRY[n].parts:
        shed(q, lambda n, c: n.y > 0.95 or (n.z > 0.95 and c.z > 8))
for n in ("bao", "crates", "buckets", "icefish", "booth", "kiosk", "court", "planter", "boxes"):
    for q in REGISTRY[f"ny_{n}"].parts:
        shed(q, lambda n, c: n.y > 0.95)
for n, q_ in REGISTRY.items():  # 目の高さより下の、下向きの面はどこからも見えない
    if n.startswith("ny_") and n not in ("ny_train", "ny_blimp", "ny_subway", "ny_wheel"):
        for q in q_.parts:
            shed(q, lambda n, c: n.z < -0.95 and c.z < 3.4)
    q_.parts = [q for q in q_.parts if q.f]
