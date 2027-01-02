"""店の中。ガラスごしに見える、看板に合う中身を形で作る (棚の絵 g_* では合わない店に使う)。

x = 真ん中、y = 奥のかべの面、z = ゆか、w・h = 見える広さ、d = かべから手前のガラスまでの奥行き。
"""
from shapes import *

YARN = ("#f28aa8", "#ffd23f", "#e2342b", "#8fd0c4", "#f7f2ea", "#a98bd6", "#f59a4a", "#5f9fd8")


def face(w, h):
    """正面 (-Y) を向いた、うすい 1 枚"""
    return Part([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [(0, 1, 2, 3)])


def wall(p, x, y, z, w, h, color, low, low_h, emit=0.34):
    """奥のかべと、下半分の腰板"""
    p.add(face(w, h).at(x, y, z).mat("plain", color, 0.85, 0, emit), box(w, 0.04, low_h).at(x, y - 0.02, z).mat("plain", low, 0.6, 0, emit * 0.5))


def soba_room(p, x, y, z, w, h, d):
    """そば屋。お品書きの札、カウンター、どんぶり、丸いす"""
    wall(p, x, y, z, w, h, "#f6e3ba", "#7a4a2a", 0.95)
    n = int(w / 0.36)
    for k in range(n):
        q = x + (k - (n - 1) / 2) * 0.33
        p.add(face(0.2, 0.62).at(q, y - 0.02, z + 1.2).mat("plain", "#fffaf0", 0.8, 0, 0.5), face(0.07, 0.44).at(q, y - 0.025, z + 1.29).mat("plain", "#33241c", 0.8))
    c = y - min(0.44, d * 0.45)
    p.add(box(w * 0.92, 0.36, 0.84).at(x, c, z).mat("darkwood", (0.85, 0.62, 0.44), 0.7), box(w * 0.94, 0.46, 0.07).at(x, c, z + 0.84).mat("hinoki", (1.0, 0.86, 0.66), 0.5, 0, 0.1))
    m = max(3, round(w / 1.05))
    for k in range(m):
        q = x + (k - (m - 1) / 2) * w * 0.9 / m
        p.add(lathe([(0.08, 0), (0.1, 0.03), (0.17, 0.15)], 10).at(q, c - 0.04, z + 0.91).mat("plain", ("#a8281e", "#23406e")[k % 2], 0.3, 0, 0.1))
        p.add(blob(0.13, k, 0.12, 3, 1, (1, 1, 0.45)).at(q, c - 0.04, z + 1.06).mat("plain", "#d8bd8c", 0.7, 0, 0.15))
        p.add(cyl(0.18, 0.08, 10).at(q, c - 0.36, z + 0.5).mat("plain", "#b8402e", 0.6), cyl(0.035, 0.5, 6).at(q, c - 0.36, z).mat("plain", "#4a3a30", 0.5))
        p.add(lathe([(0.2, 0), (0.05, 0.17)], 10).at(q, c, z + h - 0.56).mat("plain", "#ffcf7a", 0.5, 0, 0.95), cyl(0.01, 0.4, 4).at(q, c, z + h - 0.4).mat("plain", "#33241c", 0.6))


def barber_room(p, x, y, z, w, h, d):
    """床屋。かがみと、たおれる いす"""
    wall(p, x, y, z, w, h, "#f2f8fa", "#8fc4e6", 0.8, 0.62)
    c = y - min(0.56, d * 0.6)
    m = max(2, round(w / 1.8))
    for k in range(m):
        q = x + (k - (m - 1) / 2) * w * 0.94 / m
        p.add(box(1.02, 0.05, 1.3, 0.02).at(q, y - 0.03, z + 0.98).mat("plain", "#ffffff", 0.4, 0, 0.25), face(0.88, 1.16).at(q, y - 0.06, z + 1.05).mat("plain", "#a9d4e6", 0.1, 0.1, 0.45))
        p.add(Part([(-0.3, 0, 0.3), (-0.14, 0, 0.3), (0.3, 0, 0.98), (0.14, 0, 0.98)], [(0, 1, 2, 3)]).at(q, y - 0.065, z + 1.02).mat("plain", "#dff2fa", 0.2, 0, 0.5))
        p.add(box(1.1, 0.24, 0.06).at(q, y - 0.12, z + 0.88).mat("plain", "#ffffff", 0.4, 0, 0.15), box(0.8, 0.08, 0.07).at(q, y - 0.06, z + 2.32).mat("plain", "#fff6dc", 0.4, 0, 1.0))
        for i, col in enumerate(("#2f8f6a", "#e8b23c", "#3f7fd0")):
            p.add(cyl(0.04, 0.17, 6).at(q - 0.42 + i * 0.1, y - 0.14, z + 0.94).mat("plain", col, 0.25, 0, 0.1))
        red, chrome = ("plain", "#c8262e", 0.35, 0, 0.24), ("plain", "#dfe4e8", 0.25, 0.7)
        p.add(cyl(0.24, 0.05, 12).at(q, c, z).mat(*chrome), cyl(0.07, 0.34, 8).at(q, c, z + 0.05).mat(*chrome))
        p.add(box(0.54, 0.46, 0.15, 0.04).at(q, c, z + 0.38).mat(*red), box(0.52, 0.12, 0.66, 0.04).rx(8).at(q, c - 0.2, z + 0.52).mat(*red), box(0.28, 0.1, 0.17, 0.03).at(q, c - 0.29, z + 1.2).mat(*red))
        p.add(*[box(0.07, 0.44, 0.06).at(q + s * 0.31, c, z + 0.68).mat(*chrome) for s in (-1, 1)], *[box(0.05, 0.05, 0.3).at(q + s * 0.31, c, z + 0.4).mat(*chrome) for s in (-1, 1)])


def yarn_room(p, x, y, z, w, h, d):
    """毛糸屋。ます目の棚の毛糸玉と、まん中にかざった セーター"""
    wood = ("hinoki", (1.0, 0.88, 0.72), 0.7, 0, 0.12)
    p.add(face(w, h).at(x, y, z).mat("plain", "#fdeadb", 0.85, 0, 0.34))
    n = round(w / 0.62)
    n += 1 - n % 2
    cw, rows, rh, dp = w / n, 4, (h - 0.25) / 4, 0.34
    for j in range(rows + 1):
        p.add(box(w, dp, 0.04).at(x, y - dp / 2, z + 0.08 + j * rh).mat(*wood))
    for i in range(n + 1):
        p.add(box(0.04, dp, rows * rh).at(x - w / 2 + i * cw, y - dp / 2, z + 0.08).mat(*wood))
    for j in range(rows):
        for i in range(n):
            if abs(i - n // 2) <= 1 and j in (1, 2):
                continue
            col = YARN[(i * 3 + j * 5) % 8]
            for s in (-1, 1):
                p.add(ball(0.135, 7, 5).ry(35 * s).at(x + (i - (n - 1) / 2) * cw + s * 0.135, y - dp + 0.14, z + 0.255 + j * rh).mat("rope", col, 1.0, 0, 0.22))
    # セーター
    half = [(0.0, 0.0), (0.33, 0.0), (0.33, 0.52), (0.50, 0.18), (0.66, 0.26), (0.44, 0.84), (0.16, 0.94), (0.0, 0.88)]
    poly = half + [(-a, b) for a, b in half[-2:0:-1]]
    zz = z + 0.16 + rh
    p.add(box(cw * 3 - 0.02, 0.03, rh * 2 - 0.06).at(x, y - dp + 0.03, zz - 0.02).mat("plain", "#fff6ea", 0.8, 0, 0.3))
    p.add(upright(poly, 0.07).at(x, y - dp - 0.03, zz).mat("rope", "#e0527c", 1.0, 0, 0.22))
    for k, b in enumerate((0.14, 0.3)):
        p.add(face(0.66, 0.07).at(x, y - dp - 0.07, zz + b).mat("plain", ("#ffffff", "#ffd23f")[k], 1.0, 0, 0.2))


FISH = [(-1.2, 0.0), (-0.7, 0.42), (0.0, 0.55), (0.6, 0.32), (0.95, 0.05), (1.45, 0.5), (1.38, 0.0), (1.45, -0.5), (0.95, -0.05), (0.6, -0.32), (0.0, -0.5), (-0.7, -0.36)]


def fish_room(p, x, y, z, w, h, d):
    """魚屋。氷をしいた ななめの台に、魚をならべる"""
    wall(p, x, y, z, w, h, "#dcf1fa", "#4f93c4", 0.5)
    p.add(box(w, 0.03, 0.14).at(x, y - 0.02, z + h - 0.5).mat("plain", "#2f7ad8", 0.5, 0, 0.3))
    r = random.Random(7)
    for row, (yy, zz) in enumerate(((y - 0.56, z + 0.34), (y - 0.2, z + 0.78))):
        p.add(box(w * 0.95, 0.34, zz - z - 0.04).at(x, yy + 0.02, z).mat("plain", "#2f78b8", 0.5, 0, 0.1))
        p.add(box(w * 0.95, 0.44, 0.09).rx(28).at(x, yy, zz).mat("snow", "#eaf8ff", 0.5, 0, 0.3))
        n = round(w / 0.68)
        for k in range(n):
            q = x + (k - (n - 1) / 2) * w * 0.92 / n
            col = ("#7fa9c4", "#f0604c", "#5c86b4", "#ff9a6a")[(k + row * 2) % 4]
            tilt = r.uniform(-9, 9)
            put = lambda t: t.ry(tilt).rx(-62).at(q, yy - 0.04, zz + 0.115)
            p.add(put(upright([(a * 0.215, b * 0.24) for a, b in FISH][::-1], 0.06).mat("plain", col, 0.25, 0.1, 0.2)))
            p.add(put(face(0.3, 0.045).at(-0.02, -0.032, -0.07).mat("plain", "#f4f8fa", 0.3, 0, 0.3)), put(face(0.035, 0.035).at(-0.18, -0.033, 0.015).mat("plain", "#10182a", 0.3)))
    for k in range(4):  # はだか電球
        q = x + (k - 1.5) * w / 4
        p.add(ball(0.09, 8, 6).at(q, y - 0.45, z + h - 0.42).mat("plain", "#fff3cf", 0.3, 0, 1.0), cyl(0.01, 0.34, 4).at(q, y - 0.45, z + h - 0.34).mat("plain", "#24344a", 0.6))


# --- 季節のポスター。看板の絵 poster1・poster2 は夏の物なので、ほかの季節の街では形で作る -----------------

POSTERS = {  # 2 行の (文字, 高さ)、紙、文字、かざりの色、かざり
    "haru_ito": ((("春の", 0.34), ("毛糸市", 0.31)), "#ffe27a", "#b8322e", "#f28aa8", "sakura"),
    "sakura": ((("桜", 0.46), ("まつり", 0.31)), "#ffd3e2", "#a3245c", "#ffffff", "sakura"),
    "aki_ito": ((("秋の", 0.34), ("毛糸市", 0.31)), "#f6a04a", "#7a1f1a", "#ffdf6a", "icho"),
    "icho": ((("いちょう", 0.235), ("まつり", 0.31)), "#2f5a46", "#ffe27a", "#f5c22e", "icho"),
}


def front(part):
    """正面から見える面だけを残す"""
    part._bake_uv()
    ok = [i for i, q in enumerate(part.f) if newell([part.v[k] for k in q]).normalized().y < -0.5]
    part.f, part.uv, part.keep = [part.f[i] for i in ok], [part.uv[i] for i in ok], False
    return part


def poster(p, x, y, z, w, h, name, emit=0.2):
    """ポスター 1 枚。下の中央が (x, y, z)、大きさ w x h"""
    words, paper, ink, tone, kind = POSTERS[name]
    put = lambda q: p.add(q.scale(w, 1, h / 1.5).at(x, y, z))
    put(box(1.0, 0.02, 1.5).mat("plain", paper, 0.6, 0, emit))
    for (word, size), zz in zip(words, (0.9, 0.5)):
        put(front(text(word, size, 0.012, ink, emit * 0.5)).at(0, -0.018, zz))
    for a, b, r in ((-0.33, 0.27, 0.15), (0.05, 0.2, 0.11), (0.35, 0.3, 0.13), (0.36, 1.35, 0.09), (-0.4, 1.38, 0.07)):
        if kind == "icho":  # おうぎ形の葉
            fan = [(0, -0.9)] + [(math.cos(math.radians(d)) * (0.72 if d == 90 else 1), math.sin(math.radians(d)) * (0.72 if d == 90 else 1)) for d in (15, 40, 65, 82, 90, 98, 115, 140, 165)]
            fan = [(u * r, v * r) for u, v in fan]
            put(Part([(u, 0, v) for u, v in fan], [(0, k, k + 1) for k in range(1, len(fan) - 1)]).ry(a * 90).at(a, -0.014, b).mat("plain", tone, 0.6, 0, emit))
            continue
        for k in range(5):
            t = math.radians(90 + k * 72)
            put(front(cyl(r * 0.46, 0.006, 7).rx(90)).at(a + math.cos(t) * r * 0.55, -0.012, b + math.sin(t) * r * 0.55).mat("plain", tone, 0.6, 0, emit))
        put(front(cyl(r * 0.22, 0.006, 6).rx(90)).at(a, -0.018, b).mat("plain", "#f2b90f", 0.6, 0, emit))
