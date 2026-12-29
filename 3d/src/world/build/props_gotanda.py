"""東京・五反田の小物と障害物。ビル街、山手線のガード、高い所にある池上線の駅、目黒川の桜。正面は -Y。

ビルは間口 10 m。駅や川の名前は、文字の形を立体にして付ける (看板の絵は使わない)。
"""
from shapes import *

rng = random.Random(53)
STEEL, GREEN = "#7f9a94", "#7cc242"
FONT = None


def text(s, h, depth=0.05, color="#ffffff", emit=0.0, rough=0.5):
    """立体の文字。下の中央が原点、正面が -Y、h = 高さ"""
    global FONT
    if FONT is None:
        FONT = bpy.data.fonts.load("/System/Library/Fonts/ヒラギノ角ゴシック W7.ttc")
    c = bpy.data.curves.new("t", "FONT")
    c.body, c.font, c.align_x, c.size, c.extrude, c.resolution_u = s, FONT, "CENTER", h, depth / 2, 2
    o = bpy.data.objects.new("t", c)
    bpy.context.scene.collection.objects.link(o)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    q = Part([(v.co.x, -v.co.z, v.co.y + h * 0.12) for v in me.vertices], [tuple(f.vertices) for f in me.polygons], None, 30)
    bpy.data.objects.remove(o)
    q.keep = True
    return q.mat("plain", color, rough, 0, emit)


def quad(name, w, h, emit=0.0, tint=(1, 1, 1), rough=0.5):
    return plate(name, w, h).mat("plain", tint, rough, 0, emit)


# --- ビル -------------------------------------------------------------------

def shopfront(p, w, sign, inside, frame="#2c3238", lit=0.7):
    """1 階の店。ガラスごしに中の明かりが見える"""
    p.add(box(w - 0.5, 0.2, 3.5).at(0, 1.1, 0).mat("plain", "#eadfca", 0.8, 0, 0.12))
    n = max(1, round(w / 5.5))
    for k in range(n):
        x = (k + 0.5) * w / n - w / 2
        p.add(quad(inside, w / n - 0.7, 2.6, lit, rough=0.8).at(x, 0.98, 0.12))
        p.light((x, -0.8, 2.2), (1.0, 0.8, 0.55), 2.6)
    for k in range(n * 3 + 1):
        p.add(box(0.09, 0.12, 2.9).at(-w / 2 + 0.3 + k * (w - 0.6) / (n * 3), 0.1, 0).mat("plain", frame, 0.35, 0.5))
    p.add(box(w - 0.4, 0.14, 0.12).at(0, 0.1, 2.85).mat("plain", frame, 0.35, 0.5))
    p.add(box(w - 0.3, 1.5, 0.16, 0.03).at(0, -0.35, 3.0).mat("plain", frame, 0.45, 0.2))
    if sign:
        p.add(box(5.0, 0.16, 1.2, 0.02).at(0, -0.12, 3.25).mat("plain", "#eceae4", 0.5), quad(sign, 4.8, 1.07, 0.4).at(0, -0.21, 3.31))


def bldg(name, w, d, floors, style, wall, tint, glass, sign, inside, seed, top="units", tall=3.4):
    p = Prop(name, ao=2.4, fine=4.0)
    r = random.Random(seed)
    g0 = 4.7
    h = g0 + floors * tall
    for s in (-1, 1):
        p.add(box(0.35, d, g0).at(s * (w / 2 - 0.175), d / 2, 0).mat(wall, tint, 0.8))
    p.add(box(w - 0.06, 0.4, g0 - 3.12).at(0, 0.25, 3.1).mat(wall, tint, 0.8), box(w - 0.1, d - 1.25, g0 - 0.02).at(0, d / 2 + 0.6, 0).mat(wall, tint, 0.8))
    shopfront(p, w, sign, inside)
    p.add(box(w - 0.12, d - 0.12, h - g0).at(0, d / 2, g0).mat("plain", glass, 0.07, 0.35))
    for f in range(floors):
        z = g0 + f * tall
        if style == "band":  # 横に長い窓
            p.add(box(w, d, tall * 0.44).at(0, d / 2, z).mat(wall, tint, 0.8))
            for k in range(7):
                p.add(box(0.07, 0.1, tall * 0.56).at(-w / 2 + (k + 0.5) * w / 7, 0.04, z + tall * 0.44).mat("plain", "#dfe3e6", 0.4, 0.4))
        elif style == "glass":  # 全面のガラス
            p.add(box(w + 0.02, d + 0.02, 0.32).at(0, d / 2, z).mat("plain", tint, 0.35, 0.6))
        else:  # 柱と はりの間に四角い窓
            p.add(box(w, d, tall * 0.34).at(0, d / 2, z).mat(wall, tint, 0.8))
            for k in range(5):
                p.add(box(w * 0.085, 0.24, tall).at(-w / 2 + k * (w - w * 0.085) / 4 + w * 0.0425, 0.06, z).mat(wall, tint, 0.8))
            for s in (-1, 1):
                for k in range(4):
                    p.add(box(0.2, d * 0.1, tall).at(s * (w / 2 - 0.06), d * 0.05 + k * d * 0.3, z).mat(wall, tint, 0.8))
        # 明かりのついた部屋
        n = 5 if style != "tile" else 4
        lo = {"band": 0.46, "glass": 0.12, "tile": 0.36}[style] * tall
        for k in range(n):
            if r.random() < 0.34:
                x = -w / 2 + (k + 0.5) * w / n
                p.add(quad("window_lit", w / n * 0.8, tall * 0.95 - lo, 0.5, rough=0.15).at(x, 0.05, z + lo))
        for s in (-1, 1):
            if r.random() < 0.5:
                p.add(quad("window_lit", 1.7, tall * 0.95 - lo, 0.45, rough=0.15).rz(90 * s).at(s * (w / 2 - 0.045), r.uniform(1.5, d - 2), z + lo))
    if style == "glass":
        for k in range(8):
            p.add(box(0.08, 0.16, h - g0).at(-w / 2 + 0.04 + k * (w - 0.08) / 7, 0, g0).mat("plain", tint, 0.35, 0.6))
        for s in (-1, 1):
            for k in range(1, 7):
                p.add(box(0.12, 0.08, h - g0).at(s * w / 2, k * d / 7, g0).mat("plain", tint, 0.35, 0.6))
    # 屋上
    p.add(box(w + 0.12, d + 0.12, 0.9).at(0, d / 2, h).mat(wall, tuple(c * 0.95 for c in tint) if not isinstance(tint, str) else tint, 0.8))
    if top == "units":
        for k in range(3):
            p.add(box(1.7, 1.4, 1.5, 0.05).at(-w * 0.28 + k * 2.3, d * 0.45, h + 0.9).mat("plain", "#c9ced0", 0.6, 0.2), cyl(0.5, 0.06, 14).at(-w * 0.28 + k * 2.3, d * 0.45, h + 2.4).mat("plain", "#3d4246", 0.6))
    if top in ("mast", "pent"):
        p.add(box(w * 0.5, d * 0.5, 2.8).at(0, d * 0.55, h + 0.9).mat(wall, tint, 0.8))
    if top == "mast":
        for a, b, c in ((0, 3, "#e2452e"), (3, 5, "#f6f4ee"), (5, 7, "#e2452e")):
            p.add(cyl(0.12, b - a, 6).at(0, d * 0.55, h + 3.7 + a).mat("plain", c, 0.5))
        p.glow((0, d * 0.55, h + 10.8), "#ff3a2a", 1.0)
    if top == "board":
        p.add(box(w * 0.84, 0.35, 3.0).at(0, 0.6, h + 1.5).mat("plain", "#2a2f36", 0.5))
        p.add(quad(("poster1", "poster2", "poster3")[seed % 3], w * 0.8, 2.8, 0.55).at(0, 0.41, h + 1.6))
        for s in (-1, 1):
            p.add(box(0.16, 0.16, 1.4).at(s * w * 0.3, 0.7, h + 0.4).mat("plain", "#8d9296", 0.6))
    return p


bldg("go_bldg1", 10, 11, 6, "glass", "granite", "#c4d2da", "#5795be", "cafe", "g_bakery", 1, "units")
bldg("go_bldg2", 10, 11, 5, "band", "tiles", (0.93, 0.92, 0.88), "#5f8ba3", "book", "g_books", 2, "board")
bldg("go_bldg3", 10, 11, 7, "tile", "brick", (0.95, 0.80, 0.70), "#5b8399", "bread", "g_bakery", 3, "pent")
bldg("go_bldg4", 10, 11, 8, "glass", "granite", "#e8eef0", "#66aeb9", "drug", "g_sundries", 4, "mast")
bldg("go_bldg5", 10, 11, 4, "tile", "stucco", (0.96, 0.95, 0.92), "#5d8296", "soba", "g_sundries", 5, "board")
# 後ろに見える高いビル
bldg("go_tall1", 15, 14, 13, "glass", "granite", "#d5dee4", "#5b9fd0", None, "g_books", 6, "mast")
bldg("go_tall2", 14, 13, 11, "band", "concrete", (0.94, 0.94, 0.96), "#6592b0", None, "g_books", 7, "units")

# 細い雑居ビル。縦の看板が何段もつき出す
for i, (tone, signs, floors) in enumerate((((0.90, 0.86, 0.80), ("v_karaoke", "v_cafe", "v_barber"), 6), ((0.74, 0.80, 0.86), ("v_inn", "v_soba", "v_book"), 5))):
    w = 5
    p = bldg(f"go_slim{i + 1}", w, 9, floors, "tile", "mosaic" if i else "tiles", tone, "#5b7f92", ("yarn", "barber")[i], "g_sundries", 11 + i, "units", 3.1)
    for k, n in enumerate(signs):
        z = 5.1 + k * 4.3
        p.add(box(0.2, 1.06, 4.0, 0.03).at(w / 2 - 0.4, -0.75, z).mat("plain", "#e9e7e2", 0.45))
        for s in (-1, 1):
            p.add(quad(n, 0.96, 3.84, 0.6).rz(-90 * s).at(w / 2 - 0.4 - s * 0.105, -0.75, z + 0.08))
        for zz in (0.5, 3.4):
            p.add(box(0.07, 0.4, 0.07).at(w / 2 - 0.4, -0.12, z + zz).mat("plain", "#8d9195", 0.5, 0.5))

# --- 駅とガード ---------------------------------------------------------------


def train(p, y, z, x0, cars, band, band2=None, body="#d3d9dc"):
    """電車。x の向きに走る。こちら (-Y) と向こうの両側に窓がある"""
    L = 13.0
    for c in range(cars):
        x = x0 + c * (L + 0.5)
        p.add(box(L, 2.7, 2.5, 0.14, 2).at(x, y, z + 0.55).mat("plain", body, 0.28, 0.6), box(L - 1, 2.2, 0.6).at(x, y, z).mat("plain", "#2c3034", 0.8))
        p.add(box(L - 1, 1.6, 0.3, 0.05).at(x, y, z + 3.03).mat("plain", "#a9b0b4", 0.5, 0.3))
        for s in (-1, 1):
            p.add(box(L - 0.2, 0.02, 0.3).at(x, y + s * 1.36, z + 0.95).mat("plain", band, 0.4, 0, 0.12))
            p.add(box(L - 0.2, 0.02, 0.16).at(x, y + s * 1.36, z + 2.72).mat("plain", band2 or band, 0.4, 0, 0.12))
            for k in range(4):
                u = x - L / 2 + (k + 0.5) * L / 4
                p.add(box(1.45, 0.02, 0.95).at(u - 0.75, y + s * 1.37, z + 1.6).mat("plain", "#ffe9bd", 0.15, 0, 0.55))
                for q in (0.42, 0.98):
                    p.add(box(0.5, 0.03, 1.95).at(u + q, y + s * 1.365, z + 0.72).mat("plain", "#e6eaec", 0.3, 0.5), box(0.34, 0.03, 0.9).at(u + q, y + s * 1.38, z + 1.6).mat("plain", "#26343f", 0.1))


def wires(p, y, z, half, step=15):
    x = -half
    while x <= half:
        p.add(box(0.2, 0.2, 5.2).at(x, y + 2.7, z).mat("plain", "#8c979a", 0.6, 0.3), box(0.12, 4.6, 0.14).at(x, y + 0.6, z + 4.8).mat("plain", "#8c979a", 0.6, 0.3))
        x += step
    p.add(tube([(-half, y, z + 4.4), (half, y, z + 4.4)], 0.025, 4).mat("plain", "#2a2d30", 0.6))


# 山手線のガード。道の上を横切る。けた下 5.9 m
p = Prop("go_guard", ao=2.2, fine=4.0)
HALF = 42
p.add(box(HALF * 2, 6.6, 0.4).at(0, 0, 6.7).mat("concrete", (0.75, 0.75, 0.74)))
for y in (-3.2, 3.2):
    p.add(box(HALF * 2, 0.16, 1.5).at(0, y, 5.95).mat("plain", STEEL, 0.55, 0.15), box(HALF * 2, 0.5, 0.12).at(0, y, 5.9).mat("plain", STEEL, 0.55, 0.15), box(HALF * 2, 0.5, 0.12).at(0, y, 7.4).mat("plain", STEEL, 0.55, 0.15))
    for k in range(29):
        p.add(box(0.1, 0.42, 1.4).at((k - 14) * 3.0, y, 6.0).mat("plain", STEEL, 0.55, 0.15))
    for s in (-1, 1):
        p.add(box(HALF - 0.2, 0.05, 0.06).at(s * HALF / 2, y, 8.5).mat("plain", "#d9dedd", 0.5, 0.3))
for s in (-1, 1):
    for x in (6.1, 17, 29):
        p.add(box(1.3, 5.6, 5.9, 0.08).at(s * x, 0, 0).mat("concrete", (0.86, 0.85, 0.82)))
    p.add(box(1.36, 5.66, 0.5).at(s * 6.1, 0, 0.1).mat("plain", "#f2b90f", 0.5))
    p.add(quad("poster2" if s > 0 else "poster1", 1.0, 1.5, 0.2).at(s * 6.1, -2.83, 1.5))
    p.add(box(0.5, 0.3, 0.1).at(s * 2.4, 0, 5.8).mat("plain", "#fff3d8", 0.4, 0, 0.9)).light((s * 2.4, 0, 5.4), "#ffe2b0", 2.6)
p.add(box(5.6, 0.1, 1.24, 0.02).at(0, -3.36, 6.08).mat("plain", "#ffffff", 0.45, 0, 0.12), box(5.6, 0.02, 0.2).at(0, -3.42, 6.12).mat("plain", GREEN, 0.4, 0, 0.3))
p.add(text("五反田駅", 0.86, 0.05, "#1d2a22").at(0, -3.44, 6.38))
train(p, -1.4, 7.1, -20, 4, GREEN)
wires(p, -1.4, 7.1, 37.5)

# 池上線の高い駅。細い鉄の足の上に、ホームが乗っている
p = Prop("go_ikegami", ao=2.0, fine=4.0)
Z = 12.2
p.add(box(76, 5.4, 0.5).at(0, 0, Z).mat("concrete", (0.80, 0.80, 0.78)))
for y in (-2.6, 2.6):
    p.add(box(76, 0.16, 1.9).at(0, y, Z - 1.5).mat("plain", "#5f86a4", 0.5, 0.2))
    for k in range(19):
        p.add(box(0.1, 0.3, 1.9).at((k - 9) * 4, y, Z - 1.5).mat("plain", "#5f86a4", 0.5, 0.2))
for s in (-1, 1):
    for x in (6.2, 20):
        for y in (-2.2, 2.2):
            p.add(box(0.5, 0.5, Z - 1.4).at(s * x, y, 0).mat("plain", "#5f86a4", 0.5, 0.2))
        for z in (3.6, 7.2):
            p.add(box(0.26, 4.4, 0.3).at(s * x, 0, z).mat("plain", "#5f86a4", 0.5, 0.2))
        for a, b in ((3.7, 7.3), (7.3, 3.7)):
            p.add(tube([(s * x, -2.1, a), (s * x, 2.1, b)], 0.07, 5).mat("plain", "#5f86a4", 0.5, 0.2))
        p.add(box(1.2, 5.4, 0.7, 0.05).at(s * x, 0, 0).mat("concrete", (0.85, 0.84, 0.82)))
train(p, 0.9, Z + 0.5, -6, 2, "#ec7fae", "#ec7fae", "#e9edee")
for k in range(9):
    p.add(box(0.18, 0.18, 3.6).at((k - 4) * 6, -1.9, Z + 0.5).mat("plain", "#e8ebeb", 0.5))
p.add(box(52, 3.0, 0.22, 0.04).at(0, -1.7, Z + 4.1).mat("corrugated", (0.86, 0.90, 0.92), 0.6), box(52, 0.12, 0.5).at(0, -3.15, Z + 3.9).mat("plain", "#ec7fae", 0.5, 0, 0.1))
p.add(box(5.4, 0.1, 1.1, 0.02).at(0, -2.75, Z - 1.15).mat("plain", "#ffffff", 0.45, 0, 0.15), text("五反田", 0.78, 0.05, "#20344a").at(0, -2.82, Z - 1.02))

# 駅の入口。改札の明かりと時計
p = Prop("go_station", ao=2.0, fine=3.0)
p.add(box(12, 9, 7.4).at(0, 5.2, 0).mat("tiles", (0.93, 0.93, 0.90), 0.6))
p.add(box(12.4, 3.4, 0.5, 0.04).at(0, -0.4, 3.9).mat("plain", "#eef0ee", 0.4), box(12.4, 0.1, 0.32).at(0, -2.12, 3.98).mat("plain", GREEN, 0.4, 0, 0.35))
p.add(box(10.6, 0.1, 3.4).at(0, 0.66, 0.1).mat("plain", "#ffe9c4", 0.6, 0, 0.55))
for k in range(5):
    p.add(box(0.34, 0.34, 3.9).at(-5.2 + k * 2.6, -0.5, 0).mat("plain", "#dfe3e1", 0.35, 0.3))
for k in range(4):
    p.add(box(0.2, 1.0, 1.0, 0.03).at(-3.0 + k * 1.3, 0.05, 0).mat("plain", "#c6ccd0", 0.3, 0.5), box(0.14, 0.4, 0.02).at(-3.0 + k * 1.3, -0.2, 1.0).mat("plain", "#4cc9ff", 0.3, 0, 0.9))
p.add(box(7.4, 0.2, 1.5, 0.03).at(-0.6, 0.55, 4.75).mat("plain", "#1c5b3a", 0.45, 0, 0.1), text("五反田駅", 1.15, 0.08, "#ffffff", 0.4).at(-0.6, 0.4, 4.86))
p.add(cyl(0.62, 0.14, 22).rx(90).at(4.6, 0.62, 5.5).mat("plain", "#ffffff", 0.4, 0, 0.3), box(0.06, 0.03, 0.42).at(4.6, 0.45, 5.5).mat("plain", "#20242a", 0.5), box(0.3, 0.03, 0.06).at(4.74, 0.45, 5.48).mat("plain", "#20242a", 0.5))
p.light((0, -1.4, 3.0), "#fff0d0", 4.5)

# --- 目黒川 -------------------------------------------------------------------

# 川の水と、石の護岸。x が川の流れの向き、道は x = 0 を手前から奥へわたる
p = Prop("go_river", ao=0.4, ground=False, fine=6.0)
for s in (-1, 1):
    p.add(box(54, 14.4, 0.1).at(s * 33.6, 0, -2.75).mat("plain", "#2f6d78", 0.04, 0.1))
    for y in (-6.85, 6.85):
        p.add(box(54, 1.25, 3.0).at(s * 33.6, y, -2.95).mat("stonewall", (0.92, 0.90, 0.86), 0.9), box(54, 1.3, 0.18).at(s * 33.6, y, 0.0).mat("granite", (0.92, 0.91, 0.88), 0.8))
        for k in range(12):
            p.add(box(0.08, 0.08, 1.0).at(s * (8.0 + k * 3.2), y, 0.15).mat("plain", "#5c4a44", 0.5, 0.3))
        for z in (0.55, 1.1):
            p.add(box(37, 0.06, 0.06).at(s * 25.4, y, z).mat("plain", "#5c4a44", 0.5, 0.3))
    r = random.Random(9 + s)
    for k in range(26):  # 花いかだ
        x, y = s * r.uniform(7.5, 40), r.uniform(-6, 6)
        p.add(lathe([(r.uniform(0.5, 1.5), 0.0), (0, 0.012)], 9, False).scale(1.8, 0.7, 1).rz(r.uniform(-20, 20)).at(x, y, -2.64).mat("plain", "#ffc4d6", 0.8))
# 橋のらんかん
p = Prop("go_bridge", ao=0.8, fine=2.5)
for s in (-1, 1):
    p.add(box(0.5, 15.6, 0.34, 0.03).at(s * 6.5, 0, 0).mat("granite", (0.92, 0.90, 0.87), 0.8), box(0.34, 15.6, 0.14, 0.04).at(s * 6.5, 0, 1.12).mat("granite", (0.95, 0.93, 0.90), 0.7))
    for k in range(25):
        p.add(box(0.12, 0.12, 0.8).at(s * 6.5, -7.2 + k * 0.6, 0.33).mat("plain", "#b04a3c", 0.45, 0.2))
    for y in (-7.8, 7.8):
        p.add(box(0.85, 0.85, 1.7, 0.05).at(s * 6.5, y, 0).mat("granite", (0.92, 0.90, 0.87), 0.8), ball(0.36, 14, 9).at(s * 6.5, y, 2.05).mat("plain", "#fff0cf", 0.3, 0, 0.85))
        p.glow((s * 6.5, y - 0.1, 2.05), "#ffdca0", 0.8)
    p.add(text("目黒川", 0.21, 0.03, "#2a2622").at(s * 6.5, -8.25, 1.1))
    p.add(box(0.6, 15.6, 0.7).at(s * 6.5, 0, -0.75).mat("concrete", (0.8, 0.8, 0.78)))


def sakura(name, h, spread_, n, seed):
    """満開の桜。花のかたまりを枝先に重ねる"""
    p = Prop(name, ao=1.6, fine=0, ao_power=0.6)
    r = random.Random(seed)
    bark = ("cedarbark", (0.52, 0.42, 0.40), 0.95)
    top = Vector((0.1, 0.05, h * 0.42))
    p.add(tube([(0, 0, -0.1), (0.1, 0, h * 0.2), tuple(top)], [0.3, 0.2, 0.17], 8).mat(*bark))
    tips = []
    for i in range(n):
        a = i * 2.4 + r.uniform(-0.2, 0.2)
        k = spread_ * r.uniform(0.45, 1.0)
        e = Vector((math.cos(a) * k, math.sin(a) * k, h * r.uniform(0.6, 0.95) - 0.10 * k))
        p.add(tube([tuple(top), tuple(top.lerp(e, 0.5) + Vector((0, 0, 0.35))), tuple(e)], [0.12, 0.07, 0.03], 5).mat(*bark))
        tips.append(e)
    tips.append(Vector((0, 0, h * 0.95)))
    # 花の小さなかたまりを、枝先のまわりへ いくつも重ねる
    lo, hi = h * 0.45, h * 1.1
    for i, e in enumerate(tips):
        # 花の絵の板を、枝先のまわりへ重ねる
        for k in range(9):
            d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 0.7))).normalized()
            c0 = e + d * spread_ * (0.02 + 0.03 * k)
            w = spread_ * r.uniform(0.62, 0.86)
            side = Vector((-d.y, d.x, 0.2 * r.uniform(-1, 1))).normalized()
            up = side.cross(d).normalized() * (1 if side.cross(d).z >= 0 else -1)
            up = (up + Vector((0, 0, 0.35))).normalized()
            t = min(1, max(0, 0.35 + (c0.z - lo) / (hi - lo) * 0.8 + r.uniform(-0.12, 0.12)))
            tone = tuple(x + (y - x) * t for x, y in zip((0.94, 0.66, 0.78), (1.12, 1.06, 1.09)))
            p.card("sakura", [c0 - side * w / 2 - up * w * 0.44, c0 + side * w / 2 - up * w * 0.44, c0 + side * w / 2 + up * w * 0.44, c0 - side * w / 2 + up * w * 0.44],
                   lambda v, e=e: (v - e).normalized() * 0.6 + Vector((0, 0, 0.6)), tone, (0.25, 0.25, 0.4, 0.4))
    return p


sakura("go_sakura1", 5.6, 2.5, 8, 3)
sakura("go_sakura2", 4.6, 2.0, 6, 40)

# --- 通りの小物 ----------------------------------------------------------------

p = Prop("go_lamp", ao=0.8)
p.add(lathe([(0.15, 0), (0.15, 0.7), (0.08, 0.8), (0.06, 7.0)], 9).mat("plain", "#59636b", 0.4, 0.5), tube([(0, 0, 6.9), (0, -0.5, 7.35), (0, -1.9, 7.4)], 0.05, 6).mat("plain", "#59636b", 0.4, 0.5))
p.add(box(0.34, 1.0, 0.12, 0.04).at(0, -2.2, 7.34).mat("plain", "#59636b", 0.4, 0.5), box(0.26, 0.8, 0.03).at(0, -2.2, 7.32).mat("plain", "#fff4dc", 0.3, 0, 1.0))
for s in (-1, 1):
    if s > 0:
        p.add(flag("plain", 0.44, 1.5, 0.03, 3, 5).mat("fabric", "#ff9fbf", 0.9).at(0.09, 0, 5.4))
        p.add(*[flag("plain", 0.44, z, 0.03, 3, 1).mat("fabric", "#ffffff", 0.9).at(0.09, 0, 5.402 - y).scale(1.004, 1.4, 1) for y, z in ((0.0, 0.16), (1.18, 0.16))])
p.add(box(0.5, 0.03, 0.03).at(0.27, 0, 5.42).mat("plain", "#59636b", 0.4, 0.5))

# 車の信号。横に長い 3 色
p = Prop("go_signal", ao=0.6)
p.add(cyl(0.11, 5.9, 10).mat("plain", "#8e979c", 0.45, 0.4), tube([(0, 0, 5.6), (0, -2.9, 5.75)], 0.06, 7).mat("plain", "#8e979c", 0.45, 0.4))
q = [box(1.35, 0.2, 0.48, 0.08, 2).at(0, 0, 0).mat("plain", "#d5dbdd", 0.45)]
for k, c in enumerate(("#1fe0a0", "#6a5414", "#6a1a16")):
    q.append(cyl(0.17, 0.05, 16).rx(90).at(-0.42 + k * 0.42, -0.1, 0.24).mat("plain", c, 0.3, 0, 1.0 if k == 0 else 0.1))
    q.append(lathe([(0.2, 0), (0.2, 0.2)], 14, False, 200).rx(90).at(-0.42 + k * 0.42, -0.1, 0.24).mat("plain", "#596064", 0.5))
p.add(*[x.rz(-90).at(0, -2.6, 5.3) for x in q])
p.glow((-0.2, -2.18, 5.54), "#40ffc0", 0.5)
p.add(box(0.36, 0.3, 0.9, 0.04).at(0, -0.2, 2.5).mat("plain", "#3a4146", 0.5), box(0.26, 0.02, 0.3).at(0, -0.36, 2.58).mat("plain", "#28e6a8", 0.4, 0, 0.9))

p = Prop("go_hedge", ao=0.5)
p.add(box(3.0, 0.7, 0.3, 0.03).mat("granite", (0.86, 0.85, 0.83), 0.85))
for k in range(5):
    p.cross("broadleaf", -1.2 + k * 0.6, 0, 0.24, 0.85, 0.7, 2, k, (0.95, 1.05, 0.8), 0.4)

p = Prop("go_guardrail", ao=0.4)
for x in (-1.3, 1.3):
    p.add(cyl(0.05, 0.85, 8).at(x, 0, 0).mat("plain", "#eef0ee", 0.45))
for z in (0.36, 0.76):
    p.add(tube([(-1.5, 0, z), (1.5, 0, z)], 0.04, 7).mat("plain", "#eef0ee", 0.45))

p = Prop("go_cycles", ao=0.5)  # 貸し自転車の置き場
p.add(box(3.2, 0.3, 0.08).at(0, 0.55, 0).mat("plain", "#5b6468", 0.5, 0.3))
for k in range(4):
    x = -1.2 + k * 0.8
    for y in (-0.5, 0.42):
        p.add(tube([(x, y + 0.27 * math.cos(a / 10 * 2 * PI), 0.29 + 0.27 * math.sin(a / 10 * 2 * PI)) for a in range(11)], 0.024, 4, False).mat("plain", "#1f2022", 0.8))
    p.add(tube([(x, -0.5, 0.3), (x, -0.36, 0.9), (x, -0.32, 0.6), (x, 0.0, 0.35), (x, 0.42, 0.3)], 0.032, 5).mat("plain", "#ee3b46", 0.35), tube([(x - 0.24, -0.3, 0.95), (x, -0.38, 0.9), (x + 0.24, -0.3, 0.95)], 0.017, 4).mat("plain", "#30363a", 0.4), tube([(x, 0.0, 0.35), (x, 0.13, 0.78)], 0.022, 4).mat("plain", "#30363a", 0.4), box(0.15, 0.25, 0.06, 0.02).at(x, 0.14, 0.78).mat("plain", "#22262a", 0.7), box(0.32, 0.24, 0.22, 0.02).at(x, -0.66, 0.68).mat("plain", "#30363a", 0.6))

# 歩道の、黄色い点字ブロック (30 m ぶん)
p = Prop("go_tactile", ao=0, ground=False)
for k in range(25):
    p.add(box(0.36, 1.16, 0.022, 0.006).at(0, -k * 1.2 - 0.6, 0).mat("plain", "#f2c12c", 0.7))
    for x in (-0.12, 0, 0.12):
        p.add(box(0.035, 1.0, 0.008).at(x, -k * 1.2 - 0.6, 0.022).mat("plain", "#dca818", 0.7))

# 道にちった花びら
p = Prop("go_petals", ao=0, ground=False)
r = random.Random(77)
for k in range(46):
    d = abs(r.gauss(0, 0.62))
    a, w = r.uniform(0, 2 * PI), r.uniform(0.035, 0.06)
    q = fit_normals(Part([(-w, 0, 0), (0, -w * 0.62, 0), (w, 0, 0), (0, w * 0.62, 0)], [(0, 1, 2, 3)]), (0, 0, 1))
    p.add(q.rz(r.uniform(0, 180)).at(math.cos(a) * d * 1.3, math.sin(a) * d * 2.2, 0.012).mat("plain", ("#ffc7d9", "#ffdfe9", "#ffb0ca")[k % 3], 0.9))

# 境目の門: 道をまたぐ大きな案内板
p = Prop("gate_gotanda", ao=1.4, fine=2.0)
for s in (-1, 1):
    p.add(box(0.9, 0.9, 0.7, 0.05).at(s * 4.9, 0, 0).mat("granite", (0.9, 0.89, 0.86), 0.8), box(0.42, 0.42, 7.0, 0.05).at(s * 4.9, 0, 0.6).mat("plain", "#dfe5e6", 0.4, 0.4))
    p.add(box(0.44, 0.44, 0.35).at(s * 4.9, 0, 2.6).mat("plain", GREEN, 0.4, 0, 0.3))
for z in (5.0, 7.3):
    p.add(box(9.8, 0.24, 0.24).at(0, 0, z).mat("plain", "#dfe5e6", 0.4, 0.4))
p.add(box(8.4, 0.2, 2.0, 0.08).at(0, -0.06, 5.22).mat("plain", "#1c5b3a", 0.4, 0, 0.12))
for s, r_ in ((1, 0), (-1, 180)):
    p.add(text("東京 五反田", 1.12, 0.08, "#ffffff", 0.5).at(0, -0.2, 5.62).rz(r_), box(7.6, 0.04, 0.12).at(0, -0.18, 5.42).mat("plain", GREEN, 0.4, 0, 0.6).rz(r_))
p = Prop("gotanda_sill", ao=0.2, ground=False)
for k in range(12):
    p.add(box(0.93, 0.62, 0.30, 0.02).at((k - 5.5) * 0.95, 0, -0.27).mat("granite", (0.92, 0.90, 0.87), 0.85, turn=True))

# --- 障害物 ---------------------------------------------------------------------

# 自動改札。とびこえる
p = Prop("gotanda_low", ao=0.5)
for k in range(3):
    x = (k - 1) * 0.80
    p.add(box(0.26, 0.78, 0.86, 0.05, 2).at(x, 0, 0).mat("plain", "#e4e9ec", 0.3, 0.3), box(0.27, 0.6, 0.06, 0.02).at(x, 0, 0.86).mat("plain", "#2a3138", 0.3))
    p.add(box(0.19, 0.2, 0.025).at(x, -0.18, 0.92).mat("plain", "#38b6ff", 0.25, 0, 1.0), box(0.27, 0.02, 0.1).at(x, -0.395, 0.62).mat("plain", GREEN, 0.4, 0, 0.6))
    p.add(box(0.15, 0.02, 0.15).at(x, -0.40, 0.34).mat("plain", "#ff4a3d" if k == 1 else "#35d07f", 0.3, 0, 1.0))
for x in (-0.4, 0.4):
    for s in (-1, 1):
        p.add(box(0.22, 0.05, 0.42, 0.02).at(x + s * 0.14, 0.02, 0.36).mat("plain", "#ff7b2e", 0.4, 0, 0.3))
p.glow((0, -0.35, 0.98), "#59c4ff", 0.35)

# 道の青い案内板。下をくぐる
p = Prop("gotanda_bar", ao=0.6)
for s in (-1, 1):
    p.add(cyl(0.075, 3.4, 10).at(s * 1.06, 0.05, 0).mat("plain", "#cfd6d9", 0.35, 0.6), box(0.3, 0.3, 0.12, 0.02).at(s * 1.06, 0.05, 0).mat("concrete", (0.85, 0.85, 0.83)))
p.add(box(2.2, 0.1, 1.86, 0.05, 2).at(0, -0.02, 1.36).mat("plain", "#ffffff", 0.4, 0, 0.15), box(2.1, 0.02, 1.76, 0.008).at(0, -0.075, 1.41).mat("plain", "#1559b8", 0.4, 0, 0.25))
p.add(text("五反田", 0.46, 0.03, "#ffffff", 0.45).at(0.14, -0.09, 2.44), text("目黒川", 0.32, 0.03, "#ffffff", 0.45).at(0.2, -0.09, 1.84))
p.add(slab([(-0.09, 0), (0.09, 0), (0.09, 0.62), (0.24, 0.62), (0, 0.92), (-0.24, 0.62), (-0.09, 0.62)], 0.03).rx(90).at(-0.78, -0.09, 1.62).mat("plain", "#ffffff", 0.4, 0, 0.45))
for k in range(8):  # くぐる高さが分かる、黄色と黒のふち
    p.add(box(0.275, 0.14, 0.24).at(-0.9625 + k * 0.275, -0.02, 0.98).mat("plain", ("#ffc414", "#17150f")[k % 2], 0.4, 0, 0.2 if k % 2 == 0 else 0))
for s in (-1, 1):
    p.add(box(0.05, 0.05, 0.2).at(s * 0.8, 0, 1.2).mat("plain", "#cfd6d9", 0.35, 0.6))

# とまっているバス (後ろから見える)
p = Prop("gotanda_wall", ao=1.0, fine=1.0)
p.add(box(2.0, 3.15, 2.85, 0.16, 3).at(0, 0, 0.42).mat("plain", "#f4f1e6", 0.28), box(2.02, 3.0, 0.62).at(0, 0, 0.62).mat("plain", "#2fa36b", 0.3), box(1.9, 2.9, 0.3).at(0, 0, 0.24).mat("plain", "#2a2e32", 0.8))
p.add(box(2.03, 2.9, 0.1).at(0, 0, 1.3).mat("plain", "#f5b81f", 0.35))
p.add(box(1.62, 0.03, 0.92, 0.012).at(0, -1.585, 1.72).mat("plain", "#1f2c36", 0.06), box(1.62, 0.04, 0.34, 0.012).at(0, -1.585, 2.76).mat("plain", "#14171a", 0.3))
p.add(text("五反田駅", 0.26, 0.02, "#ffae2e", 1.0).at(0, -1.615, 2.79))
p.add(box(1.0, 0.03, 0.34, 0.01).at(0, -1.59, 0.8).mat("plain", "#1f7d50", 0.5))
for k in range(4):
    p.add(box(0.9, 0.035, 0.03).at(0, -1.6, 0.86 + k * 0.07).mat("plain", "#12492f", 0.5))
for s in (-1, 1):
    for k in range(3):
        p.add(box(0.02, 0.86, 0.9, 0.008).at(s * 1.005, -0.95 + k * 0.96, 1.72).mat("plain", "#22313c", 0.06))
    p.add(box(0.17, 0.05, 0.62, 0.02).at(s * 0.84, -1.585, 0.98).mat("plain", "#ff2418", 0.25, 0, 0.75), box(0.17, 0.055, 0.2, 0.02).at(s * 0.84, -1.585, 0.76).mat("plain", "#ffa01c", 0.25, 0, 0.6))
    for y in (-0.95, 1.0):
        for q in wheel(0.4, 0.26, "#d9dde0"):
            p.add(q.at(s * 0.8, y, 0))
p.add(box(1.96, 0.12, 0.2, 0.04).at(0, -1.56, 0.36).mat("plain", "#3a3f45", 0.5), quad("plate", 0.42, 0.21).at(0, -1.63, 0.5))
p.add(box(1.3, 1.6, 0.16, 0.05).at(0, 0.2, 3.26).mat("plain", "#dfe3e2", 0.5))

# 走ってくるタクシー (正面が -Y)
p = Prop("gotanda_mover", ao=0.6)
L = 1.05
body = slab([(-L, 0.26), (-L, 0.66), (-L + 0.06, 0.76), (-0.56, 0.84), (-0.30, 1.24), (-0.16, 1.29), (0.62, 1.29), (0.82, 1.18), (L - 0.05, 0.84), (L, 0.26)], 1.62, 0.09)
body.warp(lambda v: Vector((v.z - 0.81, v.x, v.y)))
body.warp(lambda v: Vector((v.x * (1 - 0.17 * max(0, v.z - 0.8) / 0.5), v.y, v.z)))
c0 = sum((v for v in body.v), Vector()) / len(body.v)
if sum(newell([body.v[i] for i in f]).dot(sum((body.v[i] for i in f), Vector()) / len(f) - c0) for f in body.f) < 0:
    body.f, body.uv = [tuple(reversed(f)) for f in body.f], [list(reversed(f)) for f in body.uv]
body.sharp = 35
p.add(body.mat("plain", "#ffc21a", 0.16, 0, 0.08))


def pane(pts, ref, color="#1d2b38"):
    return fit_normals(Part(pts, [tuple(range(len(pts)))]), ref).mat("plain", color, 0.04, 0.0)


p.add(pane([(-0.66, -0.575, 0.88), (0.66, -0.575, 0.88), (0.585, -0.345, 1.225), (-0.585, -0.345, 1.225)], (0, -1, 0.5)))
p.add(pane([(-0.60, 0.985, 0.90), (0.60, 0.985, 0.90), (0.54, 0.86, 1.16), (-0.54, 0.86, 1.16)], (0, 1, 0.2)).at(0, 0.015, 0))
for s in (-1, 1):
    x = lambda z: s * (0.812 * (1 - 0.17 * max(0, z - 0.8) / 0.5) + 0.004)
    for a in ([(-0.46, 0.89), (0.10, 0.89), (0.10, 1.21), (-0.24, 1.21)], [(0.17, 0.89), (0.80, 0.89), (0.68, 1.21), (0.17, 1.21)]):
        p.add(pane([(x(z), y, z) for y, z in a], (s, 0, 0)))
    p.add(box(0.012, 1.9, 0.14).at(s * 0.815, 0, 0.5).mat("plain", "#20242a", 0.4))
    for y in (-0.62, 0.64):
        for q in wheel(0.265, 0.2, "#f2f2ee"):
            p.add(q.at(s * 0.74, y, 0))
    p.add(cyl(0.15, 0.06, 18).rx(90).at(s * 0.55, -1.03, 0.60).mat("plain", "#f4f6f7", 0.2, 0.8), lathe([(0.12, 0), (0.07, 0.035), (0, 0.045)], 16, False).rx(90).at(s * 0.55, -1.088, 0.60).mat("plain", "#fff6d8", 0.1, 0, 0.95))
    p.glow((s * 0.55, -1.16, 0.60), "#fff0c0", 0.42)
    p.add(ball(0.085, 9, 6).scale(0.8, 0.6, 1).at(s * 0.86, -0.40, 0.94).mat("plain", "#20242a", 0.2), box(0.2, 0.03, 0.08).at(s * 0.6, 1.055, 0.64).mat("plain", "#ff2a1c", 0.3, 0, 0.6))
p.add(box(1.56, 0.1, 0.15, 0.03).at(0, -1.06, 0.26).mat("plain", "#2b3036", 0.35), box(0.62, 0.02, 0.14, 0.01).at(0, -1.065, 0.52).mat("plain", "#1a1c1f", 0.5), quad("plate", 0.32, 0.16).at(0, -1.12, 0.26))
p.add(box(0.62, 0.2, 0.2, 0.06, 2).at(0, 0.05, 1.28).mat("plain", "#fff8e4", 0.3, 0, 0.8), text("タクシー", 0.125, 0.02, "#c8321e", 0.3).at(0, -0.06, 1.32))
