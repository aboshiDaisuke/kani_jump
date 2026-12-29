"""京都の空。金色の秋の午後と、色づいた東の山なみ、山のお寺の影絵。  python3 sky_kyoto.py"""
from skykit import *

# 高い所は町の空の雲を借り、低い所 (ビルが描いてある) は うすい金色の空に置きかえる
low = gradient([(0, "#f6dcb4"), (5, "#f3e2c6"), (11, "#cfe0e8"), (18, "#a9cdea"), (90, "#7fb2e0")])
n = noise(9, 5)
low = over(low, smooth(0.52, 0.74, n) * smooth(3, 9, EL) * 0.75, srgb("#fff3df"))
c = over(load("town") * srgb("#fff2e2"), 1 - smooth(10.5, 17, EL), low)
c = over(c, glow(140, 34, 34) * 0.35, srgb("#ffe2ae"))


def hills(base, amp, seed):
    def h(a):
        r = np.radians(a)
        return base + amp * (0.55 * np.sin(r * 4 + seed) + 0.30 * np.sin(r * 9 + seed * 2.3) + 0.15 * np.sin(r * 21 + seed * 4.1)) + 0.10 * np.sin(np.radians(a) * 97 + seed)
    return h


def temple(az, el, s):
    """山の中のお寺。反った屋根を 2 段"""
    out = [rect(az, 1.9 * s, el - 0.4, el + 0.55 * s)]
    for w, z, t in ((3.2, 0.5, 0.62), (2.2, 1.25, 0.70)):
        out.append([(az - w * s / 2, el + (z + 0.10) * s), (az - w * s * 0.30, el + (z + 0.20) * s), (az - w * s * 0.20, el + (z + t) * s), (az + w * s * 0.20, el + (z + t) * s),
                    (az + w * s * 0.30, el + (z + 0.20) * s), (az + w * s / 2, el + (z + 0.10) * s), (az + w * s * 0.4, el + (z - 0.04) * s), (az - w * s * 0.4, el + (z - 0.04) * s)])
    out.append(rect(az, 1.3 * s, el + 0.9 * s, el + 1.35 * s))
    return out


def tower(az, el, s):
    """五重塔"""
    out = []
    for i in range(5):
        w, z = (2.3 - 0.22 * i) * s, el + 0.72 * i * s
        out.append(rect(az, w * 0.52, z - 0.1, z + 0.5 * s))
        out.append([(az - w / 2, z + 0.47 * s), (az - w * 0.30, z + 0.52 * s), (az - w * 0.16, z + 0.78 * s), (az + w * 0.16, z + 0.78 * s), (az + w * 0.30, z + 0.52 * s), (az + w / 2, z + 0.47 * s), (az, z + 0.40 * s)])
    out.append(rect(az, 0.07 * s, el + 3.6 * s, el + 4.7 * s))
    return out


tex, fine = noise(60, 3, 4), noise(150, 8, 3)
for base, amp, seed, far, tones in ((7.4, 2.3, 1.0, "#b3b4cc", None), (5.3, 1.9, 4.4, "#a3909a", ("#a87a5e", "#c08a5a")), (3.3, 1.1, 2.2, "#8f6a50", ("#c8582e", "#e0a040"))):
    m = ridge(hills(base, amp, seed))
    tone = np.broadcast_to(srgb(far), c.shape)
    if tones:  # 木々の色むら
        tone = over(over(tone, smooth(0.42, 0.62, tex) * 0.75, srgb(tones[0])), smooth(0.54, 0.72, fine) * 0.7, srgb(tones[1]))
        tone = over(tone, smooth(0.50, 0.66, noise(40, 21, 3)) * 0.55, srgb("#6f7a52"))
    if seed == 2.2:  # 影絵は、手前の山のうしろに立てる
        c = over(c, mask(tower(-13.5, 3.6, 1.0) + temple(9.5, 3.7, 0.95) + temple(-34, 3.6, 1.3) + tower(38, 3.4, 1.2)), srgb("#7b5f66"))
    c = over(c, m, tone)
    c = c * (1 - m[..., None] * 0.35 * np.exp(-EL / 2.5)[..., None]) + srgb("#f0cfa4") * (m * 0.35 * np.exp(-EL / 2.5))[..., None]
save("kyoto", c, "#efd2ac", 0.62)
