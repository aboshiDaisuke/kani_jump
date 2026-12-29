"""京都: 紅葉のさかりの、金色の午後 の小物と障害物。正面は -Y。

町家は間口 6 m。木・土かべ・いぶしがわら・朱色を基本に、もみじの赤と金で いろどる。
もみじの葉は桜の絵を赤や金に染める (小さい花の形が、遠目には もみじの葉に見える)。
"""
from shapes import *

rng = random.Random(794)
SHU, INK, GOLD, WOOD, DARK, TILE = "#dc3a1c", "#1d1715", "#e2ab38", "#6b4430", "#43302a", "#59616b"
LACQ = ("plain", SHU, 0.38, 0.0, 0.05)
STONE = ("granite", (0.90, 0.89, 0.84), 0.9)
MAPLE = [(0.52, 0.030, 0.012), (0.82, 0.075, 0.015), (0.95, 0.25, 0.02), (0.95, 0.60, 0.04)]  # 赤 → 金


# --- 部品 -------------------------------------------------------------------

solid_text = text


def text(*a, **k):
    """文字の、見える正面だけを残す (うらと横は板にかくれる)"""
    q = solid_text(*a, **k)
    keep = [i for i, g in enumerate(q.f) if newell([q.v[j] for j in g]).normalized().y < -0.5]
    q.f = [q.f[i] for i in keep]
    return q


def studs(n, step, w, d, h, y, z):
    """ならんだ短い角材。正面・両わき・下の面だけ。y = 正面の位置、奥へ d"""
    v, f = [], []
    for k in range(n):
        x, b = (k + 0.5 - n / 2) * step, len(v)
        for zz in (z, z + h):
            v += [(x - w / 2, y + d, zz), (x - w / 2, y, zz), (x + w / 2, y, zz), (x + w / 2, y + d, zz)]
        f += [(b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b + 2, b + 1, b)]
    return Part(v, f)

def slats(x0, x1, n, z, h, y, w=0.05, d=0.06):
    """縦の格子。見えない裏と上下の面を省いて、全部で 1 つの部品にする"""
    v, f = [], []
    for k in range(n):
        x, b = x0 + (x1 - x0) * (k + 0.5) / n, len(v)
        for a, c in ((-w / 2, y + d), (-w / 2, y), (w / 2, y), (w / 2, y + d)):
            v += [(x + a, c, z), (x + a, c, z + h)]
        f += [(b, b + 2, b + 3, b + 1), (b + 2, b + 4, b + 5, b + 3), (b + 4, b + 6, b + 7, b + 5)]
    return Part(v, f)


def rafters(x0, x1, step, y0, y1, z0, z1, w=0.07, h=0.09):
    """軒うらの たる木。下と両わきの面だけ"""
    v, f = [], []
    n = max(2, round((x1 - x0) / step))
    for k in range(n):
        x, b = x0 + (x1 - x0) * (k + 0.5) / n, len(v)
        for a, c in ((-w / 2, h), (-w / 2, 0), (w / 2, 0), (w / 2, h)):
            v += [(x + a, y0, z0 + c), (x + a, y1, z1 + c)]
        f += [(b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 5, b + 4), (b + 4, b + 5, b + 7, b + 6)]
        f.append((b, b + 2, b + 4, b + 6))
    return Part(v, f)


def slope(p, w, y0, y1, z0, z1, over=0.12, tint=(1, 1, 1), round_=True, thick=0.13):
    """かわら屋根の片流れ。軒先 (y0, z0) から棟 (y1, z1) へ、少しそる"""
    L = w + 2 * over

    def fn(u, v):
        return Vector(((u - 0.5) * L, y0 + (y1 - y0) * v, z0 + (z1 - z0) * (0.80 * v + 0.20 * v * v)))
    p.add(fit_normals(sheet(fn, max(3, round(L / 1.2)), 4, thick=thick, w=L, h=math.hypot(y1 - y0, z1 - z0)), (0, -0.4 if y1 > y0 else 0.4, 1)).mat("kawara", tint, 0.42, 0, 0.32))
    if round_:  # 軒先の丸がわらを 1 つの部品で
        n, v, f = round(L / 0.27), [], []
        for k in range(n):
            x, b = (k + 0.5 - n / 2) * L / n, len(v)
            v += [(x + 0.072 * math.cos(j * PI / 4), y0 - 0.02, z0 - 0.05 + 0.072 * math.sin(j * PI / 4)) for j in range(8)]
            f.append(tuple(range(b, b + 8)))
        p.add(fit_normals(Part(v, f), (0, -1, 0)).mat("plain", "#616b76", 0.45, 0, 0.05))


def hip(w, d, z0, z1, tw, td, lift=0.3, nu=8, nv=3, thick=0.16, layer="kawara", tint=(1, 1, 1), rough=0.5, rib=TILE, emit=0.32):
    """四方へ流れる、軒の反った屋根。w・d = 軒の大きさ、tw・td = 上の平らな所の大きさ"""
    out = []

    def edge(A, B, TA, TB, s, v):
        z = z0 + (z1 - z0) * (0.66 * v + 0.34 * v * v) + lift * abs(s) ** 3 * (1 - v) ** 2
        return Vector((s * (A + (TA - A) * v), -(B + (TB - B) * v), z))
    for k, (A, B, TA, TB) in enumerate(((w / 2, d / 2, tw / 2, td / 2), (d / 2, w / 2, td / 2, tw / 2)) * 2):
        q = sheet(lambda u, v, a=(A, B, TA, TB): edge(*a, u * 2 - 1, v), nu if A >= B else max(4, nu - 2), nv, thick=thick, w=A * 2, h=math.hypot(B - TB, z1 - z0))
        out.append(fit_normals(q, (0, -0.4, 1)).mat(layer, tint, rough, 0, emit).rz(k * 90))
    for sx in (-1, 1):
        for sy in (-1, 1):
            pts = []
            for i in range(5):
                q = edge(w / 2, d / 2, tw / 2, td / 2, 1, i / 4)
                pts.append((sx * q.x, sy * -q.y, q.z + 0.05))
            out.append(tube(pts, 0.11, 5).mat("plain", rib, 0.5))
    return out


def tile_ridge(w, y, z, h=0.3, d=0.26):
    """棟。両はしに鬼がわら"""
    out = [box(w, d, h, 0.03).at(0, y, z).mat("plain", TILE, 0.5), tube([(-w / 2, y, z + h), (w / 2, y, z + h)], d * 0.42, 7).mat("plain", TILE, 0.45)]
    for s in (-1, 1):
        out.append(upright([(-0.2, 0), (0.2, 0), (0.24, 0.3), (0.12, 0.5), (-0.12, 0.5), (-0.24, 0.3)], 0.12, 0.02).rz(90).at(s * w / 2, y, z - 0.02).mat("plain", TILE, 0.45))
    return out


def chochin(r, h, word=None, color="#fff1d2", ink=INK, emit=0.55, n=12, m=6):
    """紙のちょうちん。上の端が原点からぶら下がる"""
    prof = [(r * (0.56 + 0.44 * math.sin(PI * (0.08 + 0.84 * i / m)) ** 0.6), h * i / m) for i in range(m + 1)]
    out = [lathe(prof, n, False, sharp=180).mat("washi", color, 0.75, 0, emit)]
    for z in (-0.03, h - 0.02):
        out.append(cyl(r * 0.60, 0.05, n - 4).at(0, 0, z).mat("plain", INK, 0.4))
    out = [q.at(0, 0, -h - 0.06) for q in out]
    if word:
        k = min(h * 0.62 / len(word), r * 1.2)
        for i, ch in enumerate(word):
            out.append(text(ch, k, 0.02, ink, 0.0, 0.7).at(0, -r - 0.004, -0.06 - h / 2 + (len(word) / 2 - i - 1) * k * 1.04))
            out[-1].keep = False
    out.append(cyl(0.008, 0.07, 4).at(0, 0, -0.07).mat("plain", INK, 0.6))
    return [q.wind(hang, False) for q in out]


def cloth(w, h, cuts, color, word="", ink="#fff6e4", emit=0.04, k=0.5):
    """無地ののれん。上の中央が原点。文字を 1 枚ずつに染めぬく"""
    out, move = [], lambda v: 0.12 * max(0, min(1, -v.z / h))
    for i in range(cuts):
        x = (i + 0.5 - cuts / 2) * w / cuts
        out.append(sheet(lambda u, v, x=x: Vector((x + (u - 0.5) * w / cuts * 0.95, 0, -h * (1 - v))), 2, 3, two=True, w=w / cuts, h=h).mat("fabric", color, 0.92, 0, emit).wind(move))
    for i, ch in enumerate(word):
        s = min(w / cuts * 0.8, h * k)
        x = (i + 0.5 - len(word) / 2) * w / cuts
        out.append(text(ch, s, 0.012, ink, 0.12, 0.8).at(x, -0.012, -h * 0.5 - s * 0.45).wind(move))
        out[-1].keep = False
    out.append(tube([(-w / 2 - 0.12, 0, 0.0), (w / 2 + 0.12, 0, 0.0)], 0.026, 6).mat("bamboo", (0.95, 0.85, 0.6), 0.6))
    return out


def wagasa(r, c, ring="#fff4e0", n=18):
    """開いた和がさ。石づきが上 (+Z)、骨の先が z = 0"""
    q = lathe([(r, 0), (r * 0.80, r * 0.15), (r * 0.56, r * 0.30), (r * 0.28, r * 0.43), (0.03, r * 0.50)], n, False, sharp=25)
    q.mat("washi", (1, 1, 1), 0.6, 0, 0.12).grade(lambda v: srgb(c))
    band = lathe([(r * 0.80, r * 0.156), (r * 0.56, r * 0.306)], n, False, sharp=25).mat("plain", ring, 0.6, 0, 0.12)
    under = q.copy()
    under.f, under.uv = [tuple(reversed(g)) for g in under.f], [list(reversed(g)) for g in under.uv]
    under.at(0, 0, -0.012)
    return [q, band, under, cyl(0.045, 0.09, 8).at(0, 0, r * 0.49).mat("plain", INK, 0.5), cyl(0.014, r * 1.15, 5).at(0, 0, -r * 0.68).mat("bamboo", (0.9, 0.8, 0.55), 0.6)]


def sweets(p, x, y, w, z0=0.45):
    """だんご と おまんじゅうの棚。3 段"""
    for j in range(3):
        z, yy = z0 + j * 0.30, y + j * 0.26
        p.add(box(w, 0.30, 0.05).at(x, yy, z).mat("hinoki", (0.95, 0.72, 0.50), 0.8), box(w, 0.03, 0.26).at(x, yy + 0.14, z - 0.26).mat("darkwood", (1, 0.9, 0.8), 0.8))
        n = round(w / 0.24)
        for k in range(n):
            c = (("#ff9fb8", "#fff4e2", "#9ccb62"), ("#f6ead2", "#b9783e"), ("#e8573a", "#ffd366", "#fff4e2"))[j][k % (2 if j == 1 else 3)]
            p.add(lathe([(0.085, 0), (0.075, 0.07), (0, 0.11)], 6, False, sharp=180).at(x + (k + 0.5 - n / 2) * w / n, yy - 0.02, z + 0.05).mat("plain", c, 0.5, 0, 0.12))


def dogfence(w):
    """いぬやらい。通りぞいの、丸くそった竹のかこい"""
    prof = lambda v: (-0.10 - 0.60 * math.cos(v * PI / 2) ** 0.9, 0.98 * math.sin(v * PI / 2))
    out = [fit_normals(sheet(lambda u, v: Vector(((u - 0.5) * w, *prof(v))), 2, 6, w=w * 0.55, h=1.2 * 0.55), (0, -1, 0.3)).mat("bamboo", (1.0, 0.86, 0.58), 0.6)]
    n = max(3, round(w / 0.55))
    for k in range(n + 1):
        x = (k / n - 0.5) * (w - 0.05)
        out.append(tube([(x, *(Vector(prof(i / 5)) + Vector((-0.02, 0.01)))) for i in range(6)], 0.028, 4, False).mat("bamboo", (0.75, 0.60, 0.38), 0.7))
    out.append(tube([(-w / 2, -0.12, 0.99), (w / 2, -0.12, 0.99)], 0.035, 6).mat("bamboo", (0.85, 0.7, 0.45), 0.6))
    for s in (-1, 1):
        pts = [(s * w / 2, *prof(i / 6)) for i in range(7)] + [(s * w / 2, -0.08, 0)]
        out.append(fit_normals(Part(pts, [tuple(range(8))]), (s, 0, 0)).mat("bamboo", (0.6, 0.48, 0.32), 0.7))
    return out


def star(r, n=5):
    """もみじの葉 1 枚ぶんの、ひらたい星形"""
    v = [(math.sin(i * PI / n) * (r if i % 2 == 0 else r * 0.42), math.cos(i * PI / n) * (r if i % 2 == 0 else r * 0.42), 0) for i in range(2 * n)]
    return Part(v + [(0, 0, 0.004)], [(2 * n, (i + 1) % (2 * n), i) for i in range(2 * n)])


# --- 町家 -------------------------------------------------------------------

def machiya(name, bays, up, wall, tone, wood=WOOD, word="おちゃ", dye="#27467c", board=None, roofboard=None, lamp="茶", hang_=None, udatsu=True, W=6.0):
    """町家 1 軒。bays = 1 階の区画 (koshi 格子 / inu 格子と いぬやらい / door のれんの入り口 / shop 店先)、up = 2 階 (mushiko / sudare / koshi)"""
    p = Prop(name, ao=1.5, fine=3.0)
    H, D = 5.15, 7.2
    wd = lambda c=wood, r=0.7: ("plain", c, r)
    # 奥の箱と、両わきの焼き杉
    p.add(box(W - 0.04, D - 0.75, H).at(0, D / 2 + 0.36, 0).mat(wall, tone, 0.9))
    for s in (-1, 1):
        p.add(box(0.05, D - 0.7, 2.7).at(s * (W / 2 - 0.01), D / 2 + 0.36, 0).mat("darkwood", (0.62, 0.52, 0.46), 0.85))
        p.add(fit_normals(Part([(s * (W / 2 - 0.02), 0.02, H - 0.02), (s * (W / 2 - 0.02), D, H - 0.02), (s * (W / 2 - 0.02), 3.7, 6.85)], [(0, 1, 2)]), (s, 0, 0)).mat(wall, tone, 0.9))
        for y in (2.0, 3.8, 5.6):
            p.add(box(0.05, 0.14, H - 2.7).at(s * (W / 2 - 0.005), y, 2.7).mat(*wd()))
        for z in (2.68, 4.1, H - 0.12):
            p.add(box(0.06, D - 0.7, 0.13).at(s * (W / 2 - 0.004), D / 2 + 0.36, z).mat(*wd()))
        p.add(box(0.17, 0.42, 3.1).at(s * (W / 2 - 0.09), 0.18, 0).mat(*wd()))
    # 1 階
    p.add(box(W - 0.1, 0.55, 0.24, 0.02).at(0, 0.2, 0).mat(*STONE), box(W, 0.2, 0.22).at(0, 0.02, 2.52).mat(*wd()), box(W - 0.3, 0.06, 0.4).at(0, 0.1, 2.74).mat(wall, tone, 0.9))
    n = len(bays)
    bw = (W - 0.3) / n
    for k, kind in enumerate(bays):
        x = (k + 0.5) * bw - (W - 0.3) / 2
        if k:
            p.add(box(0.13, 0.18, 2.3).at(x - bw / 2, 0.06, 0.24).mat(*wd()))
        if kind in ("koshi", "inu"):
            p.add(box(bw, 0.04, 2.3).at(x, 0.30, 0.24).mat("plain", "#ffdca0", 0.8, 0, 0.42), box(bw - 0.12, 0.08, 0.48).at(x, 0.05, 0.24).mat("darkwood", (0.95, 0.72, 0.58), 0.8))
            p.add(slats(x - bw / 2 + 0.06, x + bw / 2 - 0.06, round(bw / 0.135), 0.72, 1.8, 0.0, 0.06, 0.07).mat(*wd()))
            for z in (0.72, 1.55, 2.32):
                p.add(box(bw - 0.12, 0.05, 0.06).at(x, 0.04, z).mat(*wd()))
            if kind == "inu":
                p.add(*[q.at(x, 0, 0) for q in dogfence(bw - 0.1)])
        elif kind == "door":
            p.add(box(bw, 0.04, 2.3).at(x, 0.42, 0.24).mat("plain", "#33241c", 0.9), box(bw - 0.1, 0.62, 0.14, 0.03).at(x, -0.28, 0).mat(*STONE))
            for s in (-1, 1):
                p.add(quad("shoji", bw / 2 - 0.08, 1.5, 0.55, (1, 0.93, 0.78), 0.8).at(x + s * bw / 4, 0.34 + 0.02 * s, 0.84), box(bw / 2 - 0.08, 0.04, 0.58).at(x + s * bw / 4, 0.35, 0.26).mat("hinoki", (0.75, 0.52, 0.36), 0.8))
            p.add(*[q.at(x, -0.10, 2.46) for q in cloth(bw - 0.16, 0.92, max(3, len(word)), dye, word)])
            p.light((x, -0.7, 1.9), (1.0, 0.72, 0.40), 2.2)
        else:  # 店先
            p.add(box(bw - 0.05, 0.04, 2.2).at(x, 1.15, 0.24).mat("plain", "#f2d9ab", 0.8, 0, 0.30), box(bw - 0.05, 1.0, 0.04).at(x, 0.65, 2.46).mat("plain", "#e8c892", 0.8, 0, 0.35))
            for s in (-1, 1):
                p.add(box(0.03, 0.9, 2.2).at(x + s * (bw / 2 - 0.04), 0.7, 0.24).mat("plain", "#c79c6a", 0.8, 0, 0.1))
            sweets(p, x, 0.0, bw - 0.16)
            for s in (-0.25, 0.25):
                p.add(box(bw * 0.4, 0.03, 0.44).at(x + s * bw, 1.11, 1.55).mat("hinoki", (0.8, 0.58, 0.40), 0.8), box(bw * 0.32, 0.03, 0.30).at(x + s * bw, 1.09, 1.62).mat("plain", ("#fff3dc", "#f0c25a")[s > 0], 0.7, 0, 0.2))
            p.light((x, -0.6, 1.9), (1.0, 0.74, 0.44), 2.8)
    # 1 階の ひさし
    slope(p, W, -1.05, 0.42, 2.78, 3.32, 0.0)
    p.add(rafters(-W / 2 + 0.05, W / 2 - 0.05, 0.46, -0.98, 0.2, 2.62, 3.0).mat(*wd()), box(W, 0.09, 0.12).at(0, -1.0, 2.62).mat(*wd()))
    # 2 階
    p.add(box(W - 0.06, 0.14, 0.14).at(0, 0.3, 4.92).mat(*wd()), box(W - 0.06, 0.10, 0.12).at(0, 0.33, 3.34).mat(*wd()))
    u = W - 0.9
    if up == "mushiko":  # 虫かご窓: 土かべの、太いしま
        for s in (-1, 1):
            p.add(box(u * 0.42, 0.06, 0.92).at(s * u * 0.25, 0.35, 3.66).mat("plain", "#2a211d", 0.9))
            p.add(slats(s * u * 0.25 - u * 0.21, s * u * 0.25 + u * 0.21, 13, 3.66, 0.92, 0.24, 0.095, 0.10).mat(wall, tone, 0.9))
            for z in (3.56, 4.58):
                p.add(box(u * 0.42 + 0.16, 0.12, 0.10, 0.03).at(s * u * 0.25, 0.30, z).mat(wall, tone, 0.9))
    else:
        m = 3
        for k in range(m):
            x, w = (k + 0.5 - m / 2) * u / m, u / m - 0.12
            p.add(quad("shoji", w, 1.35, 0.5, (1, 0.92, 0.74), 0.8).at(x, 0.33, 3.50))
            if up == "sudare":  # 巻き上げの高さが ちがう すだれ
                h = (1.30, 0.92, 1.18)[k]
                q = sheet(lambda a, b, h=h, x=x, w=w: Vector((x + (a - 0.5) * w * 1.04, 0.10, 4.90 - h * (1 - b))), 1, 4, two=True, w=h * 0.6, h=w * 0.6)
                q.uv = [[(c[1] / (w * 0.6) * h * 0.55, c[0] / (h * 0.6) * w * 0.55) for c in g] for g in q.uv]
                p.add(q.mat("bamboo", (1.0, 0.84, 0.52), 0.8, 0, 0.06).wind(lambda v: 0.05 * max(0, (4.9 - v.z) / 1.3)))
                p.add(tube([(x - w * 0.53, 0.09, 4.90 - h), (x + w * 0.53, 0.09, 4.90 - h)], 0.03, 5).mat("bamboo", (0.8, 0.6, 0.35), 0.7))
                for a in (-0.3, 0.3):
                    p.add(box(0.05, 0.012, h).at(x + a * w, 0.085, 4.90 - h).mat("plain", "#7a2f22", 0.8))
            else:
                p.add(slats(x - w / 2, x + w / 2, round(w / 0.14), 3.46, 1.45, 0.20, 0.05, 0.06).mat(*wd()))
        for k in range(m + 1):
            p.add(box(0.11, 0.14, 1.6).at((k - m / 2) * u / m, 0.27, 3.36).mat(*wd()))
        if up == "sudare":
            p.add(slats(-u / 2, u / 2, 22, 3.40, 0.42, -0.02, 0.035, 0.035).mat(*wd()), box(u + 0.1, 0.07, 0.06).at(0, 0, 3.82).mat(*wd()))
    slope(p, W, -0.72, 3.7, 5.18, 6.98, 0.0)
    slope(p, W, D + 0.5, 3.7, 5.18, 6.98, 0.0, round_=False)
    p.add(rafters(-W / 2 + 0.05, W / 2 - 0.05, 0.46, -0.66, 0.36, 5.02, 5.44).mat(*wd()), box(W, 0.09, 0.12).at(0, -0.67, 5.02).mat(*wd()))
    p.add(*tile_ridge(W - 0.1, 3.7, 6.98))
    p.add(box(W, 0.06, 0.36).at(0, 0.42, 5.08).mat("plain", DARK, 0.8), box(W, 0.06, 0.16).at(0, D - 0.1, 5.08).mat("plain", DARK, 0.8))  # 屋根と かべのすき間
    if udatsu:  # うだつ: 両はしの、小さな屋根つきの かべ
        for s in (-1, 1):
            x = s * (W / 2 - 0.13)
            p.add(box(0.22, 0.95, 1.56, 0.02).at(x, -0.18, 3.34).mat("stucco", (1.0, 0.97, 0.90), 0.85), box(0.34, 1.12, 0.10).at(x, -0.2, 4.88).mat("plain", TILE, 0.5), box(0.24, 0.05, 0.3).at(x, -0.66, 4.3).mat("plain", TILE, 0.6))
            p.add(tube([(x, -0.80, 5.02), (x, 0.3, 5.02)], 0.09, 6).mat("plain", TILE, 0.45))
    if board:  # 看板の絵
        p.add(box(3.7, 0.14, 0.98, 0.02).at(0, -0.62, 3.20).mat("plain", "#3a2a20", 0.5), quad(board, 3.5, 0.84, 0.25, (1, 0.96, 0.9)).at(0, -0.70, 3.27))
    if roofboard:  # ひさしの上の、木の看板
        L = 0.72 * len(roofboard) + 0.5
        p.add(box(L, 0.12, 0.92).at(0, -0.55, 3.22).mat("hinoki", (0.80, 0.55, 0.36), 0.7), box(L + 0.24, 0.42, 0.08).at(0, -0.55, 4.14).mat("plain", TILE, 0.5))
        p.add(text(roofboard, 0.66, 0.05, "#fff0cc", 0.12).at(0, -0.62, 3.32))
    if hang_:  # 道へつき出す縦の看板
        x = W / 2 - 0.62
        p.add(box(0.12, 0.54, 1.9, 0.02).at(x, -1.32, 3.02).mat("plain", "#33251e", 0.5), box(0.05, 1.0, 0.06).at(x, -0.6, 4.72).mat("plain", INK, 0.5))
        for s in (-1, 1):
            p.add(quad(hang_, 0.46, 1.82, 0.35).rz(-90 * s).at(x - s * 0.066, -1.32, 3.06))
    if lamp:
        x = -W / 2 + 0.62
        p.add(*[q.at(x, -0.86, 2.62) for q in chochin(0.23, 0.62, lamp)])
        p.glow((x, -1.12, 2.26), "#ffc67c", 0.55).light((x, -1.0, 2.2), (1.0, 0.66, 0.34), 1.6)
    return p


machiya("ky_machi1", ("koshi", "door", "inu"), "mushiko", "stucco", (0.96, 0.80, 0.56), WOOD, "おちゃ", "#27467c", None, "おちゃ", "茶")
machiya("ky_machi2", ("shop", "door"), "sudare", "stucco", (0.98, 0.95, 0.88), DARK, "だんご", "#a8322a", None, "だんご", "甘", None, False)
machiya("ky_machi3", ("inu", "door", "koshi"), "koshi", "stucco", (0.90, 0.60, 0.42), "#8a4028", "そば", "#33302e", "soba", None, "そば", "v_soba")
machiya("ky_machi4", ("inu", "inu", "door"), "sudare", "stucco", (0.94, 0.86, 0.70), WOOD, "やど", "#5a3a78", None, None, "宿", "v_inn")
machiya("ky_machi5", ("door", "shop"), "koshi", "stucco", (0.92, 0.74, 0.50), DARK, "きょうと", "#1f6a58", None, "きょうと", "京", None, False)


# --- 塔と寺 -------------------------------------------------------------------

def storey(p, w, d, z, h, n, wall="#f3ead6", post=SHU, green="#3f7a5c", m=None):
    """朱の柱と白い かべの 1 階ぶん。n = 正面の間の数"""
    p.add(box(w, d, h).at(0, 0, z).mat("plain", wall, 0.85, 0, 0.14))
    for k, (A, B) in enumerate(((w, d), (d, w), (w, d), (d, w))):
        c = n if k % 2 == 0 else (m or n)
        g = (A - 0.12) / c
        q = [slats(-A / 2 + 0.06 - g / 2, A / 2 - 0.06 + g / 2, c + 1, z, h, -B / 2 - 0.09, 0.24, 0.10).mat("plain", post, 0.5)]
        q += [studs(1, 1, A + 0.2, 0.14, 0.2, -B / 2 - 0.12, z + zz).mat("plain", post, 0.5) for zz in (0.0, h * 0.62, h - 0.2)]
        for i in range(c):
            x, a = -A / 2 + (i + 0.5) * A / c, A / c
            if c % 2 and i == c // 2:
                q.append(box(a - 0.26, 0.06, h * 0.62 - 0.2).at(x, -B / 2 - 0.02, z + 0.2).mat("darkwood", (0.95, 0.60, 0.42), 0.7))
            else:
                q.append(slats(x - a / 2 + 0.16, x + a / 2 - 0.16, 4, z + h * 0.26, h * 0.34, -B / 2 - 0.05, 0.06, 0.05).mat("plain", green, 0.6))
        p.add(*[g.rz(k * 90) for g in q])


def brackets(p, w, d, W2, D2, z, h, color=SHU):
    """軒を支える組み物。さかさの台形を 2 段"""
    for i in range(2):
        t = (i + 1) / 2
        p.add(box(w + (W2 - w) * t, d + (D2 - d) * t, h * 0.34).at(0, 0, z + i * h * 0.5 + h * 0.12).mat("plain", color if i else "#f3ead6", 0.6))
    n = max(3, round(W2 / 1.1))
    m = max(2, round(D2 / 1.1))
    for k in range(4):
        c, L, y = (n, W2, d / 2 + (D2 - d) * 0.42) if k % 2 == 0 else (m, D2, w / 2 + (W2 - w) * 0.42)
        p.add(studs(c, L / c, 0.2, 0.4, h * 0.9, -y, z).mat("plain", color, 0.6).rz(k * 90))


# 五重塔。坂の上の、古い木の塔
p = Prop("ky_pagoda", ao=2.4)
p.add(box(8.4, 8.4, 0.5, 0.04).mat("stonewall", (1.0, 0.97, 0.9), 0.9), box(7.4, 7.4, 0.5, 0.04).at(0, 0, 0.5).mat(*STONE))
z = 1.0
for i in range(5):
    w = 5.0 - i * 0.46
    storey(p, w, w, z, 2.0 - i * 0.12, 3, "#efe2c8", "#7a4630", "#4a6a52")
    z += 2.0 - i * 0.12
    brackets(p, w, w, w + 1.5, w + 1.5, z, 0.55, "#7a4630")
    e = w + 3.5
    p.add(*hip(e, e, z + 0.42, z + 1.62, w - 0.9 if i < 4 else 0.5, w - 0.9 if i < 4 else 0.5, 0.42, 6, 2))
    for s in (-1, 1):
        for t in (-1, 1):  # 軒の すみの風鐸
            p.add(lathe([(0.10, 0), (0.07, 0.14), (0, 0.2)], 4, False).at(s * (e / 2 - 0.1), t * (e / 2 - 0.1), z + 0.42).mat("plain", GOLD, 0.35, 0.6))
    z += 1.30
p.add(lathe([(0.5, 0), (0.5, 0.35), (0.2, 0.5), (0.07, 0.6), (0.06, 4.6), (0, 4.9)], 8).at(0, 0, z + 0.2).mat("plain", "#8a7a52", 0.4, 0.6))
for k in range(7):
    r = 0.44 - k * 0.030
    p.add(lathe([(0.07, 0), (r, 0.03), (r, 0.11), (0.07, 0.14)], 8, False).at(0, 0, z + 1.1 + k * 0.37).mat("plain", "#a08a4e", 0.4, 0.6))
p.add(ball(0.16, 8, 6).at(0, 0, z + 5.0).mat("plain", GOLD, 0.3, 0.7))

# 五本線の土べい (5 m)
p = Prop("ky_wall", ao=1.0, fine=2.6)
p.add(box(5.0, 0.62, 0.55, 0.02).mat("stonewall", (1.0, 0.97, 0.9), 0.9), box(5.0, 0.42, 1.6).at(0, 0, 0.55).mat("stucco", (0.95, 0.76, 0.50), 0.9))
for k in range(4):
    p.add(box(5.0, 0.44, 0.045).at(0, 0, 0.86 + k * 0.30).mat("plain", "#fff6e4", 0.8))
for s in (-1, 1):
    slope(p, 5.0, s * 0.62, 0, 2.20, 2.62, 0.0, thick=0.1, round_=s < 0)
p.add(tube([(-2.5, 0, 2.70), (2.5, 0, 2.70)], 0.13, 7).mat("plain", TILE, 0.45), box(5.0, 0.8, 0.06).at(0, 0, 2.13).mat("plain", WOOD, 0.7))

# --- いなりの参道 ---------------------------------------------------------------

# 道をまたぐ朱の鳥居。貫の下 5.2 m
p = Prop("ky_torii", ao=1.2)
R, S, TOP = 0.25, 4.62, 6.45
for s in (-1, 1):
    p.add(cyl(R * 1.42, 0.2, 12).at(s * S, 0, 0).mat(*STONE), cyl(R * 1.18, 0.72, 12).at(s * S, 0, 0.18).mat("plain", INK, 0.4), tube([(s * (S - 0.1 * t), 0, 0.6 + (TOP - 0.6) * t) for t in (0, 0.06, 0.35, 0.75, 1)], [R * (1 - 0.1 * t) for t in (0, 0.06, 0.35, 0.75, 1)], 12, False).mat(*LACQ))
    p.add(cyl(R * 1.1, 0.12, 12).at(s * (S - 0.1), 0, TOP - 0.1).mat("plain", INK, 0.4))
for W_, d, t, z, up, m in ((11.7, 0.66, 0.16, TOP + 0.62, 0.36, ("plain", INK, 0.45)), (11.4, 0.52, 0.34, TOP + 0.42, 0.32, LACQ)):
    p.add(fit_normals(sheet(lambda u, v, W_=W_, d=d, z=z, up=up: Vector(((u - 0.5) * W_, (v - 0.5) * d, z + up * (abs(u - 0.5) * 2) ** 2.4)), 10, 1, thick=t, w=W_, h=d), (0, 0, 1)).mat(*m))
p.add(box(10.5, 0.24, 0.36).at(0, 0, 5.25).mat(*LACQ), box(0.3, 0.2, 0.55).at(0, 0, 5.58).mat(*LACQ))
for s in (-1, 1):
    p.add(box(0.12, 0.34, 0.2).at(s * (S + 0.32), 0, 5.55).mat("plain", INK, 0.5))

# 参道の入り口の大きな鳥居だけに付く、額と しめなわ
p = Prop("ky_shime", ao=0.6)
pts = [Vector((x, -0.36, 5.62 - 0.52 * (1 - (x / 4.2) ** 2))) for x in [-4.2 + i * 0.7 for i in range(13)]]
p.add(tube(pts, [0.08 + 0.12 * (1 - (v.x / 4.2) ** 2) for v in pts], 8, True, 2.2).mat("rope", (1.0, 0.84, 0.5), 0.95, 0, 0.1))
for k in range(4):
    x = -2.6 + k * 1.73
    z = 5.5 - 0.52 * (1 - (x / 4.2) ** 2)
    for j in range(2):
        p.add(box(0.18, 0.012, 0.19).at(x + (0.09 if j % 2 else -0.03), -0.38, z - 0.2 - j * 0.17).mat("washi", (1, 1, 1), 0.8, 0, 0.25))
for s in (-1, 1):
    for k, ch in enumerate("奉納"):  # 柱の文字
        p.add(text(ch, 0.30, 0.03, INK, 0, 0.6).at(s * (S - 0.045), -R * 0.97, 3.1 - k * 0.38))
p.add(box(0.95, 0.12, 1.15, 0.03).at(0, -0.34, 5.62).mat("plain", GOLD, 0.35, 0.5), quad("n_shrine", 0.72, 0.98, 0.25).at(0, -0.41, 5.70))

# 石どうろう
p = Prop("ky_toro", ao=0.7, fine=0.9)
p.add(box(0.90, 0.90, 0.18).mat(*STONE), cyl(0.36, 0.16, 6, 0.27).at(0, 0, 0.18).mat(*STONE), cyl(0.17, 0.95, 10, 0.15).at(0, 0, 0.34).mat(*STONE), cyl(0.18, 0.2, 6, 0.42).at(0, 0, 1.27).mat(*STONE), cyl(0.27, 0.44, 6).at(0, 0, 1.47).mat(*STONE))
for k in range(6):
    p.add(quad("shoji", 0.2, 0.28, 0.8, (1, 0.9, 0.7), 0.6).at(0, -0.243, 1.55).rz(k * 60 + 30))
p.add(lathe([(0.62, 0.05), (0.60, 0.10), (0.34, 0.25), (0.12, 0.36)], 6).at(0, 0, 1.88).mat(*STONE), lathe([(0.10, 0), (0.15, 0.12), (0, 0.30)], 8, False, sharp=180).at(0, 0, 2.22).mat(*STONE))
p.add(lathe([(0.63, 0.09), (0.40, 0.235), (0.2, 0.32)], 6, False).at(0, 0, 1.895).mat("thatch", (0.66, 0.92, 0.34), 0.95))  # こけ
p.glow((0, 0, 1.7), "#ffb45e", 0.6).light((0, 0, 1.8), (1.0, 0.55, 0.22), 1.2)

# きつねの石像。赤い前かけ
p = Prop("ky_fox", ao=0.8, fine=1.0)
p.add(box(0.95, 1.15, 0.26, 0.03).mat(*STONE), box(0.74, 0.92, 0.72).at(0, 0, 0.26).mat(*STONE), box(0.88, 1.06, 0.14, 0.03).at(0, 0, 0.98).mat(*STONE))
fox = meld([ball(0.24, 14, 10).scale(0.95, 1.15, 0.95).at(0, 0.18, 0.24), tube([(0, 0.18, 0.25), (0, 0.02, 0.50), (0, -0.08, 0.80)], [0.24, 0.20, 0.13], 12),
            ball(0.17, 14, 10).scale(1.0, 1.05, 0.92).at(0, -0.12, 0.93), tube([(0, -0.2, 0.90), (0, -0.40, 0.85)], [0.11, 0.045], 10),
            tube([(0, 0.36, 0.12), (0, 0.56, 0.38), (0, 0.50, 0.78), (0, 0.36, 1.05)], [0.08, 0.15, 0.14, 0.03], 10)]
           + [tube([(s * 0.10, -0.12, 0.6), (s * 0.10, -0.20, 0.30), (s * 0.10, -0.24, 0.03)], [0.09, 0.07, 0.065], 9) for s in (-1, 1)]
           + [ball(0.08, 10, 7).scale(1, 1.5, 0.7).at(s * 0.10, -0.28, 0.05) for s in (-1, 1)]
           + [upright([(-0.075, 0), (0.075, 0), (0.0, 0.22)], 0.07, 0.015).at(s * 0.10, -0.06, 1.03) for s in (-1, 1)], 0.018, 3, 700)
p.add(fox.at(0, 0.02, 1.12).mat("plain", "#ded9cc", 0.85))
p.add(sheet(lambda u, v: Vector(((u - 0.5) * 0.44 * (0.55 + 0.75 * (1 - v)), -0.27 - 0.075 * (1 - v) + 0.5 * ((u - 0.5) * 0.9) ** 2, 1.50 + 0.36 * v)), 6, 4, two=True, w=0.4, h=0.4).mat("fabric", "#e0301e", 0.9, 0, 0.05))
p.add(tube([(0.17 * math.sin(a), -0.05 - 0.17 * math.cos(a), 1.87 - 0.02 * math.cos(a)) for a in [i * PI / 6 for i in range(13)]], 0.028, 6, False).mat("fabric", "#c02418", 0.9))
for s in (-1, 1):
    p.add(tube([(s * 0.055, -0.262, 2.06), (s * 0.10, -0.235, 2.085), (s * 0.135, -0.19, 2.10)], [0.010, 0.014, 0.008], 5).mat("plain", "#4a4038", 0.7))

# 朱の玉垣 (3 m)
p = Prop("ky_fence", ao=0.5)
for k in range(3):
    p.add(box(0.15, 0.15, 1.05).at(-1 + k, 0, 0).mat(*LACQ), box(0.19, 0.19, 0.08).at(-1 + k, 0, 1.05).mat("plain", INK, 0.5))
p.add(slats(-1.5, 1.5, 15, 0.12, 0.72, -0.03, 0.07, 0.06).mat(*LACQ), slats(1.5, -1.5, 15, 0.12, 0.72, -0.03, 0.07, 0.06).rz(180).mat(*LACQ))
for z in (0.14, 0.76):
    p.add(box(3.0, 0.09, 0.11).at(0, 0, z).mat(*LACQ))

# 小さな おやしろ
p = Prop("ky_shrine", ao=0.9)
p.add(box(6.4, 5.6, 0.7, 0.03).at(0, 0.4, 0).mat("stonewall", (1.0, 0.97, 0.9), 0.9))
for k in range(3):
    p.add(box(2.6, 0.34, 0.23 * (3 - k), 0.02).at(0, -2.55 - k * 0.34, 0).mat(*STONE))
p2 = Prop("tmp", ao=0)
storey(p2, 4.4, 3.4, 0.9, 2.5, 3)
brackets(p2, 4.4, 3.4, 5.4, 4.4, 3.4, 0.5)
del REGISTRY["tmp"]
p.merge(p2, Matrix.Translation((0, 0.8, 0)))
p.add(*[q.at(0, 0.5, 0) for q in hip(7.4, 6.6, 3.8, 5.7, 4.6, 0.3, 0.45, 8, 4, layer="thatch", tint=(0.92, 0.74, 0.58), rough=0.9, rib="#4a342a")])
p.add(box(5.0, 0.42, 0.34, 0.03).at(0, 0.5, 5.68).mat("plain", INK, 0.5), box(5.1, 0.46, 0.07).at(0, 0.5, 6.0).mat("plain", GOLD, 0.35, 0.5))
for s in (-1, 1):
    p.add(tube([(s * 2.3, 0.2, 5.6), (s * 2.3, 0.9, 6.9)], 0.07, 5).mat("plain", GOLD, 0.35, 0.5), tube([(s * 2.3, 0.8, 5.6), (s * 2.3, 0.1, 6.9)], 0.07, 5).mat("plain", GOLD, 0.35, 0.5))
    p.add(box(0.24, 0.24, 3.0).at(s * 2.2, -1.9, 0.7).mat(*LACQ))
    p.add(*[q.at(s * 1.35, -1.95, 3.5) for q in chochin(0.26, 0.7, None, "#ff6a3c", emit=0.6)])
    p.glow((s * 1.35, -2.25, 3.1), "#ff8a44", 0.6)
p.add(box(4.8, 0.2, 0.26).at(0, -1.9, 3.5).mat(*LACQ), box(1.3, 0.6, 0.55, 0.02).at(0, -1.85, 0.7).mat("hinoki", (0.72, 0.50, 0.34), 0.8), slats(-0.6, 0.6, 9, 1.24, 0.02, -2.1, 0.05, 0.5).mat("plain", DARK, 0.8))
p.add(tube([(0, -1.9, 3.5), (0, -1.95, 1.7)], 0.06, 6).mat("rope", (1.0, 0.45, 0.32), 0.9).wind(lambda v: 0.06 * max(0, 3.5 - v.z) / 2, False), ball(0.17, 10, 7).at(0, -1.9, 3.34).mat("plain", GOLD, 0.3, 0.7))
p.light((0, -2.2, 2.8), (1.0, 0.6, 0.3), 3.2)

# --- 竹林 ---------------------------------------------------------------------

def culm(p, x, y, h, r, lean, az, tone, n=5, seg=1.3):
    """竹 1 本。節ごとに色が変わり、先が道の方へ しなる"""
    dx, dy = math.cos(az) * lean, math.sin(az) * lean
    m = max(4, round(h / seg))
    pts = [(x + dx * (i / m) ** 2.2, y + dy * (i / m) ** 2.2, h * i / m) for i in range(m + 1)]
    q = tube(pts, [r * (1.08 - 0.55 * i / m) for i in range(m + 1)], n, False)
    q.sharp = 180
    q.keep = True
    p.add(q.mat("plain", tone, 0.42, 0, 0.03))
    ring = []
    for i in range(1, min(m, 6)):  # 節の白い輪は、目の高さあたりだけ
        ring.append(lathe([(r * 1.12, 0), (r * 1.12, 0.05)], n, False).at(*pts[i]).mat("plain", "#d5dba0", 0.6))
    p.add(*ring)
    return pts


def spray(p, c, w, r, tone, cell="leafA"):
    """竹の葉の かたまり"""
    d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 0.5))).normalized()
    side = Vector((-d.y, d.x, 0.35 * r.uniform(-1, 1))).normalized()
    up = side.cross(d).normalized()
    up = up if up.z > 0 else -up
    p.card(cell, [c - side * w / 2 - up * w / 2, c + side * w / 2 - up * w / 2, c + side * w / 2 + up * w / 2, c - side * w / 2 + up * w / 2],
           lambda v, c=c: (v - c).normalized() * 0.5 + Vector((0, 0, 0.7)), tone, (0.4, 0.4, 0.6, 0.6))


for i in range(2):  # 3.4 m 四方の竹やぶ。正面 (-Y) の道の方へ しなる
    p = Prop(f"ky_bamboo{i + 1}", ao=1.4, fine=0)
    r = random.Random(40 + i)
    for k in range(10):
        x, y = (k % 5 - 2) * 0.70 + r.uniform(-0.2, 0.2), (k // 5) * 1.5 + r.uniform(-0.5, 0.5)
        h = r.uniform(10.0, 13.5)
        t = r.random()
        pts = culm(p, x, y, h, r.uniform(0.075, 0.115), r.uniform(1.4, 3.4), -PI / 2 + r.uniform(-0.3, 0.3), tuple(a + (b - a) * t for a, b in zip(srgb("#6f9a3e"), srgb("#a9b852"))))
        for j in range(4):
            e = Vector(pts[-1]).lerp(Vector(pts[len(pts) // 2]), j * 0.24)
            spray(p, e + Vector((r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8), r.uniform(-0.3, 0.3))), r.uniform(2.0, 2.9), r, r.choice([(0.80, 1.0, 0.42), (0.95, 1.0, 0.50), (0.70, 0.92, 0.40)]))
    for k in range(3):
        p.cross("fern", r.uniform(-1.5, 1.5), r.uniform(-0.6, 1.4), 0, 1.0, 0.7, 2, k, (0.8, 1.0, 0.6), 0.3)

# 奥の、うす暗い竹やぶ (15 m)。竹の絵を大きくのばして使う
p = Prop("ky_grove", ao=0, ground=False, fine=0)
for y, z1, tone, k in ((0.0, 12.0, "#8fae58", 4.5), (1.6, 14.0, "#5f8246", 3.2)):
    q = sheet(lambda u, v, y=y, z1=z1: Vector(((u - 0.5) * 15, y + 0.4 * math.sin(u * 21), v * z1)), 10, 4, w=15 / k, h=z1 / k)
    p.add(q.mat("bamboo", (1, 1, 1), 0.7).grade(lambda v, t=srgb(tone): tuple(c * (0.45 + 0.75 * min(1, v.z / 9)) for c in t)))
r = random.Random(8)
for k in range(26):
    spray(p, Vector((r.uniform(-7.2, 7.2), r.uniform(-1.2, 0.4), r.uniform(7.0, 13.5))), r.uniform(3.4, 5.0), r, r.choice([(0.72, 0.95, 0.38), (0.90, 1.0, 0.45), (0.60, 0.82, 0.36)]))

# 建仁寺がき (3 m)
p = Prop("ky_gaki", ao=0.7, fine=1.6)
for s in (0, 180):
    q = sheet(lambda u, v: Vector(((u - 0.5) * 3, -0.05, 0.08 + v * 1.36)), 2, 2, w=3 * 0.42, h=1.36 * 0.42)
    p.add(q.mat("bamboo", (1.0, 0.88, 0.60), 0.6).rz(s))
    for z in (0.34, 0.78, 1.22):
        p.add(tube([(-1.5, -0.08, z), (1.5, -0.08, z)], 0.045, 6, False).mat("bamboo", (0.92, 0.78, 0.48), 0.55).rz(s))
        if s == 0:
            for x in (-1.0, 0.0, 1.0):
                p.add(box(0.05, 0.05, 0.13).at(x, -0.125, z - 0.065).mat("plain", INK, 0.8), tube([(x, -0.14, z), (x - 0.05, -0.16, z - 0.17)], 0.011, 4).mat("plain", INK, 0.8))
p.add(tube([(-1.5, 0, 1.47), (1.5, 0, 1.47)], 0.085, 8).mat("bamboo", (0.95, 0.82, 0.52), 0.55), cyl(0.075, 1.6, 8).at(-1.5, 0, 0).mat("cedarbark", (0.7, 0.55, 0.45), 0.9))

# --- もみじの川 ------------------------------------------------------------------

p = Prop("ky_river", ao=0.4, ground=False, fine=6.0)
for s in (-1, 1):
    p.add(box(54, 14.4, 0.1).at(s * 32.7, 0, -2.45).mat("plain", "#2d6a70", 0.04, 0.1))
    for y in (-6.85, 6.85):
        p.add(box(54, 1.25, 2.9).at(s * 32.7, y, -2.85).mat("stonewall", (1.0, 0.96, 0.86), 0.9), box(54, 1.3, 0.16).at(s * 32.7, y, 0.0).mat(*STONE))
    r = random.Random(19 + s)
    for k in range(60):  # 流れる もみじ。ゆるい帯になって流れる
        x = s * (5.8 + 27 * r.random() ** 1.3)
        y = (-3.4, 0.6, 4.2)[k % 3] + 1.1 * math.sin(x * 0.35 + k % 3) + r.gauss(0, 0.55)
        p.add(fit_normals(star(r.uniform(0.17, 0.34)), (0, 0, 1)).rz(r.uniform(0, 180)).at(x, y, -2.342).mat("plain", ("#e2401f", "#f08a2a", "#c92a1a", "#f4b63a")[k % 4], 0.8))
    for k in range(9):  # 川の石
        x, y = s * r.uniform(7.0, 26), r.choice((-1, 1)) * r.uniform(3.4, 5.8)
        p.add(blob(r.uniform(0.35, 0.8), k, 0.2, 1.2, 1, (1.2, 0.9, 0.6)).at(x, y, -2.42).mat("rock", (0.95, 0.95, 0.92), 0.9))

# 朱ぬりの らんかん。金の ぎぼし
p = Prop("ky_bridge", ao=0.8, fine=4)
for s in (-1, 1):
    x = s * 5.35
    p.add(box(0.5, 15.6, 0.22, 0.02).at(x, 0, 0).mat(*STONE), box(0.6, 15.6, 0.6).at(x, 0, -0.6).mat("plain", "#b8321c", 0.5))
    p.add(tube([(x, -7.7, 1.22), (x, 7.7, 1.22)], 0.095, 8).mat(*LACQ), box(0.12, 15.4, 0.12).at(x, 0, 0.86).mat(*LACQ), box(0.12, 15.4, 0.12).at(x, 0, 0.36).mat(*LACQ))
    for a in (90, -90):
        p.add(slats(-7.6, 7.6, 18, 0.22, 0.90, -0.05, 0.12, 0.05).rz(a).at(x, 0, 0).mat(*LACQ))
    for y in (-7.8, -2.6, 2.6, 7.8):
        p.add(cyl(0.21, 1.45, 10).at(x, y, 0.1).mat(*LACQ), lathe([(0.225, 0), (0.225, 0.14), (0.15, 0.19), (0.21, 0.32), (0.15, 0.44), (0, 0.58)], 10, False, sharp=70).at(x, y, 1.5).mat("plain", GOLD, 0.28, 0.6, 0.06))
        p.add(cyl(0.225, 0.08, 10).at(x, y, 0.95).mat("plain", GOLD, 0.3, 0.6))
    for y in (-5.2, 0, 5.2):
        p.add(box(0.34, 0.34, 2.4).at(x + s * 0.25, y, -2.8).mat("plain", "#b8321c", 0.5))

# 川床。水の上に はり出した お座敷。手前 (-Y) が川の方
p = Prop("ky_yuka", ao=1.2, fine=3.0)
Z0 = 0.2
p.add(box(6.4, 4.2, 0.16).at(0, 0, Z0).mat("hinoki", (0.95, 0.72, 0.52), 0.8), box(6.0, 3.8, 0.03).at(0, 0, Z0 + 0.16).mat("fabric", "#d4301f", 0.95), box(6.5, 0.12, 0.24).at(0, -2.1, Z0 - 0.1).mat("plain", WOOD, 0.7))
for x in (-2.9, 0, 2.9):
    for y in (-1.9, 0.6):
        p.add(cyl(0.11, 2.7, 7).at(x, y, Z0 - 2.7).mat("log", (0.75, 0.58, 0.45), 0.9))
for x in (-3.1, -1.05, 1.05, 3.1):
    p.add(box(0.10, 0.10, 0.85).at(x, -2.0, Z0 + 0.1).mat("plain", WOOD, 0.7))
for z in (0.46, 0.84):
    p.add(box(6.4, 0.07, 0.07).at(0, -2.0, Z0 + z).mat("plain", WOOD, 0.7))
    for s in (-1, 1):
        p.add(box(0.07, 4.0, 0.07).at(s * 3.12, 0, Z0 + z).mat("plain", WOOD, 0.7))
for x in (-1.9, 0, 1.9):  # 低い机と ざぶとん
    p.add(box(0.95, 0.62, 0.06).at(x, -0.3, Z0 + 0.50).mat("plain", INK, 0.25), box(0.75, 0.42, 0.32).at(x, -0.3, Z0 + 0.19).mat("plain", "#5a2a1e", 0.5))
    for s in (-1, 1):
        p.add(box(0.5, 0.42, 0.09).at(x, -0.3 + s * 0.72, Z0 + 0.19).mat("fabric", ("#f0b83c", "#3f7a68")[s > 0], 0.9))
        p.add(cyl(0.06, 0.08, 7).at(x + s * 0.22, -0.32, Z0 + 0.56).mat("plain", "#f6f0e0", 0.4))
for x in (-3.0, -1.0, 1.0, 3.0):
    p.add(cyl(0.03, 2.4, 5).at(x, 1.9, Z0 + 0.1).mat("plain", DARK, 0.7))
    p.add(*[q.at(x, -2.02 if abs(x) > 2 else 1.88, Z0 + 2.45) for q in chochin(0.19, 0.5, None, "#ff7446" if abs(x) > 2 else "#fff1d2", emit=0.65, n=10, m=5)])
    if abs(x) > 2:
        p.add(cyl(0.035, 2.5, 5).at(x, -2.02, Z0 + 0.1).mat("plain", DARK, 0.7))
    p.glow((x, -2.2 if abs(x) > 2 else 1.7, Z0 + 2.15), "#ffb060", 0.5)
p.add(box(6.3, 0.05, 0.05).at(0, 1.9, Z0 + 2.45).mat("plain", DARK, 0.7), box(6.3, 0.05, 0.05).at(0, -2.02, Z0 + 2.52).mat("plain", DARK, 0.7))
p.light((0, 0, Z0 + 1.9), (1.0, 0.66, 0.34), 3.4)

# 川の先に見える、丸くそった橋。わたる向きが Y
p = Prop("ky_taiko", ao=0.8, fine=0)
arc = lambda t: Vector((0, -7.6 + 15.2 * t, 0.1 + 2.1 * math.sin(PI * t)))
p.add(fit_normals(sheet(lambda u, v: arc(v) + Vector(((u - 0.5) * 2.6, 0, 0)), 1, 14, thick=0.3, w=2.6, h=16), (0, 0, 1)).mat("plain", "#c4351d", 0.5, 0, 0.04))
for s in (-1, 1):
    for z in (0.5, 0.95):
        p.add(tube([arc(k / 14) + Vector((s * 1.25, 0, z)) for k in range(0, 15, 2)], 0.07, 5).mat(*LACQ))
    for k in range(8):
        c = arc((k + 0.5) / 8)
        p.add(box(0.16, 0.16, 1.15).at(c.x + s * 1.25, c.y, c.z - 0.05).mat(*LACQ), ball(0.12, 7, 5).at(c.x + s * 1.25, c.y, c.z + 1.18).mat("plain", GOLD, 0.3, 0.6))
    for t in (0.3, 0.7):
        c = arc(t)
        p.add(cyl(0.18, c.z + 2.6, 7).at(s * 1.0, c.y, -2.7).mat("plain", "#b8321c", 0.5))

# --- 木 -----------------------------------------------------------------------

def momiji(name, h, spread_, n, seed, tones, lean=0.0):
    """もみじの木。葉のかたまりを、横に広い段に重ねる"""
    p = Prop(name, ao=1.6, fine=0, ao_power=0.6)
    r = random.Random(seed)
    bark = ("cedarbark", (0.62, 0.52, 0.48), 0.95)
    top = Vector((lean * 0.4, 0.05, h * 0.40))
    p.add(tube([(0, 0, -0.1), (0.08 + lean * 0.1, 0.05, h * 0.2), tuple(top)], [0.24, 0.17, 0.14], 8).mat(*bark))
    tips = [Vector((lean, 0, h * 0.95))]
    for i in range(n):
        a, k = i * 2.4 + r.uniform(-0.2, 0.2), spread_ * r.uniform(0.5, 1.0)
        e = Vector((math.cos(a) * k + lean, math.sin(a) * k, h * r.uniform(0.52, 0.92) - 0.08 * k))
        p.add(tube([tuple(top), tuple(top.lerp(e, 0.5) + Vector((0, 0, 0.3))), tuple(e)], [0.10, 0.06, 0.025], 5).mat(*bark))
        tips.append(e)
    lo, hi = h * 0.42, h * 1.08
    for e in tips:
        base_ = r.uniform(-0.18, 0.18)
        for k in range(10):
            d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 0.45))).normalized()
            c0 = e + Vector((d.x, d.y, d.z * 0.7)) * spread_ * (0.03 + 0.033 * k)
            w = spread_ * r.uniform(0.52, 0.76)
            side = Vector((-d.y, d.x, 0.25 * r.uniform(-1, 1))).normalized()
            up = side.cross(d).normalized()
            up = ((up if up.z >= 0 else -up) + Vector((0, 0, 0.2))).normalized()
            t = min(0.999, max(0, 0.15 + base_ + (c0.z - lo) / (hi - lo) * 0.75 + r.uniform(-0.2, 0.2))) * (len(tones) - 1)
            i = int(t)
            tone = tuple((a + (b - a) * (t - i)) * (0.72 + 0.28 * min(1, max(0, (c0.z - lo) / (hi - lo) * 1.6))) for a, b in zip(tones[i], tones[i + 1]))
            p.card("sakura", [c0 - side * w / 2 - up * w * 0.40, c0 + side * w / 2 - up * w * 0.40, c0 + side * w / 2 + up * w * 0.40, c0 - side * w / 2 + up * w * 0.40],
                   lambda v, e=e: (v - e).normalized() * 0.6 + Vector((0, 0, 0.6)), tone, (0.25, 0.25, 0.4, 0.4))
    return p


momiji("ky_momiji1", 5.4, 2.4, 8, 3, MAPLE[:3])
momiji("ky_momiji2", 4.4, 1.9, 6, 21, MAPLE[1:])
momiji("ky_momiji3", 7.6, 3.0, 10, 12, [MAPLE[0], MAPLE[1], MAPLE[2]])
momiji("ky_ichou", 7.8, 2.3, 9, 33, [(0.80, 0.48, 0.02), (0.92, 0.80, 0.04), (0.98, 0.98, 0.10)])  # いちょう

# 段づくりの松
p = Prop("ky_pine", ao=1.4, fine=0, ao_power=0.7)
r = random.Random(6)
pts = [(0, 0, -0.1), (0.35, 0, 1.2), (0.05, 0.1, 2.5), (0.5, 0, 3.7), (0.35, 0, 4.7)]
p.add(tube(pts, [0.24, 0.19, 0.15, 0.10, 0.05], 8).mat("cedarbark", (0.75, 0.60, 0.50), 0.95))
for x, y, z, w in ((1.5, -0.3, 2.3, 1.9), (-1.2, 0.2, 3.0, 1.9), (1.4, 0.3, 3.8, 1.7), (-0.6, -0.3, 4.2, 1.5), (0.4, 0, 5.0, 1.7)):
    p.add(tube([(0.2, 0, z - 0.5), (x, y, z - 0.1)], [0.08, 0.03], 5).mat("cedarbark", (0.75, 0.60, 0.50), 0.95))
    for k in range(7):
        a = k * 0.9 + r.random()
        c = Vector((x + math.cos(a) * w * 0.28, y + math.sin(a) * w * 0.28, z + 0.05 * (k % 3)))
        side = Vector((math.cos(a * 1.7), math.sin(a * 1.7), 0))
        p.card("leafB", [c - side * w / 2 - Vector((0, 0, 0.32)), c + side * w / 2 - Vector((0, 0, 0.32)), c + side * w / 2 + Vector((0, 0, 0.55)), c - side * w / 2 + Vector((0, 0, 0.55))],
               lambda v, c=c: (v - c).normalized() * 0.4 + Vector((0, 0, 0.8)), (0.42, 0.72, 0.36), (0.1, 0.1, 0.2, 0.2))

# 杉
p = Prop("ky_cedar", ao=1.0, fine=0)
p.add(tube([(0, 0, -0.2), (0.05, 0, 5), (0, 0, 10)], [0.38, 0.26, 0.08], 8).mat("cedarbark", (0.85, 0.66, 0.56), 0.95))
p.cross("cedar", 0, 0, 1.8, 6.6, 12.0, 3, 0.4, (0.95, 1.0, 0.8), 0.5)

# 丸く かりこんだ植えこみ
for i, tone in enumerate(((0.75, 1.0, 0.55), (0.80, 0.09, 0.02))):
    p = Prop(f"ky_bush{i + 1}", ao=0.6)
    for k in range(4):
        a = k * 1.6
        p.cross("sakura" if i else "leafA", math.cos(a) * 0.34, math.sin(a) * 0.28, -0.1, 1.15, 0.95, 2, a, tone, 0.3)

# 遠くの、色づいた山すその森 (15 m)
p = Prop("ky_forest", ao=0, ground=False)
r = random.Random(15)
for j in range(3):
    for k in range(9):
        c = Vector((-7.0 + k * 1.75 + r.uniform(-0.6, 0.6), j * 2.0, 1.4 + j * 2.6 + r.uniform(-0.5, 0.7)))
        w = r.uniform(4.0, 5.2)
        green = r.random() < 0.28
        tone = (0.55, 0.78, 0.36) if green else r.choice([(0.60, 0.05, 0.02), (0.85, 0.14, 0.02), (0.90, 0.34, 0.03), (0.90, 0.62, 0.05)])
        tone = tuple(t * (0.66 + 0.17 * j) for t in tone)
        p.card("leafA" if green else "sakura", [c + Vector((-w / 2, 0, -w * 0.45)), c + Vector((w / 2, 0, -w * 0.45)), c + Vector((w / 2, 0.8, w * 0.45)), c + Vector((-w / 2, 0.8, w * 0.45))], (0, -0.5, 0.85), tone, (0.1, 0.1, 0.25, 0.25))
p.add(sheet(lambda u, v: Vector(((u - 0.5) * 15, 1.0 + 4.6 * v, v * 6.2)), 4, 2, w=15, h=7).mat("plain", "#5c3a1e", 0.95))

# --- 通りの小物 -------------------------------------------------------------------

# 木の街灯。四角い あんどん
p = Prop("ky_lamp", ao=0.7)
p.add(box(0.34, 0.34, 0.34).mat(*STONE), box(0.13, 0.13, 3.0).at(0, 0, 0.3).mat("plain", DARK, 0.6), box(0.7, 0.10, 0.10).at(0, 0, 2.62).mat("plain", DARK, 0.6))
p.add(box(0.36, 0.36, 0.60).at(0, 0, 3.32).mat("plain", "#fff0cc", 0.7, 0, 0.8), box(0.46, 0.46, 0.06, 0.01).at(0, 0, 3.27).mat("plain", DARK, 0.6), lathe([(0.46, 0), (0.44, 0.06), (0.08, 0.26), (0, 0.30)], 4, False, sharp=30).rz(45).at(0, 0, 3.90).mat("plain", TILE, 0.5))
for sx in (-1, 1):
    for sy in (-1, 1):
        p.add(box(0.045, 0.045, 0.64).at(sx * 0.18, sy * 0.18, 3.30).mat("plain", DARK, 0.6))
for k in range(4):
    p.add(box(0.025, 0.02, 0.6).at(0, -0.19, 3.32).mat("plain", DARK, 0.6).rz(k * 90), box(0.36, 0.02, 0.025).at(0, -0.19, 3.62).mat("plain", DARK, 0.6).rz(k * 90))
p.glow((0, 0, 3.62), "#ffd08a", 0.9).light((0, -0.2, 3.3), (1.0, 0.72, 0.40), 2.6)

# のぼり
for n in ("v_cafe", "v_soba"):
    p = Prop(f"ky_n_{n[2:]}", ao=0.5)
    p.add(cyl(0.16, 0.12, 10).mat(*STONE), cyl(0.025, 2.9, 6).mat("bamboo", (0.95, 0.85, 0.6), 0.5), tube([(0, 0, 2.8), (0.56, 0, 2.8)], 0.013, 4).mat("plain", INK, 0.4), flag(n, 0.52, 2.0, 0.05, 4, 6, emit=0.1).at(0.02, 0, 2.79))

# 緋もうせんの縁台と 野だて がさ
p = Prop("ky_bench", ao=0.6)
p.add(box(2.0, 0.85, 0.06, 0.02).at(0, 0, 0.42).mat("hinoki", (0.8, 0.56, 0.4), 0.8), box(1.9, 0.9, 0.03).at(0, 0, 0.475).mat("fabric", "#d8301e", 0.95))
for s in (-1, 1):
    p.add(sheet(lambda u, v, s=s: Vector(((u - 0.5) * 1.9, s * (0.45 + 0.012), 0.50 - 0.22 * (1 - v))), 6, 1, two=True, w=1.9, h=0.22).mat("fabric", "#c4281a", 0.95))
    for x in (-0.85, 0.85):
        p.add(box(0.08, 0.08, 0.42).at(x, s * 0.34, 0).mat("plain", WOOD, 0.7))
p.add(box(0.42, 0.28, 0.03, 0.01).at(-0.3, -0.1, 0.505).mat("plain", INK, 0.3), cyl(0.055, 0.09, 9, 0.065).at(-0.40, -0.1, 0.53).mat("plain", "#6a8a52", 0.5))
for k, c in enumerate(("#ff9fb8", "#fff4e2", "#9ccb62")):
    p.add(ball(0.042, 8, 6).at(-0.26 + k * 0.075, -0.1, 0.57).mat("plain", c, 0.5))
p.add(*[q.rx(-10).at(0.75, 0.62, 2.35) for q in wagasa(1.35, "#d02a1c")], cyl(0.03, 1.6, 6).at(0.75, 0.74, 0).mat("bamboo", (0.9, 0.8, 0.55), 0.6), cyl(0.22, 0.14, 10).at(0.75, 0.74, 0).mat(*STONE))

# 店先に ならべた和がさ
p = Prop("ky_kasa", ao=0.5)
for x, y, r, c, a, b in ((-0.62, 0.1, 0.62, "#c8321f", 62, -14), (0.35, 0.0, 0.70, "#5a3f8a", 66, 10), (0.98, -0.45, 0.46, "#e39a24", 58, 24)):
    p.add(*[q.rx(a).rz(b).at(x, y, r * 0.90) for q in wagasa(r, c)])

# 水がめと竹の手おけ
p = Prop("ky_oke", ao=0.5)
for x, z, c in ((-0.42, 0, 0), (0.0, 0, 1), (0.42, 0, 0), (-0.21, 0.36, 1), (0.21, 0.36, 0), (0, 0.72, 0)):
    p.add(cyl(0.17, 0.32, 9, 0.2).at(x, 0, z).mat("hinoki", (0.95, 0.70, 0.48), 0.8), cyl(0.193, 0.035, 9, 0.197).at(x, 0, z + 0.2).mat("bamboo", (0.6, 0.5, 0.3), 0.7))

# ししおどし: 竹と石の小さな庭
p = Prop("ky_niwa", ao=0.6, fine=1.0)
p.add(blob(0.62, 2, 0.16, 1.1, 2, (1.1, 1.0, 0.62)).at(0, 0, 0.2).mat("rock", (1.0, 1.0, 0.95), 0.9), cyl(0.32, 0.03, 12).at(0, 0, 0.555).mat("plain", "#4f8f8c", 0.05), blob(0.4, 5, 0.2, 1.2, 1, (1.2, 0.9, 0.7)).at(0.85, 0.3, 0.1).mat("rock", (0.9, 0.95, 0.85), 0.9))
p.add(tube([(-0.75, 0.25, 0), (-0.75, 0.25, 0.95)], 0.055, 7).mat("bamboo", (0.85, 0.95, 0.5), 0.5), tube([(-0.98, 0.33, 0.95), (-0.12, 0.03, 0.74)], 0.05, 7).mat("plain", "#8fa648", 0.45))
p.cross("fern", 0.75, -0.35, 0, 0.8, 0.55, 2, 0.5, (0.85, 1, 0.6), 0.3)
p.cross("fern", -0.55, 0.65, 0, 0.9, 0.7, 2, 1.5, (0.85, 1, 0.6), 0.3)

# 道の両わきの石のふち (30 m)
p = Prop("ky_kerb", ao=0, ground=False)
for k in range(20):
    p.add(box(0.30, 1.47, 0.10).at(0, -k * 1.5 - 0.75, -0.02).mat("granite", (0.98, 0.96, 0.90) if k % 3 else (0.88, 0.86, 0.80), 0.85))


p = Prop("ky_fallen", ao=0, ground=False)
r = random.Random(77)
for k in range(30):
    d, a = abs(r.gauss(0, 0.66)), r.uniform(0, 2 * PI)
    p.add(fit_normals(star(r.uniform(0.055, 0.095)), (0, 0, 1)).rz(r.uniform(0, 180)).at(math.cos(a) * d * 1.3, math.sin(a) * d * 2.2, 0.014).mat("plain", ("#e03a1c", "#f2812a", "#c62518", "#f7bb3a")[k % 4], 0.85))

# --- 門 -----------------------------------------------------------------------

# 朱ぬりの楼門。くぐり口の下の端 5.3 m
p = Prop("gate_kyoto", ao=2.0)
for s in (-1, 1):
    for x in (4.75, 7.3):
        for y in (-1.6, 1.6):
            p.add(cyl(0.44, 0.24, 12).at(s * x, y, 0).mat(*STONE), cyl(0.31, 5.4, 14).at(s * x, y, 0.2).mat(*LACQ), cyl(0.325, 0.34, 14).at(s * x, y, 0.24).mat("plain", GOLD, 0.35, 0.5))
    p.add(box(2.2, 2.9, 4.9).at(s * 6.03, 0, 0.3).mat("plain", "#f3ead6", 0.85, 0, 0.14), box(2.9, 4.0, 0.2).at(s * 6.03, 0, 0).mat(*STONE))
    # くぐり口の横のかべ。こまかく切って、陰をなめらかに
    side = recut(fit_normals(Part([(s * 4.90, -1.4, 0.3), (s * 4.90, 1.4, 0.3), (s * 4.90, 1.4, 5.2), (s * 4.90, -1.4, 5.2)], [(0, 1, 2, 3)]), (-s, 0, 0)), 1.0)
    p.add(side.mat("plain", "#f3ead6", 0.85, 0, 0.22))
    for z in (0.3, 1.5, 3.2, 4.8):
        p.add(box(0.14, 2.8, 0.22).at(s * 4.86, 0, z).mat(*LACQ))
    p.add(box(0.12, 0.2, 4.9).at(s * 4.86, 0, 0.3).mat(*LACQ))
    for y in (-1, 1):
        q = [box(2.1, 0.12, 0.24).at(0, -1.5, z).mat(*LACQ) for z in (0.3, 1.5, 4.3)]
        q += [box(1.9, 0.03, 2.5).at(0, -1.47, 1.7).mat("plain", "#4a2a20", 0.8), slats(-0.95, 0.95, 11, 1.7, 2.6, -1.54, 0.075, 0.07).mat("plain", "#2f7358", 0.55)]
        p.add(*[g.rz(0 if y < 0 else 180).at(s * 6.03, 0, 0) for g in q])
    p.add(*[q.at(s * 6.03, -2.15, 5.0) for q in chochin(0.48, 1.25, "京都", "#fff1d2", INK, 0.5, 16, 8)])
    p.glow((s * 6.03, -2.7, 4.3), "#ffcf8a", 1.2).light((s * 6.03, -2.6, 4.1), (1.0, 0.7, 0.4), 3.5)
for y in (-1.6, 1.6):
    p.add(box(16.0, 0.36, 0.5).at(0, y, 5.3).mat(*LACQ))
p.add(box(15.6, 3.6, 0.16).at(0, 0, 5.72).mat("plain", "#f3ead6", 0.85))
# 組み物
for a in (0, 180):
    p.add(studs(13, 1.22, 0.26, 0.9, 0.24, -2.4, 5.88).mat(*LACQ).rz(a), studs(13, 1.22, 0.7, 0.2, 0.2, -2.3, 6.10).mat(*LACQ).rz(a), studs(13, 1.22, 0.2, 0.05, 0.2, -2.45, 5.90).mat("plain", "#fff6e2", 0.6).rz(a))
p.add(box(16.4, 5.0, 0.2).at(0, 0, 6.30).mat(*LACQ))
for y in (-1, 1):  # 回りえんの手すり
    p.add(slats(-8.0, 8.0, 17, 6.5, 0.72, -0.05, 0.10, 0.10).mat(*LACQ).rz(0 if y < 0 else 180).at(0, y * 2.36, 0), tube([(-8.3, y * 2.36, 7.24), (8.3, y * 2.36, 7.24)], 0.075, 6).mat(*LACQ), box(16.2, 0.09, 0.09).at(0, y * 2.36, 6.84).mat(*LACQ))
for s in (-1, 1):
    p.add(box(0.09, 4.7, 0.09).at(s * 8.05, 0, 7.2).mat(*LACQ), box(0.09, 4.7, 0.09).at(s * 8.05, 0, 6.84).mat(*LACQ))
q = Prop("tmp", ao=0)
storey(q, 13.4, 3.4, 6.5, 2.2, 7, m=2)
brackets(q, 13.4, 3.4, 14.8, 4.8, 8.7, 0.7)
del REGISTRY["tmp"]
p.merge(q)
p.add(*hip(19.0, 8.8, 9.25, 11.9, 12.6, 0.5, 0.75, 10, 3, 0.2))
p.add(*tile_ridge(12.8, 0, 11.86, 0.5, 0.42))
for s in (-1, 1):
    p.add(upright([(0, 0), (0.5, 0), (0.55, 0.5), (0.2, 1.1), (0.28, 0.6), (0.0, 0.45)], 0.24, 0.03).scale(-s, 1, 1).at(s * 6.35, 0, 12.3).mat("plain", GOLD, 0.35, 0.6))
p.add(box(2.7, 0.2, 1.55, 0.04).at(0, -2.62, 5.62).mat("plain", GOLD, 0.32, 0.5), box(2.42, 0.06, 1.28).at(0, -2.72, 5.76).mat("plain", "#1d3b34", 0.5), text("京都", 1.06, 0.07, "#ffe39a", 0.35).at(0, -2.78, 5.88))
p = Prop("kyoto_sill", ao=0.2, ground=False)
for k in range(10):
    p.add(box(0.94, 0.62, 0.30).at((k - 4.5) * 0.95, 0, -0.27).mat("granite", (0.95, 0.92, 0.86), 0.85, turn=True))

# --- 障害物 ---------------------------------------------------------------------

# 青竹の柵。とびこえる
p = Prop("kyoto_low", ao=0.5)
G1, G2, CUT = "#5fa040", "#86bd4c", "#f1e6b4"
for s in (-1, 1):
    for t in (-1, 1):  # はしは × に組む
        p.add(tube([(s * 0.78, -t * 0.27, 0.0), (s * 0.78, t * 0.20, 0.93)], 0.052, 8).mat("plain", G1, 0.35))
        p.add(cyl(0.040, 0.012, 8).at(s * 0.78, t * 0.20, 0.922).mat("plain", CUT, 0.6))
for z, r, c, y in ((0.74, 0.070, G2, 0.0), (0.42, 0.058, G1, -0.15), (0.16, 0.058, G2, -0.24)):
    p.add(tube([(-0.95, y, z), (0.95, y, z)], r, 9).mat("plain", c, 0.32, 0, 0.05))
    for x in (-0.55, 0.45):  # 節
        p.add(tube([(x - 0.014, y, z), (x + 0.014, y, z)], r * 1.13, 9, False).mat("plain", "#d6dc9a", 0.5))
    for s in (-1, 1):
        p.add(tube([(s * 0.95, y, z), (s * 0.957, y, z)], r * 0.78, 10).mat("plain", CUT, 0.6))
for k in range(5):  # ななめの細い竹
    x = -0.52 + k * 0.26
    p.add(tube([(x, -0.265, 0.05), (x, -0.045, 0.70)], 0.024, 6).mat("plain", "#a8c95e", 0.4))
for s in (-1, 1):  # 赤と白の ひも、大きな もみじ
    p.add(tube([(s * 0.78 - 0.07, -0.02, 0.74), (s * 0.78 + 0.07, -0.02, 0.74)], 0.088, 10).mat("rope", (1.0, 0.16, 0.10), 0.9, 0, 0.1), tube([(s * 0.78 - 0.03, -0.02, 0.74), (s * 0.78 + 0.03, -0.02, 0.74)], 0.093, 10).mat("rope", (1.0, 0.97, 0.9), 0.9, 0, 0.1))
leaf = [(0, -0.02), (0.06, 0.02), (0.17, -0.03), (0.13, 0.07), (0.24, 0.13), (0.12, 0.15), (0.11, 0.26), (0.045, 0.19), (0, 0.33), (-0.045, 0.19), (-0.11, 0.26), (-0.12, 0.15), (-0.24, 0.13), (-0.13, 0.07), (-0.17, -0.03), (-0.06, 0.02)]
p.add(upright(leaf, 0.035, 0.008).at(0, -0.24, 0.40).mat("plain", "#ff4a22", 0.5, 0, 0.25), tube([(0, -0.255, 0.42), (0, -0.265, 0.28)], 0.012, 5).mat("plain", "#c22c14", 0.5))

# 小さな鳥居と のれん。下をくぐる
p = Prop("kyoto_bar", ao=0.6)
for s in (-1, 1):
    p.add(cyl(0.13, 0.10, 12).at(s * 1.0, 0.03, 0).mat(*STONE), cyl(0.105, 0.34, 12).at(s * 1.0, 0.03, 0.08).mat("plain", INK, 0.4), cyl(0.085, 2.75, 12).at(s * 1.0, 0.03, 0.40).mat("plain", SHU, 0.35, 0, 0.12))
for W_, d, t, z, up, m in ((2.2, 0.26, 0.09, 3.30, 0.10, ("plain", INK, 0.45)), (2.14, 0.20, 0.15, 3.22, 0.09, ("plain", SHU, 0.35, 0, 0.12))):
    p.add(fit_normals(sheet(lambda u, v, W_=W_, d=d, z=z, up=up: Vector(((u - 0.5) * W_, 0.03 + (v - 0.5) * d, z + up * (abs(u - 0.5) * 2) ** 2.4)), 10, 1, thick=t, w=W_, h=d), (0, 0, 1)).mat(*m))
p.add(box(2.18, 0.10, 0.15).at(0, 0.03, 2.74).mat("plain", SHU, 0.35, 0, 0.12), box(0.14, 0.10, 0.24).at(0, 0.03, 2.88).mat("plain", GOLD, 0.35, 0.4))
NAVY = "#23427e"
for k in range(3):
    x = (k - 1) * 0.61
    p.add(sheet(lambda u, v, x=x: Vector((x + (u - 0.5) * 0.585, -0.03, 2.66 - 1.44 * (1 - v))), 2, 4, two=True, w=0.58, h=1.44).mat("fabric", NAVY, 0.9, 0, 0.12))
    p.add(text("おちゃ"[k], 0.50, 0.02, "#fff6e4", 0.35).at(x, -0.045, 1.90))
    p.add(upright([(-0.10, 0.17), (0.10, 0.17), (0, 0)], 0.02).at(x, -0.045, 1.50).mat("plain", "#ffd23e", 0.5, 0, 0.35))  # 下を指す しるし
for k in range(8):  # くぐる高さが分かる、黄色と黒のふち
    p.add(box(0.2275, 0.13, 0.25).at(-0.796 + k * 0.2275, -0.01, 0.95).mat("plain", ("#ffc414", "#17150f")[k % 2], 0.4, 0, 0.2 if k % 2 == 0 else 0))
for s in (-1, 1):
    p.add(tube([(s * 0.86, 0.03, 2.74), (s * 0.86, 0.03, 1.18)], 0.018, 5).mat("rope", (1.0, 0.85, 0.5), 0.9))

# おまつりの山車。よける
p = Prop("kyoto_wall", ao=1.0)


def cart_wheel(r, w, spokes, tire=INK, wood="#a3673c", hub=GOLD, n=18, t=0.09):
    """木の車輪。軸が X、中心が原点"""
    rim = lathe([(r - t, 0), (r, 0), (r, w), (r - t, w), (r - t, 0)], n, False).ry(90).at(-w / 2, 0, 0)
    out = [rim.mat("plain", tire, 0.5)]
    for k in range(spokes):
        out.append(box(w * 0.5, 0.035 + r * 0.04, r - t * 0.6).mat("plain", wood, 0.6).rx(k * 360 / spokes))
    out.append(cyl(r * 0.24, w * 1.5, 10).ry(90).at(-w * 0.75, 0, 0).mat("plain", hub, 0.35, 0.5))
    return out


p.add(box(1.72, 3.0, 0.26, 0.02).at(0, 0, 0.42).mat("plain", "#5a3324", 0.6))
for s in (-1, 1):
    for y in (-1.05, 1.05):
        p.add(*[q.at(s * 0.87, y, 0.46) for q in cart_wheel(0.46, 0.17, 7, n=12)])
p.add(box(1.62, 2.9, 1.32).at(0, 0, 0.66).mat("fabric", "#c4281c", 0.9, 0, 0.04))
for k, (A, B) in enumerate(((1.62, 2.9), (2.9, 1.62), (1.62, 2.9), (2.9, 1.62))):  # 金の もようの幕
    q = [box(A + 0.03, 0.03, 0.13).at(0, -B / 2 - 0.01, z).mat("plain", GOLD, 0.35, 0.4, 0.06) for z in (0.68, 1.82)]
    q.append(box(A - 0.3, 0.02, 0.72).at(0, -B / 2 - 0.008, 0.96).mat("fabric", "#1f4f86", 0.9, 0, 0.05))
    n = 1 if A < 2 else 2
    for i in range(n):
        x = (i + 0.5 - n / 2) * 1.3
        q.append(cyl(0.29, 0.02, 20).rx(90).at(x, -B / 2 - 0.015, 1.32).mat("plain", "#fff0cf", 0.6, 0, 0.12))
        q.append(upright([(a * 0.98, b * 0.98) for a, b in leaf], 0.02).at(x, -B / 2 - 0.042, 1.18).mat("plain", "#ea3d1e", 0.5, 0, 0.12))
    m = round(A / 0.14)
    q.append(slats(-A / 2, A / 2, m, 0.52, 0.17, -B / 2 - 0.035, 0.07, 0.03).mat("plain", GOLD, 0.5, 0.2, 0.05))
    p.add(*[g.rz(k * 90) for g in q])
p.add(box(1.98, 3.18, 0.12, 0.02).at(0, 0, 1.98).mat("plain", INK, 0.3), box(1.99, 3.19, 0.04).at(0, 0, 2.02).mat("plain", GOLD, 0.35, 0.5))
for k, (A, B) in enumerate(((1.86, 3.06), (3.06, 1.86), (1.86, 3.06), (3.06, 1.86))):  # 朱の手すり
    p.add(slats(-A / 2, A / 2, round(A / 0.24), 2.10, 0.32, -B / 2, 0.05, 0.05).mat(*LACQ).rz(k * 90), box(A + 0.08, 0.07, 0.06, 0.01).at(0, -B / 2, 2.40).mat(*LACQ).rz(k * 90))
for sx in (-1, 1):
    for sy in (-1, 1):
        p.add(box(0.10, 0.10, 1.02).at(sx * 0.74, sy * 1.28, 2.08).mat(*LACQ), box(0.12, 0.12, 0.08).at(sx * 0.74, sy * 1.28, 2.62).mat("plain", GOLD, 0.35, 0.5))
p.add(box(1.0, 1.7, 0.72).at(0, 0, 2.1).mat("plain", "#fbe2b0", 0.7, 0, 0.30))
p.add(*hip(1.98, 3.18, 3.06, 3.44, 0.36, 1.7, 0.10, 6, 2, 0.06, "plain", srgb(INK), 0.3, GOLD))
p.add(box(0.34, 1.8, 0.13, 0.03).at(0, 0, 3.42).mat("plain", GOLD, 0.35, 0.5, 0.05))
for i in range(4):  # ちょうちんの列 (前と後ろ)
    for s in (-1, 1):
        p.add(*[q.at((i - 1.5) * 0.44, s * 1.47, 3.10) for q in chochin(0.155, 0.40, None, "#ff6a3c" if i % 2 else "#fff1d2", emit=0.75, n=8, m=4)])
    p.glow(((i - 1.5) * 0.44, -1.6, 2.86), "#ff9a50" if i % 2 else "#ffd9a0", 0.42)
p.add(text("祭", 0.44, 0.03, "#c4281c", 0.1).at(0, -0.87, 2.24))

# 走ってくる人力車 (正面が -Y)
p = Prop("kyoto_mover", ao=0.6)
AX = 0.30  # 車じくの y
for s in (-1, 1):
    p.add(*[q.at(s * 0.76, AX, 0.52) for q in cart_wheel(0.52, 0.075, 12, "#26201e", "#c9402a", GOLD, 24, 0.055)])
    p.add(tube([(s * 0.40, 0.42, 0.46), (s * 0.44, -0.10, 0.42), (s * 0.44, -0.55, 0.50), (s * 0.42, -0.93, 0.62)], [0.034, 0.034, 0.030, 0.026], 7).mat("plain", INK, 0.25))  # かじ棒
    p.add(tube([(s * 0.42, -0.90, 0.61), (s * 0.42, -0.95, 0.625)], 0.034, 8).mat("plain", GOLD, 0.3, 0.6))
    # 黒ぬりの横板。金の線と もみじ
    side = [(-0.42, 0.42), (0.30, 0.42), (0.42, 0.62), (0.44, 1.02), (0.30, 1.04), (0.14, 0.84), (-0.16, 0.80), (-0.34, 0.66)]
    q = slab(side, 0.05, 0.012).rx(90).rz(90)
    p.add(q.at(s * 0.52 - 0.025 * 1, AX - 0.02, 0).mat("plain", INK, 0.16))
    p.add(tube([(s * 0.52, AX - 0.02 + a, b) for a, b in ((-0.34, 0.67), (-0.16, 0.81), (0.14, 0.85), (0.30, 1.05), (0.44, 1.03))], 0.022, 6).mat("plain", GOLD, 0.3, 0.5, 0.05))
    p.add(upright([(a * 0.72, b * 0.72) for a, b in leaf], 0.02).rz(90).at(s * 0.56, AX + 0.12, 0.53).mat("plain", "#ff5a2a", 0.4, 0, 0.2))
    # 前の小さな ちょうちん
    p.add(tube([(s * 0.44, -0.60, 0.51), (s * 0.55, -0.66, 0.72)], 0.012, 5).mat("plain", INK, 0.4))
    lamp = chochin(0.10, 0.24, None, "#fff1d2", emit=0.95, n=12, m=6)
    for g in lamp:
        g.sway = None
    p.add(*[g.at(s * 0.55, -0.66, 0.73) for g in lamp])
    p.glow((s * 0.55, -0.78, 0.55), "#ffe0a4", 0.40)
p.add(tube([(-0.42, -0.90, 0.61), (0.42, -0.90, 0.61)], 0.028, 8).mat("plain", "#c9402a", 0.35), tube([(-0.76, AX, 0.52), (0.76, AX, 0.52)], 0.035, 6).mat("plain", "#30302f", 0.4, 0.5))
p.add(box(1.0, 0.40, 0.05, 0.01).at(0, -0.24, 0.36).mat("plain", INK, 0.2), box(1.0, 0.05, 0.22, 0.02).at(0, -0.42, 0.38).rx(0).mat("plain", INK, 0.2), box(0.86, 0.32, 0.02).at(0, -0.22, 0.41).mat("fabric", "#c4281c", 0.9))
p.add(box(0.98, 0.10, 0.36, 0.02).at(0, 0.0, 0.40).mat("plain", INK, 0.2), box(0.96, 0.56, 0.17, 0.06, 3).at(0, 0.22, 0.70).mat("fabric", "#e2341f", 0.85, 0, 0.08), box(0.96, 0.16, 0.50, 0.06, 3).rx(-12).at(0, 0.52, 0.80).mat("fabric", "#e2341f", 0.85, 0, 0.08))
for x in (-0.24, 0, 0.24):
    p.add(ball(0.022, 7, 5).at(x, 0.455, 1.10).mat("plain", GOLD, 0.3, 0.5))
for k in range(4):  # たたんだ ほろ
    a = math.radians(18 + k * 14)
    p.add(tube([(math.cos(t) * 0.53, AX + 0.33 + math.sin(t) * 0.10 * math.cos(a) + k * 0.055, 0.98 + math.sin(t) * (0.34 - k * 0.055)) for t in [i * PI / 8 for i in range(9)]], 0.055, 7).mat("fabric", "#3a2f56" if k % 2 else "#4c3d70", 0.8))
q = slab([(a * 0.42, b * 0.42) for a, b in leaf], 0.02).rx(90).at(0, -0.05, 0.46)
p.add(q.mat("plain", "#ffb52e", 0.4, 0, 0.2))
