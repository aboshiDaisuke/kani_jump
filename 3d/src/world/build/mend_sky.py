"""浜の空の写真には、つなぎ目で縦にまっすぐ切れた雲がある。同じ空の別の雲を 1 つ、切れ目の手前に重ねてかくす。

    python3 mend_sky.py <直す前の sky_beach.webp> <出力.webp>

pack_sky.py で作り直した sky_beach.webp に、1 回だけかける (かけた物にもう一度かけない)。
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

FROM = (680, 622, 796, 712)  # 借りる雲 (左 上 右 下)
TO = (1482, 846, 150, 156)  # 重ねる所 (中心 x y, 幅 高さ)

a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def blur(c, r):
    k = np.exp(-0.5 * (np.arange(-3 * int(r + 1), 3 * int(r + 1) + 1) / r) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        c = np.apply_along_axis(np.convolve, axis, c, k, "same")
    return c


x0, y0, x1, y1 = FROM
c = a[y0:y1, x0:x1]
h, w = c.shape[:2]
t = np.linspace(0, 1, w)[None, :, None]
sky = c[:, :5].mean(1)[:, None] * (1 - t) + c[:, -5:].mean(1)[:, None] * t
blue = lambda q: q[..., 2] - q[..., 0]
alpha = smooth(0.14, 0.6, 1 - blue(c) / np.maximum(blue(sky), 1))
Y, X = np.mgrid[0:h, 0:w]
alpha *= smooth(0, 14, np.minimum(X, w - 1 - X)) * smooth(0, 10, Y) * (1 - smooth(0.55, 0.92, Y / h))  # 下はもやに溶かす
# ふちの画素には空の青がまざっているので、色は雲の中身から外へ広げる
core = (alpha > 0.85).astype(np.float32)[..., None]
near, wide = (blur(np.dstack([c * core, core]), r) for r in (2.5, 9))
spread = np.where(near[..., 3:] > 0.05, near[..., :3] / np.maximum(near[..., 3:], 1e-3), wide[..., :3] / np.maximum(wide[..., 3:], 1e-3))
color = c * core + spread * (1 - core)

cx, cy, W, H = TO
big = lambda q: np.asarray(Image.fromarray(q[:, ::-1].astype(np.float32)).resize((W, H), Image.BICUBIC))
alpha = np.clip(big(alpha), 0, 1)[..., None]
color = np.dstack([big(color[..., k]) for k in range(3)])
d = a[cy - H // 2:cy - H // 2 + H, cx - W // 2:cx - W // 2 + W]
haze = np.array([178, 192, 208], np.float32)  # まわりの低い雲の色へ少し寄せる
low = np.linspace(0.12, 0.5, H)[:, None, None]
d[:] = d * (1 - alpha) + (color * (1 - low) + haze * low) * alpha

with tempfile.TemporaryDirectory() as tmp:
    png = Path(tmp) / "a.png"
    Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(png, compress_level=1)
    subprocess.run(["cwebp", "-quiet", "-m", "6", "-sharp_yuv", "-q", "90", str(png), "-o", sys.argv[2]], check=True)
