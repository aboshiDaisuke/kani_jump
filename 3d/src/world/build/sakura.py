"""葉のアトラス (tex/foliage.webp) の空きマスへ、桜の花のかたまりを描き足す。  python3 sakura.py <foliage.webp>

ほかのマスの画素は、読んだまま書きもどす。
"""
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

X, Y, W, H = json.loads((Path(__file__).resolve().parent.parent / "foliage_cells.json").read_text())["cells"]["sakura"]
S = 3  # 大きく描いて縮める
rng = random.Random(12)
im = Image.new("RGBA", (W * S, H * S), (246, 176, 200, 0))
d = ImageDraw.Draw(im)
mix = lambda a, b, t: tuple(round(p + (q - p) * t) for p, q in zip(a, b))


def flower(x, y, r, t):
    turn = rng.uniform(0, 6.28)
    squash = rng.uniform(0.6, 1)
    lean = rng.uniform(0, 3.14)
    def at(a, k):
        u, v = math.cos(a) * k, math.sin(a) * k * squash
        return x + u * math.cos(lean) - v * math.sin(lean), y + u * math.sin(lean) + v * math.cos(lean)
    base = mix((226, 122, 160), (255, 236, 243), t)
    for k in range(5):  # 先が少し割れた花びら
        a = turn + k * 2 * math.pi / 5
        pts = [at(a + o, r * q) for o, q in ((0, 0.1), (-0.42, 0.55), (-0.40, 0.88), (-0.16, 1.02), (0, 0.88), (0.16, 1.02), (0.40, 0.88), (0.42, 0.55))]
        d.polygon(pts, fill=mix(base, (255, 255, 255), rng.uniform(0, 0.25)) + (255,), outline=mix(base, (214, 104, 146), 0.38) + (255,))
    for k in range(5):
        a = turn + (k + 0.5) * 2 * math.pi / 5
        px, py = at(a, r * 0.36)
        d.line([(x, y), (px, py)], fill=(214, 92, 130, 255), width=S)
    d.ellipse([x - r * 0.15, y - r * 0.15, x + r * 0.15, y + r * 0.15], fill=(236, 158, 92, 255))


spots = []
while len(spots) < 520:
    a, k = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random())
    edge = 0.80 + 0.10 * math.sin(a * 3 + 1) + 0.07 * math.sin(a * 7)
    spots.append((0.5 + math.cos(a) * k * edge * 0.47, 0.5 + math.sin(a) * k * edge * 0.45, k))
for i, (x, y, k) in enumerate(sorted(spots, key=lambda s: -s[2] + rng.uniform(-0.35, 0.35))):
    t = min(1, max(0, i / len(spots) * 0.75 + (0.5 - y) * 0.6 + rng.uniform(-0.05, 0.25)))
    flower(x * W * S, y * H * S, rng.uniform(13, 19) * S, t)
im = im.resize((W, H), Image.LANCZOS)

path = Path(sys.argv[1])
atlas = Image.open(path).convert("RGBA")
atlas.paste(im, (X, Y))
atlas.save(path, quality=96, alpha_quality=100, method=6, exact=True)
