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


BACKLESS = {"cy_caps", "cy_coil", "cy_fan", "cy_mails", "cy_folders", "cy_folder2", "cy_windows", "cy_stairs", "cy_heart", "cy_cursor", "cy_cloud1", "cy_cloud2"}
for name, p in REGISTRY.items():
    if name.startswith("cy_") and name not in ("cy_cables", "cy_frame", "cy_lamp"):
        shave(p, name[3:-1] in ("server", "chip", "ram", "screen", "tall") or name in BACKLESS)
