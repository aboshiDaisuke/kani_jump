"""ニューヨークの空。青い夜と、町明かり。段々の摩天楼・つり橋・三日月。  python3 sky_newyork.py"""
from skykit import *

# 真うしろの継ぎ目 (±180 度) をまたぐ形は、絵の横いっぱいに のびてしまうので止める
inside = lambda polys: [[(min(179.9, max(-179.9, a)), e) for a, e in q] for q in polys]

rng = np.random.default_rng(12)
c = gradient([(0, "#c07ab8"), (4, "#8a6cc4"), (12, "#4a5cc0"), (28, "#2b44a0"), (55, "#1c2f7c"), (90, "#142464")])
# うすい雲。下から町明かりで そまる
n = noise(2.6, 5) * 0.6 + noise(6.5, 8) * 0.4
cloud = smooth(0.50, 0.72, n) * smooth(3, 12, EL) * (1 - smooth(38, 65, EL))
c = over(c, cloud * 0.42, srgb("#8f86dc"))
# 星
stars = []
for _ in range(330):
    a, e = rng.uniform(-180, 180), 9 + 78 * rng.random() ** 1.2
    s = rng.uniform(0.09, 0.22) * (1 + e / 60)
    stars.append([(a - s * 1.4, e), (a, e - s), (a + s * 1.4, e), (a, e + s)])
c = over(c, mask(inside(stars)) * (1 - cloud * 0.8), srgb("#f4f6ff"))
# 三日月 (正面の少し右)
A, E = 5, 17
c = c + (glow(A, E, 9) * 0.30)[..., None] * srgb("#ffe9b8")
ring = lambda a, e, r: [(a + r * np.sin(t) / np.cos(np.radians(e)), e + r * np.cos(t)) for t in np.linspace(0, 2 * np.pi, 40, endpoint=False)]
moon = np.clip(mask([ring(A, E, 2.5)]) - mask([ring(A + 1.35, E + 0.75, 2.2)]), 0, 1)
c = over(c, moon, srgb("#fff3cc"))


def city(seed, lo, hi, tone, lit, density, spire=0.25, skip=None):
    """段々の摩天楼の影絵と、窓の明かり"""
    r = np.random.default_rng(seed)
    body, wins, a = [], [], -180.0
    while a < 180:
        w = r.uniform(2.2, 5.0)
        h = r.uniform(lo, hi) * (1.25 if r.random() < 0.2 else 1)
        if skip and skip[0] < a < skip[1]:
            h = r.uniform(1.5, 3.0)
        z, k = 0.0, 1.0
        for step in range(r.integers(1, 4)):
            top = h * (0.62 if step == 0 else 0.84 if step == 1 else 1.0)
            body.append(rect(a, w * k, 0, top))
            z, k = top, k * 0.66
        kind = r.random()
        if kind < spire:  # とがった屋根
            body.append([(a - w * k * 0.7, z), (a + w * k * 0.7, z), (a, z + h * 0.24)])
            body.append(rect(a, 0.12, z, z + h * 0.42))
        elif kind < spire + 0.2:  # 水のタンク
            body += [rect(a, 0.7, z + 0.4, z + 1.2), [(a - 0.45, z + 1.2), (a + 0.45, z + 1.2), (a, z + 1.65)], rect(a - 0.25, 0.08, z, z + 0.5), rect(a + 0.25, 0.08, z, z + 0.5)]
        for x in np.arange(a - w / 2 + 0.3, a + w / 2 - 0.2, 0.52):
            for e in np.arange(0.5, h, 0.72):
                lim = 0.5 if e < h * 0.6 else 0.31 if e < h * 0.82 else 0.19
                if abs(x - a) < w * lim and r.random() < density:
                    wins.append((r.random(), rect(x, 0.24, e, e + 0.38)))
        a += w * r.uniform(0.72, 1.0)
    global c
    c = over(c, mask(inside(body)), srgb(tone))
    for i, t in enumerate(lit):
        c = over(c, mask(inside([q for u, q in wins if i / len(lit) <= u < (i + 1) / len(lit)])) * 0.92, srgb(t))


city(1, 8, 17, "#5c66b8", ("#f2c8a8", "#c8b8f0"), 0.28)
city(2, 5, 12, "#3a478f", ("#ffd48a", "#ffc070", "#a8d8ff"), 0.36, 0.3)
# つり橋の影 (左右のひらけた所)
for m, tone in ((36, "#2a3476"), (-42, "#2a3476")):
    P, L = [], []
    for t in (-9, 9):
        P += [rect(m + t, 1.5, 0, 9.4), rect(m + t, 1.9, 9.2, 9.9)]
    P.append(rect(m, 46, 2.0, 2.7))
    cable = lambda x: 3.0 + 6.4 * (min(abs(x - 9), abs(x + 9)) / 9 - 1) ** 2 if abs(x) < 9 else max(2.4, 9.4 - 7.0 * ((abs(x) - 9) / 13) ** 0.8)
    xs = np.linspace(-22, 22, 89)
    for x0, x1 in zip(xs, xs[1:]):
        P.append([(m + x0, cable(x0) - 0.10), (m + x1, cable(x1) - 0.10), (m + x1, cable(x1) + 0.12), (m + x0, cable(x0) + 0.12)])
    P += [rect(m + x, 0.07, 2.5, cable(x)) for x in xs[::3]]
    c = over(c, mask(P), srgb(tone))
    c = over(c, mask([rect(m + x, 0.22, cable(x) + 0.05, cable(x) + 0.33) for x in xs[::4]]), srgb("#ffe2a0"))
# 遠くの灯をかかげた像 (右うしろ)
S = 66
c = over(c, mask([rect(S, 2.2, 0, 2.6), rect(S, 1.5, 2.6, 3.4), [(S - 0.62, 3.4), (S + 0.62, 3.4), (S + 0.34, 7.2), (S - 0.34, 7.2)], ring(S, 7.6, 0.42), [(S + 0.12, 6.8), (S + 0.42, 6.6), (S + 0.85, 9.0), (S + 0.62, 9.1)], *[[(S + 0.42 * np.sin(t) - 0.06, 7.7 + 0.42 * np.cos(t)), (S + 0.42 * np.sin(t) + 0.06, 7.7 + 0.42 * np.cos(t)), (S + 0.95 * np.sin(t), 7.7 + 0.85 * np.cos(t))] for t in (-1.0, -0.5, 0, 0.5, 1.0)]]), srgb("#2c5f80"))
c = over(c, mask([ring(S + 0.74, 9.45, 0.34)]), srgb("#ffdc80"))
c = c + (glow(S + 0.74, 9.45, 1.6) * 0.5)[..., None] * srgb("#ffc860")
save("newyork", c, "#b078bc", 0.42, 3.0)
