"""京都の空。秋の夕方に近い、金色の午後と、重なる山なみ。  python3 sky_kyoto.py"""
from skykit import *

c = load("town") * srgb("#fff0dc")
for h, tone, seed in ((5.2, "#a9a2b4", 1), (3.4, "#8d7f86", 2)):
    c = over(c, ridge(lambda a, h=h, s=seed: h + 1.6 * np.sin(np.radians(a) * 5 + s) + 0.8 * np.sin(np.radians(a) * 13 + s * 2)), srgb(tone))
save("kyoto", c, "#e8cdb0", 0.45)
