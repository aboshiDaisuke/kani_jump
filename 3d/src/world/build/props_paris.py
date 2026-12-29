"""パリ: 夕焼けの始まり の小物と障害物。クリーム色の石の街並み、凱旋門、セーヌ川の橋、塔の下の公園。正面は -Y。

建物は間口 10 m と 5 m。町の文字は text() で立体に作る (看板の絵は、文字のない棚と窓の明かりだけ使う)。
"""
from pals import *

STONE = ("stucco", (1.0, 0.92, 0.80), 0.85)
TRIM = ("stucco", (1.12, 1.05, 0.93), 0.8)
ZINC = "#6f82a0"
IRON = ("plain", "#1f2a2c", 0.45, 0.4)
GREEN = "#1f5c46"
GOLD = ("plain", "#ffc23c", 0.28, 0.75, 0.10)
WARM = "#ffd79a"


# --- 道具 --------------------------------------------------------------------

def bars(xs, z0, z1, y, w=0.03, d=0.03, down=False):
    """手すりの たて棒の列。見えない裏と上下は作らない"""
    v, f = [], []
    for x in xs:
        b = len(v)
        for px, py in ((x - w / 2, y + d / 2), (x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2)):
            v += [(px, py, z0), (px, py, z1)]
        f += [(b + 2 * k, b + 2 * k + 2, b + 2 * k + 3, b + 2 * k + 1) for k in range(3)]
        if down:
            f.append((b, b + 6, b + 4, b + 2))
    return Part(v, f)


def panes(rects, y):
    """正面向きの四角 (x0, z0, x1, z1) の集まり"""
    v, f = [], []
    for x0, z0, x1, z1 in rects:
        b = len(v)
        v += [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
        f.append((b, b + 1, b + 2, b + 3))
    return Part(v, f)


def prism(poly, w):
    """横から見た輪郭 (y, z) を、x の向きに幅 w だけのばす"""
    return upright(poly, w).rz(90)


def spread(n, w):
    return [-w / 2 + (k + 0.5) * w / n for k in range(n)]


def block(w, d, h, *_):
    """角を落とさない箱 (大きな景色用)"""
    return box(w, d, h)


def sign(s, h, color="#ffe9b0", emit=0.55):
    """かべの文字。正面の面だけ残して軽くする"""
    q = text(s, h, 0.01, color, emit)
    q._bake_uv()
    keep = [i for i, f in enumerate(q.f) if newell([q.v[j] for j in f]).normalized().y < -0.9]
    q.f, q.uv = [q.f[i] for i in keep], [q.uv[i] for i in keep]
    return q


def hide_back(p):
    """道から見えない、うら向きの面と、低い所の下向きの面を捨てる"""
    for q in p.parts:
        q._bake_uv()
        ok = [i for i, f in enumerate(q.f) if (n := newell([q.v[j] for j in f]).normalized()).y < 0.95 and not (n.z < -0.95 and max(q.v[j].z for j in f) < 3.0)]
        q.f, q.uv = [q.f[i] for i in ok], [q.uv[i] for i in ok]
        used = sorted({j for f in q.f for j in f})
        at = {j: k for k, j in enumerate(used)}
        q.v, q.f = [q.v[j] for j in used] or q.v, [tuple(at[j] for j in f) for f in q.f]
    p.parts = [q for q in p.parts if q.f]


def rail(p, x0, x1, y, z, h=0.95, step=0.2, side=0.0, flat=False):
    """鉄の手すり。ひし形の飾りを はさむ。side = 両はしの、かべまでの奥行き"""
    n = max(2, round((x1 - x0) / step))
    xs = [x0 + (x1 - x0) * k / n for k in range(n + 1)]
    p.add((bars(xs, z, z + h, y, 0.028, 0.028) if side and not flat else panes([(x - 0.018, z, x + 0.018, z + h) for x in xs], y)).mat(*IRON))
    for zz, t in ((z + h, 0.07), (z + h * 0.74, 0.03), (z + 0.06, 0.04)):
        if side:
            p.add(box(x1 - x0 + 0.05, t, t).at((x0 + x1) / 2, y, zz - t / 2).mat(*IRON))
            for x in (x0, x1):
                p.add(box(t, side, t).at(x, y + side / 2, zz - t / 2).mat(*IRON))
    if not side:
        p.add(panes([(x0, z + h - 0.05, x1, z + h + 0.02), (x0, z + 0.04, x1, z + 0.09)], y - 0.02).mat(*IRON))
    v, f = [], []
    for k in range(0, n, 2):
        c, m, r, b = (xs[k] + xs[k + 1]) / 2, z + h * 0.40, (x1 - x0) / n * 0.62, len(v)
        v += [(c, y - 0.018, m - r * 1.7), (c + r, y - 0.018, m), (c, y - 0.018, m + r * 1.7), (c - r, y - 0.018, m)]
        f.append((b, b + 1, b + 2, b + 3))
    p.add(Part(v, f).mat(*IRON))


def awning(p, x, w, z, depth, c1, c2, n=9, drop=0.62, y=0.0, emit=0.05):
    """布の日よけ。上のはしが z、すそに丸い ふち飾り"""
    for k in range(n):
        c = (c1, c2)[k % 2]
        a, b = x - w / 2 + k * w / n, x - w / 2 + (k + 1) * w / n
        p.add(fit_normals(sheet(lambda u, v, a=a, b=b: Vector((a + (b - a) * u, y - depth * v, z - drop * v)), 1, 1, two=True, w=b - a, h=depth), (0, -0.4, 1)).mat("fabric", c, 0.85, 0, emit))
        q = sheet(lambda u, v, a=a, b=b: Vector((a + (b - a) * u, y - depth - 0.004, z - drop - v * (0.13 + 0.09 * math.sin(PI * u)))), 2, 1, two=True, w=b - a, h=0.2)
        p.add(q.mat("fabric", c, 0.85, 0, emit))
    for s in (-1, 1):
        p.add(tube([(x + s * (w / 2 - 0.03), y, z - drop - 0.1), (x + s * (w / 2 - 0.03), y - depth, z - drop - 0.04)], 0.02, 4).mat(*IRON))


# --- 街並み ------------------------------------------------------------------

SHOPS = {  # 文字, 木の枠, 日よけの 2 色, 店の中の絵
    "cafe": ("CAFÉ", "#7c1f22", "#e0352f", "#e0352f", "g_bakery"),
    "bread": ("BOULANGERIE", "#23406e", "#fff2d8", "#f2b13c", "g_bakery"),
    "flower": ("FLEURS", "#2b6b4b", "#ff8fb0", "#fff4ee", "g_greengrocer"),
    "book": ("LIBRAIRIE", "#1f4d46", "#2f8a72", "#2f8a72", "g_books"),
    "wine": ("BISTROT", "#2b2f45", "#2f5fae", "#fff4ee", "g_bakery"),
    "cheese": ("FROMAGERIE", "#c58a2a", "#fff2d8", "#e0352f", "g_bakery"),
}


def shopfront(p, w, shop):
    name, wood, c1, c2, inside = SHOPS[shop]
    W = ("plain", wood, 0.4)
    p.add(box(w - 0.5, 0.2, 3.3).at(0, 1.0, 0).mat("plain", "#ffe3b4", 0.8, 0, 0.35))
    n = max(1, round(w / 5))
    for x in spread(n, w - 0.4):
        p.add(quad(inside, (w - 0.4) / n - 0.5, 2.25, 0.75, rough=0.8).at(x, 0.85, 0.62))
        p.light((x, -1.0, 2.0), (1.0, 0.72, 0.42), 2.7)
    # 下の羽目板と柱。1 か所だけ、とびら
    p.add(box(w - 0.5, 0.16, 0.6).at(0, 0.12, 0).mat(*W), panes([(x - 0.36, 0.14, x + 0.36, 0.48) for x in spread(round(w), w - 0.6)], 0.035).mat("plain", tuple(min(1, c * 1.7 + 0.01) for c in srgb(wood)), 0.4))
    p.add(bars([-w / 2 + 0.3 + k * (w - 0.6) / (n * 4) for k in range(n * 4 + 1)], 0, 3.15, 0.08, 0.13, 0.22).mat(*W))
    p.add(box(w - 0.5, 0.1, 0.09).at(0, 0.1, 2.42).mat(*W))
    d = -w / 2 + 0.3 + (w - 0.6) / (n * 4) * 1.5
    p.add(box(0.98, 0.1, 2.4).at(d, 0.06, 0.02).mat(*W), panes([(d - 0.32, 0.8, d - 0.03, 2.2), (d + 0.03, 0.8, d + 0.32, 2.2)], 0.0).mat("plain", "#f0b468", 0.2, 0, 0.45), ball(0.045, 6, 4).at(d + 0.4, -0.02, 1.1).mat(*GOLD))
    p.add(box(w - 0.36, 0.34, 0.92, 0.03).at(0, -0.02, 3.12).mat(*W), box(w - 0.3, 0.5, 0.1).at(0, -0.06, 4.02).mat(*W), box(w - 0.7, 0.02, 0.035).at(0, -0.2, 3.2).mat(*GOLD), box(w - 0.7, 0.02, 0.035).at(0, -0.2, 3.92).mat(*GOLD))
    h = 0.52 if w > 6 else 0.4 if len(name) < 9 else 0.34
    p.add(sign(name, h).at(0, -0.205, 3.34))
    awning(p, 0, w - 0.7, 3.14, 1.25, c1, c2, 9 if w > 6 else 5, 0.5, -0.12)
    for s in (-1, 1):  # かべの小さな明かり
        x = s * (w / 2 - 0.02 if w > 6 else w / 2 - 0.1)
        p.add(box(0.06, 0.24, 0.06).at(x * 0.95, -0.28, 3.96).mat(*IRON), ball(0.1, 7, 5).at(x * 0.95, -0.42, 3.9).mat("plain", "#fff0c8", 0.3, 0, 1.0))


def haus(name, w, d, floors, tone, shop, seed, tall=3.1, dome=False, roof=ZINC, side=()):
    """石の集合住宅。2 階と最上階に通しのバルコニー、上は青灰色の屋根と屋根窓"""
    p = Prop(name, ao=1.8, fine=10.5, ao_power=0.62)
    r = random.Random(seed)
    stone, trim = ("stucco", tone, 0.85), ("stucco", tuple(c * 1.10 for c in tone), 0.8)
    g0 = 4.5
    h = g0 + floors * tall
    n = round(w / 2)
    bays, half = spread(n, w - 0.5), 0.54
    # かべ: 奥の胴、窓のガラス、たての柱、階ごとの帯
    p.add(box(w - 0.02, d - 1.5, h).at(0, d / 2 + 0.75, 0).mat(*stone))
    edges = [-w / 2] + [e for x in bays for e in (x - half, x + half)] + [w / 2]
    for a, b in zip(edges[::2], edges[1::2]):
        p.add(box(b - a, 1.5, h - g0).at((a + b) / 2, 0.75, g0).mat(*stone))
    for s in (-1, 1):
        p.add(box(0.28, 1.5, g0).at(s * (w / 2 - 0.14), 0.75, 0).mat(*stone))
    p.add(box(w, 1.2, g0 - 4.08).at(0, 0.6, 4.1).mat(*trim))
    lit = []
    for f in range(floors):
        z = g0 + f * tall
        top = z + tall - 0.62
        p.add(box(w - 0.1, 0.62, 0.62).at(0, 0.36, top).mat(*stone))
        p.add(panes([(x - 0.045, z, x + 0.045, top) for x in bays] + [(x + s * 0.5 - 0.045, z, x + s * 0.5 + 0.045, top) for x in bays for s in (-1, 1)]
                    + [(x - half, z + 1.86, x + half, z + 1.94) for x in bays], 0.27).mat("plain", "#f3ece0", 0.5))
        for x in bays:
            if r.random() < 0.42:
                p.add(quad("window_lit", half * 2, tall - 0.62, 0.62, rough=0.2).at(x, 0.30, z))
            else:
                p.add(panes([(x - half, z, x + half, top)], 0.30).mat("plain", "#8ea6cc", 0.30, 0, 0.16))
            if f < floors - 1:  # 窓の上の、張り出した かざり
                p.add(box(1.42, 0.26, 0.13).at(x, -0.02, top + 0.16).mat(*trim))
                if f == 0:
                    p.add(upright([(-0.74, 0), (0.74, 0), (0, 0.32)], 0.22).at(x, 0.0, top + 0.28).mat(*trim))
            p.add(panes([(x + s * (half + 0.075) - 0.075, z, x + s * (half + 0.075) + 0.075, top) for s in (-1, 1)], -0.015).mat(*trim))
        if f in (0, floors - 1):
            p.add(box(w - 0.1, 0.85, 0.16).at(0, -0.36, z - 0.12).mat(*trim))
            for x in edges[1:-1:2] if f else edges[1::2]:
                p.add(prism([(0.02, 0), (-0.56, 0.42), (-0.56, 0.5), (0.02, 0.5)], 0.2).at(x - 0.2, 0, z - 0.62).mat(*trim))
            rail(p, -w / 2 + 0.12, w / 2 - 0.12, -0.7, z + 0.04, 0.92, 0.33, 0.68, f > 0)
        else:
            p.add(box(w, 0.12, 0.16).at(0, -0.03, z - 0.1).mat(*trim))
            for x in bays:
                rail(p, x - half, x + half, -0.05, z + 0.08, 0.72, 0.27)
        if f == 0:  # 目地の入った石
            for k in range(1, 5):
                for a, b in zip(edges[::2], edges[1::2]):
                    p.add(panes([(a, z + k * 0.5 - 0.02, b, z + k * 0.5 + 0.02)], -0.012).mat("plain", tuple(c * 0.55 for c in tone), 0.9))
    for s in side:  # 横のかべの窓 (角に立つ建物)
        ys = [1.5 + (k + 0.5) * (d - 1.8) / 3 for k in range(3)]
        rects = [(s * y, g0 + f * tall) for y in ys for f in range(floors)] + [(s * y, 1.0) for y in ys]
        on = [q for q in rects if r.random() < 0.4]
        for m, q in ((trim, panes([(y - 0.72, z - 0.12, y + 0.72, z + 2.55) for y, z in rects], 0)),
                     (("plain", "#8ea6cc", 0.30, 0, 0.06), panes([(y - 0.52, z, y + 0.52, z + 2.35) for y, z in rects if (y, z) not in on], -0.02)),
                     (("plain", "#ffcf86", 0.3, 0, 0.6), panes([(y - 0.52, z, y + 0.52, z + 2.35) for y, z in on], -0.02)),
                     (("plain", "#f3ece0", 0.5), panes([(y - 0.04, z, y + 0.04, z + 2.35) for y, z in rects] + [(y - 0.52, z + 1.7, y + 0.52, z + 1.77) for y, z in rects], -0.035)),
                     (IRON, panes([(y - 0.7, z + 0.76, y + 0.7, z + 0.83) for y, z in rects] + [(y + (k - 1) * 0.42 - 0.02, z, y + (k - 1) * 0.42 + 0.02, z + 0.8) for y, z in rects for k in range(3)], -0.10))):
            p.add(q.rz(90 * s).at(s * (w / 2 + 0.005), 0, 0).mat(*m))
        for z in [g0 - 0.3] + [g0 + f * tall - 0.32 for f in range(1, floors)]:
            p.add(box(0.12, d - 0.1, 0.2).at(s * (w / 2 + 0.03), d / 2, z).mat(*trim))
    # のき
    p.add(box(w, 0.5, 0.2).at(0, 0.0, h).mat(*trim), box(w + 0.04, 0.95, 0.18).at(0, 0.0, h + 0.34).mat(*trim), panes([(x - 0.14, h + 0.18, x + 0.14, h + 0.35) for x in spread(round(w * 1.6), w - 0.1)], -0.27).mat(*trim), box(w, 0.7, 0.2).at(0, 0.3, h + 0.17).mat(*stone))
    h += 0.5
    if dome:  # 角の建物の、丸い屋根
        p.add(box(w - 0.2, d - 0.3, 0.5).at(0, d / 2, h).mat(*trim))
        q = lathe([(2.45, 0), (2.42, 1.0), (2.2, 2.1), (1.7, 3.1), (0.95, 3.8), (0.5, 4.0)], 16, True, sharp=60)
        q.warp(lambda v: Vector((v.x, v.y * 1.0, v.z)))
        p.add(q.at(0, 2.6, h + 0.45).mat("tiles", tuple(c * 1.5 for c in srgb(roof)), 0.45, 0.2))
        for k in range(5):
            a = (k - 2) * PI / 4 + PI / 8 * 0
            p.add(tube([(math.sin(a) * q_, 2.6 - math.cos(a) * q_, h + 0.45 + z) for q_, z in ((2.47, 0), (2.44, 1.0), (2.22, 2.12), (1.72, 3.12), (0.97, 3.82))], 0.06, 4).mat("plain", "#d9b25a", 0.35, 0.6))
        p.add(lathe([(0.55, 0), (0.42, 0.12), (0.42, 0.8), (0.55, 0.9), (0.3, 1.2), (0.06, 1.5), (0.03, 2.6)], 10).at(0, 2.6, h + 4.4).mat(*GOLD))
        p.add(prism([(4.8, 0), (5.2, 2.6), (d - 1.2, 2.6), (d - 0.4, 0)], w - 0.1).at(0, 0, h).mat("tiles", tuple(c * 1.5 for c in srgb(roof)), 0.5, 0.2))
        for a in (-38, 0, 38):
            q = [box(0.9, 0.5, 1.35).at(0, -2.42, 0.6).mat(*trim), upright([(-0.6, 0), (0.6, 0), (0, 0.4)], 0.62).at(0, -2.42, 1.95).mat(*trim), quad("window_lit", 0.62, 1.1, 0.7).at(0, -2.69, 0.68)]
            p.add(*[k.rz(a).at(0, 2.6, h + 0.2) for k in q])
    else:
        c = tuple(min(1, k * 1.5) for k in srgb(roof))
        p.add(prism([(0.15, 0), (0.85, 2.6), (d * 0.5, 3.5), (d - 0.9, 2.6), (d - 0.2, 0)], w - 0.04).at(0, 0, h).mat("tiles", c, 0.5, 0.2))
        p.add(box(w - 0.02, 0.2, 0.14).at(0, 0.84, h + 2.54).mat("plain", ZINC, 0.4, 0.4))
        for k, x in enumerate(bays):
            p.add(box(1.06, 1.1, 1.62).at(x, 0.72, h).mat(*trim), quad("window_lit" if r.random() < 0.6 else "window_dark", 0.68, 1.22, 0.6, rough=0.3).at(x, 0.16, h + 0.22))
            p.add(upright([(-0.68, 0), (0.68, 0), (0.4, 0.3), (0, 0.42), (-0.4, 0.3)], 1.3).at(x, 0.7, h + 1.6).mat("plain", ZINC, 0.45, 0.3), panes([(x - 0.03, h + 0.22, x + 0.03, h + 1.44)], 0.14).mat("plain", "#f3ece0", 0.5))
    # えんとつの列
    for s in ((-1, 1) if w > 6 else (1,)):
        x, y = s * (w / 2 - 0.42), d * 0.55
        p.add(box(0.7, 2.7, 3.0).at(x, y, h + 1.9).mat("brick", (1.05, 0.86, 0.74), 0.9), box(0.84, 2.84, 0.16).at(x, y, h + 4.85).mat(*trim))
        for k in range(4):
            p.add(cyl(0.16, 0.62, 6, 0.12).at(x, y - 1.05 + k * 0.7, h + 5.0).mat("plain", "#c8683f", 0.8))
    shopfront(p, w, shop)
    hide_back(p)
    return p


haus("pa_haus1", 10, 11, 4, (1.0, 0.92, 0.80), "cafe", 1, side=(-1,))
haus("pa_haus2", 10, 11, 4, (0.96, 0.89, 0.79), "bread", 2, 3.3, roof="#5f7899")
haus("pa_haus3", 10, 11, 4, (1.0, 0.87, 0.77), "flower", 3, 3.0)
haus("pa_haus4", 10, 11, 4, (0.98, 0.93, 0.83), "book", 4, 3.2, roof="#66749a", side=(1,))
haus("pa_slim1", 5, 9, 4, (1.0, 0.94, 0.83), "wine", 6, 3.15, dome=True, roof="#5f7899", side=(-1, 1))
haus("pa_slim2", 5, 9, 4, (0.99, 0.90, 0.79), "cheese", 7, 3.05, side=(-1, 1))

# 花屋の前の、花のバケツ
p = Prop("pa_flowers", ao=0.5)
r = random.Random(4)
TONES = [(1.15, 1.0, 1.0), (1.3, 0.7, 0.9), (1.2, 1.1, 0.6), (0.9, 0.85, 1.3)]
for k in range(2):
    p.add(box(3.2, 0.42, 0.24 + 0.3 * k).at(0, 0.42 * k, 0).mat("hinoki", (0.8, 0.62, 0.45), 0.7))
    for i in range(6):
        x, z = -1.32 + i * 0.53, 0.24 + 0.3 * k
        p.add(cyl(0.13, 0.27, 9, 0.17).at(x, 0.42 * k, z).mat("plain", ("#9fb2bb", "#7fa8a0")[(i + k) % 2], 0.35, 0.6))
        p.cross("flowers", x, 0.42 * k, z + 0.2, 0.62, 0.46, 2, i * 0.7 + k, TONES[(i + k * 2) % 4], 0.4)

# 川と公園の向こうにならぶ、かるい建物 (間口 20 m)
for tone in ((0.99, 0.89, 0.77),):
    p = Prop("pa_back", ao=1.6, fine=0)
    r = random.Random(40)
    W, D, n = 20, 9, 9
    F, T = 3, 3.2
    H = 1.6 + F * T
    p.add(box(W, D - 0.4, H).at(0, D / 2 + 0.2, 0).mat("stucco", tone, 0.85))
    bays = spread(n, W - 0.8)
    for f in range(F):
        z = (1.3 if f == 0 else 1.6) + f * T
        lit = [x for x in bays if r.random() < 0.4]
        dim = [x for x in bays if x not in lit]
        p.add(panes([(x - 0.72, z, x + 0.72, z + 2.52) for x in bays], -0.01).mat("stucco", tuple(c * 1.14 for c in tone), 0.8))
        p.add(panes([(x - 0.55, z, x + 0.55, z + 2.35) for x in dim], -0.03).mat("plain", "#8ea6cc", 0.30, 0, 0.06), panes([(x - 0.55, z, x + 0.55, z + 2.35) for x in lit], -0.03).mat("plain", "#ffcf86", 0.3, 0, 0.6))
        p.add(panes([(x - 0.04, z, x + 0.04, z + 2.35) for x in bays] + [(x - 0.55, z + 1.7, x + 0.55, z + 1.77) for x in bays], -0.045).mat("plain", "#f3ece0", 0.5))
        p.add(box(W + 0.1, 0.5 if f == 1 else 0.2, 0.16).at(0, -0.1, z + 2.86).mat("stucco", tuple(c * 1.12 for c in tone), 0.8))
        if f:
            p.add(panes([(x - 0.7, z + 0.02, x + 0.7, z + 0.12) for x in bays] + [(x - 0.7, z + 0.78, x + 0.7, z + 0.86) for x in bays] + [(x + (k - 2.5) * 0.24 - 0.02, z, x + (k - 2.5) * 0.24 + 0.02, z + 0.8) for x in bays for k in range(6)], -0.2).mat(*IRON))
    p.add(box(W + 0.2, 0.9, 0.3).at(0, 0.1, H).mat("stucco", tuple(c * 1.12 for c in tone), 0.8))
    p.add(prism([(0.1, 0), (0.9, 2.7), (D * 0.5, 3.5), (D - 0.9, 2.7), (D - 0.1, 0)], W).at(0, 0, H + 0.3).mat("tiles", tuple(c * 1.5 for c in srgb(ZINC)), 0.5, 0.2))
    for x in bays:
        p.add(box(1.1, 1.0, 1.7).at(x, 0.62, H + 0.3).mat("stucco", tuple(c * 1.12 for c in tone), 0.8), box(1.3, 1.2, 0.16).at(x, 0.6, H + 2.0).mat("plain", ZINC, 0.45, 0.3))
    p.add(panes([(x - 0.36, H + 0.6, x + 0.36, H + 1.8) for x in bays], 0.1).mat("plain", "#ffcf86", 0.3, 0, 0.55))
    for x in (-W / 2 + 0.5, -W / 6, W / 5, W / 2 - 0.5):
        p.add(box(0.8, 2.6, 2.6).at(x, D / 2, H + 2.4).mat("brick", (1.05, 0.86, 0.74), 0.9))
        for k in range(4):
            p.add(cyl(0.16, 0.6, 6, 0.12).at(x, D / 2 - 0.9 + k * 0.6, H + 5.0).mat("plain", "#c8683f", 0.8))
    for t in (90, -90):  # 横のかべの窓
        k = 1 if t > 0 else -1
        ends = [(k * y, z) for y in (2.6, 6.2) for z in (1.3, 4.8, 8.0)]
        for m, e, o in ((("stucco", tuple(c * 1.14 for c in tone), 0.8), 0.70, 0.01), (("plain", "#ffcf86", 0.3, 0, 0.5), 0.52, 0.03)):
            p.add(panes([(y - e, z, y + e, z + 1.7 + e) for y, z in ends], -W / 2 - o).rz(t).mat(*m))
    hide_back(p)


# --- 凱旋門 -------------------------------------------------------------------

def figure(h, wings=False, arm=1, mat=TRIM, lean=0, n=6):
    """石や金の像。足もとが原点、背の高さ h"""
    q = [lathe([(0.20, 0), (0.17, 0.10), (0.12, 0.42), (0.145, 0.62), (0.13, 0.76), (0.045, 0.82)], n, False, sharp=120).scale(1, 0.8, 1), ball(0.075, n, 4).scale(0.9, 1, 1.15).at(0, -0.01, 0.90)]
    q += [tube([(arm * 0.12, 0, 0.74), (arm * 0.25, -0.08, 0.86), (arm * 0.30, -0.1, 1.06)], [0.045, 0.036, 0.026], 4, False), tube([(-arm * 0.12, 0, 0.74), (-arm * 0.21, -0.07, 0.58), (-arm * 0.12, -0.16, 0.50)], [0.045, 0.036, 0.028], 4, False)]
    for k in q[2:]:
        k.sharp = 180
    if wings:
        for s in (-1, 1):
            q.append(upright([(0, 0), (0.12, -0.18), (0.24, -0.16), (0.36, 0.02), (0.42, 0.30), (0.40, 0.52), (0.24, 0.40), (0.08, 0.22)], 0.05).scale(s, 1, 1).at(s * 0.05, 0.10, 0.58))
    return [k.scale(h).ry(lean).mat(*mat) for k in q]


p = Prop("pa_arc", ao=2.6, fine=9.0)
STONE2 = ("stucco", (1.0, 0.93, 0.83), 0.85)
R, ZS, HW, DP, HT = 5.0, 6.4, 10.6, 8.4, 13.4  # アーチの半径・立ち上がり・全体の半幅・奥行き・大きな のきの高さ
for s in (-1, 1):
    p.add(block(HW - R, DP, HT).at(s * (HW + R) / 2, 0, 0).mat(*STONE2))
    p.add(block(HW - R + 0.36, DP + 0.4, 1.3, 0.05).at(s * (HW + R) / 2 + s * 0.06, 0, 0).mat(*TRIM))
    p.add(block(HW - R + 0.24, DP + 0.3, 0.42, 0.05).at(s * (HW + R) / 2, 0, ZS - 0.3).mat(*TRIM))
arcpts = [(R * math.cos(PI * k / 20), ZS + R * math.sin(PI * k / 20)) for k in range(21)]
for y, sg in ((-DP / 2, 1), (DP / 2, -1)):
    v = [(x, y, z) for x, z in arcpts] + [(x, y, HT) for x, z in arcpts]
    f = [(k + 1, k, k + 21, k + 22) for k in range(20)]
    p.add(fit_normals(Part(v, f), (0, -sg, 0)).mat(*STONE2))
    ring = [(x * m, y - sg * 0.13, ZS + (z - ZS) * m) for m in (1.0, 1.15) for x, z in arcpts]
    p.add(fit_normals(Part(ring, f), (0, -sg, 0)).mat(*TRIM))
    outer = [(x * 1.15, y - sg * o, ZS + (z - ZS) * 1.15) for o in (0.13, 0) for x, z in arcpts]
    p.add(fit_normals(Part(outer, f), (0, 0, 1)).mat(*TRIM))
    for k in range(1, 20):  # 石の目地
        a = PI * k / 20
        d, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        c = Vector((0, y - sg * 0.14, ZS))
        p.add(fit_normals(Part([c + d * R * 1.005 - t * 0.02, c + d * R * 1.145 - t * 0.02, c + d * R * 1.145 + t * 0.02, c + d * R * 1.005 + t * 0.02], [(0, 1, 2, 3)]), (0, -sg, 0)).mat("plain", "#a48c70", 0.9))
    p.add(block(0.9, 0.5, 1.6, 0.05).at(0, y - sg * 0.12, ZS + R - 0.25).mat(*TRIM))
v = [(x, y, z) for y in (-DP / 2 - 0.13, DP / 2 + 0.13) for x, z in arcpts]
p.add(fit_normals(Part(v, [(k, k + 1, k + 22, k + 21) for k in range(20)]), (0, 0, -1)).mat(*STONE2))
for k in range(1, 3):  # アーチの内側の、格子のかざり
    y = -DP / 2 + k * DP / 3
    p.add(tube([(x * 0.99, y, ZS + (z - ZS) * 0.99) for x, z in arcpts], 0.09, 4, False).mat(*TRIM))
p.add(block(HW * 2 + 0.2, DP + 0.2, 0.9).at(0, 0, HT).mat(*TRIM))
p.add(block(HW * 2 + 1.5, DP + 1.5, 0.42, 0.05).at(0, 0, HT + 1.15).mat(*TRIM), block(HW * 2 + 0.8, DP + 0.8, 0.3).at(0, 0, HT + 0.88).mat(*STONE2))
p.add(block(HW * 2 - 0.3, DP - 0.3, 3.2).at(0, 0, HT + 1.5).mat(*STONE2), block(HW * 2 + 0.3, DP + 0.3, 0.42, 0.05).at(0, 0, HT + 4.6).mat(*TRIM), block(HW * 2 - 0.4, DP - 0.4, 0.5).at(0, 0, HT + 5.0).mat(*STONE2))
for sg, turn in ((1, 0), (-1, 180)):
    face_ = []
    face_.append(bars(spread(24, HW * 2), HT + 0.7, HT + 0.92, -DP / 2 - 0.3, 0.42, 0.34, True).mat(*TRIM))
    for k, x in enumerate(spread(13, HW * 2 - 0.6)):  # 行進する人たちの浮き彫り
        face_ += [lathe([(0.13, 0), (0.1, 0.35), (0.12, 0.5), (0.03, 0.6)], 4, False, sharp=180).scale(1, 0.6, 1).at(x, -DP / 2 - 0.12, HT + 0.06 + 0.02 * (k % 3)).mat(*TRIM), ball(0.08, 4, 3).at(x + 0.02, -DP / 2 - 0.15, HT + 0.68).mat(*TRIM)]
    for k, x in enumerate(spread(12, HW * 2 - 0.6)):  # 上の段の丸い盾
        face_ += [cyl(0.62, 0.16, 9).rx(90).at(x, -DP / 2 + 0.16, HT + 3.05).mat(*TRIM), panes([(x - 0.24, HT + 2.81, x + 0.24, HT + 3.29)], -DP / 2 - 0.01).mat(*STONE2)]
    face_.append(bars([-HW + 0.3 + k * (HW * 2 - 0.6) / 12 for k in range(13)], HT + 1.55, HT + 4.6, -DP / 2 + 0.1, 0.34, 0.3).mat(*TRIM))
    for s in (-1, 1):
        x = s * (HW + R) / 2
        face_.append(block(4.0, 1.3, 1.9, 0.06).at(x, -DP / 2 - 0.5, 0).mat(*TRIM))
        # 柱の前の大きな彫刻
        for dx, dy, z, h, a, w_, l in ((0, -0.55, 3.0, 2.9, s, True, 0), (-0.95, -0.62, 1.9, 2.4, -1, False, 6), (0.95, -0.62, 1.9, 2.4, 1, False, -6), (-0.42, -0.95, 1.9, 1.7, 1, False, 3), (0.45, -0.95, 1.9, 1.8, -1, False, -4)):
            face_ += [q.at(x + dx, -DP / 2 + dy, z) for q in figure(h, w_, a, TRIM, l)]
        face_.append(blob(0.9, 3 + s, 0.2, 1.5, 2, (1.5, 0.5, 0.9)).at(x, -DP / 2 - 0.35, 2.5).mat(*TRIM))
        face_ += [block(3.9, 0.22, 2.5, 0.04).at(x, -DP / 2 - 0.05, 8.9).mat(*TRIM), block(3.4, 0.06, 2.0).at(x, -DP / 2 - 0.15, 9.15).mat(*STONE2)]
        for k in range(4):
            face_ += [q.at(x - 1.2 + k * 0.8, -DP / 2 - 0.2, 9.2) for q in figure(1.55 + 0.1 * (k % 2), False, 1 if k % 2 else -1, TRIM, 4 - k, 5)[:3:1 + (k == 2)]]
        # アーチの角の、つばさの像
        face_ += [q.at(s * 4.1, -DP / 2 - 0.1, 11.0) for q in figure(2.0, True, -s, TRIM, -s * 28)]
    p.add(*[q.rz(turn) for q in face_])
for s in (-1, 1):  # 横の小さなアーチ
    q = [upright([(-1.5, 0), (1.5, 0), (1.5, 4.4)] + [(1.5 * math.cos(PI * k / 10), 4.4 + 1.5 * math.sin(PI * k / 10)) for k in range(1, 10)] + [(-1.5, 4.4)], 0.1).mat("plain", "#7d6654", 0.9)]
    q.append(tube([(-1.62, 0, 1.3), (-1.62, 0, 4.4)] + [(1.62 * -math.cos(PI * k / 10), 0, 4.4 + 1.62 * math.sin(PI * k / 10)) for k in range(1, 10)] + [(1.62, 0, 4.4), (1.62, 0, 1.3)], 0.16, 5).mat(*TRIM))
    p.add(*[k.rz(s * 90).at(s * (HW + 0.02), 0, 0) for k in q])
# アーチに下がる大きな旗
for k, c in enumerate(("#2c4fb0", "#ffffff", "#e23a3a")):
    q = sheet(lambda u, v, k=k: Vector(((k - 1.5 + u) * 1.05, 0.12 * math.sin((k + u) * 2.2 + v * 2), ZS + R - 0.3 - 3.5 * v)), 3, 6, two=True, w=1, h=4.2)
    p.add(q.mat("fabric", c, 0.85, 0, 0.1).wind(lambda v: 0.10 * max(0, (ZS + R - v.z) / 4.5)))
for s in (-1, 1):
    p.light((s * 6.0, -DP / 2 - 2.5, 1.0), "#ffc880", 4.5).light((s * 3.5, 0, 5.5), "#ffcf90", 4.0)
    for x in (5.6, 7.8, 10.0):
        p.add(block(0.36, 0.26, 0.2, 0.03).at(s * x, -DP / 2 - 1.6, 0).mat(*IRON), panes([(-0.14, -0.09, 0.14, 0.09)], 0).rx(-90).at(s * x, -DP / 2 - 1.6, 0.205).mat("plain", "#fff0c8", 0.3, 0, 1.0))
        p.glow((s * x, -DP / 2 - 1.62, 0.3), "#ffdca0", 0.5)

# --- セーヌ川 ------------------------------------------------------------------

# 川の水と石の岸。x が流れの向き。遠くに石のアーチの橋
p = Prop("pa_river", ao=0.5, ground=False, fine=15)
for s in (-1, 1):
    p.add(block(54, 14.4, 0.1).at(s * 33.6, 0, -2.75).mat("plain", "#4d6a96", 0.03, 0.15))
    for y, k in ((-6.85, 1), (6.85, -1)):
        p.add(block(54, 1.25, 3.0).at(s * 33.6, y, -2.95).mat("stonewall", (1.05, 0.96, 0.82), 0.9), block(54, 1.32, 0.16).at(s * 33.6, y, 0.0).mat("granite", (1.05, 0.98, 0.86), 0.8))
        p.add(block(52, 0.42, 0.72).at(s * 34.6, y, 0.14).mat("stucco", (1.0, 0.91, 0.78), 0.85), block(52, 0.56, 0.14, 0.03).at(s * 34.6, y, 0.84).mat(*TRIM))
        p.add(block(46, 1.5, 0.5).at(s * 33.6, y + k * 1.3, -2.95).mat("granite", (0.95, 0.90, 0.80), 0.85))
    r = random.Random(9 + s)
    for k in range(40):  # 水に うつる明かり
        x, y = s * r.uniform(8, 44), r.uniform(-4.6, 4.6)
        l = r.uniform(0.5, 1.6)
        p.add(fit_normals(Part([(x - l, y, -2.643), (x, y - 0.045, -2.643), (x + l, y, -2.643), (x, y + 0.045, -2.643)], [(0, 1, 2, 3)]), (0, 0, 1)).mat("plain", ("#ffc98a", "#ffa9a6", "#ffe2b0")[k % 3], 0.2, 0, 0.5))
    n = 3  # 遠くの橋
    x = s * 40
    poly = [(-6.4, 0.9), (-6.4, -2.7)]
    for i in range(n):
        c = -4.25 + i * 4.25
        poly += [(c - 1.75 * math.cos(PI * j / 8), -2.7 + 2.5 * math.sin(PI * j / 8)) for j in range(9)]
    poly += [(6.4, -2.7), (6.4, 0.9)]
    p.add(prism(poly, 5).at(x, 0, 0).mat("stucco", (1.0, 0.90, 0.76), 0.85), block(5.4, 12.8, 0.2).at(x, 0, 0.8).mat(*TRIM))
    for sx in (-1, 1):
        p.add(block(0.3, 12.8, 0.8).at(x + sx * 2.5, 0, 0.95).mat(*TRIM))
        for y in (-4.2, 0, 4.2):
            p.add(cyl(0.07, 2.6, 6).at(x + sx * 2.5, y, 1.7).mat(*IRON), ball(0.26, 7, 5).at(x + sx * 2.5, y, 4.4).mat("plain", "#ffedc4", 0.3, 0, 1.0))
            p.glow((x + sx * 2.5, y, 4.4), "#ffdca0", 0.8)

# 石の橋。欄干と、三つ玉の街灯と、金色の像の柱
p = Prop("pa_bridge", ao=0.9, fine=0)
for s in (-1, 1):
    p.add(block(0.62, 15.0, 0.3, 0.03).at(s * 6.4, 0, 0).mat(*TRIM), block(0.5, 15.0, 0.17, 0.04).at(s * 6.4, 0, 0.98).mat(*TRIM))
    for k in range(25):
        y = -7.0 + k * 0.583
        if min(abs(y + 3.6), abs(y - 3.6), abs(y)) > 0.42:
            p.add(lathe([(0.10, 0), (0.06, 0.08), (0.115, 0.26), (0.05, 0.52), (0.10, 0.70)], 5, False, sharp=80).at(s * 6.4, y, 0.29).mat(*TRIM))
    for y in (-3.6, 0, 3.6):
        p.add(block(0.7, 0.8, 1.25, 0.05).at(s * 6.4, y, 0).mat(*TRIM))
        if y == 0:
            p.add(ball(0.3, 10, 7).scale(1, 1, 0.9).at(s * 6.4, y, 1.5).mat(*GOLD))
            continue
        p.add(lathe([(0.22, 0), (0.24, 0.12), (0.10, 0.3), (0.075, 0.9), (0.10, 1.0), (0.06, 1.1), (0.05, 1.7)], 9).at(s * 6.4, y, 1.22).mat("plain", "#2a4a40", 0.4, 0.5))
        for k, (dy, z) in enumerate(((-0.52, 2.75), (0, 3.2), (0.52, 2.75))):
            if dy:
                p.add(tube(bend([(s * 6.4, y, 2.15), (s * 6.4, y + dy * 0.7, 2.2), (s * 6.4, y + dy, 2.5)], 2), 0.035, 4, False).mat(*GOLD))
            p.add(ball(0.21, 7, 4).at(s * 6.4, y + dy, z).mat("plain", "#ffeec8", 0.3, 0, 1.0), cyl(0.12, 0.07, 8).at(s * 6.4, y + dy, z - 0.24).mat(*GOLD), ball(0.05, 6, 4).at(s * 6.4, y + dy, z + 0.24).mat(*GOLD))
        p.glow((s * 6.4, y, 3.0), "#e8b070", 1.2).light((s * 6.0, y, 2.9), WARM, 3.4)
    p.add(block(0.7, 15.0, 0.75).at(s * 6.4, 0, -0.75).mat(*STONE))
    q = [(-7.0, -0.7), (-7.0, -2.4)] + [(-6.6 + 13.2 * k / 12, -2.4 + 1.5 * math.sin(PI * k / 12)) for k in range(1, 12)] + [(7.0, -2.4), (7.0, -0.7)]
    p.add(prism(q, 0.3).at(s * 6.5, 0, 0).mat("plain", "#3f6f62", 0.5, 0.2))
    for y in (-8.3, 8.3):  # 四すみの柱と、金の像
        x = s * 6.75
        p.add(block(1.7, 1.7, 0.5, 0.05).at(x, y, 0).mat(*TRIM), block(1.4, 1.4, 1.7, 0.04).at(x, y, 0.5).mat(*STONE), block(1.62, 1.62, 0.2, 0.05).at(x, y, 2.2).mat(*TRIM))
        p.add(block(1.06, 1.06, 3.4).at(x, y, 2.4).mat(*STONE))
        for a in (-1, 1):
            for b in (-1, 1):
                p.add(cyl(0.17, 3.3, 9, 0.145).at(x + a * 0.44, y + b * 0.44, 2.45).mat(*TRIM))
        p.add(block(1.5, 1.5, 0.22, 0.04).at(x, y, 5.75).mat(*TRIM), block(1.25, 1.25, 0.3, 0.04).at(x, y, 5.97).mat(*TRIM), lathe([(0.5, 0), (0.42, 0.2), (0.3, 0.3)], 12).at(x, y, 6.27).mat(*GOLD))
        for t in (0, 180):
            p.add(lathe([(0.34, 0), (0.34, 0.05), (0.26, 0.09), (0, 0.09)], 9, False).rx(90).rz(t).at(x, y - 0.70 * (1 if t == 0 else -1), 1.35).mat(*GOLD))
        p.add(*[k.at(x, y, 6.5) for k in figure(2.1, True, s, GOLD, 0, 9)])

# 川船。長さ 12 m、x の向きに進む
p = Prop("pa_boat", ao=0.8, ground=False, fine=5.0)
out = [(-6, -1.2), (4, -1.45), (5.4, -0.9), (6.2, 0), (5.4, 0.9), (4, 1.45), (-6, 1.2)]
p.add(slab([(x * 0.96, y * 0.88) for x, y in out], 0.5).at(0, 0, 0).mat("plain", "#c8372f", 0.4), slab(out, 0.6).at(0, 0, 0.4).mat("plain", "#ffffff", 0.35), slab([(x * 1.01, y * 1.03) for x, y in out], 0.1).at(0, 0, 0.96).mat("plain", "#2a57a8", 0.4))
p.add(box(8.4, 2.1, 1.25).at(-1.0, 0, 1.05).mat("plain", "#ffe0a2", 0.2, 0, 0.5))
for sy in (-1, 1):
    q = bars(spread(10, 8.6), 1.05, 2.3, -1.08, 0.12, 0.08)
    p.add(q.rz(0 if sy < 0 else 180).at(-1.0 if sy < 0 else -1.0, 0, 0).mat("plain", "#ffffff", 0.35))
p.add(box(8.8, 2.5, 0.16, 0.05).at(-1.0, 0, 2.28).mat("plain", "#ffffff", 0.35), box(1.5, 1.5, 0.9, 0.08).at(1.6, 0, 2.42).mat("plain", "#2a57a8", 0.35), box(1.54, 1.3, 0.42).at(1.6, 0, 2.72).mat("plain", "#22303c", 0.08))
for k in range(0, 9, 2):
    p.add(ball(0.09, 5, 3).at(-5.0 + k * 1.0, -1.2, 2.5).mat("plain", ("#fff0c0", "#ffb0a0")[k // 2 % 2], 0.3, 0, 1.0))
p.add(cyl(0.03, 1.4, 5).at(-5.6, 0, 1.0).mat("plain", "#ffffff", 0.4))
for k, c in enumerate(("#2c4fb0", "#ffffff", "#e23a3a")):
    p.add(box(0.26, 0.02, 0.5).at(-5.72 - k * 0.26, 0, 1.85).mat("fabric", c, 0.8))
p.light((-1, -2, 1.6), WARM, 3)

# 岸の、みどりの本の箱 (石べいの上に乗っている)
p = Prop("pa_books", ao=0.6)
for k in range(2):
    x = -1.06 + k * 2.12
    p.add(box(2.0, 0.62, 0.42, 0.02).at(x, 0, 0.98).mat("plain", GREEN, 0.5), quad("g_books", 1.86, 0.52, 0.12).rx(-24).at(x, -0.26, 1.36), box(2.0, 0.05, 0.62).rx(24).at(x, 0.26, 1.40).mat("plain", GREEN, 0.5))
    p.add(box(2.04, 0.75, 0.05).rx(-8).at(x, 0.12, 2.06).mat("plain", "#2a7458", 0.5))
    for s in (-1, 1):
        p.add(box(0.04, 0.04, 0.72).at(x + s * 0.96, -0.18, 1.38).mat("plain", GREEN, 0.5))
    for j in range(4):  # ふちに ならべた絵
        c = ("#ff8f6b", "#5fa8d8", "#ffd45a", "#d97fb0")[(j + k * 2) % 4]
        p.add(box(0.36, 0.02, 0.46).rx(-6).at(x - 0.69 + j * 0.46, -0.34, 0.86).mat("plain", "#fff6e6", 0.7), panes([(-0.14, 0.05, 0.14, 0.40)], 0).rx(-6).at(x - 0.69 + j * 0.46, -0.353, 0.86).mat("plain", c, 0.7), panes([(-0.03, 0.08, 0.03, 0.34), (-0.08, 0.08, 0.08, 0.14)], 0).rx(-6).at(x - 0.69 + j * 0.46, -0.358, 0.86).mat("plain", "#4a3f55", 0.7))
p.add(ball(0.09, 7, 5).at(0, -0.2, 1.95).mat("plain", "#fff0c8", 0.3, 0, 1.0)).light((0, -0.6, 1.8), WARM, 1.8).glow((0, -0.24, 1.95), "#ffdca0", 0.5)

# --- エッフェル塔 ---------------------------------------------------------------

# 道が足もとをくぐる。1 段目の下の端は 8 m
p = Prop("pa_tower", ao=1.6, fine=0)
BROWN, LIGHT = "#8a5f46", "#a87650"
edge = lambda z: 11.2 * math.exp(-z / 13.5) + 0.55 if z < 37 else 0.75  # 外側のりんかく (半幅)
leg = lambda z: 3.5 * math.exp(-z / 24)  # 足の太さ


def beam(a, b, w, c=BROWN, keep=True):
    q = tube([a, b], w * 0.72, 4 if w > 0.14 else 3, False)
    q.sharp = 30 if w > 0.2 else 180
    q.keep = keep
    p.add(q.mat("plain", c, 0.55, 0.15, 0.05))


def lattice(corners0, corners1, w, cross=True):
    """4 すみの柱の間を、× の鉄骨でつなぐ"""
    for k in range(4):
        a0, b0, a1, b1 = corners0[k], corners0[(k + 1) % 4], corners1[k], corners1[(k + 1) % 4]
        beam(a0, a1, w)
        beam(a1, b1, w * 0.6)
        if cross:
            beam(a0, b1, w * 0.42, LIGHT)
            beam(b0, a1, w * 0.42, LIGHT)


def square(cx, cy, r, z):
    return [Vector((cx + a * r, cy + b * r, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


L1, L2 = 8.2, 15.4
for sx in (-1, 1):
    for sy in (-1, 1):
        for zs in ([0.9, 3.3, 5.8, L1], [L1 + 0.9, 11.2, 13.3, L2]):
            for z0, z1 in zip(zs, zs[1:]):
                c0, c1 = (square(sx * (edge(z) - leg(z) / 2), sy * (edge(z) - leg(z) / 2), leg(z) / 2, z) for z in (z0, z1))
                lattice(c0, c1, 0.30 if z0 < L1 else 0.22)
        x = edge(0.3) - leg(0) / 2
        p.add(box(4.3, 4.3, 1.0).at(sx * x, sy * x, 0).mat("stonewall", (1.05, 0.96, 0.84), 0.9), box(4.0, 4.0, 0.16).at(sx * x, sy * x, 0.96).mat(*TRIM))
        p.light((sx * x, sy * x - 1.0, 2.0), "#ffb860", 4.5)
for t in (0, 180):
    for q in (box(7.4, 1.2, 3.3).at(0, -3.6, L1 + 0.7).mat("plain", "#7a4a3a", 0.5), panes([(-3.5 + k * 1.0, L1 + 1.7, -2.6 + k * 1.0, L1 + 3.6) for k in range(7)], -4.22).mat("plain", "#ffcf86", 0.3, 0, 0.75),
              panes([(-3.5 + k * 1.0, L1 + 2.9, -2.6 + k * 1.0, L1 + 2.98) for k in range(7)], -4.24).mat("plain", BROWN, 0.5), box(7.9, 1.6, 0.2).at(0, -3.6, L1 + 4.0).mat("plain", LIGHT, 0.5, 0.15, 0.08),
              upright([(-3.7, 0), (3.7, 0), (2.8, 0.9), (0, 1.35), (-2.8, 0.9)], 1.2).at(0, -3.6, L1 + 4.2).mat("plain", ZINC, 0.45, 0.3)):
        q.keep = True
        p.add(q.rz(t))
zs = [L2 + 0.8, 17.8, 20.0, 22.3, 24.7, 27.3, 30.2]
for z0, z1 in zip(zs, zs[1:]):
    lattice(square(0, 0, edge(z0) * 0.92, z0), square(0, 0, edge(z1) * 0.92, z1), 0.24 if z0 < 24 else 0.17)
for t in (0, 90, 180, 270):  # 足の間の大きなアーチと、1 段目の かざりの帯
    q = []
    r1, y = edge(3.0) - leg(3.0), -edge(5.6) + 0.45
    for m, w in ((1.0, 0.20), (1.12, 0.14))[:2 if t in (0, 180) else 1]:
        q.append(tube([(m * r1 * math.cos(PI * k / 16), y, 1.6 * m + 5.6 * m * math.sin(PI * k / 16) ** 0.8) for k in range(1, 16)], w, 4, False))
    for k in range(1, 15, 2) if t in (0, 180) else ():
        pt = lambda m, j: (m * r1 * math.cos(PI * j / 16), y, 1.6 * m + 5.6 * m * math.sin(PI * j / 16) ** 0.8)
        q.append(tube([pt(1.0, k), pt(1.12, k + 1)], 0.05, 3, False))
    for k in q:
        k.sharp, k.keep = 30, True
        p.add(k.mat("plain", LIGHT, 0.5, 0.15, 0.08).rz(t))
for z, r_, h in ((L1, edge(L1) + 0.5, 0.75), (L2, edge(L2) + 0.45, 0.6)):
    for t in (0, 90, 180, 270):
        q = [box(r_ * 2, 0.3, h).at(0, -r_ + 0.15, z).mat("plain", BROWN, 0.55, 0.15, 0.05), box(r_ * 2 + 0.3, 0.5, 0.14).at(0, -r_ + 0.1, z + h).mat("plain", LIGHT, 0.5, 0.15, 0.08)]
        q.append(panes([(x - 0.11, z + 0.1, x + 0.11, z + h - 0.06) for x in spread(round(r_ * 3), r_ * 2 - 0.1)], -r_ - 0.02).mat("plain", "#ffce82", 0.4, 0, 0.75))
        q.append(panes([(x - 0.035, z + h + 0.1, x + 0.035, z + h + 0.75) for x in spread(round(r_ * 2.4), r_ * 2)], -r_ + 0.05).mat("plain", LIGHT, 0.5, 0.15, 0.08))
        q.append(box(r_ * 2, 0.08, 0.08).at(0, -r_ + 0.05, z + h + 0.72).mat("plain", LIGHT, 0.5, 0.15, 0.08))
        for k in q:
            k.keep = True
            p.add(k.rz(t))
    inner = max(0.2, edge(z) - leg(z) - 0.2)  # 真ん中が空いた床
    for t in (0, 90, 180, 270):
        p.add(box(r_ * 2 - 0.3, r_ - inner, 0.16).at(0, -(r_ + inner) / 2 + 0.1, z + h - 0.2).rz(t).mat("plain", "#6d4a38", 0.7))
p.add(box(2.2, 2.2, 0.9, 0.08).at(0, 0, 30.2).mat("plain", BROWN, 0.5, 0.15, 0.05), box(1.9, 1.9, 0.5).at(0, 0, 31.0).mat("plain", "#ffce82", 0.4, 0, 0.8), lathe([(1.15, 0), (0.9, 0.5), (0.4, 1.0), (0.14, 1.3), (0.1, 3.6), (0.02, 4.6)], 8).at(0, 0, 31.5).mat("plain", LIGHT, 0.5, 0.2, 0.1))
r = random.Random(12)
for k in range(46):  # きらきらの電球
    z = r.uniform(2, 30)
    s = r.choice((-1, 1))
    e = edge(z)
    x = s * (e - r.choice((0, leg(z)))) if z < L2 else s * e * 0.92
    p.glow((x, -e if z < L2 else -e * 0.92, z), "#ffd890", r.uniform(0.35, 0.8))

# --- 公園 ---------------------------------------------------------------------

# メリーゴーラウンド
p = Prop("pa_carousel", ao=1.0, fine=3.0)
p.add(lathe([(3.5, 0), (3.5, 0.3), (3.3, 0.36)], 16).mat("plain", "#c8413c", 0.4), lathe([(3.52, 0.10), (3.52, 0.22)], 16, False).mat(*GOLD), lathe([(3.28, 0.37), (0.0, 0.38)], 16, False).mat("planks", (1.0, 0.8, 0.6), 0.6))
p.add(lathe([(1.0, 0.36), (1.0, 3.6)], 12, False, sharp=20).mat("plain", (1, 1, 1), 0.3, 0, 0.3).grade(lambda v: srgb("#fff0d0") if int((math.atan2(v.x, -v.y) / PI + 1) * 6 + 0.01) % 2 else srgb("#ff9fae")))
N = 16
for k in range(N):
    a0, a1 = 2 * PI * k / N, 2 * PI * (k + 1) / N
    d = lambda a, r_, z: Vector((math.sin(a) * r_, -math.cos(a) * r_, z))
    c = ("#e8423e", "#fff3dc")[k % 2]
    p.add(fit_normals(Part([d(a0, 3.8, 3.75), d(a1, 3.8, 3.75), d(a1, 2.0, 4.75), d(a0, 2.0, 4.75), d(a1, 0.35, 6.0), d(a0, 0.35, 6.0)], [(0, 1, 2, 3), (3, 2, 4, 5)]), (0, 0, 1)).mat("fabric", c, 0.8, 0, 0.12))
    p.add(fit_normals(Part([d(a0, 3.8, 3.75), d(a1, 3.8, 3.75), d(a1, 3.82, 3.32), d((a0 + a1) / 2, 3.86, 3.12), d(a0, 3.82, 3.32)], [(0, 4, 3, 2, 1)]), d((a0 + a1) / 2, 1, 0)).mat("fabric", ("#ffd45a", "#e8423e")[k % 2], 0.7, 0, 0.2))
    p.add(ball(0.085, 6, 4).at(*d(a0, 3.88, 3.72)).mat("plain", "#fff2c8", 0.3, 0, 1.0))
p.add(lathe([(3.7, 3.70), (0.9, 3.55)], 24, False).scale(1, 1, 1).mat("plain", "#ffe2a8", 0.6, 0, 0.5))
p.parts[-1].f = [tuple(reversed(q)) for q in p.parts[-1].f]
p.parts[-1].uv = [list(reversed(q)) for q in p.parts[-1].uv]
p.add(lathe([(0.4, 0), (0.45, 0.1), (0.2, 0.3), (0.28, 0.55), (0.0, 0.95)], 10).at(0, 0, 5.95).mat(*GOLD))
for k in range(6):
    a = 2 * PI * k / 6 + 0.2
    up = 0.28 * (k % 3)
    c = ("#ffffff", "#ffd2dc", "#cfe6ff")[k % 3]
    H = lambda q: q.at(0, 0, 0.95 + up).rz(90 + math.degrees(a)).at(math.sin(a) * 2.5, -math.cos(a) * 2.5, 0)
    # 馬 (頭が -Y、まわる向き)
    p.add(H(ball(0.26, 7, 5).scale(0.8, 1.5, 0.85).at(0, 0, 0.42).mat("plain", c, 0.3)), H(tube([(0, -0.28, 0.5), (0, -0.44, 0.78), (0, -0.46, 0.92)], [0.15, 0.1, 0.09], 6).mat("plain", c, 0.3)), H(ball(0.12, 7, 4).scale(0.75, 1.5, 0.85).rx(28).at(0, -0.58, 0.90).mat("plain", c, 0.3)))
    p.add(H(tube([(0, -0.18, 0.72), (0, -0.34, 0.92), (0, -0.40, 1.06)], [0.05, 0.06, 0.03], 5).mat(*GOLD)), H(tube([(0, 0.36, 0.5), (0, 0.5, 0.4), (0, 0.52, 0.1)], [0.05, 0.06, 0.02], 5).mat(*GOLD)), H(box(0.42, 0.34, 0.12).at(0, 0.02, 0.58).mat("plain", ("#e8423e", "#3f7fd0", "#38a878")[k % 3], 0.4)))
    for sx in (-1, 1):
        for y, e in ((-0.26, -0.42), (0.26, 0.42)):
            p.add(H(tube([(sx * 0.11, y, 0.32), (sx * 0.12, (y + e) / 2 - 0.04, 0.12), (sx * 0.12, e, -0.02)], [0.06, 0.045, 0.045], 4, False).mat("plain", c, 0.3)))
    p.add(cyl(0.035, 3.35, 6).at(math.sin(a) * 2.5, -math.cos(a) * 2.5, 0.36).mat(*GOLD))
p.light((0, -3.2, 2.4), "#ffd08a", 5).glow((0, -1.5, 3.4), "#ffd08a", 2.6)

# ふんすい
p = Prop("pa_fountain", ao=0.9)
p.add(lathe([(3.1, 0), (3.1, 0.35), (3.25, 0.42), (3.25, 0.55), (2.85, 0.55), (2.8, 0.3)], 20, False).mat(*TRIM), lathe([(2.85, 0.40), (0, 0.40)], 20, False).mat("plain", "#6fb0d8", 0.05, 0.1, 0.1))
p.add(lathe([(0.7, 0.3), (0.5, 0.5), (0.3, 0.9), (0.35, 1.3), (1.3, 1.62), (1.42, 1.78), (1.25, 1.76), (0.3, 1.66)], 14, False).mat(*TRIM), lathe([(1.27, 1.74), (0, 1.74)], 20, False).mat("plain", "#8cc4e6", 0.05, 0.1, 0.12))
p.add(lathe([(0.28, 1.65), (0.16, 1.9), (0.16, 2.2), (0.6, 2.45), (0.66, 2.55), (0.1, 2.5)], 14, False).mat(*TRIM))
WATER = ("plain", "#dff4ff", 0.1, 0, 0.35)
p.add(tube([(0, 0, 2.45), (0, 0, 3.1), (0, 0, 3.7)], [0.12, 0.09, 0.03], 7).mat(*WATER))
for k in range(9):
    a = 2 * PI * k / 9
    d = lambda r_, z: (math.sin(a) * r_, -math.cos(a) * r_, z)
    p.add(tube(bend([d(0.62, 2.5), d(0.85, 2.45), d(1.05, 1.75)], 2), [0.035, 0.05, 0.06, 0.06, 0.07], 4).mat(*WATER))
    p.add(tube(bend([d(2.6, 0.4), d(2.1, 1.5), d(1.5, 1.5), d(1.1, 0.4)][:4], 2), [0.03, 0.035, 0.04, 0.045, 0.05, 0.06, 0.07], 4).mat(*WATER))
p.light((0, -2.4, 0.9), "#ffe0b0", 3.0)

# 花だん (3.2 m)
p = Prop("pa_bed", ao=0.4)
p.add(box(3.2, 1.3, 0.24, 0.03).mat(*TRIM), box(3.0, 1.1, 0.04).at(0, 0, 0.22).mat("plain", "#4a3627", 1.0))
r = random.Random(6)
for k in range(12):
    x, y = -1.25 + (k % 6) * 0.5, -0.28 + 0.52 * (k // 6)
    p.cross("flowers", x + r.uniform(-0.05, 0.05), y, 0.18, 0.86, 0.64, 2, k * 0.8, [(1.35, 0.72, 0.85), (1.3, 1.2, 1.05), (1.3, 1.05, 0.55)][(k % 6) // 2], 0.4)


def tree(name, h, spread_, n, seed, tone):
    """並木のマロニエ。まるい葉のかたまり"""
    p = Prop(name, ao=1.4, fine=0, ao_power=0.7)
    r = random.Random(seed)
    bark = ("cedarbark", (0.62, 0.54, 0.46), 0.95)
    p.add(cyl(0.72, 0.05, 14).mat(*IRON), cyl(0.5, 0.02, 12).at(0, 0, 0.045).mat("plain", "#3a2c22", 1.0))
    p.add(tube([(0, 0, 0), (0.05, 0.02, h * 0.22), (-0.03, 0, h * 0.46), (0.02, 0, h * 0.7)], [0.19, 0.14, 0.12, 0.05], 8).mat(*bark))
    C = Vector((0, 0, h * 0.68))
    for i in range(6):
        a = i * 1.05
        p.add(tube([(0, 0, h * 0.36 + 0.1 * i), (math.cos(a) * spread_ * 0.5, math.sin(a) * spread_ * 0.5, h * 0.56 + 0.12 * i)], [0.07, 0.025], 5).mat(*bark))
    for i in range(n):
        a, b = i * 2.4 + r.uniform(-0.3, 0.3), math.acos(1 - 1.8 * (i + 0.5) / n)
        d = Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b)))
        c = C + Vector((d.x * spread_, d.y * spread_, d.z * h * 0.30)) * r.uniform(0.50, 0.98)
        s = spread_ * r.uniform(0.36, 0.50)
        u = Vector((-math.sin(a), math.cos(a), r.uniform(-0.3, 0.3))).normalized()
        w = d.cross(u).normalized()
        w = -w if w.z < 0 else w
        k = 1.45 + 0.75 * max(-0.4, d.z) + r.uniform(-0.12, 0.12)
        p.card("leafA" if i % 3 else "leafB", [c - u * s - w * s, c + u * s - w * s, c + u * s + w * s, c - u * s + w * s], lambda v: (v - C).normalized() + Vector((0, 0, 0.55)), tuple(k * t for t in tone), (0.35, 0.35, 0.6, 0.6))
    return p


tree("pa_tree1", 6.8, 2.1, 46, 3, (1.0, 1.12, 0.72))
tree("pa_tree2", 5.6, 1.75, 40, 8, (1.18, 1.05, 0.62))

# 公園の低い鉄の柵 (3 m) と、刈りこんだ生け垣
p = Prop("pa_fence", ao=0.4)
rail(p, -1.5, 1.5, 0, 0.05, 0.72, 0.25)
p.add(p.parts[0].copy().rz(180), p.parts[-1].copy().rz(180))
for x in (-1.5, 1.5):
    p.add(cyl(0.05, 0.9, 7).at(x, 0, 0).mat(*IRON), ball(0.07, 7, 5).at(x, 0, 0.94).mat(*GOLD))
p = Prop("pa_hedge", ao=0.5)
q = recut(box(3.0, 0.7, 0.72, 0.08), 0.5)
p.add(q.warp(lambda v: v + Vector((0, 0, 0)) + Vector((noise.noise(v * 5), noise.noise(v * 5 + Vector((9, 0, 0))), noise.noise(v * 5 + Vector((0, 9, 0))))) * 0.07 * min(1, v.z * 3)).mat("fabric", "#4f7a34", 0.95).grade(lambda v: mix(srgb("#2f5426"), srgb("#86a94a"), 0.25 + v.z * 0.7 + 0.5 * noise.noise(v * 9))))
for k in range(6):
    p.cross("leafB", -1.25 + k * 0.5, 0, 0.42, 0.7, 0.5, 2, k, (1.5, 1.6, 0.9), 0.2)

# --- 通りの小物 ----------------------------------------------------------------

p = Prop("pa_lamp", ao=0.7)
LAMP = ("plain", "#234238", 0.42, 0.45)
p.add(lathe([(0.24, 0), (0.24, 0.1), (0.17, 0.18), (0.18, 0.55), (0.10, 0.72), (0.075, 0.85), (0.055, 3.5), (0.10, 3.58), (0.05, 3.68), (0.05, 3.85)], 10).mat(*LAMP), lathe([(0.105, 0), (0.105, 0.08)], 10, False).at(0, 0, 0.74).mat(*GOLD))
p.add(tube([(-0.4, 0, 3.5), (0.4, 0, 3.5)], 0.025, 5).mat(*LAMP), ball(0.045, 5, 3).at(-0.42, 0, 3.5).mat(*GOLD), ball(0.045, 5, 3).at(0.42, 0, 3.5).mat(*GOLD))
p.add(lathe([(0.13, 0), (0.24, 0.52)], 6, False, sharp=20).at(0, 0, 3.86).mat("plain", "#ffe9b8", 0.25, 0, 1.0))
for k in range(6):
    a = 2 * PI * k / 6
    p.add(tube([(math.sin(a) * 0.135, -math.cos(a) * 0.135, 3.85), (math.sin(a) * 0.25, -math.cos(a) * 0.25, 4.39)], 0.017, 4, False).mat(*LAMP))
p.add(lathe([(0.16, 0), (0.15, 0.04)], 6).at(0, 0, 3.83).mat(*LAMP), lathe([(0.30, 0), (0.27, 0.05), (0.13, 0.24), (0.08, 0.28), (0.09, 0.34), (0.0, 0.46)], 6, sharp=20).at(0, 0, 4.38).mat(*LAMP))
p.glow((0, 0, 4.13), "#e8b070", 0.95).light((0, 0, 3.7), "#ffcf8c", 3.2)

# カフェの丸いテーブルと、籐のいす
p = Prop("pa_table", ao=0.5)
p.add(cyl(0.36, 0.035, 16).at(0, 0, 0.72).mat("plain", "#fff6e8", 0.25), lathe([(0.375, 0.715), (0.375, 0.75)], 16, False).mat(*GOLD), cyl(0.028, 0.7, 6).mat(*IRON), lathe([(0.24, 0), (0.2, 0.03), (0.03, 0.07)], 10).mat(*IRON))
p.add(lathe([(0.03, 0), (0.05, 0.02), (0.055, 0.08)], 9).at(-0.12, -0.08, 0.76).mat("plain", "#ffffff", 0.2), cyl(0.048, 0.01, 8).at(-0.12, -0.08, 0.825).mat("plain", "#5a3420", 0.3))
p.add(cyl(0.035, 0.16, 5).at(0.14, 0.06, 0.755).mat("plain", "#bfe0ea", 0.1), blob(0.09, 2, 0.3, 2, 1).at(0.14, 0.06, 0.96).mat("plain", "#ff6f7f", 0.7))
for s in (-1, 1):
    q = [cyl(0.21, 0.05, 12).at(0, 0, 0.44).mat("rope", ("#e8b25c", "#e05a48")[s > 0], 0.8)]
    for a in range(4):
        t = PI / 4 + a * PI / 2
        q.append(tube([(math.cos(t) * 0.16, math.sin(t) * 0.16, 0.44), (math.cos(t) * 0.21, math.sin(t) * 0.21, 0)], 0.017, 4).mat("plain", "#c98a4a", 0.5))
    q.append(tube(bend([(-0.19, 0.08, 0.45), (-0.2, 0.17, 0.8), (0, 0.22, 0.95), (0.2, 0.17, 0.8), (0.19, 0.08, 0.45)], 3), 0.02, 5).mat("plain", "#c98a4a", 0.5))
    q.append(sheet(lambda u, v: Vector(((u - 0.5) * 0.36, 0.13 + 0.07 * math.sin(PI * u) + 0.02 * v, 0.55 + 0.3 * v)), 3, 1, thick=0.02).mat("rope", ("#e8b25c", "#e05a48")[s > 0], 0.8))
    p.add(*[k.rz(90 * -s).at(s * 0.62, 0, 0) for k in q])

# 円筒の広告塔。絵は形で作る
p = Prop("pa_morris", ao=0.8)
p.add(lathe([(0.72, 0), (0.72, 0.3), (0.64, 0.42), (0.60, 0.5), (0.60, 3.0), (0.70, 3.06), (0.72, 3.3), (0.80, 3.4)], 15, True, sharp=40).mat("plain", GREEN, 0.4), lathe([(0.80, 3.4), (0.62, 3.72), (0.34, 3.98), (0.12, 4.1), (0.12, 4.25), (0.0, 4.6)], 15, False, sharp=50).mat("plain", "#2a7458", 0.4), lathe([(0.725, 3.12), (0.725, 3.2)], 18, False).mat(*GOLD))
for k in range(3):
    c, d = ("#ff8d5c", "#5aa9dc", "#ffcf4a")[k], ("#5a2f58", "#fff3da", "#d8424e")[k]
    def poster(u, v, rr=0.612, a0=k * 120):
        a = math.radians(a0 + (u - 0.5) * 92)
        return Vector((math.sin(a) * rr, -math.cos(a) * rr, 0.68 + v * 2.15))
    p.add(fit_normals(sheet(lambda u, v: poster(-0.05 + 1.1 * u, -0.03 + 1.06 * v, 0.606), 6, 1), (math.sin(math.radians(k * 120)), -math.cos(math.radians(k * 120)), 0)).mat("plain", "#fff6e2", 0.6))
    p.add(fit_normals(sheet(lambda u, v: poster(u, v), 6, 1), (math.sin(math.radians(k * 120)), -math.cos(math.radians(k * 120)), 0)).mat("plain", c, 0.6, 0, 0.1))
    n0 = (math.sin(math.radians(k * 120)), -math.cos(math.radians(k * 120)), 0)
    if k == 0:  # 塔と月
        p.add(fit_normals(sheet(lambda u, v: poster(0.5 + (u - 0.5) * 0.62 * (1 - v) ** 1.9 + (u - 0.5) * 0.03, 0.08 + 0.76 * v, 0.640), 2, 7), n0).mat("plain", d, 0.6), fit_normals(sheet(lambda u, v: poster(0.76 + 0.12 * v * math.cos(2 * PI * u), 0.80 + 0.065 * v * math.sin(2 * PI * u), 0.640), 10, 1), n0).mat("plain", "#fff0b0", 0.6, 0, 0.3))
    elif k == 1:  # 船
        p.add(fit_normals(sheet(lambda u, v: poster(0.5 + (u - 0.5) * (0.45 + 0.3 * v), 0.2 + 0.14 * v, 0.640), 4, 1), n0).mat("plain", "#d8424e", 0.6), fit_normals(sheet(lambda u, v: poster(0.5 + 0.34 * u * (1 - v), 0.37 + 0.42 * v, 0.640), 2, 2), n0).mat("plain", d, 0.6))
    else:  # 花
        for a in range(6):
            t = a * PI / 3
            p.add(fit_normals(sheet(lambda u, v: poster(0.5 + 0.22 * math.cos(t) + 0.13 * v * math.cos(2 * PI * u), 0.58 + 0.12 * math.sin(t) + 0.07 * v * math.sin(2 * PI * u), 0.640), 8, 1), n0).mat("plain", d, 0.6))
        p.add(fit_normals(sheet(lambda u, v: poster(0.5 + (u - 0.5) * 0.05, 0.1 + 0.36 * v, 0.632), 1, 1), n0).mat("plain", "#2f7a52", 0.6))
p.glow((0, -0.7, 3.25), "#ffe0a0", 0.7).light((0, -0.9, 2.9), WARM, 1.8)

p = Prop("pa_bench", ao=0.5)
for s in (-1, 1):
    p.add(tube(bend([(s * 0.75, -0.24, 0), (s * 0.75, -0.18, 0.42), (s * 0.75, 0.16, 0.42), (s * 0.75, 0.28, 0.95)], 3), 0.032, 5).mat(*IRON), tube([(s * 0.75, 0.14, 0.42), (s * 0.75, 0.3, 0)], 0.032, 5).mat(*IRON))
for k in range(4):
    p.add(box(1.85, 0.085, 0.035).at(0, -0.17 + k * 0.105, 0.43).mat("hinoki", (0.35, 0.62, 0.45), 0.55))
for k in range(3):
    p.add(box(1.85, 0.03, 0.09).rx(-14).at(0, 0.20 + k * 0.035, 0.56 + k * 0.13).mat("hinoki", (0.35, 0.62, 0.45), 0.55))

# 黒板のお品書き
p = Prop("pa_menu", ao=0.4)
for s in (1, -1):
    q = [box(0.66, 0.035, 1.0).at(0, 0, 0).mat("hinoki", (0.62, 0.40, 0.26), 0.7), box(0.54, 0.02, 0.80).at(0, -0.016, 0.12).mat("plain", "#22302c", 0.8), sign("MENU", 0.17, "#fff3d0", 0.15).at(0, -0.03, 0.70),
         panes([(-0.2, 0.60 - k * 0.09, 0.2 - 0.07 * (k % 2), 0.625 - k * 0.09) for k in range(4)], -0.028).mat("plain", ("#ffd98a"), 0.8)]
    p.add(*[k.rx(-11).at(0, -0.2, 0).rz(0 if s > 0 else 180) for k in q])

# 丸い頭の車止め (3 m に 3 本)
p = Prop("pa_bollard", ao=0.4)
for x in (-1.2, 0, 1.2):
    p.add(lathe([(0.09, 0), (0.055, 0.12), (0.05, 0.72), (0.075, 0.76), (0.09, 0.86), (0.06, 0.95), (0, 0.98)], 7, False).at(x, 0, 0).mat(*LAMP))

# --- 入口の門 -------------------------------------------------------------------

# 植物のような鉄の柱と、ガラスの ひさし
p = Prop("gate_paris", ao=1.2, fine=2.5)
VINE = ("plain", "#2f8062", 0.4, 0.35)
for s in (-1, 1):
    p.add(box(1.1, 1.1, 0.7, 0.05).at(s * 4.95, 0, 0).mat(*TRIM), box(0.9, 0.9, 0.12, 0.03).at(s * 4.95, 0, 0.68).mat(*TRIM))
    p.add(limb([(s * 4.95, 0, 0.7), (s * 5.02, 0, 2.4), (s * 4.88, 0, 4.2), (s * 4.95, 0, 5.4), (s * 5.35, 0, 6.3)], [0.24, 0.15, 0.13, 0.13, 0.10], 8, 3).mat(*VINE))
    for z, r_ in ((0.95, 0.27), (2.5, 0.2), (4.3, 0.19)):
        p.add(lathe([(r_ * 0.7, -0.12), (r_, 0), (r_ * 0.7, 0.12)], 10, False, sharp=120).at(s * (4.95 + (0.06 if z == 2.5 else 0)), 0, z).mat(*VINE))
    # まがった茎の先の、花のような明かり
    p.add(limb([(s * 4.95, 0, 4.5), (s * 5.5, -0.1, 5.7), (s * 5.55, -0.3, 6.9), (s * 5.0, -0.6, 7.4), (s * 4.55, -0.75, 7.0)], [0.10, 0.09, 0.075, 0.06, 0.05], 7, 4).mat(*VINE))
    p.add(lathe([(0.05, 0.10), (0.17, 0.04), (0.24, -0.10), (0.20, -0.16)], 10, False).at(s * 4.52, -0.77, 6.9).mat(*VINE), ball(0.24, 12, 8).scale(1, 1, 1.35).at(s * 4.52, -0.77, 6.62).mat("plain", "#ff9c3a", 0.2, 0, 1.0))
    p.glow((s * 4.52, -0.95, 6.6), "#ffa040", 1.5).light((s * 4.4, -1.2, 5.8), "#ffb060", 4.2)
    for a, b, c in (((4.95, 3.2), (4.3, 4.3), (3.4, 4.95)), ((4.95, 1.6), (5.5, 2.4), (5.3, 3.2))):  # つる
        p.add(limb([(s * a[0], 0, a[1]), (s * b[0], 0, b[1]), (s * c[0], 0, c[1])], [0.09, 0.06, 0.045], 7, 5).mat(*VINE))
    for x, z, t in ((5.25, 3.25, -30), (4.45, 4.2, 40), (5.55, 5.3, -50)):  # 葉
        p.add(upright([(0, 0), (0.17, 0.2), (0.14, 0.45), (0, 0.7), (-0.14, 0.45), (-0.17, 0.2)], 0.05).ry(s * t).at(s * x, 0, z).mat("plain", "#55a878", 0.4, 0.2))
p.add(limb([(-4.95, 0, 5.0), (-2.4, 0, 4.92), (0, 0, 4.88), (2.4, 0, 4.92), (4.95, 0, 5.0)], [0.11, 0.11, 0.11], 8, 5).mat(*VINE))
shape = [(-3.0, 0.1), (-2.6, 0), (2.6, 0), (3.0, 0.1), (3.15, 0.75), (2.7, 1.25), (1.4, 1.5), (0, 1.6), (-1.4, 1.5), (-2.7, 1.25), (-3.15, 0.75)]
p.add(upright([(x * 1.05, z * 1.1 - 0.05) for x, z in shape], 0.16, 0.03).at(0, -0.05, 5.02).mat(*VINE), upright(shape, 0.24, 0.02).at(0, -0.05, 5.08).mat("plain", "#ffeec2", 0.45, 0, 0.35))
for t in (0, 180):
    p.add(sign("PARIS", 1.05, "#1f6a50", 0.05).at(0, -0.20 if t == 0 else -0.10, 5.30).rz(t))
# ガラスの扇。色ガラスを鉄の骨でとめる
C = Vector((0, 0.05, 5.0))
fan = lambda a, m: C + Vector((math.cos(a) * 5.5 * m, 0, math.sin(a) * 3.9 * m))
n = 14
for k in range(n):
    a0, a1 = PI * (0.06 + 0.88 * k / n), PI * (0.06 + 0.88 * (k + 1) / n)
    for m0, m1, c in ((0.42, 0.72, ("#8fd8d0", "#ffd98a")[k % 2]), (0.72, 0.97, ("#ffb36b", "#bfeadf")[k % 2])):
        q = Part([fan(a0, m0), fan(a1, m0), fan(a1, m1), fan((a0 + a1) / 2, m1 * (1.04 if m1 > 0.9 else 1)), fan(a0, m1)], [(0, 1, 2, 3, 4)])
        q = fit_normals(q, (0, -1, 0))
        back = q.copy()
        back.f, back.uv = [tuple(reversed(f)) for f in back.f], [list(reversed(f)) for f in back.uv]
        p.add(q.mat("plain", c, 0.1, 0.1, 0.42), back.mat("plain", c, 0.1, 0.1, 0.42))
for k in range(n + 1):
    a = PI * (0.06 + 0.88 * k / n)
    p.add(tube([fan(a, 0.36), fan(a, 1.0)], 0.045, 4, False).mat(*VINE), ball(0.09, 6, 4).at(*fan(a, 1.02)).mat(*GOLD))
for m, r_ in ((0.72, 0.04), (0.97, 0.07)):
    p.add(tube([fan(PI * (0.06 + 0.88 * k / 28), m) for k in range(29)], r_, 6, False).mat(*VINE))

p = Prop("paris_sill", ao=0.2, ground=False)
for k in range(12):
    p.add(box(0.93, 0.62, 0.30).at((k - 5.5) * 0.95, 0, -0.27).mat("granite", (1.0, 0.93, 0.82), 0.85, turn=True))

# --- 障害物 ---------------------------------------------------------------------

CRUST = lambda v: mix(srgb("#c8742a"), srgb("#f4c06a"), 0.5 + 0.5 * math.sin(v.x * 60 + v.y * 75 + v.z * 60))


def baguette(l, r_=0.05):
    q = limb([(-l / 2, 0, 0), (-l / 4, 0, 0.01), (l / 4, 0, 0.01), (l / 2, 0, 0)], [r_ * 0.35, r_, r_, r_ * 0.35], 7, 2)
    return q.mat("plain", (1, 1, 1), 0.75).grade(CRUST)


# パンの台。とびこえる
p = Prop("paris_low", ao=0.5)
p.add(box(1.84, 0.62, 0.07, 0.015).at(0, 0, 0.50).mat("hinoki", (0.9, 0.62, 0.40), 0.6), box(1.66, 0.46, 0.5).at(0, 0.02, 0).mat("hinoki", (0.66, 0.42, 0.26), 0.7))
for k in range(9):  # 赤と白の たれ布
    q = sheet(lambda u, v, k=k: Vector((-0.92 + (k + u) * 1.84 / 9, -0.325 - 0.012 * math.sin(PI * u), 0.56 - v * (0.24 + 0.07 * math.sin(PI * u)))), 4, 1, two=True, w=0.2, h=0.3)
    p.add(q.mat("fabric", ("#e8392f", "#fff6e8")[k % 2], 0.85, 0, 0.12))
    p.add(box(1.84 / 9, 0.64, 0.012).at(-0.92 + (k + 0.5) * 1.84 / 9, 0, 0.565).mat("fabric", ("#e8392f", "#fff6e8")[k % 2], 0.85, 0, 0.08))
p.add(sign("PAIN", 0.20, "#fff0c4", 0.3).at(0, -0.235, 0.06))
WICK = ("rope", "#d99a4e", 0.85)
for k, x in enumerate((-0.60, 0.0, 0.60)):
    p.add(lathe([(0.20, 0), (0.25, 0.09), (0.265, 0.17), (0.245, 0.17), (0.22, 0.06)], 12, False, sharp=60).scale(1.04, 0.95, 1).at(x, 0, 0.575).mat(*WICK), cyl(0.235, 0.02, 10).at(x, 0, 0.67).mat("plain", "#7a4a22", 0.9), tube([(x + 0.272 * math.sin(a), -0.25 * math.cos(a), 0.745) for a in (2 * PI * j / 12 for j in range(13))], 0.022, 4, False).mat("rope", "#b87632", 0.85))
for k, (dx, dy, t) in enumerate(((-0.10, 0.06, -14), (0.0, 0.08, 4), (0.10, 0.05, 16), (-0.05, -0.05, -6), (0.06, -0.05, 9))):  # 立てたバゲット
    p.add(baguette(0.38, 0.045).ry(90).ry(t).at(-0.60 + dx * 0.9, dy, 0.79))
for k in range(5):  # クロワッサン
    a = k * 1.26
    c = limb([(-0.115, 0.05, 0), (-0.06, -0.025, 0.012), (0, -0.045, 0.02), (0.06, -0.025, 0.012), (0.115, 0.05, 0)], [0.018, 0.042, 0.055, 0.042, 0.018], 6, 2).mat("plain", (1, 1, 1), 0.6).grade(lambda v: mix(srgb("#b8601e"), srgb("#ffc46a"), 0.5 + 0.5 * math.sin(v.x * 90)))
    p.add(c.rz(k * 70).at(math.cos(a) * 0.12, math.sin(a) * 0.11, 0.775) if k < 4 else c.at(0, -0.02, 0.86))
for x, y, z in ((-0.1, 0.05, 0.78), (0.11, 0.05, 0.78), (0.0, -0.08, 0.80)):  # 丸いパン
    p.add(ball(0.125, 10, 6).scale(1, 1, 0.75).at(0.60 + x, y, z).mat("plain", (1, 1, 1), 0.75).grade(lambda v: mix(srgb("#fff0cf"), srgb("#cf8036"), step(0.02, 0.05, abs(v.x - v.y - 0.60)))))

# カフェの日よけの看板。下をくぐる
p = Prop("paris_bar", ao=0.6)
for s in (-1, 1):
    p.add(cyl(0.07, 3.3, 10).at(s * 1.05, 0.08, 0).mat(*LAMP), lathe([(0.17, 0), (0.17, 0.08), (0.08, 0.16)], 10).at(s * 1.05, 0.08, 0).mat(*LAMP), ball(0.085, 9, 6).at(s * 1.05, 0.08, 3.33).mat(*GOLD))
p.add(box(2.16, 0.12, 1.30, 0.05, 2).at(0, 0.04, 1.20).mat("plain", "#ffc23c", 0.35, 0.3, 0.1), box(2.04, 0.03, 1.18, 0.01).at(0, -0.03, 1.26).mat("plain", "#8c1f24", 0.4, 0, 0.22))
p.add(text("CAFÉ", 0.62, 0.05, "#fff0c0", 0.7).at(0, -0.06, 1.70))
p.add(slab([(-0.17, 0), (0.12, 0), (0.17, 0.2), (-0.21, 0.2)], 0.03).rx(90).at(0, -0.05, 1.33).mat("plain", "#fff0c0", 0.4, 0, 0.55), tube([(0.13, -0.065, 1.38), (0.23, -0.065, 1.42), (0.21, -0.065, 1.50), (0.15, -0.065, 1.50)], 0.016, 5).mat("plain", "#fff0c0", 0.4, 0, 0.55))
for s in (-1, 1):
    p.add(tube(bend([(s * 0.40, -0.05, 1.42), (s * 0.60, -0.05, 1.50), (s * 0.82, -0.05, 1.40)], 3), 0.014, 5).mat("plain", "#ffc23c", 0.35, 0.3, 0.3))
awning(p, 0, 2.2, 3.22, 0.5, "#e8392f", "#fff6e8", 9, 0.42, 0.10, 0.18)
awning(p, 0, 2.2, 3.22, -0.34, "#e8392f", "#fff6e8", 9, 0.42, 0.10, 0.18)
for k in range(8):  # くぐる高さが分かる、黄色と黒のふち (五反田と同じ印)
    p.add(box(0.275, 0.14, 0.24).at(-0.9625 + k * 0.275, 0.02, 0.92).mat("plain", ("#d2a000", "#0c0b09")[k % 2], 0.9))
for s in (-1, 1):
    p.add(box(0.05, 0.05, 0.1).at(s * 0.8, 0.04, 1.14).mat(*LAMP))

# みどりの売店 (キオスク)。よける
p = Prop("paris_wall", ao=0.9, fine=2.2)
KIOSK = ("plain", "#1f7a5a", 0.38)
p.add(box(1.96, 3.12, 0.34, 0.03).mat("plain", "#174f3c", 0.45), box(1.80, 2.96, 2.3).at(0, 0, 0.3).mat(*KIOSK), box(2.0, 3.18, 0.14, 0.03).at(0, 0, 2.58).mat(*KIOSK), box(1.96, 3.14, 0.06).at(0, 0, 2.72).mat(*GOLD))
q = lathe([(1.40, 0), (1.34, 0.14), (1.06, 0.40), (0.62, 0.60), (0.26, 0.68), (0.20, 0.78)], 8, True, sharp=30).rz(22.5)
p.add(q.scale(0.755, 1.2, 0.85).at(0, 0, 2.78).mat("plain", "#2a9470", 0.35))
p.add(lathe([(0.17, 0), (0.19, 0.05), (0.07, 0.10), (0, 0.24)], 8).at(0, 0, 3.40).mat(*GOLD))
for s in (-1, 1):  # かどの柱
    for y in (-1.5, 1.5):
        p.add(cyl(0.075, 2.3, 8).at(s * 0.91, y, 0.32).mat("plain", "#2a9470", 0.35), ball(0.09, 8, 5).at(s * 0.91, y, 2.62).mat(*GOLD))
# 正面: 花がいっぱいの まど口
p.add(box(1.5, 0.04, 1.26).at(0, -1.47, 1.06).mat("plain", "#f7c477", 0.5, 0, 0.5), box(1.4, 0.16, 0.05).at(0, -1.50, 1.42).mat("hinoki", (0.8, 0.6, 0.42), 0.6), box(1.72, 0.40, 0.09, 0.02).at(0, -1.50, 0.98).mat(*TRIM))
p.add(sign("FLEURS", 0.27, "#fff0c0", 0.6).at(0, -1.605, 2.605), box(1.62, 0.05, 0.42, 0.02).at(0, -1.57, 2.55).mat("plain", "#174f3c", 0.4))
awning(p, 0, 1.84, 2.52, 0.24, "#ff86ac", "#fff6f0", 9, 0.24, -1.49, 0.15)
r = random.Random(21)
PETALS = ("#ff5d8a", "#ffd04a", "#ffffff", "#ff8a4a", "#b88cff", "#ff3f4a")


def bunch(x, y, z, size, c, pot, k):
    """バケツの花たば"""
    out = [cyl(size * 0.62, size * 1.3, 7, size * 0.8).at(x, y, z).mat("plain", pot, 0.35, 0.4), blob(size * 0.95, k, 0.25, 2, 1, (1, 1, 0.8)).at(x, y, z + size * 1.7).mat("plain", "#3f8a4a", 0.8)]
    for j in range(7):
        a, u = j * 2.4, 0.28 + 0.70 * (j / 7) ** 0.5
        out.append(ball(size * 0.42, 5, 3).scale(1, 1, 0.8).at(x + math.cos(a) * size * u, y + math.sin(a) * size * u, z + size * (2.55 - 0.75 * u)).mat("plain", c, 0.6, 0, 0.14))
    return out


for k in range(5):
    p.add(*bunch(-0.66 + k * 0.33, -1.52, 1.06, 0.15, PETALS[k % 6], "#cfd8dc", k))
for k in range(4):  # 奥の段と、つり下げた花
    p.add(*bunch(-0.50 + k * 0.33, -1.47, 1.45, 0.11, PETALS[(k + 2) % 6], "#d9a35a", k + 20))
for k in range(3):
    x = -0.45 + k * 0.45
    p.add(blob(0.10, k, 0.2, 2, 1).at(x, -1.50, 1.98).mat("plain", "#3f8a4a", 0.8), cyl(0.008, 0.24, 4).at(x, -1.50, 2.05).mat(*IRON))
    for j in range(5):
        p.add(ball(0.042, 5, 3).at(x + 0.09 * math.cos(j * 1.3), -1.58, 1.97 + 0.07 * math.sin(j * 1.3)).mat("plain", PETALS[(k * 2 + 1) % 6], 0.6, 0, 0.14))
for k in range(4):
    p.add(*bunch(-0.66 + k * 0.44, -1.44, 0.30, 0.19, PETALS[(k + 3) % 6], ("#8fb4c4", "#d9a35a")[k % 2], k + 9))
for s in (-1, 1):  # 横: 絵はがきの棚
    p.add(box(0.05, 2.5, 1.6, 0.02).at(s * 0.915, 0, 0.72).mat("plain", "#174f3c", 0.5))
    for i in range(3):
        for j in range(5):
            p.add(panes([(-0.18, 0, 0.18, 0.42)], -0.945).rz(90 * s).at(0, -0.94 + j * 0.47, 0.80 + i * 0.5).mat("plain", ("#ffcf6b", "#ff9a86", "#8fd0e8", "#fff3da", "#c7a4e8", "#9fd89a")[(i * 2 + j * 5 + 3 * (s > 0)) % 6], 0.6, 0, 0.12))
    p.add(ball(0.09, 9, 6).at(s * 0.86, -1.60, 2.42).mat("plain", "#fff0c8", 0.3, 0, 1.0))
    p.glow((s * 0.86, -1.72, 2.42), "#ffd890", 0.55)

# 小さな丸い車 (正面が -Y)。屋根にバゲット
p = Prop("paris_mover", ao=0.6)


def lump(rx, ry, rz, x, y, z, k=2.6):
    """角の丸い、ふくらんだ箱"""
    q = ball(1, 28, 18)
    return q.warp(lambda v: v / max(1e-6, (abs(v.x) ** k + abs(v.y) ** k + abs(v.z) ** k) ** (1 / k))).scale(rx, ry, rz).at(x, y, z)


parts = [lump(0.66, 0.92, 0.27, 0, 0, 0.50, 3.2), lump(0.50, 0.42, 0.22, 0, -0.50, 0.66, 2.3), lump(0.52, 0.42, 0.20, 0, 0.52, 0.66, 2.3), lump(0.58, 0.58, 0.40, 0, 0.10, 0.84, 2.7)]
parts += [lump(0.21, 0.33, 0.25, s * 0.62, y, 0.44, 2.3) for s in (-1, 1) for y in (-0.56, 0.58)]
body = meld(parts, 0.022, 4, 1600)
SKYB, CREAM = srgb("#58b8d8"), srgb("#fff2d6")
p.add(body.mat("plain", (1, 1, 1), 0.16, 0, 0.06).grade(lambda v: mix(SKYB, CREAM, step(1.10, 1.15, v.z))))
GLASS = ("plain", "#22323f", 0.04)


def window(turn, x0, x1, z0, z1, taper=0.0, out=0.020, m=GLASS):
    """車体にぴったり そわせた窓。turn = その面が正面になる向き"""
    skin = Face(body.copy().rz(-turn))
    def fn(u, v):
        x = x0 + (x1 - x0) * u
        k = 1 - taper * v
        q, n = skin.at((x0 + x1) / 2 + (x - (x0 + x1) / 2) * k, z0 + (z1 - z0) * v)
        return q + n * out
    p.add(fit_normals(sheet(fn, 10, 5), (0, -1, 0)).rz(turn).mat(*m))


window(0, -0.40, 0.40, 0.89, 1.10, 0.16)
window(180, -0.40, 0.40, 0.90, 1.10, 0.16)
for t in (90, -90):
    k = 1 if t == 90 else -1
    window(t, *sorted((k * -0.26, k * 0.07)), 0.87, 1.09, 0.10)
    window(t, *sorted((k * 0.13, k * 0.42)), 0.87, 1.09, 0.10)
for s in (-1, 1):
    for y in (-0.56, 0.58):
        for q in wheel(0.25, 0.17, "#fff2d6"):
            p.add(q.at(s * 0.70, y, 0))
    p.add(lathe([(0.145, 0), (0.15, 0.05), (0.13, 0.07)], 16).rx(90).at(s * 0.47, -0.80, 0.66).mat("plain", "#eef2f4", 0.2, 0.8), lathe([(0.125, 0), (0.07, 0.035), (0, 0.045)], 16, False).rx(90).at(s * 0.47, -0.868, 0.66).mat("plain", "#fff6d8", 0.1, 0, 0.95))
    p.glow((s * 0.47, -0.96, 0.66), "#fff0c0", 0.42)
    p.add(ball(0.07, 8, 6).scale(0.8, 0.5, 1).at(s * 0.70, -0.34, 0.92).mat("plain", "#eef2f4", 0.2, 0.7), ball(0.05, 7, 5).at(s * 0.5, 0.92, 0.62).mat("plain", "#ff2a1c", 0.3, 0, 0.7))
for y, k in ((-0.93, 1), (0.93, -1)):
    p.add(limb([(-0.72, y + k * 0.10, 0.34), (-0.4, y, 0.34), (0.4, y, 0.34), (0.72, y + k * 0.10, 0.34)], [0.045, 0.05, 0.045], 8, 3).mat("plain", "#eef2f4", 0.2, 0.8))
p.add(face_line := Face(body).line(smile(0.20, 0, 0.53, 0.05), 0.022).mat("plain", "#eef2f4", 0.2, 0.7))
p.add(box(0.34, 0.02, 0.12, 0.01).at(0, -0.975, 0.28).mat("plain", "#fff6e2", 0.5), sign("PARIS", 0.075, "#26406e", 0).at(0, -0.990, 0.30))
for x in (-0.33, 0.33):  # 屋根の荷台
    p.add(tube([(x, -0.22, 1.18), (x, -0.22, 1.245), (x, 0.42, 1.245), (x, 0.42, 1.18)], 0.016, 5).mat("plain", "#c9a26a", 0.5))
for y in (-0.22, 0.10, 0.42):
    p.add(tube([(-0.36, y, 1.245), (0.36, y, 1.245)], 0.016, 5).mat("plain", "#c9a26a", 0.5))
for k, x in enumerate((-0.22, -0.07, 0.08, 0.22)):
    p.add(baguette(0.82, 0.062).rz(90 + (k - 1.5) * 4).at(x, 0.08 + 0.03 * (k % 2), 1.30))
p.add(tube([(-0.32, 0.02, 1.25), (-0.2, 0.02, 1.36), (0.2, 0.02, 1.36), (0.32, 0.02, 1.25)], 0.016, 5).mat("plain", "#e8392f", 0.6))
