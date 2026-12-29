"""パリの空。桃色からうす紫の夕焼けに、金色のうす雲と、遠くの屋根。  python3 sky_paris.py"""
from skykit import *

rng = np.random.default_rng(7)
c = gradient([(0, "#ffd9b0"), (4, "#ffbcae"), (9, "#f59dbb"), (18, "#c394d8"), (42, "#978fdc"), (90, "#6a7cd0")])
# 正面の奥の金色の光と、右うしろの太陽
c = over(c, glow(4, 2, 26) * 0.55, srgb("#ffdc9c"))
c = over(c, glow(156, 24, 30) * 0.8, srgb("#ffe2a8"))
# うすい雲。まちの空の雲の形を借りて、下は金色、上は桃色に染める
town = load("town")
white = town.min(-1) / np.maximum(town.max(-1), 1e-3)
cloud = smooth(0.30, 0.85, white) * smooth(13, 24, EL) * (1 - smooth(58, 82, EL))
warm = np.exp(-np.maximum(EL - 6, 0) / 20)[..., None]
lit_ = np.clip(town.mean(-1) * 1.5, 0.25, 1)[..., None]
tint = (srgb("#ffdcb4") * warm + srgb("#ffc6da") * (1 - warm)) * lit_ + srgb("#a886c8") * (1 - lit_)
c = over(c, cloud * 0.66, tint)
# 地平線の近くは、ちぎれて長くのびた雲
soft, fine_ = noise(3, 3, 4), noise(9, 5, 4)
band = np.sin(EL * 0.75 + 7 * soft + 1.2) * 0.5 + 0.5
low = smooth(0.50, 0.95, band * 0.6 + fine_ * 0.75) * smooth(5, 9, EL) * (1 - smooth(17, 27, EL))
c = over(c, low * 0.40, srgb("#ffe0b6"))
# 遠くの町の屋根。奥の列ほど、空にとける
for layer, (lo, hi, col) in enumerate(((3.4, 5.2, "#e9a9a8"), (2.0, 3.9, "#c690a6"))):
    polys, x = [], -180.0
    while x < 180:
        w, h = rng.uniform(3.2, 7.5), rng.uniform(lo, hi)
        polys.append([(x, 0), (x + w, 0), (x + w, h), (x + w - 0.45, h + 0.85), (x + 0.45, h + 0.85), (x, h)])
        for _ in range(rng.integers(1, 4)):
            polys.append(rect(x + rng.uniform(0.7, w - 0.7), 0.34, h, h + rng.uniform(1.2, 1.7)))
        if rng.random() < 0.16:  # 丸屋根と塔
            m = x + w / 2
            polys.append([(m + 1.25 * np.cos(t), h + 0.7 + 2.1 * np.sin(t)) for t in np.linspace(0, np.pi, 12)])
            polys.append(rect(m, 0.18, h + 2.6, h + 4.0))
        x += w
    c = over(c, mask(polys) * 0.9, srgb(col))
    if layer == 1:  # 窓の明かり
        dots = [rect(rng.uniform(-180, 180), 0.16, e, e + 0.26) for e in rng.uniform(0.9, 2.8, 420)]
        c = over(c, mask(dots) * 0.8, srgb("#ffe6a6"))
# 塔の影絵。道の上の塔と二つ並んで見えないように、みくちゃんのうしろの空に置く
T = -148
half = lambda z: 4.6 * np.exp(-z / 6.0) + 0.16
zs = np.linspace(0, 23, 24)
tower = [[(T - half(z), z) for z in zs] + [(T, 25)] + [(T + half(z), z) for z in zs[::-1]]]
hole = [[(T + 3.0 * np.cos(t), 2.0 + 2.2 * np.sin(t)) for t in np.linspace(0, np.pi, 14)] + [(T - 3.0, 0), (T + 3.0, 0)], [(T - 1.1, 5.4), (T + 1.1, 5.4), (T + 0.6, 8.4), (T - 0.6, 8.4)]]
decks = [rect(T, 2 * half(4.6) + 1.2, 4.5, 5.2), rect(T, 2 * half(9) + 0.9, 8.7, 9.3), rect(T, 1.1, 22.4, 23.0)]
c = over(c, np.maximum(np.clip(mask(tower) - mask(hole), 0, 1), mask(decks)) * 0.85, srgb("#a8708e"))
save("paris", c, "#f7cbc8", 0.55, 2.2)
