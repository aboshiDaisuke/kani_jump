"""青い夜のニューヨークの小物と障害物。劇場街、赤れんがの町と食堂、大きなつり橋、高架の地下鉄。正面は -Y。

建物は間口 10 m。看板は、文字と絵の形を立体にして光らせる。走る向きから読めるよう、つき出した看板は横 (±X) を向く。
"""
from mathutils.bvhtree import BVHTree

from shapes import *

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

# --- 高架の地下鉄 -----------------------------------------------------------------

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
    lettering(p, "SUBWAY", 0.80, "#ffffff", (0, s * 3.50, Z - 0.93), rz, 0.06, 0.8)
# 銀色の電車
for c in range(4):
    x, y, z = -19.8 + c * 13.2, 1.0, Z + 0.35
    p.add(box(12.8, 2.7, 2.75, 0.22, 2).at(x, y, z + 0.5).mat("plain", "#c6d2ea", 0.3, 0.45, 0.05), box(11.8, 2.2, 0.55).at(x, y, z).mat("plain", "#26304e", 0.8), box(11.6, 1.5, 0.28, 0.05).at(x, y, z + 3.2).mat("plain", "#8a98ba", 0.5, 0.3))
    p.add(rect(12.6, 0.95, "#ffe6a8", 0.6).rz(180).at(x, y + 1.375, z + 1.6))
    for s in (-1,):
        for q in range(2):  # 波板のすじ
            p.add(box(12.6, 0.03, 0.05).at(x, y + s * 1.36, z + 0.72 + q * 0.2).mat("plain", "#8fa0c6", 0.3, 0.5))
        p.add(box(12.6, 0.03, 0.2).at(x, y + s * 1.365, z + 2.78).mat("plain", "#3f7dff", 0.4, 0, 0.7))
        for k in range(4):
            u = x - 6.4 + (k + 0.5) * 3.2
            p.add(rect(1.3, 0.95, "#ffe6a8", 0.75).rz(0 if s < 0 else 180).at(u - 0.7, y + s * 1.375, z + 1.6))
            for e in (0.48, 1.04):
                p.add(box(0.5, 0.03, 2.0).at(u + e, y + s * 1.365, z + 0.7).mat("plain", "#eaf0fc", 0.3, 0.4), rect(0.32, 0.8, "#ffe6a8", 0.65).rz(0 if s < 0 else 180).at(u + e, y + s * 1.39, z + 1.65))
        p.add(disc(0.36, 0.36, YELLOW, 0.8, n=14).rz(0 if s < 0 else 180).at(x - 0.02, y + s * 1.40, z + 1.15), star(0.27, "#2a3fd0", 0.5).rz(0 if s < 0 else 180).at(x - 0.02, y + s * 1.42, z + 1.15))
# 駅舎とホーム (左右の、道から外れた所)
for s in (-1, 1):
    x = s * 13.5
    p.add(box(12, 2.1, 0.2).at(x, -4.1, Z + 0.35).mat("planks", (0.95, 0.72, 0.56), 0.85), box(12, 0.3, 0.5).at(x, -5.1, Z - 0.1).mat("plain", EL, 0.5, 0.1))
    p.add(box(11.4, 0.2, 1.1).at(x, -5.0, Z + 0.55).mat("plain", "#e2574a", 0.6, 0, 0.12))
    for k in range(6):
        u = x - 4.9 + k * 1.96
        p.add(box(0.16, 0.16, 2.9).at(u - 0.98, -5.0, Z + 0.5).mat("plain", CREAM, 0.6), rect(1.5, 1.15, "#ffd98a", 0.6).at(u, -5.04, Z + 1.75))
    p.add(slab([(-6.4, -1.5), (6.4, -1.5), (6.4, 0), (-6.4, 0)], 0.14).rx(16).at(x, -4.1, Z + 3.35).mat("corrugated", (0.42, 0.78, 0.74), 0.6), slab([(-6.4, 0), (6.4, 0), (6.4, 1.5), (-6.4, 1.5)], 0.14).rx(-16).at(x, -4.1, Z + 3.35).mat("corrugated", (0.42, 0.78, 0.74), 0.6))
    p.add(box(6, 0.1, 0.9, 0.03).at(x, -5.2, Z + 0.66).mat("plain", "#1d2c7c", 0.4, 0, 0.3), *[star(0.28, YELLOW, 0.8, k * 0.9, Z + 1.1).at(x, -5.27, 0) for k in range(-2, 3)])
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
    p.add(cyl(0.09, 2.3, 8).at(-0.15, y, 0).mat("plain", EL, 0.5, 0.2), ball(0.27, 12, 8).at(-0.15, y, 2.5).mat("plain", "#5dffa8", 0.3, 0, 0.95)).glow((-0.15, y, 2.5), "#3ce890", 0.9)
    p.add(box(0.2, 0.2, 3.4).at(RUN * 0.5, y, 0).mat("plain", EL, 0.5, 0.1))
p.add(box(0.12, 1.7, 0.62, 0.03).at(-0.15, 0, 2.95).mat("plain", "#1d2c7c", 0.4, 0, 0.3), *[shed(text("SUBWAY", 0.30, 0.04, "#ffffff", 0.8), lambda n, c: n.y > -0.9).rz(-90).at(-0.23, 0, 3.10) for _ in (0,)])
p.light((-0.9, 0, 2.3), "#50ff9c", 3.2)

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
for q in REGISTRY["ny_el"].parts:  # 電車・駅舎の後ろがわ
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
