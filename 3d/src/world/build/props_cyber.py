"""サイバー空間の小物と障害物。サーバーの大通り、基板の町、データの川、画面とまどの回廊。正面は -Y。

建物は間口 10 m。暗い体に、光る線・ランプ・まどを重ねて見せる。文字は text() で立体に作る。
"""
from mathutils.bvhtree import BVHTree

from shapes import *

INK, DEEP, NAVY, STEEL = "#10143a", "#1b2256", "#2c3780", "#5a68b8"
CY, PK, VI, LM, GOLD, WHITE = "#2fdcff", "#ff48bc", "#9a68ff", "#b4ff48", "#ffc04a", "#f2f6ff"
NEON = (CY, PK, VI, LM)


# --- よく使う形 -----------------------------------------------------------------

def pan(w, h, color, emit=0.9, rough=0.4):
    """正面を向いた 1 枚の面。下の中央が原点"""
    return Part([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [(0, 1, 2, 3)]).mat("plain", color, rough, 0, emit)


def lit(q, color, emit=0.9):
    return q.mat("plain", color, 0.35, 0, emit)


def arc(r, t, a0=0, a1=360, n=32, sides=6):
    """正面を向いた輪 (か、その一部)。角度は真上から時計回り"""
    pts = [(math.sin(math.radians(a0 + (a1 - a0) * k / n)) * r, 0, math.cos(math.radians(a0 + (a1 - a0) * k / n)) * r) for k in range(n + 1)]
    return tube(pts, t, sides, abs(a1 - a0) < 359)


def flat_ring(r0, r1, n=28):
    """正面を向いた、うすい輪の面"""
    pts = [(math.sin(2 * PI * k / n) * r, 0, math.cos(2 * PI * k / n) * r) for r in (r0, r1) for k in range(n)]
    return fit_normals(Part(pts, [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]), (0, -1, 0))


def disc(r, n=20):
    return fit_normals(Part([(math.sin(2 * PI * k / n) * r, 0, math.cos(2 * PI * k / n) * r) for k in range(n)], [tuple(range(n))]), (0, -1, 0))


def power(p, x, y, z, r, color=WHITE, emit=1.0, t=0.13):
    """電源ボタンの印"""
    p.add(lit(arc(r, t * r, 32, 328, 20, 6), color, emit).at(x, y, z), lit(box(t * r * 2, t * r * 2, r * 0.95).at(0, 0, r * 0.28), color, emit).at(x, y, z))


def pixels(rows, tones, s, depth, emit=0.5):
    """文字で描いたドット絵を、立方体の列にする。同じ色の並びは 1 本にまとめる"""
    out, H, W = [], len(rows), max(len(r) for r in rows)
    for j, row in enumerate(rows):
        i = 0
        while i < len(row):
            c, k = row[i], i
            while i < len(row) and row[i] == c:
                i += 1
            if c in tones:
                out.append(box((i - k) * s, depth, s).at(((i + k) / 2 - W / 2) * s, 0, (H - 1 - j) * s).mat("plain", tones[c], 0.5, 0, emit))
    return out


HEART = [".XX...XX.", "XoXX.XXXX", "XoXXXXXXX", "XXXXXXXXX", ".XXXXXXX.", "..XXXXX..", "...XXX...", "....X...."]
SMILE = ["..XXXXXX..", ".XXXXXXXX.", "XXXXXXXXXX", "XX#XXXX#XX", "XX#XXXX#XX", "XXXXXXXXXX", "X#XXXXXX#X", "XX######XX", ".XXXXXXXX.", "..XXXXXX.."]


def fan(p, x, y, z, r, hue, blades=7):
    """冷却の羽根。(x, z) が真ん中、y が正面"""
    p.add(lit(disc(r * 0.98, 24), INK, 0.0).at(x, y + 0.02, z), flat_ring(r * 0.94, r * 1.1).mat("plain", STEEL, 0.35, 0.4).at(x, y - 0.12, z), flat_ring(r * 0.90, r * 0.99).mat("plain", hue, 0.35, 0, 0.9).at(0, -0.02, 0).at(x, y - 0.12, z))
    for k in range(blades):
        a = k * 360 / blades
        q = Part([(0.16 * r, 0, 0.05 * r), (0.62 * r, -0.10, -0.06 * r), (0.90 * r, -0.12, 0.18 * r), (0.80 * r, 0.0, 0.46 * r), (0.40 * r, 0.02, 0.30 * r)], [(0, 1, 2, 3, 4)])
        p.add(fit_normals(q, (0, -1, 0)).ry(a).at(x, y - 0.03, z).mat("plain", "#7f8fe0", 0.4, 0.2, 0.18))
    p.add(cyl(r * 0.2, 0.12, 14).rx(90).at(x, y - 0.03, z).mat("plain", hue, 0.35, 0, 0.7))


# --- サーバーの塔 ----------------------------------------------------------------

def unit(p, r, kind, x, z, w, h, hue):
    """ラックに入る 1 段。正面が y = 0"""
    tone = r.choice(("#303c92", "#3b48a8", "#2b3584"))
    p.add(box(w, 0.3, h - 0.07).at(x, 0.15, z).mat("plain", tone, 0.42, 0.3))
    y = -0.012
    if kind == "leds":
        n = 6
        for k in range(n):
            p.add(pan(0.17, 0.13, r.choice(NEON[:2] + (hue, hue, LM, WHITE)), 1.0).at(x - w / 2 + 0.28 + k * 0.29, y, z + h * 0.56))
        p.add(pan(w * 0.36, 0.05, INK, 0).at(x + w * 0.28, y, z + h * 0.6), pan(w * 0.36, 0.05, INK, 0).at(x + w * 0.28, y, z + h * 0.42), pan(w * 0.86, 0.05, hue, 0.8).at(x, y, z + h * 0.16))
    elif kind == "bays":
        n = 6
        for k in range(n):
            u = x - w / 2 + (k + 0.5) * w / n
            p.add(box(w / n * 0.78, 0.1, h - 0.3).at(u, -0.05, z + 0.11).mat("plain", "#46539f", 0.35, 0.35), pan(w / n * 0.4, 0.09, r.choice((LM, LM, CY, hue)), 1.0).at(u, -0.105, z + 0.2))
    elif kind == "vent":
        for k in range(int((h - 0.2) / 0.17)):
            p.add(pan(w * 0.86, 0.13, "#6a78cc", 0.06).rx(24).at(x, -0.02, z + 0.12 + k * 0.17))
    elif kind == "screen":
        p.add(pan(w * 0.88, h - 0.3, "#122a72", 0.5).at(x, y, z + 0.11))
        n = 9
        for k in range(n):
            p.add(pan(w * 0.88 / n * 0.62, (h - 0.55) * r.uniform(0.2, 1), hue if k % 3 else WHITE, 0.85).at(x - w * 0.40 + k * w * 0.8 / (n - 1), y - 0.01, z + 0.2))
    elif kind == "fan":
        fan(p, x, y, z + h / 2 - 0.03, min(w, h) * 0.41, hue)
        for s in (-1, 1):
            p.add(pan(0.12, 0.12, hue, 0.9).at(x + s * (w / 2 - 0.14), y, z + h / 2 - 0.1 + s * (h / 2 - 0.2)))
    elif kind == "ports":
        n = 6
        for j in (0, 1):
            for k in range(n):
                p.add(pan(0.19, 0.16, INK, 0).at(x - w / 2 + (k + 0.5) * w / n, y, z + h * (0.2 + 0.4 * j)))
        for k in range(5):
            a, b = sorted(r.sample(range(n), 2))
            xa, xb = (x - w / 2 + (q + 0.5) * w / n for q in (a, b))
            p.add(tube([(xa, y, z + h * 0.68), (xa, -0.16, z + h * 0.6), ((xa + xb) / 2, -0.24, z + h * 0.08 - 0.1 * k), (xb, -0.16, z + h * 0.25), (xb, y, z + h * 0.29)], 0.04, 4, False).mat("plain", (CY, PK, GOLD, LM, VI)[k], 0.4, 0, 0.45))


TALLNESS = dict(leds=0.62, bays=1.1, vent=0.8, screen=1.7, fan=2.5, ports=0.95)


def server(name, h, hue, hue2, seed, label=None, d=7.5, w=10, cols=3):
    p = Prop(name, ao=1.6, fine=8.0)
    r = random.Random(seed)
    p.add(box(w - 0.1, d - 0.35, h - 0.2).at(0, d / 2 + 0.17, 0.1).mat("plain", "#28317c", 0.5, 0.2), box(w, d + 0.3, 0.34, 0.05).at(0, d / 2 - 0.15, 0).mat("plain", STEEL, 0.5, 0.3))
    cw = (w - 0.4 * (cols + 1)) / cols
    for c in range(cols + 1):
        x = -w / 2 + 0.2 + c * (cw + 0.4)
        p.add(box(0.36, 0.6, h).at(x, 0.15, 0).mat("plain", NAVY, 0.4, 0.35), pan(0.1, h - 1.2, hue if c % 2 else hue2, 0.95).at(x, -0.16, 0.7))
    for c in range(cols):
        x = -w / 2 + 0.4 + cw / 2 + c * (cw + 0.4)
        z, last = 0.4, None
        first = ["fan", "bays", "ports", "leds"] if (c + seed) % 3 == 0 else ["bays", "screen", "leds", "ports"] if (c + seed) % 3 == 1 else ["leds", "ports", "fan", "bays"]
        while z < h - 0.7:
            kind = first.pop(0) if first else r.choice([k for k in TALLNESS if k != last and (k != "ports" or z < 7)])
            uh = TALLNESS[kind]
            if z + uh > h - 0.4:
                kind, uh = "vent", h - 0.35 - z
                if uh < 0.35:
                    break
            unit(p, r, kind, x, z, cw, uh, hue if (c + int(z)) % 2 else hue2)
            z, last = z + uh, kind
    # 横の面: たての光と、通気口
    for s in (-1, 1):
        for y in (1.2, d - 0.8):
            p.add(pan(0.12, h - 1.6, hue2, 0.8).rz(90 * s).at(s * (w / 2 - 0.035), y, 0.9))
        for k in range(int((h - 3) / 2.6)):
            p.add(pan(d * 0.5, 0.9, INK, 0).rz(90 * s).at(s * (w / 2 - 0.04), d * 0.52, 2.0 + k * 2.6), pan(d * 0.44, 0.12, (hue, hue2)[k % 2], 0.6).rz(90 * s).at(s * (w / 2 - 0.03), d * 0.52, 2.35 + k * 2.6))
    p.add(box(w + 0.2, d + 0.2, 0.5, 0.06).at(0, d / 2, h - 0.2).mat("plain", NAVY, 0.4, 0.3), lit(box(w + 0.26, d + 0.26, 0.1).at(0, d / 2, h - 0.02), hue, 0.9))
    for k in range(3):
        p.add(box(1.8, 2.0, 1.1, 0.08).at(-3 + k * 3, d * 0.5, h + 0.3).mat("plain", STEEL, 0.5, 0.2), lit(box(1.84, 2.04, 0.1).at(-3 + k * 3, d * 0.5, h + 0.9), hue2, 0.7))
    if label:
        p.add(box(4.6, 0.25, 1.5, 0.08).at(0, -0.22, 4.9).mat("plain", INK, 0.4), lit(box(4.7, 0.2, 0.08).at(0, -0.24, 4.86), hue), lit(box(4.7, 0.2, 0.08).at(0, -0.24, 6.38), hue), text(label, 0.95, 0.08, WHITE, 1.0).at(0, -0.38, 5.12))
    for x in (-3.3, 3.3):
        p.light((x, -1.0, 2.0), hue if x < 0 else hue2, 2.8)
    return p


server("cy_server1", 13.5, CY, VI, 1, "0101")
server("cy_server2", 15.6, PK, CY, 2)
server("cy_server3", 11.0, VI, PK, 3, "DATA")

# 遠くに見える、データの塔。まどの光がビットの並びに見える
for i, (w, d, h, a, b) in enumerate(((14, 12, 38, CY, VI), (13, 12, 31, PK, VI), (12, 11, 44, VI, CY))):
    p = Prop(f"cy_tall{i + 1}", ao=0, fine=0)
    r = random.Random(31 + i)
    p.add(box(w, d, h).at(0, d / 2, 0).mat("plain", ("#26307c", "#38296e", "#202c74")[i], 0.5, 0.2, 0.05))
    for s in (-1, 1):
        for y in (0, d):
            p.add(lit(box(0.24, 0.24, h).at(s * w / 2, y, 0), a, 0.85))
    for z in range(4, h, 9):
        p.add(lit(box(w + 0.3, d + 0.3, 0.22).at(0, d / 2, z), b, 0.7))
    for q in range(3):  # 正面と、左右の面
        n = 7
        for j in range(int(h / 1.9) - 1):
            k = 0
            while k < n:
                run = r.choice((1, 1, 2, 3))
                run = min(run, n - k)
                if r.random() < 0.52:
                    v = (w if q == 0 else d) / n
                    e = pan(v * run - 0.55, 0.75, r.choice((a, a, b, WHITE)), r.choice((0.35, 0.6, 0.85)))
                    u = (k + run / 2) * v - (w if q == 0 else d) / 2
                    z = 1.4 + j * 1.9
                    p.add(e.at(u, -0.03, z) if q == 0 else e.rz(90 * (1 if q == 1 else -1)).at((1 if q == 1 else -1) * (w / 2 + 0.03), d / 2 + u, z))
                k += run
    p.add(box(w * 0.55, d * 0.55, 3).at(0, d / 2, h).mat("plain", DEEP, 0.5, 0.2), lit(box(w * 0.56, d * 0.56, 0.25).at(0, d / 2, h + 2.8), a), cyl(0.14, 6, 6).at(0, d / 2, h + 3).mat("plain", STEEL, 0.4, 0.3), lit(ball(0.5, 10, 7).at(0, d / 2, h + 9.2), b, 1.0))
    p.glow((0, d / 2, h + 9.2), b, 2.4)

# 道の上をわたる、ケーブルの束と受け皿。いちばん低い所で 5.6 m
p = Prop("cy_cables", ao=1.0, fine=3.0)
for s in (-1, 1):
    p.add(box(0.5, 1.8, 7.7, 0.06).at(s * 6.7, 0, 0).mat("plain", NAVY, 0.4, 0.3), box(0.9, 2.2, 0.5, 0.06).at(s * 6.7, 0, 0).mat("plain", STEEL, 0.5, 0.3))
    for y in (-0.92, 0.92):
        p.add(lit(box(0.12, 0.04, 6.4).at(s * 6.7, y, 0.8), CY))
    for k in range(8):
        q = [pan(1.3, 0.62, INK, 0).at(0, -0.255, 0.9 + k * 0.78), pan(1.34, 0.05, VI, 0.8).at(0, -0.265, 0.84 + k * 0.78)]
        q += [pan(0.16, 0.13, (CY, PK, LM, WHITE)[(j * 3 + k) % 4], 1.0).at(-0.45 + j * 0.3, -0.27, 1.22 + k * 0.78) for j in range(4)]
        q += [pan(1.0, 0.07, STEEL, 0.4).at(0, -0.27, 1.02 + k * 0.78)]
        p.add(*[e.rz(-90 * s).at(s * 6.7, 0, 0) for e in q])
for y in (-0.95, 0.95):
    p.add(box(14.4, 0.16, 0.5).at(0, y, 7.2).mat("plain", STEEL, 0.4, 0.4))
    p.add(lit(box(14.0, 0.05, 0.1).at(0, y * 1.1, 7.4), PK if y < 0 else CY))
for k in range(13):
    p.add(box(0.16, 1.9, 0.12).at(-6.6 + k * 1.1, 0, 7.22).mat("plain", STEEL, 0.4, 0.4))
for k, c in enumerate((CY, PK, LM, VI, GOLD, "#3a78ff", "#ff7a48")):
    y = -0.66 + k * 0.22
    p.add(tube([(x, y, 7.44 + 0.05 * math.sin(x * 1.3 + k)) for x in (-7, -3.5, 0, 3.5, 7)], 0.1, 5).mat("plain", c, 0.35, 0, 0.35))
for k, (c, z) in enumerate(((CY, 5.75), (PK, 6.1), (LM, 6.4))):
    y = -0.75 + 0.5 * k
    pts = [(-6.4 + 12.8 * t / 12, y, 7.2 - (7.2 - z) * 4 * (t / 12) * (1 - t / 12)) for t in range(13)]
    p.add(tube(pts, 0.085, 6, False).mat("plain", c, 0.35, 0, 0.6))
    for t in (2 + k, 6 + k, 9 + k):
        p.add(lit(ball(0.17, 10, 7).at(*pts[t]), WHITE, 1.0)).glow(pts[t], c, 0.7)
p.add(box(3.6, 0.2, 1.1, 0.06).at(0, -1.12, 7.0).mat("plain", INK, 0.4), text("0101", 0.8, 0.06, CY, 1.0).at(0, -1.25, 7.12), text("0101", 0.8, 0.06, CY, 1.0).rz(180).at(0, 1.25, 7.12), box(3.6, 0.2, 1.1, 0.06).at(0, 1.12, 7.0).mat("plain", INK, 0.4))

# 歩道に立つ、冷却の羽根
p = Prop("cy_fan", ao=0.8, fine=2.0)
p.add(box(2.3, 0.7, 2.5, 0.1).at(0, 0, 0.35).mat("plain", NAVY, 0.4, 0.3), box(2.0, 0.9, 0.35, 0.05).mat("plain", STEEL, 0.5, 0.3), lit(box(2.34, 0.74, 0.08).at(0, 0, 2.55), CY))
fan(p, 0, -0.37, 1.6, 0.98, CY, 7)
p.light((0, -0.9, 1.4), CY, 1.8)

# --- 基板の町 -------------------------------------------------------------------

def legs(p, w, d, z, n, y0=0.0, metal="#ffcf6a", sides=True):
    """IC の足。正面と左右に、折れ曲がって下りる"""
    def leg(q):
        return [e.mat("plain", metal, 0.3, 0.5, 0.28) for e in (box(q, 0.55, 0.16).at(0, -0.2, z), box(q, 0.16, z + 0.16).at(0, -0.5, 0), box(q * 1.1, 0.5, 0.12).at(0, -0.72, 0))]
    for k in range(n):
        for e in leg(w / n * 0.42):
            p.add(e.at(-w / 2 + (k + 0.5) * w / n, y0, 0))
    if sides:
        m = max(2, round(d / (w / n)))
        for s in (-1, 1):
            for k in range(m):
                for e in leg(d / m * 0.42):
                    p.add(e.rz(90 * s).at(s * w / 2, y0 + (k + 0.5) * d / m, 0))


def windows(p, x0, x1, z, n, r, hue, y, h=0.9, p_on=0.75):
    for k in range(n):
        on = r.random() < p_on
        v = (x1 - x0) / n
        p.add(pan(v * 0.62, h, r.choice((hue, hue, "#ffe08a")) if on else "#2a3478", 0.75 if on else 0.05, 0.15).at(x0 + (k + 0.5) * v, y, z))


# 黒い IC チップのビル。下の階ほど大きい
def chip(name, label, tiers, hue, seed):
    p = Prop(name, ao=1.6, fine=5.0)
    r = random.Random(seed)
    z = 0
    for i, (w, d, h) in enumerate(tiers):
        lift = 1.1 if i == 0 else 0.6
        y0 = (8 - d) / 2 if i else 0.7
        q = Prop("_t")
        legs(q, w - 0.3, d, lift + 0.35, max(5, int(w / 1.05)))
        for e in q.parts:
            p.add(e.at(0, y0, z))
        p.add(box(w - 0.5, d, h, 0.14, 1).at(0, y0 + d / 2, z + lift - 0.25).mat("plain", ("#3b4690", "#434a9c", "#4a4ea8")[i % 3], 0.5, 0.1, 0.07))
        yb = y0 - 0.012
        for f in range(int((h - 0.9) / 1.75)):
            windows(p, -w / 2 + 0.8, w / 2 - 0.8, z + lift + 0.55 + f * 1.75 + (1.75 if i == 0 else 0), int(w / 1.25), r, hue, yb)
        p.add(pan(w - 1.0, 0.09, hue, 0.95).at(0, yb, z + lift + h - 0.62))
        for s in (-1, 1):
            p.add(pan(d - 1.0, 0.09, hue, 0.95).rz(90 * s).at(s * (w / 2 - 0.235), y0 + d / 2, z + lift + h - 0.62))
            for f in range(int((h - 0.9) / 1.75)):
                p.add(pan(d * 0.6, 0.55, hue, 0.35).rz(90 * s).at(s * (w / 2 - 0.235), y0 + d / 2, z + lift + 0.8 + f * 1.75))
        z += lift + h - 0.25
    del REGISTRY["_t"]
    w, d, h = tiers[0]
    p.add(box(4.8, 0.14, 1.5, 0.05).at(0, 0.62, 1.55).mat("plain", INK, 0.4), text(label, 0.98, 0.06, WHITE, 0.95).at(0, 0.52, 1.78))
    p.add(lit(disc(0.3, 16), hue).at(-w / 2 + 0.95, 0.685, 2.25))
    w, d, h = tiers[-1]
    for k in range(9):  # 放熱板
        p.add(box(0.16, d * 0.8, 1.5).at(-w * 0.38 + k * w * 0.095, 4, z - 0.05).mat("plain", "#8b9be8", 0.35, 0.5))
    p.light((-2.5, -0.8, 1.5), hue, 2.6).light((2.5, -0.8, 1.5), hue, 2.6)
    return p


chip("cy_chip1", "CPU", ((9.8, 7.5, 5.6), (7.2, 5.6, 4.2), (4.6, 4, 2.6)), CY, 5)
chip("cy_chip2", "8 BIT", ((9.8, 7.5, 4.4), (8.2, 6.2, 3.0)), PK, 6)

# 立ててさした、メモリーの板
for i, (h, board, hue) in enumerate(((13.5, "#0f7a62", LM), (10.5, "#3a3fa8", CY))):
    p = Prop(f"cy_ram{i + 1}", ao=1.6, fine=5.0)
    p.add(box(10, 2.6, 1.5, 0.1).at(0, 1.6, 0).mat("plain", INK, 0.45), lit(box(10.02, 2.62, 0.08).at(0, 1.6, 1.2), hue, 0.8), box(9.6, 0.5, h).at(0, 1.6, 0.6).mat("plain", board, 0.42, 0.1, 0.24))
    for k in range(16):
        for y in (1.33,):
            p.add(box(0.36, 0.05, 1.0).at(-4.5 + k * 0.6, y, 1.5).mat("plain", GOLD, 0.3, 0.5, 0.3))
    for j in range(3 if i == 0 else 2):
        for k in range(3):
            z, x = 3.2 + j * 3.3, -3.1 + k * 3.1
            for y, s in ((1.12, 1),):
                p.add(box(2.4, 0.5, 2.5, 0.08).at(x, y, z).mat("plain", "#39448e", 0.45, 0.1, 0.06))
                if s > 0:
                    for m in range(4):
                        for e in (-1, 1):
                            p.add(box(0.26, 0.3, 0.16).at(x + e * 1.28, 1.2, z + 0.3 + m * 0.58).mat("plain", "#dfe5ff", 0.25, 0.7, 0.1))
                    p.add(pan(1.5, 0.12, (CY, PK, LM)[(j + k) % 3], 0.95).at(x, 0.86, z + 1.9), pan(0.9, 0.12, WHITE, 0.6).at(x - 0.3, 0.86, z + 1.55))
                    windows(p, x - 0.95, x + 0.95, z + 0.45, 3, random.Random(j * 5 + k + i), hue, 0.86, 0.6, 0.6)
    for s in (-1, 1):
        for k in range(int(h / 1.4)):
            p.add(pan(0.3, 0.5, GOLD, 0.35).rz(90 * s).at(s * 4.81, 1.6, 1.8 + k * 1.4))
        p.add(box(0.5, 1.2, 3.4, 0.08).at(s * 4.85, 1.6, 1.0).mat("plain", "#e8ecff", 0.4))  # とめる つめ
    for k in range(5):  # 上へのびる金の線
        p.add(pan(0.09, 0.9, GOLD, 0.6).at(-4 + k * 2, 1.33, h - 0.4))
    p.add(box(10, 5.0, 2.6, 0.1).at(0, 5.6, 0).mat("plain", DEEP, 0.5))
    p.light((-2.5, -0.6, 2), hue, 2.6).light((2.5, -0.6, 2), hue, 2.6)

# コンデンサの塔。3 本ならぶ
p = Prop("cy_caps", ao=1.6, fine=5.0)
p.add(box(10, 8, 0.5, 0.06).at(0, 4, 0).mat("plain", "#1c6e64", 0.5, 0.1))
for x, y, r_, h, c, e in ((-3.1, 2.3, 1.75, 8.6, "#2f55d8", CY), (0.7, 2.0, 1.6, 6.2, "#d83a98", "#ffd0f0"), (3.6, 3.2, 1.35, 10.5, "#6a3fd8", LM)):
    p.add(lathe([(r_ * 1.06, 0.5), (r_ * 1.06, 0.8), (r_, 0.95), (r_, h * 0.12 + 0.6), (r_ * 0.94, h * 0.12 + 0.75), (r_, h * 0.12 + 0.9), (r_, h - 0.2), (r_ * 0.93, h)], 22).at(x, y, 0).mat("plain", c, 0.32, 0.1, 0.12))
    p.add(cyl(r_ * 0.88, 0.1, 22).at(x, y, h - 0.03).mat("plain", "#dfe6ff", 0.22, 0.8))
    for a in (0, 90):
        p.add(box(r_ * 1.3, 0.1, 0.05).rz(a + 45).at(x, y, h + 0.06).mat("plain", "#5b68a8", 0.4, 0.5))
    for a in (-28, 40):  # 白い帯に、マイナスの印
        q = lathe([(r_ + 0.015, 1.9 + h * 0.1), (r_ + 0.015, h - 0.4)], 4, False, 26).rz(a - 13).at(x, y, 0)
        p.add(q.mat("plain", e, 0.35, 0, 0.5))
        for k in range(3):
            v = Vector((math.sin(math.radians(a)) * (r_ + 0.02), -math.cos(math.radians(a)) * (r_ + 0.02), 2.6 + h * 0.1 + k * (h - 3.5) / 3.2))
            p.add(box(0.42, 0.06, 0.13).rz(a).at(x + v.x, y + v.y, v.z).mat("plain", c, 0.4))
    p.add(lit(tube([(x + math.sin(k * PI / 12) * r_ * 1.08, y - math.cos(k * PI / 12) * r_ * 1.08, 0.86) for k in range(25)], 0.06, 4, False), e))
p.light((-3, -0.5, 1.6), CY, 2.6).light((1, -0.5, 1.6), PK, 2.6)

# コイル。赤銅の線を巻いた、大きな糸まき
p = Prop("cy_coil", ao=1.4, fine=3.0)
p.add(box(10, 8, 0.5, 0.06).at(0, 4, 0).mat("plain", "#1c6e64", 0.5, 0.1))
for x, r_, h, c in ((-2.4, 2.1, 6.6, "#ff9a4a"), (2.8, 1.7, 4.6, "#ff6fb4")):
    y = 2.7
    for z in (0.5, h):
        p.add(cyl(r_ * 1.12, 0.45, 26, bevel=0.08).at(x, y, z).mat("plain", "#3b4798", 0.4, 0.2))
    p.add(cyl(r_ * 0.9, h - 0.5, 18).at(x, y, 0.6).mat("plain", INK, 0.6))
    n = int((h - 1.0) / 0.46)
    for k in range(n):
        z = 1.18 + k * (h - 1.35) / (n - 1)
        p.add(tube([(x + math.sin(a * PI / 8) * r_, y + math.cos(a * PI / 8) * r_, z) for a in range(17)], 0.215, 6, False).mat("plain", c, 0.25, 0.55, 0.12))
    p.add(lit(cyl(r_ * 0.7, 0.12, 20).at(x, y, h + 0.45), CY, 0.8), lit(tube([(x + math.sin(k * PI / 12) * r_ * 1.13, y - math.cos(k * PI / 12) * r_ * 1.13, h + 0.22) for k in range(25)], 0.06, 4, False), CY))
p.light((-2, -0.4, 1.8), "#ffb060", 2.8)

# 道をまたぐ、大きな抵抗。体のいちばん低い所で 5.5 m
p = Prop("cy_resistor", ao=1.2, fine=3.0)
prof = [(0.0, -3.5), (0.62, -3.45), (1.0, -3.1), (1.08, -2.6), (0.95, -2.1), (0.82, -1.7), (0.82, 1.7), (0.95, 2.1), (1.08, 2.6), (1.0, 3.1), (0.62, 3.45), (0.0, 3.5)]
p.add(lathe(prof, 22, False, sharp=180).ry(90).at(0, 0, 6.7).mat("plain", "#ffd9a0", 0.4, 0, 0.16))
for x, c, k in ((-2.6, "#ff4a5a", 1.10), (-1.2, VI, 0.84), (-0.3, "#29c8ff", 0.84), (0.6, "#8fe03a", 0.84), (2.6, GOLD, 1.10)):
    p.add(cyl(k, 0.5, 22).ry(90).at(x - 0.25, 0, 6.7).mat("plain", c, 0.3, 0, 0.5))
for s in (-1, 1):
    p.add(tube([(s * 3.4, 0, 6.7), (s * 5.3, 0, 6.7), (s * 5.85, 0, 6.5), (s * 6.1, 0, 5.9), (s * 6.1, 0, 0.1)], 0.17, 9).mat("plain", "#dfe6ff", 0.2, 0.8, 0.08))
    p.add(lathe([(1.05, 0), (0.8, 0.16), (0.36, 0.5), (0.2, 0.95)], 16).at(s * 6.1, 0, 0).mat("plain", "#c9d2f4", 0.22, 0.7, 0.08))
    p.add(lit(arc(0.3, 0.05, 0, 360, 16, 4).rx(90), CY).at(s * 6.1, 0, 3.0)).glow((s * 6.1, 0, 3.0), CY, 0.8)
    p.add(lit(arc(0.3, 0.05, 0, 360, 16, 4).rx(90), PK).at(s * 6.1, 0, 4.6))

# LED の明かり。色ちがいの 3 本
p = Prop("cy_leds", ao=0.8, fine=0)
for k, (x, c, h) in enumerate(((-0.95, PK, 1.9), (0, CY, 2.7), (0.95, LM, 1.5))):
    for s in (-1, 1):
        p.add(box(0.07, 0.07, h).at(x + s * 0.15, 0, 0).mat("plain", "#dfe6ff", 0.25, 0.7))
    p.add(cyl(0.42, 0.14, 16).at(x, 0, h).mat("plain", c, 0.3, 0, 0.4), lathe([(0.36, 0.12), (0.36, 0.55), (0.31, 0.78), (0.18, 0.93), (0, 0.98)], 16, False, sharp=180).at(x, 0, h).mat("plain", c, 0.12, 0, 0.75))
    p.add(lit(ball(0.12, 8, 6).at(x - 0.12, -0.27, h + 0.66), WHITE, 1.0)).glow((x, 0, h + 0.5), c, 1.0)
p.add(box(2.9, 0.8, 0.14, 0.03).mat("plain", "#1c6e64", 0.5, 0.1)).light((0, -0.3, 1.6), CY, 2.0)

# 小さな部品のならび
p = Prop("cy_parts", ao=0.6)
p.add(box(3.0, 1.1, 0.14, 0.03).mat("plain", "#1c6e64", 0.5, 0.1))
for k, c in enumerate(("#ffd9a0", "#8fd0ff", "#ffd9a0")):
    y = -0.3 + k * 0.3
    p.add(cyl(0.13, 0.8, 12).ry(90).at(-1.25, y, 0.34).mat("plain", c, 0.4, 0, 0.12), tube([(-1.42, y, 0.1), (-1.4, y, 0.32), (-0.3, y, 0.32), (-0.28, y, 0.1)], 0.025, 5).mat("plain", "#dfe6ff", 0.25, 0.7))
    for m, e in enumerate((PK, CY, LM)):
        p.add(cyl(0.137, 0.09, 12).ry(90).at(-1.1 + m * 0.18, y, 0.34).mat("plain", e, 0.35, 0, 0.4))
p.add(box(1.1, 0.7, 0.36, 0.04).at(0.65, 0, 0.24).mat("plain", "#242a52", 0.45), text("OK", 0.3, 0.02, LM, 0.9).rx(-90).at(0.65, -0.12, 0.61))
for s in (-1, 1):
    for k in range(5):
        p.add(box(0.1, 0.24, 0.26).at(0.23 + k * 0.21, s * 0.43, 0.12).mat("plain", GOLD, 0.25, 0.75, 0.12))

# --- データの川 -----------------------------------------------------------------

p = Prop("cy_river", ao=0.4, ground=False, fine=0)  # 岸の光る石と、流れにうかぶ箱
r = random.Random(12)
for s in (-1, 1):
    for y in (-7.0, 7.0):
        p.add(box(54, 1.1, 3.0).at(s * 33.6, y, -2.95).mat("plain", NAVY, 0.45, 0.2), box(54, 1.2, 0.2).at(s * 33.6, y, 0.0).mat("plain", "#6a78cc", 0.4, 0.2))
        e = -math.copysign(0.56, y)
        for z, c in ((-0.35, CY), (-0.95, VI)):
            p.add(lit(box(54, 0.04, 0.13).at(s * 33.6, y + e, z), c, 0.9))
        for k in range(11):
            x = s * (7.8 + k * 3.0)
            p.add(box(0.3, 0.3, 1.0).at(x, y, 0.2).mat("plain", STEEL, 0.4, 0.3), lit(box(0.32, 0.32, 0.12).at(x, y, 1.05), (CY, PK)[k % 2], 0.95))
        for z, c in ((0.62, CY), (0.98, PK)):
            p.add(lit(box(33, 0.05, 0.06).at(s * 23.6, y, z), c, 0.55))
    for k in range(28):
        x, y, w = s * r.uniform(7.6, 40), r.uniform(-5.6, 5.6), r.uniform(0.3, 1.0)
        c = r.choice((CY, CY, PK, VI, LM))
        p.add(box(w * r.choice((1, 1.8)), w, w * 0.6).at(x, y, -1.62).mat("plain", c, 0.35, 0, 0.45))

p = Prop("cy_bridge", ao=0.7, fine=4.0)  # 光の橋。左右に弓なりの帯と、たての光の糸
for s in (-1, 1):
    x = s * 6.5
    p.add(box(0.7, 16.2, 0.34, 0.04).at(x, 0, 0).mat("plain", NAVY, 0.4, 0.3), box(0.6, 15.8, 0.8).at(x, 0, -0.8).mat("plain", DEEP, 0.4, 0.3), lit(box(0.74, 16.0, 0.09).at(x, 0, 0.12), CY))
    p.add(lit(box(0.78, 15.6, 0.12).at(x, 0, -0.5), PK))
    top = lambda t: 1.1 + 4.6 * (1 - t * t)
    pts = [(x, -8 + k, top(-1 + k / 8)) for k in range(17)]
    p.add(tube(pts, 0.17, 8).mat("plain", WHITE, 0.3, 0, 0.35), lit(tube([(a + -s * 0.17, b, c) for a, b, c in pts], 0.07, 5), CY, 1.0), lit(tube([(a, b, c * 0.72 + 0.1) for a, b, c in pts], 0.06, 5), PK, 0.9))
    for k in range(1, 16):
        y = -8 + k
        p.add(lit(box(0.05, 0.05, top(-1 + k / 8) - 0.3).at(x, y, 0.3), (CY, VI)[k % 2], 0.7))
    p.add(box(0.12, 15.8, 0.12).at(x, 0, 1.1).mat("plain", WHITE, 0.3, 0, 0.4))
    for y in (-8, 8):
        p.add(box(1.0, 1.0, 1.9, 0.08).at(x, y, 0).mat("plain", NAVY, 0.4, 0.3), lit(box(1.04, 1.04, 0.1).at(x, y, 1.4), PK), lit(box(0.62, 0.62, 0.62, 0.08).rz(45).at(x, y, 2.05), CY, 0.9)).glow((x, y, 2.35), CY, 1.2)


def folder(p, x, y, z, k, c, c2):
    p.add(upright([(-1.3 * k, 0), (1.3 * k, 0), (1.3 * k, 1.75 * k), (0.1 * k, 1.75 * k), (-0.15 * k, 2.05 * k), (-1.3 * k, 2.05 * k)], 0.18 * k, 0.03).at(x, y + 0.2 * k, z).mat("plain", c2, 0.45, 0, 0.35))
    p.add(box(2.1 * k, 0.05, 1.5 * k).rz(1).at(x, y + 0.06 * k, z + 0.4 * k).mat("plain", WHITE, 0.5, 0, 0.4))
    p.add(upright([(-1.3 * k, 0), (1.3 * k, 0), (1.36 * k, 1.5 * k), (-1.36 * k, 1.5 * k)], 0.16 * k, 0.05).rx(9).at(x, y - 0.12 * k, z).mat("plain", c, 0.4, 0, 0.45))


def sheet_file(p, x, y, z, k, hue, face=True):
    w, h = 1.7 * k, 2.2 * k
    p.add(upright([(-w / 2, 0), (w / 2, 0), (w / 2, h * 0.76), (w * 0.2, h), (-w / 2, h)], 0.14 * k, 0.02).at(x, y, z).mat("plain", WHITE, 0.45, 0, 0.32))
    p.add(upright([(w * 0.2, h * 0.76), (w / 2, h * 0.76), (w * 0.2, h)], 0.18 * k).at(x, y, z).mat("plain", hue, 0.4, 0, 0.6))
    for j, u in enumerate((0.7, 0.55, 0.7, 0.4)):
        for s in (1, -1):
            p.add(pan(w * u, 0.13 * k, hue if j % 2 else STEEL, 0.6).rz(0 if s > 0 else 180).at(x - w * (0.7 - u) / 2, y - s * 0.075 * k, z + h * (0.62 - j * 0.14)))


def mail(p, x, y, z, k, seal=PK):
    w, h = 2.5 * k, 1.6 * k
    p.add(box(w, 0.26 * k, h, 0.05 * k).at(x, y, z).mat("plain", WHITE, 0.5, 0, 0.34))
    f = y - 0.14 * k
    for s in (-1, 1):
        p.add(tube([(x + s * w * 0.47, f, z + h * 0.95), (x, f - 0.02, z + h * 0.42)], 0.045 * k, 5).mat("plain", CY, 0.4, 0, 0.7), tube([(x + s * w * 0.47, f, z + h * 0.06), (x + s * w * 0.12, f - 0.02, z + h * 0.5)], 0.03 * k, 5).mat("plain", CY, 0.4, 0, 0.5))
    p.add(*[q.at(x, f - 0.03, z + h * 0.24) for q in pixels(HEART, {"X": seal, "o": WHITE}, 0.075 * k, 0.1 * k, 0.75)])


p = Prop("cy_folders", ao=0.8, ground=False)
folder(p, 0, 0, 0, 1.0, GOLD, "#ff9a3c")
sheet_file(p, 2.3, 0.5, 1.2, 0.8, PK)
sheet_file(p, -2.2, 0.8, 1.7, 0.7, CY)
p = Prop("cy_folder2", ao=0.8, ground=False)
folder(p, 0, 0, 0, 0.9, "#4fc8ff", "#2f7ae8")
sheet_file(p, 1.9, -0.4, 1.3, 0.75, LM)
p = Prop("cy_mails", ao=0.8, ground=False)
mail(p, 0, 0, 0, 1.0)
mail(p, 2.4, 0.9, 1.7, 0.62, VI)
mail(p, -2.1, 0.7, 1.9, 0.5, "#ff8a3c")
for x, z in ((-1.7, 0.4), (-2.0, 0.8), (-1.6, 1.2)):  # とんでいる しるし
    p.add(lit(box(0.7, 0.06, 0.08).at(x, 0.1, z), CY, 0.8))


def cloud(p, k, hue):
    """線でふちどった雲の形"""
    bumps = [(-1.7, 0.75, 0.75), (-0.75, 1.35, 1.05), (0.65, 1.6, 1.2), (1.75, 0.9, 0.9)]
    q = [ball(r_, 18, 12).scale(1, 0.62, 1).at(x, 0, z) for x, z, r_ in bumps] + [box(3.5, 0.9, 0.95, 0.3, 3).at(0, 0, 0)]
    m = meld(q, 0.09, 4, 900)
    p.add(m.scale(k).mat("plain", (1, 1, 1), 0.6, 0, 0.42).grade(lambda v: tuple(a + (b - a) * min(1, max(0, v.z / (2.6 * k))) for a, b in zip(srgb(hue), srgb("#ffffff")))))


for i, hue in enumerate(("#6f9cff", "#ff8ad8")):
    p = Prop(f"cy_cloud{i + 1}", ao=1.0, ground=False)
    cloud(p, 1.25 if i == 0 else 0.95, hue)
    k = 1.25 if i == 0 else 0.95
    arrow = upright([(-0.17, 0), (0.17, 0), (0.17, 0.7), (0.48, 0.7), (0, 1.25), (-0.48, 0.7), (-0.17, 0.7)], 0.16)
    if i:
        arrow = arrow.ry(180).at(0, 0, 1.25)
    p.add(lit(arrow.scale(k).at(0.1 * k, -0.80 * k, 0.55 * k), CY if i == 0 else VI, 0.8))
    for j, x in enumerate((-1.3, -0.45, 0.4, 1.25)):  # おりてくる光のつぶ
        for m in range(3):
            p.add(lit(box(0.13, 0.13, 0.3).at(x * k, 0, -0.7 - m * 0.75 - 0.3 * (j % 2)), (CY, PK)[(j + m) % 2], 0.85))

# 地球の網。陸を点で描く
LAND = {70: [(-165, -85), (-55, -25), (20, 178)], 60: [(-165, -65), (-46, -44), (10, 170)], 50: [(-125, -60), (0, 140)], 40: [(-120, -75), (-5, 0), (15, 125), (138, 142)], 30: [(-115, -85), (-5, 120), (130, 134)],
        20: [(-105, -98), (-76, -72), (-15, 50), (74, 86), (99, 110)], 10: [(-85, -62), (-12, 45), (75, 80), (99, 106), (120, 126)], 0: [(-79, -50), (10, 43), (100, 118)], -10: [(-77, -37), (14, 39), (122, 146)],
        -20: [(-69, -41), (14, 35), (45, 49), (117, 147)], -30: [(-71, -51), (18, 31), (115, 152)], -40: [(-73, -63), (144, 148), (172, 176)], -50: [(-73, -68)]}
p = Prop("cy_globe", ao=0, ground=False)
R = 3.4
p.add(ball(R * 0.97, 24, 14).mat("plain", "#1c3fb8", 0.3, 0.1, 0.28))
for a in range(0, 180, 30):
    p.add(lit(arc(R, 0.04, 0, 360, 30, 3).rz(a), CY, 0.6))
for la in (-45, -20, 0, 20, 45):
    c, z = math.cos(math.radians(la)) * R, math.sin(math.radians(la)) * R
    p.add(lit(tube([(math.sin(k * PI / 16) * c, math.cos(k * PI / 16) * c, z) for k in range(33)], 0.04, 3, False), CY, 0.6))
for la, spans in LAND.items():
    st = 9 / math.cos(math.radians(la))
    for a, b in spans:
        n = max(1, round((b - a) / st))
        for k in range(n):
            lo = math.radians(a + (k + 0.5) * (b - a) / n - 138)
            la_ = math.radians(la)
            q = pan(0.44, 0.44, LM).at(0, -0.05, -0.22).rx(-la).rz(math.degrees(lo)).at(math.sin(lo) * math.cos(la_) * R, -math.cos(lo) * math.cos(la_) * R, math.sin(la_) * R)
            p.add(q.mat("plain", LM, 0.4, 0, 0.7))
for tilt, c, r_ in ((18, PK, 1.32), (-24, WHITE, 1.5)):
    ringq = tube([(math.sin(k * PI / 20) * R * r_, math.cos(k * PI / 20) * R * r_, 0) for k in range(41)], 0.07, 5, False).ry(tilt)
    p.add(lit(ringq, c, 0.85))
    for a in (30, 160, 275):
        v = Vector((math.sin(math.radians(a)) * R * r_, math.cos(math.radians(a)) * R * r_, 0))
        t = math.radians(tilt)
        v = Vector((v.x * math.cos(t), v.y, -v.x * math.sin(t)))
        p.add(lit(ball(0.24, 10, 7).at(*v), WHITE, 1.0)).glow(tuple(v), c, 1.1)
p.light((0, -3.8, 0), CY, 4.0)

# --- 画面とまどの回廊 -------------------------------------------------------------

def frame_ui(p, x, y, z, w, h, hue, body="#1a2f8a", emit=0.35, back=False):
    """まど。上に色の帯と 3 つの丸。(x, z) は左右の真ん中と下"""
    p.add(box(w, 0.16, h, 0.04).at(x, y, z).mat("plain", hue, 0.4, 0, 0.55), pan(w - 0.18, h - 0.72, body, emit).at(x, y - 0.085, z + 0.09))
    for k in range(3):
        p.add(lit(disc(0.12, 10), (WHITE, GOLD, INK)[k], 0.9 if k < 2 else 0).at(x + w / 2 - 0.3 - k * 0.36, y - 0.09, z + h - 0.32))
    p.add(pan(w * 0.34, 0.14, WHITE, 0.8).at(x - w / 2 + w * 0.17 + 0.25, y - 0.09, z + h - 0.38))


def button(p, x, y, z, w, h, label, hue):
    p.add(box(w, 0.16, h, 0.07, 2).at(x, y, z).mat("plain", hue, 0.35, 0, 0.6), text(label, h * 0.62, 0.05, WHITE, 1.0).at(x, y - 0.10, z + h * 0.16))


def key(w, d, h, t=0.07):
    """上がすぼまったキー。底はない"""
    a, b = w / 2, d / 2
    v = [(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0), (-a + t, -b + t, h), (a - t, -b + t, h), (a - t, b - t, h), (-a + t, b - t, h)]
    return Part(v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])


def monitor(name, kind, h, hue, hue2, shell):
    """大きなモニター。下はかたむいたキーボード"""
    p = Prop(name, ao=1.6, fine=5.0)
    w, z0 = 9.8, 3.0
    p.add(box(9.9, 6.8, 2.3, 0.1).at(0, 4.6, 0).mat("plain", NAVY, 0.45, 0.2), box(10, 7.6, 0.3, 0.05).at(0, 4.0, 0).mat("plain", STEEL, 0.4, 0.3))
    tilt = lambda q: q.rx(34).at(0, 0.1, 0.35)
    p.add(tilt(box(9.7, 2.6, 0.3).at(0, 1.3, 0)).mat("plain", shell, 0.4, 0.1))
    r = random.Random(len(kind) * 7)
    for j in range(4):  # キー
        x = -4.6
        while x < 4.55:
            k = min(4.6 - x, r.choice((0.62, 0.62, 0.62, 1.0)) if j else r.choice((0.62, 2.4)))
            c = r.choice(("#e8ecff", "#e8ecff", "#cfd6ff", hue, hue2))
            p.add(tilt(key(k - 0.08, 0.53, 0.22).at(x + k / 2, 0.42 + j * 0.6, 0.29)).mat("plain", c, 0.4, 0, 0.35 if c in (hue, hue2) else 0.14))
            x += k
    p.add(box(2.4, 1.6, 1.2).at(0, 3.4, 2.1).mat("plain", STEEL, 0.4, 0.3), box(w, 1.2, h, 0.18, 2).at(0, 2.6, z0).mat("plain", shell, 0.35, 0.1), box(w - 1.4, 1.6, h - 1.6, 0.1).at(0, 3.6, z0 + 0.8).mat("plain", NAVY, 0.45, 0.2))
    y = 1.985
    p.add(pan(w - 0.6, h - 1.0, "#152a80", 0.5, 0.12).at(0, y, z0 + 0.66), lit(box(w + 0.04, 1.24, 0.09).at(0, 2.6, z0 + h - 0.3), hue, 0.9))
    power(p, w / 2 - 0.6, y - 0.03, z0 + 0.34, 0.17, hue, 1.0)
    p.add(pan(1.1, 0.1, hue2, 0.9).at(-w / 2 + 1.0, y - 0.01, z0 + 0.3))
    y -= 0.12
    b, H = z0 + 0.95, h - 1.6
    if kind == "hello":
        frame_ui(p, -0.4, y, b, 7.4, H, hue, "#fff4ff", 0.5)
        p.add(text("HELLO", 1.5, 0.12, "#7a3cff", 0.45).at(-0.4, y - 0.18, b + 0.55))
        p.add(*[q.at(-0.4, y - 0.18, b + 2.3) for q in pixels(SMILE, {"X": GOLD, "#": "#3a2470"}, min(0.24, (H - 3.4) / 10), 0.16, 0.5)])
        frame_ui(p, 3.3, y - 0.35, b + H * 0.42, 2.5, 1.9, hue2, "#22348c")
        button(p, 3.3, y - 0.48, b + H * 0.42 + 0.3, 1.5, 0.75, "OK", PK)
    elif kind == "load":
        frame_ui(p, 0, y, b, 8.2, H, hue, "#161f66", 0.5)
        p.add(text("LOADING", 1.05, 0.12, WHITE, 0.95).at(0, y - 0.18, b + 2.05), box(6.6, 0.16, 0.95, 0.06).at(0, y - 0.12, b + 0.75).mat("plain", WHITE, 0.4, 0, 0.5), box(6.4, 0.2, 0.75).at(0, y - 0.12, b + 0.85).mat("plain", INK, 0.4))
        for k in range(8):
            p.add(lit(box(0.62, 0.24, 0.6).at(-2.78 + k * 0.72, y - 0.14, b + 0.92), LM if k < 6 else CY, 0.85))
        for k in range(8):  # くるくる回る印
            a = k * PI / 4
            p.add(lit(ball(0.10 + 0.022 * k, 8, 6), CY, 0.25 + 0.09 * k).at(math.sin(a) * 0.8, y - 0.16, b + 4.3 + math.cos(a) * 0.8))
    elif kind == "code":
        frame_ui(p, -0.3, y, b, 8.4, H, hue, "#141a52", 0.45)
        p.add(text("</>", 1.5, 0.12, CY, 0.95).at(1.9, y - 0.18, b + 0.8))
        rr = random.Random(4)
        for j in range(int((H - 1.2) / 0.52)):
            x = -4.1 + 0.45 * rr.choice((0, 1, 1, 2))
            for _ in range(rr.choice((1, 2, 3))):
                k = rr.uniform(0.6, 1.7)
                if x + k > (0.2 if j < 5 else 3.4):
                    break
                p.add(pan(k, 0.24, rr.choice((PK, LM, CY, WHITE, GOLD, VI)), 0.8).at(x + k / 2, y - 0.1, b + H - 1.25 - (int((H - 1.2) / 0.52) - 1 - j) * 0.52))
                x += k + 0.2
    else:  # お絵かき
        frame_ui(p, 0.2, y, b, 8.2, H, hue, "#bfefff", 0.55)
        for k, c in enumerate((PK, GOLD, LM, CY, VI)):
            p.add(box(0.6, 0.14, 0.6, 0.05).at(-3.35, y - 0.12, b + 0.4 + k * 0.74).mat("plain", c, 0.4, 0, 0.6))
        land = ["............oo......", "....WWW.....oo......", "..WWWWWWW...........", "....................", ".....G.......G......", "....GGG.....GGG.....", "...GGGGG...GGGGG....", "GGGGGGGGGGGGGGGGGGGG", "gggggggggggggggggggg"]
        s = min(0.33, (H - 1.2) / 9)
        p.add(*[q.at(0.75, y - 0.1, b + 0.3) for q in pixels(land, {"o": GOLD, "W": WHITE, "G": "#4fd85a", "g": "#2fa04a"}, s, 0.1, 0.5)])
    p.light((-2.6, 0.2, 4.4), hue, 3.4).light((2.6, 0.2, 4.4), hue2, 3.4)
    return p


monitor("cy_screen1", "hello", 8.2, PK, CY, "#e6e9ff")
monitor("cy_screen2", "load", 7.6, CY, VI, "#5b69c4")
monitor("cy_screen3", "code", 9.4, VI, PK, "#46529e")
monitor("cy_screen4", "paint", 7.0, LM, CY, "#e6e9ff")

# かさなった まど。空にうかぶ
p = Prop("cy_windows", ao=1.0, ground=False)
frame_ui(p, -1.0, 0.8, 0.4, 4.4, 3.2, VI, "#241a70")
for k in range(4):
    p.add(pan(2.8 - 0.5 * (k % 2), 0.2, (CY, WHITE)[k % 2], 0.7).at(-1.2 - 0.25 * (k % 2), 0.68, 0.9 + k * 0.42))
frame_ui(p, 1.2, 0, 1.5, 3.8, 2.8, CY, "#123a8c")
p.add(*[q.at(1.2, -0.15, 1.8) for q in pixels(HEART, {"X": PK, "o": WHITE}, 0.2, 0.12, 0.7)])
frame_ui(p, 0.6, -0.7, 0.0, 2.6, 1.7, PK, "#fff0fa", 0.5)
button(p, 0.6, -0.84, 0.25, 1.4, 0.66, "OK", VI)

# 道をまたぐ、まどのわく。上の帯の下の端が 6.0 m
p = Prop("cy_frame", ao=1.2, fine=4.0)
for s in (-1, 1):
    p.add(box(0.5, 0.5, 6.4, 0.06).at(s * 5.1, 0, 0).mat("plain", PK, 0.35, 0, 0.5), box(0.95, 0.95, 0.55, 0.06).at(s * 5.1, 0, 0).mat("plain", STEEL, 0.4, 0.3), lit(box(0.14, 0.54, 5.2).at(s * 5.1, 0, 0.8), WHITE, 0.8))
p.add(box(10.7, 0.5, 1.7, 0.1).at(0, 0, 6.0).mat("plain", PK, 0.35, 0, 0.5), lit(box(10.74, 0.54, 0.1).at(0, 0, 6.08), WHITE, 0.9))
for s in (1, -1):
    q = [text("HELLO", 1.0, 0.08, WHITE, 1.0).at(-2.2, -0.28, 6.38)]
    for k, (c, t) in enumerate(((WHITE, "×"), (GOLD, "□"), (CY, "–"))):
        q += [box(0.95, 0.12, 0.95, 0.06).at(4.55 - k * 1.15, -0.28, 6.4).mat("plain", c, 0.4, 0, 0.55)]
    q += [box(0.6, 0.06, 0.13).ry(45 * e).at(4.55 - e * 0.046, -0.37, 6.83).mat("plain", "#6a1a78", 0.4) for e in (-1, 1)]
    q += [box(0.5, 0.06, 0.1).at(3.4, -0.37, z).mat("plain", "#6a1a78", 0.4) for z in (6.62, 7.04)] + [box(0.1, 0.06, 0.5).at(3.4 + e * 0.2, -0.37, 6.63).mat("plain", "#6a1a78", 0.4) for e in (-1, 1)]
    q += [box(0.5, 0.06, 0.12).at(2.25, -0.37, 6.68).mat("plain", "#6a1a78", 0.4)]
    p.add(*[e.rz(0 if s > 0 else 180) for e in q])
p.light((0, -1, 5.6), PK, 3.2)

# キーの階段
p = Prop("cy_stairs", ao=1.0, fine=2.0)
for k, t in enumerate("ASDFG"):
    h = 0.55 + k * 0.62
    c = ("#f2f4ff", CY, "#f2f4ff", PK, "#f2f4ff")[k]
    x = -2.7 + k * 1.35
    p.add(box(1.2, 1.3, h).at(x, 0, 0).mat("plain", NAVY, 0.45, 0.2))
    p.add(lathe([(0.87, 0), (0.85, 0.1), (0.72, 0.42), (0.66, 0.46)], 4, True).rz(45).at(x, 0, h).mat("plain", c, 0.4, 0, 0.35 if c in NEON else 0.16), lit(box(1.24, 1.34, 0.07).at(x, 0, h - 0.06), (CY, VI)[k % 2], 0.9))
    p.add(text(t, 0.46, 0.03, "#3a2a90", 0.1).rx(-90).at(x, -0.2, h + 0.475), text(t, 0.44, 0.04, WHITE, 0.9).at(x, -0.66, max(0.06, h - 0.62)))

# ドットの木としげみ、ハート、やじるし
for i, (leaf, leaf2) in enumerate((("#2fe0a0", "#9cff5a"), ("#ff6fc8", "#ffb8ec"))):
    p = Prop(f"cy_tree{i + 1}", ao=1.4, ao_power=0.8)
    r = random.Random(8 + i)
    p.add(box(0.44, 0.44, 2.2).mat("plain", "#8a5ad0", 0.6, 0, 0.1), box(1.5, 1.5, 0.3, 0.04).mat("plain", STEEL, 0.4, 0.2), lit(box(1.54, 1.54, 0.07).at(0, 0, 0.16), leaf, 0.8))
    for z, n in ((1.8, 3), (2.4, 5), (3.0, 5), (3.6, 3), (4.2, 1)):
        for a in range(n):
            for b in range(n):
                u, v = a - (n - 1) / 2, b - (n - 1) / 2
                edge = max(abs(u), abs(v)) == (n - 1) / 2
                if not edge or (n > 1 and abs(u) == abs(v) and r.random() < 0.75) or (n == 5 and r.random() < 0.08):
                    continue
                c = leaf2 if r.random() < 0.28 else leaf
                p.add(box(0.6, 0.6, 0.6).at(u * 0.6, v * 0.6, z).mat("plain", tuple(q * r.uniform(0.75, 1.05) for q in srgb(c)), 0.55, 0, 0.22))
    for x, y, z in ((-0.95, -1.35, 3.1), (0.6, -1.4, 2.6), (0.2, -1.0, 4.05)):
        p.add(lit(box(0.24, 0.24, 0.24).at(x, y, z), WHITE, 0.9))
p = Prop("cy_bush", ao=0.6)
r = random.Random(20)
p.add(box(3.0, 0.8, 0.3, 0.03).mat("plain", NAVY, 0.4, 0.3), lit(box(3.04, 0.84, 0.06).at(0, 0, 0.16), CY))
for k in range(9):
    for j in range(2):
        for z in range(r.choice((1, 2, 2))):
            p.add(box(0.32, 0.34, 0.32).at(-1.28 + k * 0.32, -0.17 + j * 0.34, 0.3 + z * 0.32).mat("plain", ("#2fe0a0", "#4ff0a8", "#23bf94", PK)[r.choice((0, 0, 1, 2, 2, 3)) if z else r.choice((0, 2))], 0.55, 0, 0.2))
p = Prop("cy_heart", ao=0.6)
p.add(cyl(0.5, 0.3, 16, bevel=0.05).mat("plain", STEEL, 0.4, 0.3), lit(cyl(0.4, 0.05, 16).at(0, 0, 0.3), PK), *[q.at(0, 0, 1.0) for q in pixels(HEART, {"X": PK, "o": WHITE}, 0.2, 0.4, 0.55)])
p.glow((0, 0.3, 1.8), PK, 0.9).light((0, -0.5, 1.4), PK, 2.0)
CURSOR = [(0, 2.2), (0, 0.35), (0.42, 0.72), (0.72, 0.02), (1.06, 0.17), (0.77, 0.85), (1.32, 0.88)]
p = Prop("cy_cursor", ao=0.8)
grow = [(-0.14, 2.52), (-0.14, 0.04), (0.36, 0.44), (0.65, -0.18), (1.25, 0.09), (0.98, 0.72), (1.65, 0.77)]
p.add(upright(grow[::-1], 0.26).at(-0.6, 0.06, 0.95).mat("plain", "#7a3cff", 0.4, 0, 0.6), upright(CURSOR[::-1], 0.42, 0.03).at(-0.6, 0, 0.95).mat("plain", WHITE, 0.4, 0, 0.42))
p.add(cyl(0.6, 0.3, 16, bevel=0.05).mat("plain", STEEL, 0.4, 0.3), lit(cyl(0.5, 0.05, 16).at(0, 0, 0.3), CY))
p.glow((0, 0.3, 2.0), VI, 0.9)

# --- どの景色にもある物 -----------------------------------------------------------

p = Prop("cy_lamp", ao=0.8)  # 輪の街灯
p.add(lathe([(0.24, 0), (0.24, 0.3), (0.1, 0.45), (0.07, 5.6)], 8).mat("plain", "#6f7ed0", 0.35, 0.4), lit(cyl(0.25, 0.08, 12).at(0, 0, 0.34), CY), tube([(0, 0, 5.4), (0, -0.25, 5.95), (0, -0.9, 6.15)], 0.05, 6).mat("plain", "#6f7ed0", 0.35, 0.4))
p.add(lit(tube([(math.sin(k * PI / 9) * 0.55, -1.4 - math.cos(k * PI / 9) * 0.55, 6.15) for k in range(19)], 0.085, 6, False), "#cdf4ff", 1.0)).glow((0, -1.4, 6.1), CY, 0.95)
p.add(lit(box(0.05, 0.05, 2.6).at(0, -0.09, 1.2), PK, 0.9)).light((0, -1.4, 5.8), "#9fe4ff", 4.2)

p = Prop("cy_trace", ao=0, ground=False)  # 歩道を流れる光の線 (30 m ぶん)
for x, c, off in ((-0.32, CY, 0), (0, GOLD, 3), (0.32, PK, 6)):
    p.add(lit(box(0.07, 30, 0.02).at(x, -15, 0), c, 0.75))
    for k in range(4):
        y = -(2.2 + off + k * 7.5) % 30
        p.add(lit(cyl(0.17, 0.03, 10).at(x, -30 - y if y < -30 else -abs(y), 0), WHITE, 0.95))

p = Prop("cy_cubes", ao=0.7)  # 積んだデータの箱
for x, y, z, k, c in ((-0.62, 0.1, 0, 1.0, CY), (0.5, -0.1, 0, 0.9, PK), (-0.1, 0.05, 1.0, 0.8, VI)):
    p.add(box(k, k, k, 0.05).rz(8 * x).at(x, y, z).mat("plain", NAVY, 0.35, 0.2))
    for s in (-1, 1):
        for q in (-1, 1):
            p.add(lit(box(0.07, 0.07, k * 1.01).at(s * k / 2, q * k / 2, 0).rz(8 * x).at(x, y, z), c), lit(box(k, 0.07, 0.07).at(0, s * k / 2, (q + 1) / 2 * (k - 0.06)).rz(8 * x).at(x, y, z), c), lit(box(0.07, k, 0.07).at(s * k / 2, 0, (q + 1) / 2 * (k - 0.06)).rz(8 * x).at(x, y, z), c))
    p.add(text("01"[int(x > 0)], k * 0.55, 0.03, WHITE, 0.95).at(0, -k / 2 - 0.02, k * 0.2).rz(8 * x).at(x, y, z))
p.light((0, -0.6, 0.8), CY, 1.8)

p = Prop("cy_sign", ao=0.7)  # うかぶ案内
p.add(cyl(0.42, 0.35, 14, bevel=0.05).mat("plain", STEEL, 0.4, 0.3), lit(cyl(0.34, 0.05, 14).at(0, 0, 0.35), CY), box(0.1, 0.1, 1.1).at(0, 0, 0.35).mat("plain", "#6f7ed0", 0.35, 0.4))
frame_ui(p, 0, 0, 1.4, 1.9, 1.5, CY, "#152a80", 0.5)
p.add(text("</>", 0.56, 0.05, LM, 1.0).at(0, -0.12, 1.55))

# 境目の門: 光る輪の入口と、電源ボタンの印
p = Prop("gate_cyber", ao=1.4, fine=2.0)
C, RR = 1.3, 6.1
for s in (-1, 1):
    p.add(box(1.7, 1.7, 0.9, 0.1).at(s * 5.95, 0, 0).mat("plain", STEEL, 0.4, 0.3), lit(box(1.74, 1.74, 0.1).at(s * 5.95, 0, 0.55), CY), box(1.2, 1.2, 0.8, 0.08).at(s * 5.95, 0, 0.85).mat("plain", NAVY, 0.4, 0.3))
    p.light((s * 5.4, -1.2, 2.2), CY if s < 0 else PK, 3.6)
band = [(math.sin(math.radians(a)), math.cos(math.radians(a))) for a in range(-90, 91, 6)]
p.add(tube([(x * RR, 0, C + z * RR) for x, z in band], 0.46, 8).mat("plain", NAVY, 0.35, 0.3))
for y in (-0.42, 0.42):
    p.add(lit(tube([(x * (RR - 0.22), y, C + z * (RR - 0.22)) for x, z in band[:16]], 0.1, 6), CY, 1.0), lit(tube([(x * (RR - 0.22), y, C + z * (RR - 0.22)) for x, z in band[15:]], 0.1, 6), PK, 1.0))
p.add(lit(tube([(x * (RR + 0.8), 0, C + z * (RR + 0.8)) for x, z in band[1:-1]], 0.07, 6), VI, 0.9))
for k in range(1, 12):  # 輪のまわりの目もり
    a = math.radians(-90 + k * 15)
    if k != 6:
        p.add(lit(box(0.16, 0.5, 0.5).at(0, 0, RR + 0.55).ry(math.degrees(a)).at(0, 0, C), (CY, PK)[k > 6], 0.8))
Z = C + RR + 0.75
p.add(cyl(1.5, 0.7, 30, bevel=0.1).at(0, 0, -0.35).rx(90).at(0, 0, Z).mat("plain", INK, 0.35, 0.2))
for s in (0, 180):
    p.add(*[q.rz(s).at(0, 0, Z) for q in (lit(arc(1.36, 0.09, 0, 360, 32, 6), VI, 1.0).at(0, -0.36, 0), lit(arc(0.78, 0.13, 34, 326, 26, 8), WHITE, 1.0).at(0, -0.42, 0), lit(box(0.26, 0.2, 0.86, 0.08, 2).at(0, -0.42, 0.18), WHITE, 1.0))])
p.glow((0, -0.7, Z), CY, 2.6)
p = Prop("cyber_sill", ao=0.2, ground=False)
for k in range(8):
    p.add(box(0.96, 0.62, 0.30).at(k - 3.5, 0, -0.27).mat("plain", "#46529e", 0.4, 0.3), lit(box(0.8, 0.16, 0.02).at(k - 3.5, 0, 0.025), CY if k < 4 else PK, 0.95))

# --- 障害物 ---------------------------------------------------------------------

# とびこえる: 上やじるしのキーボード
p = Prop("cyber_low", ao=0.45)
p.add(box(1.9, 0.86, 0.3, 0.07, 2).mat("plain", "#3a469c", 0.4, 0.2), lit(box(1.92, 0.88, 0.06).at(0, 0, 0.2), PK, 1.0))
for k in range(3):
    x = (k - 1) * 0.61
    c, ink = (("#f6f7ff", "#6a3cff"), ("#ffcf3a", "#5a2a00"), ("#f6f7ff", "#6a3cff"))[k]
    p.add(lit(box(0.5, 0.62, 0.08).at(x, 0, 0.29), CY, 1.0))
    p.add(lathe([(0.395, 0), (0.40, 0.08), (0.335, 0.52), (0.30, 0.57)], 4).rz(45).scale(1, 1.18, 1).at(x, 0, 0.37).mat("plain", c, 0.35, 0, 0.30))
    a = upright([(-0.055, 0), (0.055, 0), (0.055, 0.15), (0.15, 0.15), (0, 0.33), (-0.15, 0.15), (-0.055, 0.15)], 0.03)
    p.add(a.copy().scale(1.15).rx(-9).at(x, -0.342, 0.42).mat("plain", ink, 0.4), a.scale(1.15).rx(-90).at(x, -0.17, 0.945).mat("plain", ink, 0.4))
p.glow((0, -0.4, 0.3), PK, 0.5)

# くぐる: レーザーの横棒の門
p = Prop("cyber_bar", ao=0.5)
for s in (-1, 1):
    p.add(box(0.2, 0.36, 3.3, 0.04).at(s * 1.06, 0.03, 0).mat("plain", "#dfe4ff", 0.35, 0.2, 0.1), box(0.34, 0.5, 0.2, 0.04).at(s * 1.06, 0.03, 0).mat("plain", "#46529e", 0.4, 0.3))
    for k in range(4):
        p.add(cyl(0.085, 0.1, 12).ry(-90 * s).at(s * 0.97, 0, 1.55 + k * 0.4).mat("plain", "#3a469c", 0.3, 0.3))
for k in range(4):  # 赤い光の棒
    p.add(lit(cyl(0.05, 1.9, 8).ry(90).at(-0.95, 0, 1.55 + k * 0.4), "#ff2a4a", 1.0))
    p.add(lit(cyl(0.022, 1.9, 6).ry(90).at(-0.95, -0.045, 1.55 + k * 0.4), "#ffe0e4", 1.0))
    for x in (-0.6, 0, 0.6):
        p.glow((x, -0.05, 1.55 + k * 0.4), "#ff2a4a", 0.42)
p.add(box(2.3, 0.4, 0.42, 0.06).at(0, 0.02, 2.98).mat("plain", "#3a2a80", 0.35, 0.2))
for x in (-0.62, 0, 0.62):  # 下をさす やじるし
    p.add(lit(upright([(-0.17, 0.26), (0, 0.06), (0.17, 0.26), (0.17, 0.36), (0, 0.17), (-0.17, 0.36)], 0.04).at(x, -0.2, 2.98), "#ffd23a", 1.0))
for k in range(8):  # くぐる高さが分かる、黄色と黒のふち
    p.add(box(0.275, 0.2, 0.3).at(-0.9625 + k * 0.275, -0.02, 0.87).mat("plain", ("#ffc414", "#17150f")[k % 2], 0.4, 0, 0.35 if k % 2 == 0 else 0))
p.add(lit(box(2.2, 0.06, 0.04).at(0, -0.13, 0.86), "#ffe27a", 0.9))

# よける: 鍵のかかったサーバーラック
p = Prop("cyber_wall", ao=0.9, fine=1.2)
p.add(box(1.9, 3.05, 3.45, 0.06).at(0, 0.03, 0.12).mat("plain", "#4a3aa8", 0.4, 0.2), box(2.0, 3.2, 0.24, 0.04).mat("plain", "#8d9af0", 0.4, 0.3), box(2.0, 3.2, 0.2, 0.04).at(0, 0, 3.4).mat("plain", "#8d9af0", 0.4, 0.3))
for s in (-1, 1):
    p.add(box(0.16, 0.16, 3.2).at(s * 0.92, -1.52, 0.22).mat("plain", "#8d9af0", 0.35, 0.3), pan(0.06, 3.0, PK, 1.0).at(s * 0.92, -1.61, 0.3))
    for k in range(5):
        p.add(box(0.05, 2.5, 0.42, 0.01).at(s * 0.955, 0, 0.42 + k * 0.6).mat("plain", "#5d4cc4", 0.4, 0.2), pan(2.2, 0.06, (CY, PK)[k % 2], 0.8).rz(90 * s).at(s * 0.985, 0, 0.6 + k * 0.6))
r = random.Random(3)
for j, z in enumerate((0.3, 0.68, 2.72, 3.06)):
    p.add(box(1.62, 0.1, 0.32, 0.02).at(0, -1.52, z).mat("plain", "#2a2470", 0.4, 0.2))
    for k in range(6):
        p.add(pan(0.13, 0.1, r.choice((LM, CY, GOLD, WHITE)), 1.0).at(-0.65 + k * 0.17, -1.575, z + 0.11))
    p.add(pan(0.42, 0.05, "#8d9af0", 0.3).at(0.5, -1.575, z + 0.18), pan(0.42, 0.05, "#8d9af0", 0.3).at(0.5, -1.575, z + 0.08))
p.add(box(1.62, 0.12, 1.58, 0.05).at(0, -1.5, 1.07).mat("plain", "#ff3d78", 0.35, 0, 0.5), box(1.44, 0.03, 1.40, 0.01).at(0, -1.565, 1.16).mat("plain", "#3a1460", 0.4, 0, 0.1))
p.add(box(0.78, 0.12, 0.62, 0.06, 2).at(0, -1.61, 1.3).mat("plain", "#ffd23a", 0.35, 0.1, 0.55), arc(0.25, 0.065, -90, 90, 12, 8).at(0, -1.61, 2.05).mat("plain", WHITE, 0.3, 0.2, 0.5))
for s in (-1, 1):
    p.add(cyl(0.065, 0.2, 8).at(s * 0.25, -1.61, 1.87).mat("plain", WHITE, 0.3, 0.2, 0.5))
p.add(disc(0.1, 14).at(0, -1.675, 1.68).mat("plain", "#3a1460", 0.5), pan(0.09, 0.24, "#3a1460", 0).at(0, -1.675, 1.4))
p.glow((0, -1.7, 1.7), "#ff5a90", 0.9)

# 走ってくる、機械の大きなマウス
p = Prop("cyber_mover", ao=0.5)


def hump(u, v):
    """マウスの背中。u = 左右、v = 前 (-Y) → 後ろ"""
    a = (u - 0.5) * PI
    y = -math.cos(v * PI) * 0.95
    w = 0.80 * (max(0.0, 1 - (abs(y) / 0.95) ** 3.0)) ** 0.42
    top = 0.26 + 0.98 * max(0.0, 1 - ((y - 0.18) / (0.80 if y > 0.18 else 1.16)) ** 2) ** 0.5
    k = math.copysign(abs(math.sin(a)) ** 0.75, a)
    return Vector((k * w, y, 0.26 + (top - 0.26) * max(0, math.cos(a)) ** 0.6))


shell_ = fit_normals(sheet(hump, 18, 20), (0, 0, 1))
shell_.sharp = 180
p.add(shell_.mat("plain", (1, 1, 1), 0.22, 0, 0.16).grade(lambda v: srgb("#ffb31a") if v.y < -0.12 else srgb("#fff3dc")))
tree = BVHTree.FromPolygons(shell_.v, shell_.f)
drop = lambda x, y: tree.ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)))[0]
for pts, c, t, e in (([(0, -0.92 + 0.0333 * k) for k in range(25)], "#5a2a00", 0.024, 0), ([(-0.785 * math.cos(k * PI / 32), -0.12) for k in range(33)], "#5a2a00", 0.022, 0)):
    q = [drop(x, y) for x, y in pts]
    p.add(tube([v + Vector((0, 0, 0.004)) for v in q if v], t, 6).mat("plain", c, 0.4, 0, e))
c = drop(0, -0.5)
p.add(cyl(0.2, 0.17, 18, bevel=0.03).ry(90).at(-0.085, c.y, c.z - 0.02).mat("plain", "#4a3aa8", 0.35, 0.1, 0.1), lit(cyl(0.206, 0.05, 18).ry(90).at(-0.025, c.y, c.z - 0.02), CY, 1.0))
rim = [hump(1, i / 20) for i in range(21)] + [hump(0, 1 - i / 20) for i in range(1, 20)]
low = lambda k, z, h, col, e: slab([(v.x * k * 1.03, v.y * k * 1.03) for v in rim], h).at(0, 0, z).mat("plain", col, 0.35, 0.1, e)
p.add(low(1.0, 0.16, 0.13, "#4a3aa8", 0.05), low(1.015, 0.20, 0.045, PK, 1.0), low(0.86, 0.02, 0.15, "#1a1440", 0))
for s in (-1, 1):  # 目のような前の明かり
    o = Vector((s * 0.42, -0.82, 0.47))
    p.add(ball(0.17, 16, 11).scale(1, 0.6, 1).at(*o).mat("plain", "#4a3aa8", 0.35, 0.1), lathe([(0.13, 0), (0.09, 0.05), (0, 0.075)], 16, False).rx(90).at(o.x, o.y - 0.085, o.z).mat("plain", "#eafcff", 0.1, 0, 1.0))
    p.glow((o.x, o.y - 0.2, o.z), "#c0f4ff", 0.46)
tail = [(0, 0.86, 0.5), (0, 1.02, 0.72), (0.05, 1.04, 1.0), (0.2, 0.98, 1.22), (0.42, 0.95, 1.3)]
p.add(tube([v for v in tail], 0.045, 7).mat("plain", "#6a5cd8", 0.4), lit(box(0.24, 0.14, 0.13, 0.03).at(0.5, 0.95, 1.235), LM, 0.8))


# ===== 2 つ目の町なみ ===========================================================
CREAMY, DARK, SLATE, RED_ = "#eef0ff", "#161c4c", "#39459c", "#ff3a5c"


def edge(p, w, d, z, c, e=0.9, t=0.1, y=None):
    """箱のまわりをひと回りする、光の帯。y = 前の面"""
    p.add(lit(box(w + 0.06, d + 0.06, t).at(0, (y or 0) + d / 2, z), c, e))


def plinth(p, w=10, d=8, c=STEEL):
    p.add(box(w, d, 0.4, 0.05).at(0, d / 2, 0).mat("plain", c, 0.5, 0.2))


def side_lines(p, w, d, h, hue, hue2, y0=0.0):
    """横の面の、たての光とまど"""
    for s in (-1, 1):
        p.add(pan(0.12, h - 1.6, hue, 0.8).rz(90 * s).at(s * (w / 2 + 0.012), y0 + 0.7, 0.9), pan(0.12, h - 1.6, hue2, 0.8).rz(90 * s).at(s * (w / 2 + 0.012), y0 + d - 0.7, 0.9))
        for k in range(int((h - 2.4) / 1.7)):
            p.add(pan(d * 0.52, 0.5, (hue, hue2, "#2a3478", "#2a3478")[(k * 3 + (s > 0)) % 4], 0.5).rz(90 * s).at(s * (w / 2 + 0.012), y0 + d / 2, 1.7 + k * 1.7))


# --- サーバー街: 丸いデータの炉と、大きなテープの機械 ----------------------------------------
p = Prop("cy_core", ao=1.6, fine=0)
plinth(p)
p.add(cyl(4.3, 1.5, 28, bevel=0.12).at(0, 4.4, 0.3).mat("plain", NAVY, 0.4, 0.3), cyl(2.5, 12.2, 24).at(0, 4.4, 1.6).mat("plain", "#2446c8", 0.25, 0.1, 0.32))
for k in range(12):
    a = k * PI / 6
    x, y = math.sin(a) * 3.55, 4.4 - math.cos(a) * 3.55
    p.add(box(0.42, 0.42, 12.0, 0.05).rz(math.degrees(a)).at(x, y, 1.7).mat("plain", STEEL, 0.35, 0.4))
    p.add(lit(box(0.1, 0.06, 11.0).at(0, -0.24, 0).rz(math.degrees(a)).at(x, y, 2.2), (CY, PK)[k % 2]))
for z in (4.4, 7.4, 10.4):
    p.add(lathe([(3.3, 0), (4.0, 0.1), (4.0, 0.42), (3.3, 0.52)], 28, False).at(0, 4.4, z).mat("plain", NAVY, 0.35, 0.3), lit(lathe([(4.03, 0.18), (4.03, 0.34)], 28, False).at(0, 4.4, z), CY))
r = random.Random(71)
for k in range(46):  # 炉の中をのぼる、データのつぶ
    a = r.uniform(-1.6, 1.6)
    a_, z_ = math.degrees(a), r.uniform(2.0, 12.6)
    p.add(pan(0.34, r.choice((0.2, 0.2, 0.5, 0.9)), r.choice((CY, CY, WHITE, PK, LM)), 0.95).at(0, -2.54, 0).rz(a_).at(0, 4.4, z_))
p.add(cyl(4.1, 0.9, 28, bevel=0.15).at(0, 4.4, 13.6).mat("plain", NAVY, 0.4, 0.3), lit(cyl(4.14, 0.12, 28).at(0, 4.4, 13.95), PK), lathe([(3.2, 14.5), (2.6, 15.5), (1.2, 16.2), (0, 16.4)], 20, False).at(0, 4.4, 0).mat("plain", STEEL, 0.35, 0.3), cyl(0.1, 3.2, 6).at(0, 4.4, 16.3).mat("plain", STEEL, 0.4, 0.3), lit(ball(0.34, 9, 7).at(0, 4.4, 19.6), PK, 1.0))
p.glow((0, 4.4, 19.6), PK, 1.8)
p.add(box(4.2, 0.5, 1.3, 0.08).at(0, 0.02, 0.3).mat("plain", INK, 0.4), text("CORE", 0.85, 0.06, CY, 1.0).at(0, -0.27, 0.5))
p.light((-2.8, -0.6, 2.4), CY, 3.0).light((2.8, -0.6, 2.4), PK, 3.0)

p = Prop("cy_tape", ao=1.6, fine=0)  # 昔の計算機。大きなテープの輪が 2 つ
W, D, H = 9.6, 7.0, 11.6
plinth(p)
p.add(box(W, D, H, 0.18, 2).at(0, D / 2 + 0.3, 0.3).mat("plain", "#c9d2f8", 0.35, 0.1), box(W - 0.9, 0.2, 5.4, 0.08).at(0, 0.26, 5.6).mat("plain", DARK, 0.35, 0.1))
for x, hue in ((-2.15, CY), (2.15, PK)):
    z = 8.7
    p.add(lit(arc(1.95, 0.09, 0, 360, 30, 5), hue).at(x, 0.12, z), cyl(1.86, 0.2, 28).rx(90).at(x, 0.2, z).mat("plain", "#6f7ed8", 0.3, 0.3), cyl(1.35, 0.24, 24).rx(90).at(x, 0.18, z).mat("plain", "#3b2a86", 0.4), cyl(0.62, 0.34, 18).rx(90).at(x, 0.2, z).mat("plain", CREAMY, 0.35, 0.1))
    for k in range(3):
        a = k * 2 * PI / 3 + 0.4 * (x > 0)
        p.add(cyl(0.3, 0.02, 12).rx(90).at(x + math.sin(a) * 1.6, -0.02, z + math.cos(a) * 1.6 * 0.98).mat("plain", DARK, 0.4), lit(disc(0.13, 10).at(x + math.sin(a) * 0.36, -0.16, z + math.cos(a) * 0.36), hue))
p.add(tube([(-4.0, 0.08, 8.4), (-3.3, 0.02, 6.3), (-0.6, 0.0, 6.0), (0.6, 0.0, 6.0), (3.3, 0.02, 6.3), (4.0, 0.08, 8.4)], 0.07, 5).mat("plain", GOLD, 0.35, 0, 0.5), box(1.3, 0.35, 0.7, 0.05).at(0, 0.1, 5.75).mat("plain", STEEL, 0.35, 0.3))
r = random.Random(72)
for j in range(4):  # 点滅するランプの板
    for k in range(14):
        p.add(pan(0.3, 0.24, r.choice((RED_, GOLD, LM, CY, "#4a55a8", "#4a55a8")), 0.9).at(-3.9 + k * 0.6, 0.28, 3.7 + j * 0.42))
p.add(box(8.4, 1.1, 0.9, 0.1).at(0, -0.05, 1.7).mat("plain", "#8f9cf0", 0.35, 0.1), box(8.2, 0.08, 0.5).at(0, -0.62, 1.86).mat("plain", DARK, 0.4))
for k in range(9):
    p.add(box(0.5, 0.2, 0.3, 0.05).at(-3.5 + k * 0.875, -0.66, 1.96).mat("plain", (PK, GOLD, CY)[k % 3], 0.35, 0, 0.5))
p.add(box(W + 0.3, D + 0.3, 0.5, 0.08).at(0, D / 2 + 0.3, H + 0.3).mat("plain", "#6f7ed8", 0.35, 0.2))
edge(p, W, D, H - 0.2, CY, y=0.3)
side_lines(p, W, D, H, PK, CY, 0.3)
p.add(box(5.0, 0.3, 1.5, 0.08).at(0, 0.7, H + 0.8).mat("plain", INK, 0.4), text("TAPE", 1.05, 0.08, GOLD, 1.0).at(0, 0.5, H + 1.02))
p.light((-2.6, -1.0, 3.4), CY, 3.0).light((2.6, -1.0, 3.4), GOLD, 3.0)

# --- レトロゲームの街 -------------------------------------------------------------
ALIEN = ["....XXX....", "..XXXXXXX..", ".XXWWWWWXX.", ".XXWWoWWXX.", ".XXWWWWWXX.", "..XXXXXXX..", ".X.X.X.X.X.", "X..X...X..X"]  # 一つ目の、まるいおばけ
CRABB = ["X..........X", "XX.XX..XX.XX", "XX.Xo..Xo.XX", ".XXXXXXXXXX.", "..XXXXXXXX..", ".XX.XXXX.XX.", "X...X..X...X"]
SHIP = [".....W.....", "....WWW....", "....WCW....", "..R.WWW.R..", "..WWWWWWW..", ".WWWWWWWWW.", ".WW.RRR.WW."]

p = Prop("cy_arcade", ao=1.8, fine=0)  # ビルの大きさの、ゲームの機械
W = 9.4
prof = [(0.4, 0.3), (0.4, 3.6), (-0.9, 4.2), (-0.9, 4.8), (1.6, 5.6), (2.3, 11.2), (0.2, 12.0), (0.2, 14.6), (7.6, 14.6), (7.6, 0.3)]
plinth(p)
p.add(slab(prof, W - 0.5).rx(90).rz(90).at(-(W - 0.5) / 2, 0, 0).mat("plain", "#5a34c8", 0.35, 0.1, 0.08))
for s in (-1, 1):  # 横の板と、ふちの光
    grow_ = [(a - 0.35 if a < 5 else a, b + (0.25 if b > 14 else 0)) for a, b in prof]
    p.add(slab(grow_, 0.34).rx(90).rz(90).at(s * (W / 2 - 0.17) - 0.17, 0, 0).mat("plain", "#ff4fae", 0.35, 0.05, 0.22))
    p.add(lit(tube([(s * W / 2, a - 0.02, b) for a, b in grow_[:8]], 0.07, 5), CY))
scr = lambda q: q.rx(-7.1)
p.add(scr(pan(7.4, 5.3, "#0c1246", 0.35, 0.1)).at(0, 1.62, 5.75), scr(box(7.9, 0.25, 0.3).at(0, 0, 0)).at(0, 1.62, 5.5).mat("plain", DARK, 0.4))
for q in pixels(ALIEN, {"X": LM, "W": WHITE, "o": INK}, 0.2, 0.14, 0.8):
    p.add(scr(q.at(-1.9, -0.08, 3.1)).at(0, 1.62, 5.75))
for q in pixels(ALIEN, {"X": PK, "W": WHITE, "o": INK}, 0.2, 0.14, 0.8):
    p.add(scr(q.at(1.5, -0.08, 2.6)).at(0, 1.62, 5.75))
for q in pixels(SHIP, {"W": WHITE, "C": CY, "R": RED_}, 0.17, 0.14, 0.8):
    p.add(scr(q.at(0.2, -0.08, 0.3)).at(0, 1.62, 5.75))
for x, z, c in ((0.2, 1.75, GOLD), (0.2, 2.2, GOLD), (-2.9, 1.2, CY), (3.0, 4.3, CY), (-0.4, 4.6, WHITE), (2.7, 0.8, WHITE)):
    p.add(scr(lit(box(0.13, 0.12, 0.3).at(x, -0.08, z), c)).at(0, 1.62, 5.75))
p.add(box(8.3, 0.24, 1.9, 0.06).at(0, 0.12, 12.35).mat("plain", "#ffd23a", 0.35, 0, 0.6), text("GAME", 1.5, 0.1, "#7a1f9a", 0.3).at(0, -0.06, 12.5))
top = lambda x, y, z=0: (x, 0.35 - 1.25 + y * 0.98, 4.62 + y * 0.32 + z)
p.add(cyl(0.12, 1.1, 8).at(*top(-2.6, 0.75)).mat("plain", "#dfe6ff", 0.3, 0.5), ball(0.44, 14, 10).at(*top(-2.6, 0.75, 1.3)).mat("plain", RED_, 0.2, 0, 0.35), cyl(0.6, 0.12, 16).at(*top(-2.6, 0.75, -0.02)).mat("plain", DARK, 0.4))
for k, (x, y, c) in enumerate(((0.3, 0.6, GOLD), (1.4, 1.0, LM), (2.5, 1.1, CY), (0.7, 1.5, PK))):
    p.add(cyl(0.42, 0.26, 16, bevel=0.06).at(*top(x, y, -0.05)).mat("plain", c, 0.25, 0, 0.6))
p.add(box(2.6, 0.2, 2.0, 0.06).at(0, 0.32, 0.9).mat("plain", DARK, 0.4, 0.2))
for s in (-1, 1):
    p.add(lit(box(0.16, 0.12, 0.7).at(s * 0.55, 0.2, 1.7), GOLD), lit(box(0.7, 0.12, 0.1).at(s * 0.55, 0.2, 1.3), RED_))
p.light((0, -1.4, 5.0), LM, 3.4).light((-3, -1, 2), PK, 2.6).light((3, -1, 2), CY, 2.6)

p = Prop("cy_handheld", ao=1.6, fine=0)  # 立てて置いた、手のひらのゲーム機のビル
W, H = 8.4, 13.2
plinth(p)
p.add(box(W, 3.4, H, 0.5, 3).at(0, 2.2, 0.3).mat("plain", "#e9e4ff", 0.35, 0.05), box(W - 1.0, 0.12, 5.7, 0.1).at(0, 0.5, 6.9).mat("plain", "#4a52a4", 0.35, 0.1), pan(5.8, 4.7, "#ffb46a", 0.6, 0.12).at(0, 0.42, 7.4))
scene = ["....................", "........yyyy........", ".......yyyyyy.......", ".......yyyyyy.......", "..p...yyyyyyyy...p..", ".ppp..........pppp..", "pppppp..r..r.pppppp.", "ppppppp.rrrr.ppppppp", "bbbbbbbrrrrrrbbbbbbb", "bbwwbbbbrbbrbbbwwbbb", "bbbbbbbbbbbbbbbbbbbb"]  # 夕日の海と、カニ
p.add(*[q.at(0, 0.34, 7.6) for q in pixels(scene, {"w": "#d8f4ff", "y": "#fff0a0", "p": "#8a4ad0", "r": RED_, "b": "#2f6cf0"}, 0.28, 0.12, 0.5)])
p.add(box(0.75, 0.4, 2.3, 0.08).at(-2.3, 0.4, 2.5).mat("plain", DARK, 0.35, 0.1), box(2.3, 0.42, 0.75, 0.08).at(-2.3, 0.4, 3.27).mat("plain", DARK, 0.35, 0.1))
for x, z, c in ((1.3, 2.7, GOLD), (2.9, 2.7, CY), (2.1, 4.1, LM)):
    p.add(cyl(0.6, 0.42, 20, bevel=0.08).rx(90).at(x, 0.6, z).mat("plain", c, 0.25, 0, 0.45))
for k in range(7):
    p.add(lit(disc(0.13, 8).at(-1.5 + k * 0.5, 0.48, 1.25), (PK, VI)[k % 2], 0.7))
p.add(lit(disc(0.12, 10).at(-3.3, 0.42, 10.6), RED_), box(7.0, 5.0, 8).at(0, 6.2, 0).mat("plain", NAVY, 0.45, 0.2), box(1.6, 0.6, 0.5).at(2.0, 2.2, H + 0.2).mat("plain", "#8a90c8", 0.4))
edge(p, W, 3.4, H - 1.0, CY, 0.8, 0.09, 0.5)
p.light((0, -1.0, 7.4), "#ffb46a", 3.4).light((2, -0.8, 3), PK, 2.6)

p = Prop("cy_claw", ao=1.4, fine=0)  # 大きなクレーンの箱。中に、色の立方体と ハート
W, D = 9.2, 6.4
plinth(p)
p.add(box(W, D, 2.4, 0.1).at(0, D / 2 + 0.2, 0.3).mat("plain", "#ff6fc0", 0.35, 0, 0.25), box(W, D, 1.4, 0.1).at(0, D / 2 + 0.2, 8.4).mat("plain", "#7a4cf0", 0.35, 0, 0.25), pan(W - 0.3, 5.8, "#30389a", 0.32).at(0, D, 2.7), box(W - 0.4, D - 0.4, 0.1).at(0, D / 2 + 0.2, 2.7).mat("plain", "#8ff0ff", 0.4, 0, 0.45))
for sx in (-1, 1):
    for y in (0.35, D + 0.05):
        p.add(box(0.3, 0.3, 5.8).at(sx * (W / 2 - 0.15), y, 2.6).mat("plain", CREAMY, 0.35, 0, 0.2))
r = random.Random(73)
for k in range(26):
    s_, x, y = r.uniform(0.7, 1.05), r.uniform(-3.7, 3.7), r.uniform(1.0, D - 0.8)
    p.add(box(s_, s_, s_, 0.09).rz(r.uniform(0, 90)).ry(r.uniform(-25, 25)).at(x, y, 2.75 + (0.75 if k > 15 else 0)).mat("plain", r.choice((GOLD, CY, LM, PK, VI, "#ff8a4a")), 0.35, 0, 0.42))
p.add(*[q.rx(-20).at(-1.4, 1.1, 3.7) for q in pixels(HEART, {"X": RED_, "o": WHITE}, 0.2, 0.5, 0.55)])
p.add(cyl(0.09, 2.2, 7).at(1.2, 1.9, 6.2).mat("plain", "#dfe6ff", 0.3, 0.5), cyl(0.55, 0.4, 14, bevel=0.08).at(1.2, 1.9, 5.9).mat("plain", "#dfe6ff", 0.3, 0.4), box(W - 0.6, 0.24, 0.24).at(0, 1.9, 8.1).mat("plain", STEEL, 0.4, 0.3))
for k in range(3):
    a = k * 120
    p.add(tube([(0, 0.35, 0), (0, 0.85, -0.5), (0, 0.62, -1.15), (0, 0.25, -1.4)], 0.09, 5).rz(a + 20).at(1.2, 1.9, 5.95).mat("plain", "#dfe6ff", 0.3, 0.5))
for k in range(12):
    p.add(lit(ball(0.16, 7, 5).at(-4.1 + k * 0.745, 0.16, 8.55), (GOLD, WHITE)[k % 2], 1.0))
p.add(text("CATCH!", 0.9, 0.08, WHITE, 1.0).at(0, 0.1, 8.78), box(3.2, 0.3, 1.2, 0.08).at(2.4, 0.1, 0.8).mat("plain", DARK, 0.4), cyl(0.09, 0.6, 7).at(-2.6, -0.1, 2.5).mat("plain", "#dfe6ff", 0.3, 0.5), ball(0.28, 11, 8).at(-2.6, -0.1, 3.2).mat("plain", RED_, 0.2, 0, 0.35), box(2.2, 0.8, 0.25, 0.05).at(-2.4, 0.0, 2.35).mat("plain", DARK, 0.4), lit(cyl(0.26, 0.16, 12).at(-1.8, -0.1, 2.58), LM))
edge(p, W, D, 2.5, CY, y=0.2)
side_lines(p, W, D, 2.4, CY, PK, 0.2)
p.light((-2.4, -0.8, 4), PK, 3.2).light((2.4, -0.8, 4), CY, 3.2)

p = Prop("cy_coin", ao=0.7, fine=0)  # 台の上で光る、大きなコイン
p.add(cyl(0.85, 0.35, 20, bevel=0.06).mat("plain", STEEL, 0.4, 0.3), lit(cyl(0.7, 0.05, 20).at(0, 0, 0.35), GOLD), cyl(0.92, 0.24, 26, bevel=0.05).rx(90).at(0, 0.12, 1.75).mat("plain", GOLD, 0.22, 0.4, 0.42), arc(0.72, 0.05, 0, 360, 24, 4).at(0, -0.13, 1.75).mat("plain", "#fff0a8", 0.3, 0.2, 0.6), box(0.24, 0.1, 0.8, 0.03).at(0, -0.14, 1.35).mat("plain", "#fff0a8", 0.3, 0.2, 0.7))
p.glow((0, 0, 1.75), GOLD, 1.3)
for i, (art_, c, s_) in enumerate(((CRABB, "#ff7a4a", 0.2), (ALIEN, LM, 0.2))):  # 台の上のドット絵
    p = Prop(f"cy_pix{i + 1}", ao=0.6, fine=0)
    p.add(box(2.2, 0.9, 0.5, 0.06).mat("plain", NAVY, 0.4, 0.3), lit(box(2.24, 0.94, 0.07).at(0, 0, 0.36), (CY, PK)[i]), *[q.at(0, 0, 0.5) for q in pixels(art_, {"X": c, "W": WHITE, "o": WHITE if art_ is CRABB else INK}, s_, 0.42, 0.45)])

# --- メモリの谷 -----------------------------------------------------------------
def stack(name, tiers, seed, hues):
    """うすい板を何枚も重ねた、高いメモリの塔。段ごとに引っこむ"""
    p = Prop(name, ao=1.4, fine=0)
    r = random.Random(seed)
    plinth(p, 10, 8, DARK)
    z = 0.4
    for t, (w, n, back) in enumerate(tiers):
        for k in range(n):
            hue = hues[(k + t) % len(hues)]
            p.add(box(w, 7.4 - back, 0.86, 0.05).at(0, 4.0 + back / 2, z).mat("plain", ("#3a47a8", "#4453bc", "#333f96")[k % 3], 0.35, 0.15, 0.08))
            p.add(lit(box(w - 0.3, 7.1 - back, 0.24).at(0, 4.0 + back / 2, z + 0.86), hue, 0.7))
            y = 0.3 + back - 0.015
            for m in range(int(w / 1.2)):
                if r.random() < 0.7:
                    p.add(pan(0.62, 0.3, r.choice((hue, WHITE, GOLD, hue)), 0.85).at(-w / 2 + 0.75 + m * 1.2, y, z + 0.28))
            if k % 3 == 1:
                for s in (-1, 1):
                    p.add(box(0.5, 0.8, 0.5, 0.05).at(s * (w / 2 + 0.05), 2.2 + back, z + 0.15).mat("plain", GOLD, 0.3, 0.5, 0.25), pan(4.0, 0.3, hue, 0.6).rz(90 * s).at(s * (w / 2 + 0.012), 4.6, z + 0.28))
            z += 1.1
        if t < len(tiers) - 1:  # 段の上の、小さな庭
            for m in range(4):
                p.add(box(0.6, 0.6, r.uniform(0.5, 1.1)).at(-w / 2 + 1.2 + m * (w - 2.4) / 3, 0.8 + back, z).mat("plain", r.choice(("#2fe0a0", "#4ff0a8", PK)), 0.5, 0, 0.25))
    p.add(box(tiers[-1][0] - 1.4, 3.5, 0.8, 0.08).at(0, 4.6, z).mat("plain", STEEL, 0.4, 0.3))
    for k in range(4):
        p.add(lit(box(0.18, 0.18, 1.6 + 0.7 * (k % 2)).at(-2.4 + k * 1.6, 4.6, z + 0.7), hues[k % len(hues)]))
    for x in (-3, 3):
        p.light((x, -0.8, 2.2), hues[0 if x < 0 else 1], 3.2)
    return p


q_ = stack("cy_stack1", ((10, 6, 0), (8.4, 6, 1.6), (6.4, 6, 3.0)), 81, (CY, VI))
q_.add(box(4.4, 0.2, 1.2, 0.05).at(0, 0.24, 2.5).mat("plain", INK, 0.4), text("64 GB", 0.8, 0.06, WHITE, 1.0).at(0, 0.1, 2.68))
q_ = stack("cy_stack2", ((10, 9, 0), (7.6, 4, 2.0)), 82, (PK, GOLD))
q_.add(box(4.4, 0.2, 1.2, 0.05).at(0, 0.24, 3.6).mat("plain", INK, 0.4), text("RAM", 0.85, 0.06, PK, 1.0).at(0, 0.1, 3.76))
stack("cy_stack3", ((10, 3, 0), (9.0, 3, 1.2), (7.8, 3, 2.4), (6.4, 3, 3.6)), 83, (LM, CY))

p = Prop("cy_flow", ao=0.4, ground=False, fine=0)  # 谷の上をわたる、光の流れ。いちばん低い所で 9 m
for k, c in enumerate((CY, WHITE, VI, PK, CY)):
    y = -1.6 + k * 0.8
    pts = [(-7.8 + 15.6 * t / 14, y, 12.4 - (2.8 + 0.25 * (k % 2)) * 4 * (t / 14) * (1 - t / 14)) for t in range(15)]
    p.add(lit(tube(pts, 0.07, 4, False), c, 0.8))
    for t in range(k % 3, 15, 3):
        p.add(lit(box(0.34, 0.34, 0.34, 0.04).rz(t * 20).at(*pts[t]), c, 0.8))

# --- ドローンの港 ----------------------------------------------------------------
def drone(p, x, y, z, k=1.0, c=CREAMY, hue=CY, load=True, rot=0):
    q = [ball(0.62, 14, 9).scale(1, 1.25, 0.55).at(0, 0, 0.62).mat("plain", c, 0.3, 0.05, 0.1), lit(disc(0.17, 12).rx(-14).at(0, -0.74, 0.62), hue), ball(0.2, 9, 6).scale(1.6, 0.5, 0.8).at(0, -0.62, 0.66).mat("plain", INK, 0.15)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            q += [tube([(sx * 0.35, sy * 0.4, 0.66), (sx * 1.15, sy * 1.05, 0.86)], 0.075, 5).mat("plain", STEEL, 0.4, 0.3), cyl(0.13, 0.3, 9).at(sx * 1.15, sy * 1.05, 0.74).mat("plain", NAVY, 0.4, 0.3),
                  lit(tube([(sx * 1.15 + math.sin(a * PI / 6) * 0.72, sy * 1.05 + math.cos(a * PI / 6) * 0.72, 1.02) for a in range(13)], 0.05, 3, False), hue), box(1.3, 0.12, 0.03).rz(35 * sx * sy).at(sx * 1.15, sy * 1.05, 1.04).mat("plain", "#dfe6ff", 0.3)]
        q.append(tube([(sx * 0.45, -0.7, 0.05), (sx * 0.45, 0.7, 0.05)], 0.05, 5).mat("plain", STEEL, 0.4, 0.3))
        q.append(cyl(0.035, 0.4, 5).at(sx * 0.45, 0, 0.06).mat("plain", STEEL, 0.4, 0.3))
    if load:
        q += [box(0.85, 0.85, 0.7, 0.05).at(0, 0, -0.42).mat("plain", "#ffb45a", 0.5, 0, 0.12), box(0.14, 0.87, 0.71).at(0, 0, -0.42).mat("plain", hue, 0.4, 0, 0.5)]
    p.add(*[e.scale(k).rz(rot).at(x, y, z) for e in q])


p = Prop("cy_drone", ao=0.6, ground=False, fine=0)
drone(p, 0, 0, 0, 1.0, CREAMY, CY, False)
p = Prop("cy_fly", ao=0.5, ground=False, fine=0)  # 荷物を運ぶ 3 台 (x の向きに飛ぶ。world.js)
drone(p, 0, 0, 0, 1.35, CREAMY, CY, True, 90)
drone(p, -5.2, 1.4, 1.2, 1.1, "#ffd0ea", PK, True, 90)
drone(p, 4.6, 1.8, 1.7, 1.0, "#d8ffd0", LM, True, 90)

p = Prop("cy_port", ao=1.8, fine=0)  # 発着の台。2 階建て。上に荷物と、とまったドローン
plinth(p, 10, 8.4)
for x in (-4.2, 0, 4.2):
    for y in (1.2, 6.8):
        p.add(box(0.6, 0.6, 4.2, 0.05).at(x, y, 0.4).mat("plain", STEEL, 0.4, 0.3), lit(box(0.1, 0.04, 3.4).at(x, y - 0.32, 0.8), CY))
p.add(box(9.4, 0.3, 3.6).at(0, 7.4, 0.4).mat("plain", NAVY, 0.45, 0.2), box(10.4, 8.6, 0.6, 0.1).at(0, 4.2, 4.6).mat("plain", NAVY, 0.4, 0.3), lit(box(10.46, 8.66, 0.1).at(0, 4.2, 4.86), CY))
for k in range(16):  # 前のふちの、しま模様
    p.add(box(0.6, 0.06, 0.3).at(-4.8 + k * 0.64, -0.13, 4.64).mat("plain", (GOLD, INK)[k % 2], 0.4, 0, 0.5 if k % 2 == 0 else 0))
for x, hue in ((-2.4, CY), (2.4, PK)):
    p.add(cyl(2.1, 0.14, 28).at(x, 3.6, 5.2).mat("plain", SLATE, 0.4, 0.2), lit(arc(1.75, 0.07, 0, 360, 28, 4).rx(90), hue).at(x, 3.6, 5.36), *[lit(q, WHITE, 0.9) for q in (box(0.22, 1.7, 0.05).at(x - 0.55, 3.6, 5.34), box(0.22, 1.7, 0.05).at(x + 0.55, 3.6, 5.34), box(1.0, 0.22, 0.05).at(x, 3.6, 5.34))])
drone(p, -2.4, 3.5, 5.42, 1.2, CREAMY, CY, False, 20)
drone(p, 2.4, 3.6, 7.4, 1.2, "#ffd0ea", PK, True, -25)
r = random.Random(74)
for x, y, z, k in ((-3.2, 3.2, 0.4, 1.3), (-1.7, 3.8, 0.4, 1.1), (-3.0, 3.4, 1.7, 1.0), (1.4, 3.0, 0.4, 1.2), (3.0, 3.4, 0.4, 1.4), (2.9, 3.4, 1.8, 1.1), (1.5, 3.2, 1.6, 0.9)):  # 下は荷物おきば
    c = r.choice(("#ffb45a", "#ff9ac8", "#8fe0ff", "#c8ff9a"))
    p.add(box(k, k, k, 0.05).at(x, y, z).mat("plain", c, 0.5, 0, 0.14), box(k * 0.16, k * 1.02, k * 1.01).at(x, y, z).mat("plain", WHITE, 0.4, 0, 0.4), pan(k * 0.4, k * 0.3, INK, 0).at(x + k * 0.26, y - k * 0.52, z + k * 0.5))
p.add(box(5.4, 0.24, 1.3, 0.06).at(0, 0.5, 3.1).mat("plain", INK, 0.4), text("DRONE PORT", 0.66, 0.05, CY, 1.0).at(0, 0.34, 3.42))
p.light((-2.6, 0.4, 3), CY, 3.2).light((2.6, 0.4, 3), GOLD, 3.2)

p = Prop("cy_control", ao=1.4, fine=0)  # 管制の塔
plinth(p, 9.6, 8)
p.add(box(8.8, 6.4, 3.6, 0.1).at(0, 3.8, 0.4).mat("plain", NAVY, 0.4, 0.2), lathe([(1.9, 4.0), (1.35, 6.0), (1.25, 11.5), (2.4, 13.0)], 16).at(0, 3.8, 0).mat("plain", "#6f7ed8", 0.35, 0.2), lathe([(2.7, 13.0), (3.5, 15.2)], 12).at(0, 3.8, 0).mat("plain", "#8fe8ff", 0.12, 0.1, 0.55), lathe([(2.5, 12.7), (2.9, 13.05)], 16).at(0, 3.8, 0).mat("plain", NAVY, 0.4, 0.3), lathe([(3.8, 15.2), (3.8, 15.6), (2.2, 16.3), (0.6, 16.5)], 16).at(0, 3.8, 0).mat("plain", CREAMY, 0.35, 0.1))
for k in range(12):
    a = k * PI / 6
    p.add(tube([(math.sin(a) * 2.75, 3.8 - math.cos(a) * 2.75, 13.0), (math.sin(a) * 3.55, 3.8 - math.cos(a) * 3.55, 15.2)], 0.07, 4).mat("plain", NAVY, 0.4, 0.3))
for z in (6.2, 8.0, 9.8):
    p.add(lit(lathe([(1.42, 0), (1.42, 0.2)], 16, False).at(0, 3.8, z), PK))
p.add(lit(lathe([(3.84, 15.3), (3.84, 15.46)], 16, False).at(0, 3.8, 0), CY), cyl(0.08, 3.0, 6).at(0.8, 3.8, 16.3).mat("plain", STEEL, 0.4, 0.3), lit(ball(0.26, 8, 6).at(0.8, 3.8, 19.4), RED_, 1.0), box(2.6, 0.2, 0.7).rz(24).at(-0.4, 3.8, 17.2).mat("plain", "#dfe6ff", 0.35, 0.3), cyl(0.12, 1.0, 6).at(-0.4, 3.8, 16.4).mat("plain", STEEL, 0.4, 0.3))
p.glow((0.8, 3.8, 19.4), RED_, 1.5)
for k in range(4):
    p.add(pan(1.5, 1.4, (CY, "#ffe08a", CY, CY)[k], 0.65).at(-3.15 + k * 2.1, 0.585, 1.5))
edge(p, 8.8, 6.4, 3.7, CY, y=0.6)
side_lines(p, 8.8, 6.4, 3.6, CY, PK, 0.6)
p.light((-2.6, -0.4, 2.4), CY, 3.0).light((2.6, -0.4, 2.4), PK, 2.6)

p = Prop("cy_charge", ao=0.9, fine=0)  # 充電スタンド。電池の柱と、つないだ線
p.add(box(2.6, 1.2, 0.2, 0.05).mat("plain", STEEL, 0.4, 0.3), box(1.1, 0.8, 2.5, 0.16, 2).at(-0.5, 0, 0.2).mat("plain", CREAMY, 0.35, 0.05, 0.1), box(0.8, 0.06, 1.1, 0.03).at(-0.5, -0.41, 1.3).mat("plain", INK, 0.2), *[lit(box(0.5, 0.06, 0.2).at(-0.5, -0.45, 1.4 + k * 0.28), (LM, LM, GOLD)[k]) for k in range(3)], lit(box(1.14, 0.84, 0.08).at(-0.5, 0, 0.42), LM))
bolt = [(0.12, 0.6), (-0.2, 0.22), (-0.02, 0.22), (-0.12, -0.12), (0.22, 0.32), (0.03, 0.32)][::-1]
p.add(lit(upright([(a * 1.5, b * 1.5) for a, b in bolt], 0.1).at(-0.5, 0, 3.0), LM), tube([(-0.02, -0.2, 1.1), (0.35, -0.5, 0.45), (0.8, -0.4, 0.35), (1.0, 0, 1.0)], 0.06, 6).mat("plain", "#ff8a3c", 0.4, 0, 0.25), cyl(0.36, 1.1, 14, bevel=0.06).at(1.0, 0, 0.2).mat("plain", NAVY, 0.4, 0.2), lit(cyl(0.38, 0.5, 14).at(1.0, 0, 0.35), LM, 0.7), cyl(0.15, 0.14, 10).at(1.0, 0, 1.3).mat("plain", "#dfe6ff", 0.3, 0.5))
p.glow((-0.5, 0, 3.4), LM, 1.0).light((0, -0.8, 1.6), LM, 2.2)

# --- 光ファイバーの森 --------------------------------------------------------------
def fiber(name, h, n, spread_, hues, seed, base_c=NAVY):
    """根元の束から、光の糸が噴水のように開く木"""
    p = Prop(name, ao=0.8, fine=0)
    r = random.Random(seed)
    p.add(lathe([(0.75, 0), (0.7, 0.4), (0.36, 0.7), (0.3, h * 0.42), (0.42, h * 0.5)], 12).mat("plain", base_c, 0.4, 0.2), lit(lathe([(0.76, 0.12), (0.75, 0.24)], 12, False), hues[0]), lit(lathe([(0.35, h * 0.30), (0.36, h * 0.34)], 12, False), hues[1 % len(hues)]))
    for k in range(n):
        a = k * 2.4 + r.uniform(-0.2, 0.2)
        R_ = spread_ * (0.25 + 0.75 * ((k + 0.5) / n) ** 0.6)
        top_ = h * (1.0 - 0.25 * R_ / spread_) + r.uniform(-0.3, 0.3)
        pts = []
        for t in range(5):
            u = t / 4
            pts.append((math.sin(a) * (0.2 + R_ * u ** 1.5), -math.cos(a) * (0.2 + R_ * u ** 1.5), h * 0.45 + (top_ - h * 0.45) * math.sin(PI * 0.72 * u) / math.sin(PI * 0.5) - 0.0))
        c = hues[k % len(hues)]
        p.add(lit(tube(pts, [0.065, 0.055, 0.048, 0.04, 0.03], 3, False), c, 0.5))
        e = lit(box(0.2, 0.2, 0.2).rx(40).rz(k * 25).at(*pts[-1]), WHITE if k % 3 == 0 else c, 1.0)
        p.add(e)
    for k in range(5):
        a = k * 2 * PI / 5
        p.glow((math.sin(a) * spread_ * 0.6, -math.cos(a) * spread_ * 0.6, h * 0.82), hues[k % len(hues)], 1.5)
    p.light((0, -1.0, h * 0.55), hues[0], 3.4)
    return p


fiber("cy_fiber1", 7.6, 38, 3.0, (CY, "#7fb8ff", WHITE), 91)
fiber("cy_fiber2", 5.6, 32, 2.5, (PK, VI, "#ffb8ec"), 92)
fiber("cy_fiber3", 10.5, 44, 4.2, (LM, "#4ff0c8", CY), 93)
p = Prop("cy_shroom", ao=0.7, fine=0)  # 光るきのこ
for x, y, k, c in ((0, 0, 1.0, PK), (0.95, 0.25, 0.62, CY), (-0.8, 0.35, 0.72, VI), (0.45, -0.5, 0.4, LM)):
    p.add(lathe([(0.2 * k, 0), (0.13 * k, 0.3 * k), (0.15 * k, 1.1 * k)], 8, False).at(x, y, 0).mat("plain", CREAMY, 0.5, 0, 0.3), lathe([(0.16 * k, 1.0 * k), (0.78 * k, 1.0 * k), (0.74 * k, 1.25 * k), (0.45 * k, 1.55 * k), (0, 1.66 * k)], 12, False).at(x, y, 0).mat("plain", c, 0.3, 0, 0.55))
    for j in range(4):
        a = j * 1.7 + x
        p.add(lit(ball(0.09 * k, 6, 4).at(x + math.sin(a) * 0.5 * k, y - math.cos(a) * 0.5 * k, 1.5 * k), WHITE))
p.glow((0, -0.2, 1.3), PK, 1.2)
p = Prop("cy_bank", ao=0.8, fine=0)  # 森の床の、段々の土手 (10 m)
r = random.Random(94)
for k in range(10):
    for j in range(3):
        h_ = 0.3 + j * 0.45 + r.choice((0, 0.15, 0.3))
        p.add(box(0.98, 1.4, h_).at(-4.5 + k, 0.7 + j * 1.45, 0).mat("plain", r.choice(("#1c6e78", "#1a5a80", "#237a6e")), 0.55, 0, 0.12))
        if r.random() < 0.55:
            p.add(lit(box(0.9, 0.06, 0.06).at(-4.5 + k, 0.02 + j * 1.45, h_), r.choice((LM, CY, CY, PK)), 0.8))
        if r.random() < 0.45:
            b_ = r.uniform(0.3, 0.5)
            p.add(box(b_, b_, b_ * 1.6).at(-4.5 + k + r.uniform(-0.2, 0.2), 0.7 + j * 1.45, h_).mat("plain", r.choice(("#2fe0a0", "#4ff0a8", "#23bf94")), 0.5, 0, 0.3))

# --- エラー画面の一角 --------------------------------------------------------------
def crack(p, y, pts, c=INK):
    for a, b in zip(pts, pts[1:]):
        p.add(tube([(a[0], y, a[1]), (b[0], y, b[1])], 0.05, 3).mat("plain", c, 0.5))


p = Prop("cy_error", ao=1.6, fine=0)  # こわれた大画面。ERROR 404
plinth(p)
p.add(box(9.6, 5.6, 2.2, 0.1).at(0, 4.4, 0.3).mat("plain", NAVY, 0.45, 0.2))
q = Prop("_e")
q.add(box(9.6, 1.2, 8.6, 0.16, 2).at(0, 0.6, 0).mat("plain", "#5b3a78", 0.35, 0.1), pan(9.0, 7.6, "#2436e8", 0.7, 0.12).at(0, -0.02, 0.6))
q.add(text("ERROR", 1.8, 0.1, WHITE, 1.0).at(-0.4, -0.1, 5.4), text("404", 2.4, 0.12, "#ffe14a", 1.0).at(-1.4, -0.1, 2.1))
q.add(*[e.at(2.7, -0.12, 1.9) for e in pixels(["..XXXXXX..", ".XXXXXXXX.", "XXXXXXXXXX", "XX#XXXX#XX", "XXXXXXXXXX", "XXX####XXX", "XX#XXXX#XX", ".XXXXXXXX."], {"X": WHITE, "#": "#2436e8"}, 0.28, 0.12, 0.7)])
for k in range(5):
    q.add(pan(6.6 - 1.1 * (k % 3), 0.14, WHITE, 0.7).at(-0.7 - 0.55 * (k % 3), -0.05, 0.85 + k * 0.24))
crack(q, -0.12, [(4.4, 8.0), (3.2, 7.1), (3.7, 6.3), (2.5, 5.2), (2.9, 4.5)])
crack(q, -0.12, [(3.2, 7.1), (2.0, 7.5), (1.3, 7.0)])
q.add(lit(box(9.66, 1.24, 0.1).at(0, 0.6, 8.3), RED_))
p.add(*[e.ry(4.5).at(0, 1.4, 2.7) for e in q.parts])
del REGISTRY["_e"]
r = random.Random(95)
for k in range(12):  # はがれ落ちた、画素
    s_ = r.uniform(0.3, 0.7)
    p.add(box(s_, s_, s_).at(r.uniform(-4.2, 4.6), r.uniform(-0.3, 1.0), 0.4).mat("plain", r.choice(("#2436e8", WHITE, "#5a6cff", PK)), 0.4, 0, 0.45))
p.light((0, -0.6, 5), "#6f80ff", 4.4).light((-3, -0.6, 2), RED_, 2.8)

p = Prop("cy_popups", ao=1.4, fine=0)  # 警告のまどが、ビルのように積みあがる
plinth(p)
p.add(box(9.0, 5.0, 9.5).at(0, 5.0, 0.3).mat("plain", "#3a2a78", 0.45, 0.2, 0.05))
for x, z, w, h, y, hue, body in ((-2.0, 0.5, 5.6, 3.6, 1.6, PK, "#fff0fa"), (2.2, 1.4, 4.8, 3.4, 0.8, RED_, "#fff4e8"), (-1.2, 4.3, 5.8, 3.4, 1.3, GOLD, "#fff8e0"), (2.6, 5.2, 4.2, 3.0, 0.9, VI, "#f4f0ff"), (-2.4, 7.9, 4.6, 3.0, 1.7, CY, "#eafcff"), (1.6, 8.6, 5.0, 3.4, 1.1, RED_, "#fff0f0")):
    frame_ui(p, x, y, z, w, h, hue, body, 0.5)
    tri_ = [(-0.62, 0), (0.62, 0), (0, 1.08)]
    p.add(upright(tri_, 0.12).at(x - w * 0.28, y - 0.12, z + h * 0.32).mat("plain", GOLD, 0.35, 0, 0.6), box(0.14, 0.1, 0.42).at(x - w * 0.28, y - 0.2, z + h * 0.32 + 0.36).mat("plain", INK, 0.5), box(0.14, 0.1, 0.13).at(x - w * 0.28, y - 0.2, z + h * 0.32 + 0.14).mat("plain", INK, 0.5))
    for k in range(3):
        p.add(pan(w * (0.44 - 0.1 * (k == 2)), 0.17, "#6a5aa8", 0.25).at(x + w * 0.16 - (w * 0.05 if k == 2 else 0), y - 0.1, z + h * 0.62 - k * 0.36))
    button(p, x + w * 0.22, y - 0.12, z + 0.26, 1.2, 0.56, ("NO", "OK")[int(x > 0)], hue)
p.light((-2.6, -0.4, 3), PK, 3.2).light((2.6, -0.4, 4), GOLD, 3.2)

p = Prop("cy_bin", ao=1.4, fine=0)  # ビルの大きさの、ごみ箱
plinth(p, 9, 8)
p.add(lathe([(2.9, 0.4), (3.0, 0.7), (3.7, 7.6), (3.95, 7.8), (3.95, 8.3), (3.5, 8.3)], 24).at(0, 4.2, 0).mat("plain", "#6f8af0", 0.3, 0.1, 0.14))
for k in range(16):
    a = k * PI / 8
    p.add(tube([(math.sin(a) * 3.12, 4.2 - math.cos(a) * 3.12, 1.3), (math.sin(a) * 3.68, 4.2 - math.cos(a) * 3.68, 7.0)], 0.13, 5).mat("plain", "#c4d2ff", 0.3, 0.1, 0.25))
for k in range(3):  # ぐるりと回る矢印
    a0 = k * 120 - 48
    p.add(lit(arc(1.25, 0.17, a0, a0 + 76, 8, 6), LM).at(0, 0.45, 4.3))
    a = math.radians(a0 + 88)
    p.add(lit(upright([(-0.4, 0), (0.4, 0), (0, 0.62)][::1], 0.3).ry(a0 + 88 + 90).at(math.sin(a) * 1.25 - 0.12 * math.cos(a), 0.45, 4.3 + math.cos(a) * 1.25), LM))
sheet_file(p, -1.6, 3.6, 7.7, 1.25, PK)
sheet_file(p, 1.5, 4.4, 7.9, 1.35, CY)
folder(p, 0.2, 5.0, 7.9, 1.0, GOLD, "#ff9a3c")
p.add(text("ごみばこ", 0.85, 0.06, WHITE, 1.0).at(0, 0.02, 0.62), box(4.4, 0.3, 1.2, 0.06).at(0, 0.25, 0.42).mat("plain", INK, 0.4))
p.light((0, -0.6, 3), LM, 3.4)

p = Prop("cy_cone", ao=0.6, fine=0)  # 工事中の柵。黄色と黒
for s in (-1, 1):
    p.add(box(0.12, 0.6, 0.1).at(s * 1.1, 0, 0).mat("plain", STEEL, 0.4, 0.3), box(0.12, 0.12, 1.2).at(s * 1.1, 0, 0).mat("plain", STEEL, 0.4, 0.3), lit(ball(0.17, 8, 6).at(s * 1.1, 0, 1.32), "#ff8a2a", 1.0)).glow((s * 1.1, 0, 1.32), "#ff8a2a", 0.8)
for z in (0.45, 0.85):
    for k in range(6):
        p.add(box(0.41, 0.09, 0.26).at(-1.02 + k * 0.41, -0.05, z).mat("plain", (GOLD, INK)[(k + (z > 0.6)) % 2], 0.4, 0, 0.45 if (k + (z > 0.6)) % 2 == 0 else 0))
p = Prop("cy_glitch", ao=0.6, fine=0)  # ずれた色の立方体
r = random.Random(96)
for k in range(9):
    s_ = r.uniform(0.3, 0.75)
    x, z = r.uniform(-0.9, 0.9), r.uniform(0, 1.7)
    p.add(box(s_ * 1.3, s_, s_ * 0.7).at(x, r.uniform(-0.3, 0.3), z).mat("plain", ("#ff2ad0", INK, CY, "#ff2ad0", LM)[k % 5], 0.45, 0, 0.5 if k % 5 != 1 else 0), pan(s_ * 1.5, 0.07, (CY, RED_)[k % 2], 0.9).at(x + 0.15, -0.72, z + s_ * 0.4))

# --- データの滝 ------------------------------------------------------------------
p = Prop("cy_fall", ao=1.0, fine=0)  # 間口 26 m のがけを落ちる、光の滝
r = random.Random(97)
for k in range(13):
    x, h_ = -12 + k * 2.0, 13.5 + 2.2 * math.sin(k * 1.3) + (2.5 if k in (0, 12) else 0)
    p.add(box(2.0, 6.0, h_).at(x, 5.0 + 0.4 * (k % 2), 0).mat("plain", ("#26317c", "#2c3a8e", "#222c70")[k % 3], 0.5, 0.2), lit(box(1.9, 0.12, 0.12).at(x, 2.0 + 0.4 * (k % 2), h_ - 0.06), CY, 0.7))
for k in range(54):  # 落ちてくるデータ
    x = -10.8 + 21.6 * (k + 0.5) / 54
    top_ = 12.6 + 2.0 * math.sin((x + 12) / 2 * 1.3)
    c = r.choice((CY, CY, "#4f8cff", WHITE, VI))
    z = top_
    y = 1.75 + 0.5 * math.sin(k * 0.9)
    while z > 1.2:
        ln = r.uniform(0.8, 3.4)
        z0 = max(0.9, z - ln)
        p.add(lit(pan(0.24, z - z0, c).at(x, y, z0), c, r.choice((0.45, 0.6, 0.85))))
        z = z0 - r.uniform(0.15, 0.7)
p.add(pan(22.4, 12.6, "#1c4ad0", 0.42).at(0, 1.98, 0.9))
p.add(box(24, 3.2, 0.7, 0.08).at(0, 0.7, 0).mat("plain", NAVY, 0.4, 0.3), box(23.2, 2.5, 0.06).at(0, 0.75, 0.68).mat("plain", "#3ab8ff", 0.2, 0, 0.6), lit(box(24.06, 0.06, 0.1).at(0, -0.92, 0.5), CY))
for k in range(24):  # しぶき
    s_ = r.uniform(0.16, 0.5)
    p.add(lit(box(s_, s_, s_).rz(r.uniform(0, 90)).at(r.uniform(-11, 11), r.uniform(-0.3, 1.5), 0.7 + r.uniform(0, 1.2) ** 2 * 0.8), r.choice((WHITE, CY, CY, "#8fd8ff")), 0.8))
for x in (-8, -2.7, 2.7, 8):
    p.light((x, -0.6, 2.2), CY, 4.0)
    p.glow((x, 0.4, 1.4), CY, 2.4)

p = Prop("cy_spout", ao=0.4, ground=False, fine=0)  # 道の上をこえて、左右の滝をつなぐ光の弧。いちばん低い所 6.8 m
for k in range(9):
    y = -4 + k
    c = (CY, WHITE, "#4f8cff", VI)[k % 4]
    pts = [(-9.6 + 19.2 * t / 18, y + 0.3 * math.sin(t), 6.4 + 5.4 * math.sin(PI * t / 18) + 0.3 * math.sin(k * 2.1)) for t in range(19)]
    p.add(lit(tube(pts, 0.07 if k % 2 else 0.1, 4, False), c, 0.7))
    for t in range(2 + k % 3, 18, 4):
        p.add(lit(box(0.3, 0.3, 0.3).rz(20 * t).at(*pts[t]), WHITE, 0.9))

# --- ホログラムのクジラの広場 ---------------------------------------------------------
p = Prop("cy_whale", ao=0, ground=False, fine=0)  # x の向きに泳ぐ (world.js)。頭が +X。体の長さ 15 m
BODY = [(-7.6, 0.10, 0.9), (-6.2, 0.38, 0.75), (-4.4, 0.85, 0.5), (-2.2, 1.5, 0.25), (0.2, 2.05, 0.05), (2.6, 2.3, 0.0), (4.8, 2.15, 0.05), (6.4, 1.6, 0.2), (7.3, 0.85, 0.35), (7.6, 0.0, 0.4)]


def wpt(j, a, k=1.0):
    x, r_, z = BODY[j]
    low_ = 0.92 if math.cos(a) < 0 else 1.0
    return Vector((x, math.sin(a) * r_ * 1.02 * k, z + math.cos(a) * r_ * 0.9 * low_ * k))


n = 20
vs = [wpt(j, 2 * PI * k / n) for j in range(len(BODY)) for k in range(n)]
fs = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(len(BODY) - 1) for k in range(n)]
w_ = Part(vs, fs, None, 180)
mid = newell([w_.v[i] for i in w_.f[4 * n]])
if mid.z < 0:
    w_.f = [tuple(reversed(q)) for q in w_.f]
w_.mat("plain", (1, 1, 1), 0.2, 0.1, 0.45).grade(lambda v: tuple(a + (b - a) * min(1, max(0, (v.z + 1.6) / 2.6)) for a, b in zip(srgb("#bff6ff"), srgb("#2f6cf0"))))
p.add(w_)
for j in range(1, len(BODY) - 1):  # 体をまわる光の輪
    p.add(lit(tube([wpt(j, 2 * PI * k / n, 1.012) for k in range(n + 1)], 0.035, 3, False), CY, 0.95))
for k in range(0, n, 2):
    p.add(lit(tube([wpt(j, 2 * PI * k / n, 1.012) for j in range(1, len(BODY) - 1)], 0.03, 3, False), "#8fd8ff", 0.8))
for k in range(6):  # のどの、みぞ
    a = PI + (k - 2.5) * 0.2
    p.add(lit(tube([wpt(j, a, 1.025) for j in range(4, 9)], 0.05, 4, False), WHITE, 0.8))
for s in (-1, 1):
    p.add(ball(0.2, 10, 7).at(5.7, s * 1.72, -0.1).mat("plain", INK, 0.1), lit(ball(0.075, 6, 4).at(5.82, s * 1.88, 0.0), WHITE))
    fin = [(2.6, s * 1.9, -0.9), (3.6, s * 2.1, -1.0), (2.0, s * 4.4, -2.0), (0.9, s * 4.9, -2.2), (1.2, s * 3.4, -1.6)]
    f_ = Part(fin + [(a, b, c - 0.16) for a, b, c in fin], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [((i + 1) % 5, i, i + 5, (i + 1) % 5 + 5) for i in range(5)])
    if newell([f_.v[i] for i in f_.f[0]]).z < 0:
        f_.f = [tuple(reversed(q)) for q in f_.f]
    p.add(f_.mat("plain", "#3f86ff", 0.25, 0, 0.5), lit(tube([fin[1], fin[2], fin[3]], 0.05, 4), CY))
    tl = [(-7.2, s * 0.05, 0.95), (-8.0, s * 1.2, 1.35), (-9.6, s * 2.6, 1.7), (-9.0, s * 1.2, 1.35), (-8.6, s * 0.05, 1.1)]
    f_ = Part(tl + [(a, b, c - 0.14) for a, b, c in tl], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [((i + 1) % 5, i, i + 5, (i + 1) % 5 + 5) for i in range(5)])
    if newell([f_.v[i] for i in f_.f[0]]).z < 0:
        f_.f = [tuple(reversed(q)) for q in f_.f]
    p.add(f_.mat("plain", "#3f86ff", 0.25, 0, 0.5), lit(tube([tl[0], tl[1], tl[2]], 0.05, 4), CY))
for k in range(9):  # 潮ふき
    a = k * 0.7
    p.add(lit(box(0.18, 0.18, 0.18).at(4.4 + math.cos(a) * 0.13 * k, math.sin(a) * 0.12 * k, 2.3 + 0.32 * k), (WHITE, CY)[k % 2], 0.9))

p = Prop("cy_stage", ao=1.2, fine=0)  # クジラを映す、丸い広場と投影の塔 (間口 14 m)
p.add(cyl(6.2, 0.3, 36, bevel=0.06).at(0, 6.4, 0).mat("plain", SLATE, 0.4, 0.2), cyl(4.6, 0.3, 32, bevel=0.06).at(0, 6.4, 0.3).mat("plain", NAVY, 0.4, 0.2))
for r_, z, c in ((6.0, 0.31, CY), (4.4, 0.61, PK), (3.0, 0.61, CY)):
    p.add(lit(tube([(math.sin(k * PI / 18) * r_, 6.4 + math.cos(k * PI / 18) * r_, z) for k in range(37)], 0.07, 4, False), c))
p.add(lathe([(1.7, 0.6), (1.5, 1.3), (0.9, 1.8), (0.8, 3.0), (1.5, 3.7), (1.6, 4.1), (1.2, 4.1)], 20).at(0, 6.4, 0).mat("plain", STEEL, 0.35, 0.3), lit(cyl(1.15, 0.1, 20).at(0, 6.4, 4.05), CY, 1.0))
for k in range(5):  # 上へのびる、光の輪
    p.add(lit(tube([(math.sin(a * PI / 12) * (1.3 + 0.55 * k), 6.4 + math.cos(a * PI / 12) * (1.3 + 0.55 * k), 5.0 + k * 1.1) for a in range(25)], 0.045, 3, False), (CY, VI)[k % 2], 0.75))
for k in range(8):
    a = k * PI / 4 + PI / 8
    x, y = math.sin(a) * 5.3, 6.4 - math.cos(a) * 5.3
    p.add(box(0.5, 0.5, 1.0, 0.06).at(x, y, 0.3).mat("plain", STEEL, 0.4, 0.3), lit(box(0.54, 0.54, 0.09).at(x, y, 1.05), (CY, PK)[k % 2]))
for k in range(3):  # 見物の ベンチ
    p.add(box(2.6, 0.6, 0.14, 0.04).at(-3.6 + k * 3.6, 0.1 - 0.4 * (k == 1), 0.5).mat("plain", CREAMY, 0.4, 0, 0.15), lit(box(2.4, 0.4, 0.4).at(-3.6 + k * 3.6, 0.1 - 0.4 * (k == 1), 0.08), VI, 0.5))
p.glow((0, 6.4, 4.4), CY, 3.4).light((0, 4.6, 4.4), CY, 4.6)
p = Prop("cy_aqua", ao=1.4, fine=0)  # 水族館のビル。大きな窓の中に、ドットの魚
FISH = ["...XXX...X", "..XXXXX.XX", ".XoXXXXXXX", "..XXXXX.XX", "...XXX...X"]
W, D, H = 9.8, 7.2, 10.6
plinth(p)
p.add(box(W, D, H, 0.12).at(0, D / 2 + 0.5, 0.3).mat("plain", "#2c3a94", 0.4, 0.2), box(W - 1.2, 0.2, 6.2, 0.1).at(0, 0.44, 2.6).mat("plain", STEEL, 0.35, 0.3), pan(W - 1.8, 5.6, "#1466d8", 0.55, 0.1).at(0, 0.32, 2.9))
for x, z, c, k in ((-2.4, 6.6, "#ff9a4a", 0.2), (1.6, 5.4, PK, 0.24), (-1.9, 4.0, LM, 0.16), (2.7, 7.3, GOLD, 0.15), (0.2, 7.3, CY, 0.13)):
    p.add(*[q.at(x, 0.2, z) for q in pixels(FISH, {"X": c, "o": INK}, k, 0.12, 0.65)])
for k in range(9):
    h_ = 0.7 + 0.5 * ((k * 7) % 4)
    for j in range(int(h_ / 0.3)):
        p.add(pan(0.26, 0.3, ("#2fe0a0", "#ff6fc8")[k % 3 == 0], 0.45).at(-3.7 + k * 0.92 + 0.12 * (j % 2), 0.24, 2.92 + j * 0.3))
for k in range(12):
    p.add(lit(disc(0.08 + 0.05 * (k % 3), 8).at(-3.6 + (k * 2.7) % 7.4, 0.28, 3.6 + (k * 1.7) % 4.6), "#c8f4ff", 0.8))
p.add(box(6.2, 0.3, 1.4, 0.08).at(0, 0.4, 9.2).mat("plain", INK, 0.4), text("AQUARIUM", 0.88, 0.06, CY, 1.0).at(0, 0.2, 9.46), box(3.0, 0.2, 2.0, 0.05).at(0, 0.44, 0.4).mat("plain", "#8fe8ff", 0.2, 0, 0.5))
edge(p, W, D, H - 0.1, CY, y=0.5)
side_lines(p, W, D, H, CY, PK, 0.5)
p.light((-2.4, -0.7, 4.6), "#4fb0ff", 4.0).light((2.4, -0.7, 4.6), CY, 4.0)

# --- 街をつなぐ、4 つの店と倉庫 --------------------------------------------------------
p = Prop("cy_cloudhub", ao=1.6, fine=0)  # 雲の形の屋根をのせた、荷物の倉庫。まん中に、上へ送る矢印
W, D, H = 9.8, 7.4, 7.6
plinth(p)
p.add(box(W, D, H, 0.12).at(0, D / 2 + 0.4, 0.3).mat("plain", "#3450c0", 0.4, 0.15, 0.05))
for x, y, z, k in ((0, 3.6, 9.6, 3.0), (-3.0, 3.8, 8.7, 2.2), (3.1, 3.8, 8.9, 2.3), (-1.4, 2.0, 8.4, 1.9), (1.7, 2.0, 8.4, 1.8)):
    p.add(ball(k, 14, 9).scale(1.05, 0.9, 0.82).at(x, y, z).mat("plain", "#dff2ff", 0.55, 0, 0.42))
p.add(box(W + 0.2, 0.3, 0.4).at(0, 0.3, 7.3).mat("plain", NAVY, 0.4, 0.2), lit(box(W + 0.24, 0.1, 0.12).at(0, 0.12, 7.4), CY))
arrow = [(-1.35, 1.9), (-0.55, 1.9), (-0.55, 0), (0.55, 0), (0.55, 1.9), (1.35, 1.9), (0, 3.5)]
p.add(pan(4.4, 4.8, "#142a8c", 0.4, 0.2).at(0, 0.38, 1.9), lit(upright(arrow, 0.24).at(0, 0.3, 2.5), LM))
for s in (-1, 1):  # 両わきの、荷物の出入り口
    p.add(box(2.2, 0.16, 2.9, 0.05).at(s * 3.65, 0.36, 0.4).mat("plain", INK, 0.4), *[pan(1.9, 0.36, ("#5a6cd8", CY)[k == 2], 0.4).at(s * 3.65, 0.26, 0.6 + k * 0.52) for k in range(5)], pan(1.8, 1.5, "#ffe08a", 0.6, 0.08).at(s * 3.65, 0.38, 4.5), box(0.1, 0.08, 1.5).at(s * 3.65, 0.34, 4.5).mat("plain", NAVY, 0.4))
folder(p, -2.6, -0.2, 0.42, 1.1, GOLD, "#ff9a3c")
mail(p, 2.6, -0.1, 0.42, 1.0)
p.add(box(4.6, 0.28, 1.15, 0.06).at(0, 0.0, 5.9 + 0.95).mat("plain", INK, 0.4), text("CLOUD", 0.82, 0.06, WHITE, 1.0).at(0, -0.16, 7.0))
side_lines(p, W, D, H, CY, PK, 0.4)
p.light((0, -1.0, 4.4), CY, 4.4)

p = Prop("cy_vault", ao=1.6, fine=0)  # 金庫の銀行。丸い扉の差しわたし 6.4 m
W, D, H = 9.8, 7.4, 10.4
plinth(p)
p.add(box(W, D, H, 0.12).at(0, D / 2 + 0.6, 0.3).mat("plain", "#46509c", 0.4, 0.2, 0.04), box(W + 0.3, D + 0.3, 0.7, 0.1).at(0, D / 2 + 0.5, H).mat("plain", GOLD, 0.35, 0.3, 0.18))
for s in (-1, 1):  # 柱
    for k in range(2):
        x = s * (4.45 - k * 0.7)
        p.add(cyl(0.26, 8.0, 10).at(x, 0.4, 0.8).mat("plain", CREAMY, 0.35, 0.1, 0.15), box(0.7, 0.7, 0.4, 0.04).at(x, 0.4, 0.4).mat("plain", GOLD, 0.35, 0.3, 0.2), box(0.7, 0.7, 0.4, 0.04).at(x, 0.4, 8.7).mat("plain", GOLD, 0.35, 0.3, 0.2))
p.add(cyl(3.2, 0.5, 32, bevel=0.1).rx(90).at(0, 0.62, 4.6).mat("plain", "#8f9cd8", 0.3, 0.4, 0.1), cyl(2.6, 0.7, 30, bevel=0.12).rx(90).at(0, 0.6, 4.6).mat("plain", "#5a68b8", 0.3, 0.4, 0.06), lit(arc(2.9, 0.08, 0, 360, 32, 4).at(0, 0.08, 4.6), CY), lit(arc(1.75, 0.06, 0, 360, 24, 4).at(0, -0.14, 4.6), GOLD))
for k in range(12):
    a = k * PI / 6
    p.add(cyl(0.17, 0.12, 8).rx(90).at(math.sin(a) * 2.22, -0.08, 4.6 + math.cos(a) * 2.22).mat("plain", CREAMY, 0.3, 0.3, 0.15))
for k in range(3):  # 回すハンドル
    p.add(tube([(-1.35, 0, 0), (1.35, 0, 0)], 0.12, 6).ry(k * 60 + 15).at(0, -0.45, 4.6).mat("plain", GOLD, 0.3, 0.4, 0.3))
    for s in (-1, 1):
        a = math.radians(k * 60 + 15)
        p.add(ball(0.22, 9, 6).at(s * 1.35 * math.cos(a), -0.45, 4.6 - s * 1.35 * math.sin(a)).mat("plain", RED_, 0.25, 0, 0.4))
p.add(cyl(0.45, 0.6, 14, bevel=0.08).rx(90).at(0, -0.1, 4.6).mat("plain", GOLD, 0.3, 0.4, 0.3), box(4.4, 0.26, 1.3, 0.06).at(0, 0.4, 8.6).mat("plain", INK, 0.4), text("BANK", 0.95, 0.07, GOLD, 1.0).at(0, 0.24, 8.8))
for k in range(5):  # 扉の下の、金の延べ棒のかわりの 0 と 1
    p.add(box(0.9, 0.5, 0.36, 0.05).at(-1.0 + k * 1.0 if k < 3 else -0.5 + (k - 3) * 1.0, -0.2, 0.4 + (0.38 if k > 2 else 0)).mat("plain", GOLD, 0.25, 0.4, 0.4))
side_lines(p, W, D, H, GOLD, CY, 0.6)
p.light((0, -1.2, 4.0), GOLD, 4.2)

p = Prop("cy_battery", ao=1.6, fine=0)  # 電池の発電所。高さのちがう 3 本
plinth(p, 10, 8)
p.add(box(9.8, 7.4, 1.6, 0.1).at(0, 4.1, 0.3).mat("plain", NAVY, 0.4, 0.3), lit(box(9.86, 7.46, 0.12).at(0, 4.1, 1.5), LM))
for x, y, h, r_, hue, n in ((-3.1, 3.4, 8.6, 1.65, LM, 4), (0.4, 4.4, 11.6, 1.8, GOLD, 3), (3.55, 3.2, 7.0, 1.4, CY, 5)):
    p.add(cyl(r_, h, 22, bevel=0.14).at(x, y, 1.9).mat("plain", "#33409c", 0.3, 0.2, 0.06), cyl(r_ + 0.05, h * 0.2, 22).at(x, y, 1.9 + h * 0.79).mat("plain", hue, 0.3, 0.1, 0.4), cyl(r_ * 0.42, 0.6, 14, bevel=0.06).at(x, y, 1.9 + h).mat("plain", "#dfe6ff", 0.3, 0.5), lit(lathe([(r_ + 0.04, 0), (r_ + 0.04, 0.12)], 22, False).at(x, y, 2.3), hue))
    for k in range(5):
        z = 2.7 + k * h * 0.145
        p.add(box(r_ * 1.1, 0.14, h * 0.115, 0.05).at(x, y - r_ - 0.0, z).mat("plain", hue if k < n else "#232c78", 0.3, 0, 0.75 if k < n else 0))
    p.add(box(r_ * 0.5, 0.1, 0.13).at(x, y - r_ - 0.06, 1.9 + h * 0.88).mat("plain", INK, 0.4), box(0.13, 0.1, r_ * 0.5).at(x, y - r_ - 0.06, 1.9 + h * 0.88 + 0.065 - r_ * 0.25).mat("plain", INK, 0.4))
p.add(tube([(-3.1, 3.4, 11.0), (-2.6, 3.6, 12.6), (-0.6, 4.2, 14.6), (0.4, 4.4, 14.0)], 0.12, 6).mat("plain", "#ff8a3c", 0.4, 0, 0.3), tube([(3.55, 3.2, 9.4), (3.4, 3.4, 11.4), (1.6, 4.2, 14.4), (0.4, 4.4, 14.0)], 0.12, 6).mat("plain", PK, 0.4, 0, 0.3))
p.add(box(4.8, 0.3, 1.2, 0.06).at(0, 0.24, 0.42).mat("plain", INK, 0.4), text("POWER", 0.85, 0.06, LM, 1.0).at(0, 0.06, 0.6), lit(upright([(a * 1.4, b * 1.4) for a, b in bolt], 0.12).at(-3.2, 0.25, 0.65), GOLD), lit(upright([(a * 1.4, b * 1.4) for a, b in bolt], 0.12).at(3.2, 0.25, 0.65), GOLD))
p.light((0, -0.8, 4.4), LM, 4.4)

p = Prop("cy_apps", ao=1.6, fine=0)  # 絵のボタンが並ぶ、アプリの店
W, D, H = 9.8, 7.4, 12.4
plinth(p)
p.add(box(W, D, H, 0.4, 3).at(0, D / 2 + 0.5, 0.3).mat("plain", "#4a3cb8", 0.35, 0.1, 0.06), pan(W - 0.9, H - 4.1, "#1b2470", 0.3, 0.3).at(0, 0.48, 3.6))
ICON = {
    "note": (["...XX", "...X.", "...X.", ".XXX.", ".XX.."], PK), "star": (["..X..", "XXXXX", ".XXX.", ".X.X.", "X...X"], GOLD), "chat": (["XXXXX", "X.X.X", "XXXXX", ".X...", "....."], LM),
    "home": (["..X..", ".XXX.", "XXXXX", ".X.X.", ".X.X."], "#ff8a4a"), "sun": (["X.X.X", ".XXX.", "XXXXX", ".XXX.", "X.X.X"], CY), "up": (["..X..", ".XXX.", "X.X.X", "..X..", "..X.."], VI),
    "key": (["XXX..", "X.X..", "XXXXX", "...X.", "....."], RED_), "crab": (["X...X", "X.X.X", ".XXX.", "XXXXX", ".X.X."], "#ff5a6a"), "leaf": (["...XX", ".XXXX", ".XXX.", ".XX..", "X...."], "#2fe0a0")}
for k, (art_, hue) in enumerate(ICON.values()):
    x, z = -2.75 + (k % 3) * 2.75, 9.3 - (k // 3) * 2.65
    p.add(box(2.1, 0.3, 2.1, 0.12, 2).at(x, 0.42, z).mat("plain", hue, 0.3, 0, 0.42), *[q.at(x, 0.24, z + 0.42) for q in pixels(art_, {"X": WHITE}, 0.25, 0.1, 0.8)])
p.add(box(W - 0.6, 1.6, 0.3, 0.08).at(0, -0.1, 3.0).mat("plain", PK, 0.35, 0, 0.35), lit(box(W - 0.56, 0.08, 0.1).at(0, -0.92, 3.1), WHITE), pan(6.6, 2.2, "#ffe6b0", 0.6, 0.08).at(-1.2, 0.48, 0.6), box(1.7, 0.12, 2.4, 0.06).at(3.3, 0.45, 0.4).mat("plain", CY, 0.2, 0, 0.5))
for k in range(4):  # 店先の台と品物
    x = -3.7 + k * 1.65
    p.add(box(1.3, 0.8, 0.7, 0.05).at(x, 0.05, 0.4).mat("plain", CREAMY, 0.4, 0, 0.1), box(0.6, 0.12, 0.8, 0.05).rx(-14).at(x, 0.05, 1.1).mat("plain", (CY, GOLD, LM, PK)[k], 0.3, 0, 0.6))
p.add(box(4.6, 0.3, 1.3, 0.08).at(0, 0.7, H + 0.5).mat("plain", INK, 0.4), text("APPS", 0.95, 0.07, WHITE, 1.0).at(0, 0.52, H + 0.68))
side_lines(p, W, D, H, PK, CY, 0.5)
p.light((0, -1.2, 3.6), PK, 4.4)

# --- 仮想の月面 ------------------------------------------------------------------
def crater(x, y):
    """月の地面の高さ。へこみと、ふち"""
    h_ = 0.55 + 0.35 * noise.noise(Vector((x * 0.16, y * 0.16, 3.3))) + 0.12 * noise.noise(Vector((x * 0.6, y * 0.6, 1.3)))
    for cx, cy, r_ in ((-7.5, 6.5, 2.6), (2.5, 3.6, 1.7), (8.6, 8.4, 3.0), (-1.5, 11.5, 2.4), (-11, 2.6, 1.3), (11.8, 2.4, 1.2)):
        q = math.hypot(x - cx, y - cy) / r_
        h_ += (-0.85 * (1 - q * q) if q < 1 else 0) + 0.42 * math.exp(-((q - 1.05) / 0.22) ** 2)
    return h_


p = Prop("cy_moon", ao=1.0, fine=0)  # 間口 28 m、奥行き 16 m の月の地面
g_ = sheet(lambda u, v: Vector(((u - 0.5) * 28, v * 16, (crater((u - 0.5) * 28, v * 16) if 0 < v else 0.0) * min(1, (0.5 - abs(u - 0.5)) * 14) + 0.02)), 42, 22, w=28, h=16)
p.add(fit_normals(g_, (0, 0, 1)).mat("plain", "#aeb6e8", 0.9, 0, 0.12).grade(lambda v: tuple(c * (0.55 + 0.4 * max(0, min(1, v.z))) for c in srgb("#c8cef8"))))
for k in range(1, 8, 2):  # 格子の線 (仮想の世界のしるし)
    y = 1 + k * 2
    p.add(lit(tube([(-13.4 + t * 1.34, y, crater(-13.4 + t * 1.34, y) * min(1, (0.5 - abs((-13.4 + t * 1.34) / 28)) * 14) + 0.05) for t in range(21)], 0.03, 3, False), CY, 0.7))
r = random.Random(98)
for k in range(9):
    x, y = r.uniform(-12, 12), r.uniform(1, 14)
    p.add(blob(r.uniform(0.3, 0.8), k + 200, 0.3, 1.3, 1, (1.2, 1, 0.8)).at(x, y, crater(x, y)).mat("plain", "#9aa2d8", 0.9, 0, 0.06))

p = Prop("cy_rocket", ao=1.4, fine=0)  # 発射台のロケット
p.add(cyl(3.0, 0.6, 24, bevel=0.08).at(0, 0, 0).mat("plain", NAVY, 0.4, 0.3), lit(lathe([(3.04, 0.3), (3.04, 0.44)], 24, False), GOLD))
p.add(lathe([(0.8, 1.9), (1.45, 2.4), (1.75, 5.0), (1.75, 8.8), (1.45, 11.0), (0.8, 12.9), (0.0, 13.9)], 20, True, sharp=60).mat("plain", CREAMY, 0.3, 0.05, 0.12))
for z0, z1, r0, r1, c in ((11.0, 13.9, 1.47, 0.0, RED_),):
    p.add(lathe([(1.475, 11.0), (0.825, 12.9), (0.03, 13.94)], 20, False).mat("plain", c, 0.3, 0, 0.3))
p.add(lathe([(1.77, 5.4), (1.77, 5.9)], 20, False).mat("plain", RED_, 0.3, 0, 0.3), lathe([(1.0, 1.2), (0.65, 1.9)], 14).mat("plain", STEEL, 0.4, 0.4))
for z in (7.2, 9.4):
    p.add(cyl(0.58, 0.2, 18).rx(90).at(0, -1.62, z).mat("plain", STEEL, 0.3, 0.4), lit(disc(0.44, 16).at(0, -1.84, z), CY, 0.8))
for k in range(4):
    fin = upright([(1.4, 1.9), (3.0, 0.6), (3.0, 2.4), (1.7, 5.0)], 0.22).rz(45 + k * 90)
    p.add(fin.mat("plain", RED_, 0.3, 0, 0.25))
for k in range(9):  # 整備のやぐら
    p.add(box(1.3, 1.3, 0.14).at(-3.4, 1.0, 0.6 + k * 1.35).mat("plain", STEEL, 0.4, 0.3))
for sx in (-1, 1):
    for sy in (-1, 1):
        p.add(box(0.14, 0.14, 12.2).at(-3.4 + sx * 0.6, 1.0 + sy * 0.6, 0.4).mat("plain", RED_, 0.4, 0.1, 0.2))
for z in (6.0, 9.9):
    p.add(box(1.8, 0.4, 0.24).at(-2.3, 0.7, z).mat("plain", STEEL, 0.4, 0.3))
p.glow((0, 0, 1.0), GOLD, 2.2).light((0, -2.4, 2.0), GOLD, 3.6)

p = Prop("cy_dome", ao=1.4, fine=0)  # 月の基地。ガラスの丸屋根の中に、ドットの木
p.add(cyl(4.0, 1.0, 28, bevel=0.1).mat("plain", CREAMY, 0.35, 0.1, 0.1), lit(lathe([(4.04, 0.6), (4.04, 0.76)], 28, False), CY))
for k in range(8):
    a = k * PI / 4
    p.add(tube([(math.sin(a) * 3.6 * math.cos(t * PI / 12), -math.cos(a) * 3.6 * math.cos(t * PI / 12), 1.0 + 3.4 * math.sin(t * PI / 12)) for t in range(7)], 0.07, 4).mat("plain", "#c8f4ff", 0.2, 0.1, 0.5))
for z, r_ in ((2.3, 3.33), (3.5, 2.42)):
    p.add(tube([(math.sin(k * PI / 12) * r_, math.cos(k * PI / 12) * r_, z) for k in range(25)], 0.06, 4, False).mat("plain", "#c8f4ff", 0.2, 0.1, 0.5))
p.add(lit(cyl(3.4, 0.06, 24).at(0, 0, 1.0), "#4fd89a", 0.35))
for x, y, k in ((-1.2, 0.2, 1.0), (1.1, 0.6, 0.8), (0.2, -1.4, 0.65)):
    p.add(box(0.26 * k, 0.26 * k, 1.0 * k).at(x, y, 1.0).mat("plain", "#8a5ad0", 0.5, 0, 0.15))
    for z, w in ((0.9, 1.1), (1.35, 0.8), (1.75, 0.42)):
        p.add(box(w * k, w * k, 0.45 * k).at(x, y, 1.0 + z * k).mat("plain", ("#2fe0a0", "#9cff5a")[int(z > 1.3)], 0.5, 0, 0.3))
p.add(box(1.8, 2.2, 1.9, 0.2, 2).at(0, -4.0, 0).mat("plain", CREAMY, 0.35, 0.1, 0.1), box(1.1, 0.1, 1.4, 0.05).at(0, -5.1, 0.1).mat("plain", NAVY, 0.3, 0.2), lit(box(1.3, 0.08, 0.1).at(0, -5.12, 1.6), GOLD), text("BASE 1", 0.4, 0.04, PK, 0.9).at(0, -5.14, 1.95).at(0, 0.9, 0.1))
p.light((0, -0.6, 3), CY, 3.6)

p = Prop("cy_rover", ao=0.8, fine=0)  # 月を走る車と、旗
p.add(box(1.5, 2.6, 0.4, 0.08).at(0, 0, 0.62).mat("plain", CREAMY, 0.35, 0.1), box(1.2, 0.9, 0.5, 0.06).at(0, 0.6, 1.02).mat("plain", GOLD, 0.35, 0.2, 0.15), box(1.3, 0.8, 0.06).rx(22).at(0, -0.4, 1.35).mat("plain", "#3a55d8", 0.2, 0.3, 0.25), cyl(0.05, 1.3, 6).at(0.5, -1.0, 1.0).mat("plain", STEEL, 0.4, 0.3), box(0.5, 0.3, 0.3, 0.04).at(0.5, -1.05, 2.3).mat("plain", CREAMY, 0.35, 0.1), lit(disc(0.11, 10).at(0.38, -1.21, 2.45), CY), lit(disc(0.11, 10).at(0.62, -1.21, 2.45), CY))
for s in (-1, 1):
    for y in (-1.0, 0, 1.0):
        p.add(cyl(0.38, 0.26, 12, bevel=0.05).ry(90).at(s * 0.95 - 0.13, y, 0.4).mat("plain", NAVY, 0.5, 0.2), lit(cyl(0.17, 0.28, 10).ry(90).at(s * 0.95 - 0.14, y, 0.4), PK, 0.7))
p = Prop("cy_flag", ao=0.5, fine=0)
p.add(cyl(0.05, 3.4, 6).mat("plain", "#dfe6ff", 0.3, 0.4), box(1.9, 0.05, 1.2).at(0.98, 0, 2.1).mat("plain", VI, 0.5, 0, 0.35), *[q.at(0.98, -0.02, 2.3) for q in pixels(CRABB, {"X": "#ff8a9a", "o": WHITE}, 0.12, 0.1, 0.6)], cyl(0.4, 0.2, 12, bevel=0.05).mat("plain", STEEL, 0.4, 0.3))

# --- データの列車 -----------------------------------------------------------------
TRACK = 7.4  # レールの上の高さ。けたの下は 6.1 m
p = Prop("cy_track", ao=1.2, ground=False, fine=0)
for y in (-2.0, 2.0):
    p.add(box(190, 1.9, 0.7, 0.06).at(0, y, TRACK - 1.0).mat("plain", NAVY, 0.4, 0.3), box(190, 0.5, 0.3).at(0, y, TRACK - 0.3).mat("plain", STEEL, 0.35, 0.4))
    for s in (-1, 1):
        p.add(lit(box(190, 0.05, 0.12).at(0, y + s * 0.97, TRACK - 0.7), (CY, PK)[y > 0]))
for x in (-66, -48, -30, -16, -6.4, 6.4, 16, 30, 48, 66):
    p.add(box(1.0, 5.6, 0.7, 0.08).at(x, 0, TRACK - 1.7).mat("plain", STEEL, 0.4, 0.3), box(0.9, 1.3, TRACK - 1.6, 0.08).at(x, 0, 0).mat("plain", NAVY, 0.4, 0.3), lit(box(0.94, 1.34, 0.1).at(x, 0, 1.4), CY), lit(box(0.1, 0.04, 3.4).at(x, -0.67, 1.8), PK))
for s in (0, 180):
    q = [box(5.4, 0.2, 1.3, 0.06).at(0, -3.15, TRACK - 1.1).mat("plain", INK, 0.4), lit(box(5.5, 0.16, 0.08).at(0, -3.17, TRACK - 1.12), GOLD), lit(box(5.5, 0.16, 0.08).at(0, -3.17, TRACK + 0.18), GOLD), text("DATA LINE", 0.7, 0.05, WHITE, 1.0).at(0.35, -3.28, TRACK - 0.75), lit(cyl(0.36, 0.08, 16).rx(90).at(-2.2, -3.24, TRACK - 0.46), PK)]
    p.add(*[e.rz(s) for e in q])

p = Prop("cy_station", ao=1.6, fine=0)  # 高いホームの駅。間口 12 m。ホームは正面 (道) と平行ではなく、線路ぞい
p.add(box(12, 3.4, 0.6, 0.08).at(0, 0, TRACK - 0.1).mat("plain", SLATE, 0.4, 0.2), lit(box(12.06, 0.08, 0.1).at(0, -1.7, TRACK + 0.34), GOLD))
for x in (-5, 0, 5):
    p.add(box(0.3, 0.3, 4.2).at(x, 1.0, TRACK + 0.5).mat("plain", CREAMY, 0.35, 0.1, 0.1), box(1.2, 1.2, TRACK - 0.1, 0.06).at(x, 0.4, 0).mat("plain", NAVY, 0.4, 0.3))
p.add(box(13, 4.4, 0.36, 0.12).rx(-6).at(0, 0, TRACK + 4.7).mat("plain", "#7f6cf0", 0.35, 0.1, 0.2), lit(box(13.04, 0.08, 0.14).at(0, -2.2, TRACK + 5.05), CY), box(12, 0.14, 2.2).at(0, 1.5, TRACK + 0.5).mat("plain", "#3a55c8", 0.2, 0.1, 0.25))
for k in range(4):
    p.add(box(1.6, 0.5, 0.12, 0.03).at(-4.2 + k * 2.8, 0.9, TRACK + 0.95).mat("plain", PK, 0.4, 0, 0.35), box(1.2, 0.3, 0.45).at(-4.2 + k * 2.8, 0.9, TRACK + 0.5).mat("plain", STEEL, 0.4, 0.3))
for k in range(14):  # 下から上がる、光の階段
    p.add(box(0.52, 1.8, 0.2).at(-5.8 + k * 0.54, 2.75, 0.4 + k * 0.52).mat("plain", STEEL, 0.4, 0.2), lit(box(0.06, 1.8, 0.08).at(-6.07 + k * 0.54, 2.75, 0.52 + k * 0.52), CY))
p.light((-3, -1.6, 3.4), CY, 3.4).light((3, -1.6, 3.4), PK, 3.4)

p = Prop("cy_train", ao=0.6, ground=False, fine=0)  # 3 両。レールの上が原点。x の向きに走る
for c in range(3):
    x = (c - 1) * 9.4
    p.add(box(9.0, 2.3, 2.7, 0.35, 3).at(x, 0, 0.35).mat("plain", CREAMY, 0.25, 0.1, 0.14), box(8.4, 1.6, 0.4).at(x, 0, 0.0).mat("plain", NAVY, 0.4, 0.3))
    for s in (-1, 1):
        p.add(pan(8.0, 1.0, "#143a8c", 0.4, 0.1).rz(0 if s < 0 else 180).at(x, s * 1.165, 1.55), lit(box(8.8, 0.05, 0.14).at(x, s * 1.16, 1.15), PK), lit(box(8.8, 0.05, 0.1).at(x, s * 1.16, 0.86), CY))
        for k in range(6):  # まどから見える、運んでいるデータ
            p.add(pan(0.72, 0.62, (GOLD, CY, LM, PK, VI, WHITE)[(k + c * 2) % 6], 0.7).rz(0 if s < 0 else 180).at(x - 3.2 + k * 1.28, s * 1.19, 1.72))
    if c < 2:
        p.add(box(0.6, 1.7, 2.0).at(x + 4.7, 0, 0.6).mat("plain", NAVY, 0.4, 0.2))
for s in (-1, 1):
    x = s * 13.9
    p.add(ball(1.0, 14, 10).scale(1.5, 1.14, 1.3).at(x, 0, 1.62).mat("plain", CREAMY, 0.25, 0.1, 0.14), ball(0.92, 12, 8).scale(1.35, 0.98, 0.62).at(x + s * 0.42, 0, 2.15).mat("plain", "#143a8c", 0.1, 0.1, 0.3))
    for y in (-0.6, 0.6):
        p.add(lit(ball(0.17, 8, 6).at(x + s * 1.22, y, 1.15), WHITE, 1.0)).glow((x + s * 1.4, y, 1.15), CY, 0.8)


# 見えない面 (建物の後ろと、小さな物の底) をはぶいて、軽くする
def shave(p, back):
    for q in p.parts:
        q._bake_uv()
        keep = []
        for k, f in enumerate(q.f):
            n = newell([q.v[i] for i in f])
            u = n.normalized() if n.length > 1e-9 else n
            if not (u.z < -0.97 and n.length < 1.2) and not (back and u.y > 0.97):
                keep.append(k)
        q.f, q.uv = [q.f[k] for k in keep], [q.uv[k] for k in keep]
    p.parts = [q for q in p.parts if q.f]


BACKLESS = {"cy_cloudhub", "cy_vault", "cy_battery", "cy_apps", "cy_core", "cy_tape", "cy_arcade", "cy_handheld", "cy_claw", "cy_stack1", "cy_stack2", "cy_stack3", "cy_port", "cy_control", "cy_error", "cy_popups", "cy_bin", "cy_fall", "cy_aqua",
            "cy_caps", "cy_coil", "cy_fan", "cy_mails", "cy_folders", "cy_folder2", "cy_windows", "cy_stairs", "cy_heart", "cy_cursor", "cy_cloud1", "cy_cloud2"}
for name, p in REGISTRY.items():
    if name.startswith("cy_") and name not in ("cy_cables", "cy_frame", "cy_lamp", "cy_whale", "cy_track", "cy_train", "cy_fly", "cy_drone", "cy_moon"):
        shave(p, name[3:-1] in ("server", "chip", "ram", "screen", "tall") or name in BACKLESS)

# 無地の面の、絵の座標をそろえて、頂点を減らす
for name, p in REGISTRY.items():
    if name.startswith("cy_"):
        for q in p.parts:
            if q.layer == "plain" and not q.sign:
                q.uv = [[(0.5, 0.5)] * len(f_) for f_ in q.f]

# 1 つの物の明かりは 1 つにまとめる (1 チャンクの明かりは 14 個まで)
for name, p in REGISTRY.items():
    if name.startswith("cy_") and name != "cy_fall" and len(p.lights) > 1:
        k = len(p.lights)
        p.lights = [(sum((q[0] for q in p.lights), Vector((0, 0, 0))) / k, tuple(sum(q[1][c] for q in p.lights) / k * 1.35 for c in range(3)), max(q[2] for q in p.lights) * 1.3)]
REGISTRY["cy_charge"].lights = []
